"""Paired, offline competing-load experiment on fresh Sionna PHY estimates."""
import argparse, csv, json, itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from backhaul_lab.rate_sionna_phy import (sha, reference, choose_modes, mode_record,
                                          MODES, N, replay_config)
from backhaul_lab.rate_study import StudyPolicy
from backhaul_lab.rate_control import calibrate
from backhaul_lab.rate_experiment import trial, burst, table, dump
from backhaul_lab.rate_sim import Simulator

LINKS = [('los',6), ('wall',0), ('wall',6)]
DESIGN = [('quiet',0)] + list(itertools.product(('pulse','late','present'),(50,100)))
POLICIES = ('calibrated','adaptive','goodput-following')
SEEDS = list(range(3001,3101))

def sweep(phy):
    meta=json.loads((phy/'manifest.json').read_text())
    assert meta['status']=='completed' and meta['reference']==reference()
    assert sha(phy/'phy_modes.csv')==meta['phy_csv_sha256']
    modes=[]
    with (phy/'phy_modes.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            m,k,n,e,b,d=map(int,(row[key] for key in
                ('bits_per_symbol','k','n','block_errors','blocks','margin_db')))
            assert b==meta['blocks_per_cell'] and n==N
            (a,den),=[(a,z) for q,a,z in MODES if q==m and N*a//z==k]
            modes.append(mode_record(row['state'],d,m,a,den,e,b))
    assert len(modes)==48
    return choose_modes(modes)

class PathLoad(Simulator):
    def __init__(self,cfg,seed,profile,load,probe=False):
        super().__init__(cfg,profile,seed)
        self.load=load
        self.probe=probe
        if probe:
            self.seed+=500000  # same link-scale draw, independent calibration noise

    def conditions(self,t):
        active=(self.scenario=='present' or (not self.probe and
                (self.scenario=='late' or (self.scenario=='pulse' and 48<=t<96))))
        return self.base, self.load if active else 0

def run_one(job):
    cfg,link,seed=job
    results,windows=[],[]
    for profile,load in DESIGN:
        pre=PathLoad(cfg,seed,profile,load,True)
        initial,status,trace=calibrate(lambda r:burst(pre,r,cfg),cfg)
        for policy in POLICIES:
            sim=PathLoad(cfg,seed,profile,load)
            rows,summary=trial(sim,cfg,policy,initial,profile,seed,policy_factory=StudyPolicy)
            key=dict(link=link,profile=profile,load_mbps=load,seed=seed,policy=policy)
            assert len(rows)==24 and all(r['start']==i*6 for i,r in enumerate(rows))
            assert summary['wall_s']==144 and all(r['end']<=r['elapsed_s'] for r in rows)
            assert all(0<=r['lost']<=r['packets'] for r in rows)
            rec=dict(**key,service_mbps=sim.base,initial_mbps=initial,calibration=status,
                     probe_s=pre.now(),valid=summary['valid'],valid_loss_pct=summary['loss_pct'],
                     verified_mbps=summary['verified_wall_mbps'],valid_p95_ms=summary['phone_p95_ms'])
            for name,slice_ in [('all',rows),('first',rows[:8]),('middle',rows[8:16]),('last',rows[16:])]:
                packets=sum(r['packets'] for r in slice_)
                lost=sum(r['lost'] for r in slice_)
                rec[name+'_loss_pct']=100*lost/packets
                rec[name+'_mbps']=sum(r['received_bits'] for r in slice_)/1e6/(6*len(slice_))
                rec[name+'_valid']=sum(not r['invalid'] for r in slice_)
            results.append(rec)
            for r in rows:
                windows.append(dict(**key,**{k:r[k] for k in ('window','start','end','offered',
                    'packets','lost','received_bits','phone_p95_ms','invalid','decision','next_rate')}))
    return results,windows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--phy',type=Path,default=Path('data/phy'))
    ap.add_argument('--out',type=Path,default=Path('data/load'))
    ap.add_argument('--jobs',type=int,default=4)
    a=ap.parse_args()
    selected=sweep(a.phy)
    jobs=[]
    rates={}
    for state,db in LINKS:
        cfg,service=replay_config(selected,db)
        link=f'{state}-{db}'
        rates[link]=cfg['sim']['base_capacity_mbps']=service[state]
        assert service[state]*.9*.975>100 # no zero-service clipping in this design
        jobs.extend((cfg,link,seed) for seed in SEEDS)
    a.out.mkdir(parents=True,exist_ok=False)
    meta=dict(status='running',design=DESIGN,policies=POLICIES,seeds=SEEDS,
              nominal_mbps=rates,phy_hash=sha(a.phy/'phy_modes.csv'),
              locked_hash=sha(Path('data/simulation/rate-v1/locked.json')))
    dump(a.out/'manifest.json',meta)
    records=[]
    with (a.out/'windows.csv').open('w',newline='') as f, ProcessPoolExecutor(a.jobs) as pool:
        for i,(trials,rows) in enumerate(pool.map(run_one,jobs,chunksize=2),1):
            if i==1:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
            records.extend(trials)
            writer.writerows(rows)
            if i%25==0: print(i,'/',len(jobs),flush=True)
    assert len(records)==6300
    table(a.out/'trials.csv',records)
    meta.update(status='completed',trials=len(records),trials_sha256=sha(a.out/'trials.csv'),
                windows_sha256=sha(a.out/'windows.csv'))
    dump(a.out/'manifest.json',meta)

if __name__=='__main__':
    main()
