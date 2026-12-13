"""Continuous synthetic VBR aggregate over archived Sionna PHY service curves."""
from pathlib import Path
import argparse, itertools, random
import numpy as np
from load_sweep import (sweep, replay_config, LINKS, POLICIES, PathLoad, calibrate,
                        burst, StudyPolicy, table, dump, sha)
from backhaul_lab.rate_control import Observation, gate

SEEDS=range(4001,4101)
COUNTS=(4,8,16,24)
LOADS=(0,50,100)
SECONDS=144
SPS=20
W=4
METRICS=['shed_pct','loss_pct','useful_mbps','retained_pct','cameras95_pct',
         'jain','queue_p95_ms','queue_variation_ms']

def streams():
    # Each source spends 72 seconds in either state, in independently shuffled 2 s runs.
    traces=[]
    for seed in SEEDS:
        rng=np.random.default_rng(seed)
        arr=rng.permuted(np.tile([3.,7.],(max(COUNTS),SECONDS//4)),axis=1)
        traces.append(arr.T.repeat(2,axis=0))
    demand=np.array(traces)
    assert np.all(demand.mean(axis=1)==5)
    return demand

def baseline(cfg):
    starts=[]; scales=[]; uncertain=[]
    for seed in SEEDS:
        pre=PathLoad(cfg,seed,'quiet',0,True)
        rate,status,_=calibrate(lambda r:burst(pre,r,cfg),cfg)
        starts.append(rate); scales.append(pre.base)
        uncertain.append(int(status!='confirmed tested rate'))
    noise=cfg['sim']['capacity_noise_fraction']
    service=np.array([np.random.default_rng(100000+s).uniform(1-noise,1+noise,SECONDS*SPS)
                      for s in SEEDS])*np.array(scales)[:,None]
    return starts, uncertain, service

def simulate(cfg,starts,service,src,policy):
    count=len(SEEDS)
    capacity=service.T/SPS
    demand=src.sum(axis=2)
    q=np.zeros(count)
    accepted=np.zeros_like(demand)
    offered=np.zeros_like(demand)
    delivered=np.zeros_like(demand)
    delay=np.zeros_like(service)
    ctl=[StudyPolicy(policy,r,cfg) for r in starts]
    for second in range(SECONDS):
        if second%W==0:
            limits=np.array([p.rate for p in ctl])
        offered[:,second]=np.minimum(limits,demand[:,second])
        tick_in=offered[:,second]/SPS
        previous=q
        losses=np.zeros(count)
        for step in range(second*SPS,(second+1)*SPS):
            balance=q+tick_in-capacity[step]
            losses+=np.maximum(0,balance-cfg['sim']['buffer_mbit'])
            q=np.clip(balance,0,cfg['sim']['buffer_mbit'])
            delay[:,step]=1000*q/service[:,step]
        accepted[:,second]=offered[:,second]-losses
        delivered[:,second]=accepted[:,second]+previous-q
        if (second+1)%W==0:
            end=second+1
            offered_w=offered[:,end-W:end].sum(axis=1)
            received_w=delivered[:,end-W:end].sum(axis=1)
            lost_w=offered_w-accepted[:,end-W:end].sum(axis=1)
            for i,p in enumerate(ctl):
                rate=offered_w[i]/W
                o=Observation(end-W,end,rate,W,received_w[i]*1e6,
                              round(offered_w[i]*1e6/9600),round(lost_w[i]*1e6/9600),
                              0.,sender_mbps=rate)
                assert not gate(o,cfg)
                p.update(o)
    assert np.allclose(accepted.sum(1),delivered.sum(1)+q)
    assert np.all(delivered>=-1e-8) and np.all(accepted<=offered+1e-8)
    assert np.all(accepted>=-1e-8) and np.all(accepted<=demand+1e-8)
    for name,a,b in [('all',0,144),('before',0,48),('during',48,96),('after',96,144)]:
        d=demand[:,a:b]; sent=offered[:,a:b].sum(1); keep=accepted[:,a:b]
        # Assign admission and overflow proportionally. Phase attribution follows arrival time.
        x=src[:,a:b,:]
        frac=(x*(keep/d)[:,:,None]).sum(1)/x.sum(1)
        lat=delay[:,a*SPS:b*SPS]
        out=dict(shed_pct=100*(1-sent/d.sum(1)),loss_pct=100*(1-keep.sum(1)/sent),
                 useful_mbps=delivered[:,a:b].mean(1),retained_pct=100*keep.sum(1)/d.sum(1),
                 cameras95_pct=100*(frac>=.95-1e-10).mean(1),
                 jain=frac.mean(1)**2/(frac**2).mean(1),queue_p95_ms=np.percentile(lat,95,axis=1),
                 queue_variation_ms=np.abs(np.diff(lat,axis=1)).mean(1))
        assert np.allclose(out['retained_pct'],(100-out['shed_pct'])*(1-out['loss_pct']/100))
        assert np.allclose((x.sum(1)*frac).sum(1),keep.sum(1))
        assert all(np.isfinite(m).all() for m in out.values())
        yield name,{k:np.clip(v,0,100) if k.endswith('pct') else v for k,v in out.items()}

def main(out,phy):
    selected=sweep(phy)
    sources=streams()
    raw=[]; summary=[]; diffs=[]
    boot=np.random.default_rng(18903).integers(0,100,(2000,100))
    out.mkdir(parents=True,exist_ok=False)
    for state,db in LINKS:
        cfg,rates=replay_config(selected,db)
        link=f'{state}-{db}'
        cfg['sim']['base_capacity_mbps']=rates[state]
        assert cfg['session_s']==W and cfg['sim']['dt_s']==1/SPS
        starts,uncertain,base=baseline(cfg)
        reference={}
        for n,load in itertools.product(COUNTS,LOADS):
            service=base.copy()
            service[:,48*SPS:96*SPS]-=load
            assert service.min()>0
            key=dict(link=link,cameras=n,extra_mbps=load)
            paired={}
            for p in POLICIES:
                for phase,vals in simulate(cfg,starts,service,sources[:,:,:n],p):
                    if phase=='before':
                        if load==0: reference[n,p]=vals
                        else: assert all(np.array_equal(vals[k],reference[n,p][k]) for k in METRICS)
                    row=dict(**key,policy=p,phase=phase)
                    summary.append(dict(**row,seeds=len(SEEDS),uncertain=sum(uncertain),
                                    **{k:round(float(np.median(v)),6) for k,v in vals.items()}))
                    for i,s in enumerate(SEEDS):
                        raw.append(dict(**row,seed=s,initial=starts[i],uncertain=uncertain[i],
                                        **{k:round(float(v[i]),9) for k,v in vals.items()}))
                    if phase=='during': paired[p]=vals
            for a,b in [(POLICIES[0],POLICIES[1]),(POLICIES[2],POLICIES[1]),(POLICIES[2],POLICIES[0])]:
                for m in ['loss_pct','retained_pct','useful_mbps','queue_p95_ms']:
                    delta=paired[a][m]-paired[b][m]
                    lo,hi=np.percentile(np.median(delta[boot],axis=1),[2.5,97.5])
                    diffs.append(dict(**key,phase='during',policy_a=a,policy_b=b,metric=m,
                                      paired_median=np.median(delta),low95=lo,high95=hi))
        print(link,rates[state],sum(uncertain),'uncertain calibrations',flush=True)
    assert len(raw)==43200 and len(summary)==432 and len(diffs)==432
    for name,rows in [('trials_by_phase',raw),('summary',summary),('paired',diffs)]:
        table(out/(name+'.csv'),rows)
    dump(out/'manifest.json',dict(status='completed',trials=len(raw)//4,phases=4,
        seeds=list(SEEDS),phy_csv_sha=sha(phy/'phy_modes.csv'),vbr_sha=__import__('hashlib').sha256(sources.tobytes()).hexdigest(),
        summary_sha=sha(out/'summary.csv'),bootstrap_draws=2000))

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--phy',type=Path,default=Path('data/phy'))
    arg.add_argument('--out',type=Path,default=Path('data/cameras'))
    opts=arg.parse_args()
    main(opts.out,opts.phy)
