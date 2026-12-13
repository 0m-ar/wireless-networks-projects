"""Optional Sionna PHY extension: replay archived RT CIRs through a coded link proxy.
No full 802.11ax MAC/PHY implementation. No synthetic PHY result fallback.
"""
import argparse
import csv
import hashlib
import importlib.metadata as md
import itertools
import json
import math
import random
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .collect import PROJECT_ROOT
from .rate_experiment import dump, settings, table
from .rate_study import SCENARIOS, POLICIES, aggregate, evaluate

REFERENCE = PROJECT_ROOT / 'data/sionna-backhaul/reference'
OLD = PROJECT_ROOT / 'data/simulation/rate-v2-study'
MODES = ((2, 1, 2), (2, 3, 4), (4, 1, 2), (4, 3, 4),
         (6, 2, 3), (6, 5, 6), (8, 3, 4), (8, 5, 6))
MARGINS = (0, 6, 12)
N = 1536
BW_HZ = 80e6
NF_DB = 7.0
SYMBOL_EFF = 0.5  # explicit hypothetical fraction of BW used for data symbols
TARGET_BLER = 0.10


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(directory=REFERENCE):
    directory = Path(directory)
    cfg = json.loads((directory/'config.json').read_text())
    result = json.loads((directory/'results.json').read_text())
    if result['sionna_rt'] != '2.2.1':
        raise ValueError('Expected the archived Sionna RT 2.2.1 reference')
    rows = []
    for row in result['paths']:
        h = complex(row['cir_real'], row['cir_imag'])
        gain = 10*math.log10(abs(h)**2)
        if row['valid_paths'] != 1 or abs(gain-row['gain_db']) > 1e-5 or abs(-gain-row['loss_db']) > 1e-5:
            raise ValueError('CIR and reported path gain do not match')
        noise = -174+10*math.log10(BW_HZ)+NF_DB
        snr = cfg['tx_power_dbm']+gain-noise
        rows.append(dict(state=row['scenario'],cir_real=h.real,cir_imag=h.imag,
                         path_loss_db=-gain,rx_dbm=cfg['tx_power_dbm']+gain,
                         assumed_noise_dbm=noise,nominal_snr_db=snr))
    if sorted(r['state'] for r in rows) != ['los','wall']:
        raise ValueError('Expected LOS and wall reference states')
    return dict(source='archived executed Sionna RT; no new RT solve',
                rt_version=result['sionna_rt'],results_sha256=sha(directory/'results.json'),
                config_sha256=sha(directory/'config.json'),frequency_hz=cfg['frequency_hz'],
                assumed_bw_hz=BW_HZ,assumed_nf_db=NF_DB,states=rows)


def wilson_upper(errors, total):
    if not 0 <= errors <= total or total <= 0:
        raise ValueError('Invalid block counts')
    z=1.95996398454
    p=errors/total
    return min(1,(p+z*z/(2*total)+z*math.sqrt(p*(1-p)/total+z*z/(4*total*total)))/(1+z*z/total))


def mode_record(state, margin, m, a, b, errors, blocks):
    k=N*a//b
    bler=errors/blocks
    raw=BW_HZ*SYMBOL_EFF*m*k/N/1e6
    return dict(state=state,margin_db=margin,bits_per_symbol=m,k=k,n=N,
                blocks=blocks,block_errors=errors,bler=bler,bler_wilson95_upper=wilson_upper(errors,blocks),
                raw_proxy_mbps=raw,successful_service_mbps=raw*(1-bler))


