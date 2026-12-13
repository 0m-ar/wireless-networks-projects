"""Reuse the project's coded-link chain with new Sionna RT LOS paths."""
import argparse, math, json
from pathlib import Path
import backhaul_lab.rate_sionna_phy as phy
from backhaul_lab.rate_experiment import table,dump
from importlib.metadata import version

def trace():
    import sionna.rt as rt
    import mitsuba as mi
    assert version('sionna-rt')=='2.2.1'
    tx=15
    distance=5
    cases=[]
    for ghz in (2.4,5):
        scene=rt.load_scene()
        scene.frequency=ghz*1e9
        spec=dict(num_rows=1,num_cols=1,pattern="iso",polarization="V")
        scene.tx_array=rt.PlanarArray(**spec)
        scene.rx_array=rt.PlanarArray(**spec)
        scene.add(rt.Transmitter("camera",position=[0,0,1.5],power_dbm=tx))
        scene.add(rt.Receiver("satellite",position=[distance,0,1.5]))
        paths=rt.PathSolver()(scene,max_depth=1,seed=42,los=True,samples_per_src=10000)
        valid=paths.valid.numpy().reshape(-1)
        assert valid.sum()==1
        a,t=paths.cir(out_type='numpy',normalize_delays=False)
        h=complex(a.reshape(-1)[valid][0])
        pl=-20*math.log10(abs(h))
        fspl=20*math.log10(4*math.pi*distance*ghz*1e9/299792458)
        assert abs(pl-fspl)<0.02
        for bw in ([20] if ghz==2.4 else [20,80]):
            noise=-174+phy.NF_DB+10*math.log10(bw*1e6)
            cases.append(dict(state=f'{ghz}GHz-{bw}',frequency_ghz=ghz,bw_mhz=bw,
                cir_real=h.real,cir_imag=h.imag,path_loss_db=pl,free_space_db=fspl,
                assumed_noise_dbm=noise,nominal_snr_db=tx-pl-noise))
    return dict(rt_version=rt.__version__,variant=mi.variant(),distance_m=distance,
        tx_dbm=tx,nf_db=phy.NF_DB,states=cases)

def main(out,device):
    ref=trace()
    print(ref,flush=True)
    widths={r['state']:r['bw_mhz'] for r in ref['states']}
    # Only the inputs, mode rate scaling, and group selection differ from the original PHY sweep.
    record=phy.mode_record
    def scaled(state,*args):
        r=record(state,*args)
        for name in ['raw_proxy_mbps','successful_service_mbps']:
            r[name]*=widths[state]*1e6/phy.BW_HZ
        return r
    def select(rows):
        chosen=[]
        for key in widths:
            group=[r for r in rows if r['state']==key]
            assert len(group)==len(phy.MODES)
            chosen.append(max((r for r in group if r['bler_wilson95_upper']<=.10),
                              key=lambda r:r['successful_service_mbps']))
        return chosen
    phy.reference=lambda:ref
    phy.mode_record=scaled
    phy.choose_modes=select
    phy.MARGINS=(0,)
    phy.phy_run(out,1024,64,device,13122026)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--out',type=Path,default=Path('data/access-phy'))
    arg.add_argument('--device',default='auto')
    a=arg.parse_args()
    main(a.out,a.device)