def choose_modes(rows):
    selected=[]
    for state,margin in itertools.product(('los','wall'), MARGINS):
        group=[r for r in rows if r['state']==state and r['margin_db']==margin]
        expected={(m,N*a//b,N) for m,a,b in MODES}
        if len(group)!=len(expected) or {(r['bits_per_symbol'],r['k'],r['n']) for r in group}!=expected:
            raise ValueError('Incomplete or duplicate PHY mode sweep')
        eligible=[r for r in group if r['bler_wilson95_upper']<=TARGET_BLER]
        if not eligible:
            raise ValueError(f'No supported PHY mode for {state}, {margin} dB; do not invent a fallback')
        selected.append(max(eligible,key=lambda r:r['successful_service_mbps']))
    return selected


def phy_run(out, blocks, batch, device, seed):
    # Imported only here so the existing offline test suite remains dependency-free.
    import torch
    from sionna.phy.mapping import Mapper, Demapper
    from sionna.phy.fec.ldpc import LDPC5GEncoder, LDPC5GDecoder
    version=md.version('sionna')
    if version != '2.2.1':
        raise RuntimeError(f'Expected Sionna 2.2.1, found {version}')
    if blocks < 100 or batch < 1:
        raise ValueError('Use at least 100 blocks per cell')
    if device=='auto': device='cuda:0' if torch.cuda.is_available() else 'cpu'
    ref=reference()
    out.mkdir(parents=True,exist_ok=False)
    meta=dict(status='running',phy_version=version,torch_version=torch.__version__,device=device,
              gpu=torch.cuda.get_device_name(device) if device.startswith('cuda') else None,
              reference=ref,seed=seed,blocks_per_cell=blocks,batch_size=batch,decoder_iterations=20,
              cuda_runtime=torch.version.cuda, snr_definition='Es/N0 after ideal scalar equalization',
              margin_grid_db=MARGINS,modes=MODES,symbol_efficiency=SYMBOL_EFF,target_bler=TARGET_BLER,
              limitations=['5G NR LDPC surrogate, not Wi-Fi 6 LDPC','single-path flat fading with perfect CSI',
                           'AWGN generated by seeded PyTorch; no interference waveform or MAC retries',
                           'constant successful-block service proxy; not a measured UDP capacity'])
    dump(out/'manifest.json',meta)
    rng=torch.Generator(device=device); rng.manual_seed(seed)
    rows=[]
    audits=[]
    controls=[]
    # Separate stream for controls: validating the chain must not change the sweep's samples.
    control_rng=torch.Generator(device=device); control_rng.manual_seed(seed+1)
    with torch.no_grad():
        for m,a,b in MODES:
            k=N*a//b
            enc=LDPC5GEncoder(k,N,num_bits_per_symbol=m,device=device)
            dec=LDPC5GDecoder(enc,hard_out=True,num_iter=20,device=device)
            mapper=Mapper('qam',m,device=device)
            demapper=Demapper('app','qam',m,device=device)
            control_bits=torch.randint(0,2,(16,k),generator=control_rng,device=device).float()
            coded=enc(control_bits)
            clean_symbols=mapper(coded)
            def check_shape(t,shape):
                if tuple(t.shape)!=tuple(shape):
                    raise RuntimeError(f"Expected {shape}, got {tuple(t.shape)}")
            check_shape(coded,(16,N))
            check_shape(clean_symbols,(16,N//m))
            if not torch.all((coded==0)|(coded==1)).item() or not clean_symbols.is_complex():
                raise RuntimeError("Expected binary coded bits and complex symbols")
            for case in ref['states']:
                ch=complex(case['cir_real'],case['cir_imag'])
                llr=demapper((ch*clean_symbols)/ch,torch.tensor(.01,device=device))
                check_shape(llr,(16,N))
                hard=dec(llr)
                check_shape(hard,(16,k))
                if ((llr>0)!=coded.bool()).any().item() or (hard!=control_bits).any().item():
                    raise RuntimeError("Noiseless coded-bit LLR or information-bit roundtrip failed")
            bad_noise=torch.complex(torch.randn(clean_symbols.shape,generator=control_rng,device=device),
                                    torch.randn(clean_symbols.shape,generator=control_rng,device=device))*math.sqrt(10/2)
            bad=dec(demapper(clean_symbols+bad_noise,torch.tensor(10.,device=device)))
            bad_blocks=int((bad!=control_bits).any(-1).sum().item())
            if bad_blocks<12:
                raise RuntimeError("Low-SNR negative control did not yield the expected high BLER")
            controls.append(dict(m=m,k=k,n=N,blocks=16,noiseless_block_errors_each_channel=0,
                                 minus10dB_block_errors=bad_blocks,information_shape=list(control_bits.shape),
                                 encoded_shape=list(coded.shape),symbols_shape=list(clean_symbols.shape),
                                 llr_shape=list(llr.shape),decoded_shape=list(hard.shape)))
            for state,margin in itertools.product(ref['states'],MARGINS):
                # Normalize received noise to unit-energy transmitted QAM symbols.
                # Retain the actual complex RT path coefficient, not just rounded dB.
                h=torch.tensor(complex(state['cir_real'],state['cir_imag']),dtype=torch.complex64,device=device)
                snr=10**((state['nominal_snr_db']-margin)/10)
                noise_var=float(abs(complex(state['cir_real'],state['cir_imag']))**2/snr)
                errors=0
                totals=torch.zeros(4,dtype=torch.float64,device=device)
                eq_variance=torch.tensor(1/snr,dtype=torch.float32,device=device)
                for start in range(0,blocks,batch):
                    size=min(batch,blocks-start)
                    bits=torch.randint(0,2,(size,k),generator=rng,device=device).float()
                    symbols=mapper(enc(bits))
                    nr=torch.randn(symbols.shape,generator=rng,device=device)
                    ni=torch.randn(symbols.shape,generator=rng,device=device)
                    y=h*symbols+torch.complex(nr,ni)*math.sqrt(noise_var/2)
                    eq=y/h
                    llrs=demapper(eq,eq_variance)
                    decoded=dec(llrs)
                    check_shape(symbols,(size,N//m))
                    check_shape(llrs,(size,N))
                    check_shape(decoded,(size,k))
                    totals+=torch.stack((symbols.abs().square().sum(),(eq-symbols).abs().square().sum(),
                                         (decoded!=bits).sum(),torch.isfinite(llrs).logical_not().sum())).double()
                    errors+=int((decoded!=bits).any(dim=-1).sum().item())
                energy,noise_energy,bit_errors,nonfinite=totals.tolist()
                measured=10*math.log10(energy/noise_energy)
                target=10*math.log10(snr)
                if nonfinite or not errors<=bit_errors<=errors*k or abs(measured-target)>.15:
                    raise RuntimeError(f"PHY power or error-count audit failed: {measured=} {target=}")
                audits.append(dict(state=state['state'],margin_db=margin,m=m,k=k,blocks=blocks,
                                   target_esn0_db=target,measured_esn0_db=measured,
                                   mean_symbol_energy=energy/(blocks*(N//m)),rx_noise_variance=noise_var,
                                   target_equalized_noise=1/snr,observed_equalized_noise=noise_energy/(blocks*(N//m)),
                                   nonfinite_llrs=int(nonfinite),bit_errors=int(bit_errors),block_errors=errors))
                rows.append(mode_record(state['state'],margin,m,a,b,errors,blocks))
                print(state['state'],margin,m,k,errors,'/',blocks,flush=True)
                # Persist finished cells even if a later configuration fails. Replay requires a completed manifest.
                table(out/'phy_modes.csv',rows)
                table(out/'noise_audit.csv',audits)
                dump(out/'tensor_and_decoder_controls.json',controls)
    table(out/'phy_modes.csv',rows)
    table(out/'noise_audit.csv',audits)
    dump(out/'tensor_and_decoder_controls.json',controls)
    selected=choose_modes(rows)
    table(out/'selected_modes.csv',selected)
    meta.update(status='completed',mode_rows=len(rows),phy_csv_sha256=sha(out/'phy_modes.csv'))
    dump(out/'manifest.json',meta)


def replay_config(selected, margin):
    cfg=settings(PROJECT_ROOT/'data/simulation/rate-v1/locked.json')
    rates={r['state']:r['successful_service_mbps'] for r in selected if r['margin_db']==margin}
    if set(rates)!= {'los','wall'} or not all(math.isfinite(v) and v>0 for v in rates.values()):
        raise ValueError('Missing positive state services')
    cfg['sim']['base_capacity_mbps']=rates['los']
    cfg['study']=dict(margin=.9,wall_ratio=rates['wall']/rates['los'])
    return cfg,rates


def paired_ci(values, draws=2000, seed=3107):
    if len(values)<2: raise ValueError('At least two paired observations required')
    rng=random.Random(seed)
    boot=sorted(st.median(rng.choices(values,k=len(values))) for _ in range(draws))
    return st.median(values),boot[round(.025*(draws-1))],boot[round(.975*(draws-1))]


def compare(new,old):
    index={(r['scenario'],int(r['seed']),r['strategy']):r for r in old}
    if len(index)!=len(old):
        raise ValueError("Duplicate archived pairing keys")
    groups=[]
    for scenario,policy in itertools.product(SCENARIOS,POLICIES):
        group=[r for r in new if r['scenario']==scenario and r['strategy']==policy]
        for metric in ('verified_wall_mbps','loss_pct'):
            values=[float(r[metric])-float(index[scenario,r['seed'],policy][metric]) for r in group]
            med,lo,hi=paired_ci(values)
            groups.append(dict(scenario=scenario,strategy=policy,metric=metric,n=len(values),
                               median_paired_delta=med,ci95_low=lo,ci95_high=hi))
    return groups


def evaluate_with_audit(job):
    return evaluate(job,phase_audit=True)


def replay(phy,out,margin,seeds,jobs):
    meta=json.loads((phy/'manifest.json').read_text())
    if meta['status']!='completed' or meta['phy_version']!='2.2.1' or meta['reference']!=reference() or meta['phy_csv_sha256']!=sha(phy/'phy_modes.csv'):
        raise ValueError('PHY provenance does not match completed reference study')
    rows=[]
    with (phy/'phy_modes.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            # Recompute rate and BLER from raw counts, instead of trusting derived values.
            m,k,n,err,blocks,mdB=[int(r[x]) for x in ('bits_per_symbol','k','n','block_errors','blocks','margin_db')]
            match=[(a,b) for mm,a,b in MODES if mm==m and N*a//b==k and n==N]
            if len(match)!=1 or blocks!=meta['blocks_per_cell']: raise ValueError('Unexpected mode record')
            rows.append(mode_record(r['state'],mdB,m,*match[0],err,blocks))
    cfg,rates=replay_config(choose_modes(rows),margin)
    old_meta=json.loads((OLD/'manifest.json').read_text())
    paired_seeds=old_meta['evaluation_seeds'][:seeds]
    if len(paired_seeds)!=seeds or seeds<2: raise ValueError('Request 2–100 archived paired seeds')
    out.mkdir(parents=True,exist_ok=False)
    manifest=dict(status='running',phy_manifest_sha256=sha(phy/'manifest.json'),phy_csv_sha256=sha(phy/'phy_modes.csv'),
                  old_trials_sha256=sha(OLD/'trials.csv'),margin_db=margin,service_proxy_mbps=rates,
                  paired_seeds=paired_seeds,policies=POLICIES,scenarios=SCENARIOS,
                  limitations=['same abstract queue and synthetic competing traffic as rate-v2-study',
                               'LOS proxy sets base service; existing wall-switch cases use wall/LOS ratio',
                               'other capacity changes remain abstract; per-seed jitter unchanged',
                               'paired CIs conditional on fixed PHY curve, not field uncertainty'])
    dump(out/'manifest.json',manifest)
    cal=[]; summary=[]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for i,(c,s) in enumerate(ex.map(evaluate_with_audit,((cfg,s,seed) for s in SCENARIOS for seed in paired_seeds),chunksize=2),1):
            cal.append(c);summary.extend(s)
            if i%seeds==0: print('Scenario',i//seeds,'/',len(SCENARIOS),flush=True)
    table(out/'calibrations.csv',cal);table(out/'trials.csv',summary)
    table(out/'comparison.csv',aggregate(summary))
    with (OLD/'trials.csv').open(newline='') as f: old=list(csv.DictReader(f))
    table(out/'paired_model_deltas.csv',compare(summary,old))
    manifest.update(status='completed',n_trials=len(summary));dump(out/'manifest.json',manifest)


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('inspect')
    a=sub.add_parser('phy');a.add_argument('--out',type=Path,required=True);a.add_argument('--blocks',type=int,default=1024);a.add_argument('--batch',type=int,default=32);a.add_argument('--device',default='auto');a.add_argument('--seed',type=int,default=17029)
    b=sub.add_parser('replay');b.add_argument('--phy',type=Path,required=True);b.add_argument('--out',type=Path,required=True);b.add_argument('--margin',type=int,choices=MARGINS,default=6);b.add_argument('--seeds',type=int,default=100);b.add_argument('--jobs',type=int,default=4)
    args=p.parse_args()
    if args.command=='inspect': print(json.dumps(reference(),indent=2))
    elif args.command=='phy': phy_run(args.out,args.blocks,args.batch,args.device,args.seed)
    else: replay(args.phy,args.out,args.margin,args.seeds,args.jobs)

if __name__=='__main__': main()
