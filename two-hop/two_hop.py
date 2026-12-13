"""Two serial queues. Units are Mbit per 50 ms tick unless named Mbps."""
import argparse, csv, itertools, json, hashlib, gzip
from pathlib import Path
import numpy as np
from cameras import streams,baseline,COUNTS,LOADS,POLICIES,SEEDS,SPS,SECONDS,W
from load_sweep import sweep,replay_config,sha,table,dump
from backhaul_lab.rate_control import Observation
from backhaul_lab.rate_study import StudyPolicy

# name, access mode, share of remaining common airtime reserved for access, attempt probability
DESIGN=[
 ('dual24','2.4GHz-20',0,.04),
 ('shared5','5GHz-80',.5,.04),
 ('wired','ethernet',0,0),
 ('split5','5GHz-80',0,.04),
 ('split5_20','5GHz-20',0,.04),
 ('ideal24','2.4GHz-20',0,0),
 ('ideal5','5GHz-80',.5,0),
 ('share40','5GHz-80',.4,.04),
 ('share60','5GHz-80',.6,.04),
 ('low24','2.4GHz-20',0,.02),
 ('high24','2.4GHz-20',0,.08)]
METRICS=['demand_mbps','cap_mbps','sent_mbps','suppressed_pct','access_drop_mbps','backhaul_drop_mbps',
    'access_loss_pct','backhaul_loss_pct','loss_pct','delivered_mbps','storage_change_mbps']
def efficiency(n,p):
    # Analytic slotted contention stress model, not a DCF implementation.
    if p==0: return 1.
    idle=(1-p)**n
    return n*p*(1-p)**(n-1)/(1-idle+.02*idle)

def readaccess(folder):
    md=json.loads((folder/'manifest.json').read_text())
    assert md['status']=='completed' and md['phy_csv_sha256']==sha(folder/'phy_modes.csv')
    modes=list(csv.DictReader((folder/'phy_modes.csv').open()))
    assert len(modes)==24
    result={'ethernet':1000.}
    for state,bw in [('2.4GHz-20',20),('5GHz-20',20),('5GHz-80',80)]:
        group=[r for r in modes if r['state']==state]
        assert len(group)==8 and all(int(r['blocks'])==1024 for r in group)
        best=max(float(r['successful_service_mbps']) for r in group if float(r['bler_wilson95_upper'])<=.1)
        assert 0<best<=bw*.5*8*5/6+1e-8
        result[state]=best
    return result

def step(a,b,x,ac,bh,load,share,buffer=4.):
    # Background is backhaul-only and consumes its own airtime first.
    remaining=bh-load
    assert np.all(remaining>0)
    # Separate channels can serve simultaneously. On a common channel unused
    # access airtime returns to backhaul. A reserved backhaul slot cannot be
    # borrowed upstream in this directional scheduler.
    cap=np.where(share>0,ac*share*(remaining/bh),ac)
    moved=np.minimum(a+x,cap)
    available=remaining-np.where(share>0,moved/ac*bh,0.)
    out=np.minimum(b+moved,available)
    aa=a+x-moved
    bb=b+moved-out
    return np.minimum(aa,buffer),np.minimum(bb,buffer),np.maximum(0,aa-buffer),np.maximum(0,bb-buffer),out,moved

def update(policy,rate,streak,sent,received,lost):
    # Vectorized version of StudyPolicy, with the same 1200-byte rounding.
    ok=(100*np.rint(lost*1e6/9600)/np.rint(sent*1e6/9600)<=1)&(received/W>=.95*(sent/W))
    streak=np.where(ok,streak+1,0)
    cut=np.where(policy==1,.8*rate,np.minimum(rate,.95*received/W))
    new=np.where(ok,rate+12*(streak==2),cut)
    return np.where(policy==0,rate,np.clip(new,20,320)),np.where(streak==2,0,streak)

def check_policy(cfg):
    rng=np.random.default_rng(1721)
    for j,name in enumerate(POLICIES):
        obj=StudyPolicy(name,151.25,cfg)
        rate=151.25; streak=0
        for k in range(500):
            sent=min(rate, rng.uniform(8,170))*4
            loss=sent*rng.choice([0.,0.,0.,.005,.01,.0101,.08,.2])
            got=sent-loss
            obj.update(Observation(0,4,sent/4,4,got*1e6,round(sent*1e6/9600),round(loss*1e6/9600),0.,sender_mbps=sent/4))
            rate,streak=update(j,rate,streak,sent,got,loss)
            assert abs(float(rate)-obj.rate)<1e-8

def probe_rates(ac,bh,share):
    # Additional sensitivity only: bracket on both queues at quiet mean service.
    # In deterministic constant-rate fluid probes the backlog and deficits
    # over 4 s follow from cumulative service, with a fresh start each time.
    def passes(rate):
        a,b,la,lb,y,_=step(0.,0.,rate*W,ac*W,bh*W,0,share)
        return ((la+lb)<=.01*rate*W)&(y>=.95*rate*W)
    low=np.full_like(ac,20.); high=np.full_like(ac,320.)
    assert passes(low).all() and not passes(high).any()
    for i in range(4):
        mid=(low+high)/2
        ok=passes(mid)
        low=np.where(ok,mid,low);high=np.where(ok,high,mid)
    assert passes(low).all()
    return low

def run(n,demand,rates,base,starts,uncertain,access_scale,tick,mode,results,write):
    designs=DESIGN if mode=='common' else DESIGN[:3]
    jobs=list(itertools.product(designs,LOADS,range(3)))
    col=lambda seq: np.array(list(seq))[:,None]
    sh=col(d[2] for d,l,p in jobs)
    bg=col(l/SPS for d,l,p in jobs)
    policies=col(p for d,l,p in jobs)
    ac0=col(rates[d[1]]*efficiency(n,d[3]) for d,l,p in jobs)
    wired=col(d[1]=='ethernet' for d,l,p in jobs)
    ac=ac0*np.where(wired,1,access_scale)
    shape=ac.shape
    rates0=np.broadcast_to(starts,shape).copy() if mode=='common' else probe_rates(ac,base.mean(axis=1),sh)
    r=rates0.copy()
    streak=np.zeros(shape,dtype=int)
    a=np.zeros(shape); b=a.copy()
    # Each aggregate input is the sum of n nonzero independent camera traces.
    # Sender cap and access service are shared proportionally, with a pooled queue.
    prev=None
    phase_data=[]
    for sec in range(SECONDS):
        if sec%48==0:
            load=bg if sec==48 else 0.
            init=a+b
            sent=np.zeros(shape); cap=sent.copy(); la=sent.copy(); lb=sent.copy(); delivered=sent.copy(); moved=sent.copy()
        if sec%W==0:
            sw=np.zeros(shape); yw=sw.copy(); lw=sw.copy()
        src=np.minimum(r,demand[:,sec])
        sent+=src;cap+=r;sw+=src
        for t in range(sec*SPS,(sec+1)*SPS):
            access=ac*np.where(wired,1.,tick[:,t])/SPS
            a,b,da,db,y,z=step(a,b,src/SPS,access,base[:,t]/SPS,load,sh)
            la+=da;lb+=db;delivered+=y;moved+=z
            yw+=y;lw+=da+db
        if (sec+1)%W==0:
            r,streak=update(policies,r,streak,sw,yw,lw)
        if (sec+1)%48: continue
        change=a+b-init
        assert np.max(np.abs(sent-delivered-la-lb-change))<1e-7
        assert np.all(a>=0) and np.all(b>=0) and np.all(moved>0)
        total=np.broadcast_to(demand[:,sec-47:sec+1].sum(1),shape)
        raw=[total/48,cap/48,sent/48,np.maximum(0,100*(1-sent/total)),la/48,lb/48,
             100*la/sent,100*lb/moved,100*(la+lb)/sent,delivered/48,change/48]
        stats=np.stack(raw,axis=-1)
        assert np.isfinite(stats).all()
        if sec==47:
            grouped=stats.reshape(len(designs),3,3,len(SEEDS),-1)
            assert np.allclose(grouped,grouped[:,0:1,:,:,:])
        phase=['before','during','after'][sec//48]
        for i,(d,l,p) in enumerate(jobs):
            key=(mode,d[0],n,l,POLICIES[p],phase)
            results[key]=stats[i].copy()
            for j,seed in enumerate(SEEDS):
                write((*key,seed,rates0[i,j],uncertain[j] if mode=='common' else 0,*np.round(stats[i,j],9)))
    print(n,mode,'done',flush=True)

def main(dest,phy,access):
    dest.mkdir(parents=True,exist_ok=False)
    rates=readaccess(access)
    cfg,svc=replay_config(sweep(phy),0)
    cfg['sim']['base_capacity_mbps']=svc['wall']
    assert cfg['sim']['buffer_mbit']==4 and cfg['sim']['dt_s']==1/SPS and W==4
    check_policy(cfg)
    starts,uncertain,base=baseline(cfg)
    sources=streams()
    scale=np.array([np.random.default_rng(600000+s).uniform(.9,1.1) for s in SEEDS])
    tick=np.array([np.random.default_rng(700000+s).uniform(.975,1.025,SECONDS*SPS) for s in SEEDS])
    keys=['initialization','path','cameras','load_mbps','policy','phase']
    results={}
    with gzip.open(dest/'trials.csv.gz','wt',newline='') as f:
        w=csv.writer(f)
        w.writerow(keys+['seed','initial_mbps','uncertain']+METRICS)
        for n in COUNTS:
            demand=sources[:,:,:n].sum(2)
            for mode in ['common','path']:
                run(n,demand,rates,base,starts,uncertain,scale,tick,mode,results,w.writerow)
    assert len(results)==14*4*3*3*3
    summary=[]
    for k,v in results.items():
        summary.append(dict(zip(keys,k),seeds=len(SEEDS),**dict(zip(METRICS,np.round(np.median(v,axis=0),7)))))
    table(dest/'summary.csv',summary)
    # Require the wired control to reproduce the previous one-queue camera study.
    checks=0
    with open('data/cameras/summary.csv') as f:
        for old in csv.DictReader(f):
            if old['link']!='wall-0' or old['phase']=='all':continue
            key=('common','wired',int(old['cameras']),int(old['extra_mbps']),old['policy'],old['phase'])
            row=np.median(results[key],axis=0)
            for j,label in ((3,'shed_pct'),(8,'loss_pct'),(9,'useful_mbps')):
                assert abs(float(old[label])-row[j])<1e-6,(key,label,old[label],row[j])
                checks+=1
    assert checks==324
    # Paired percentile bootstrap. Never treat the 3 phases as separate trials.
    rng=np.random.default_rng(12013)
    idx=rng.integers(0,len(SEEDS),(2000,len(SEEDS)))
    rows=[]
    for key,v in results.items():
        mode,path,n,l,p,phase=key
        if phase!='during':continue
        refs=[]
        if p!=POLICIES[0]:refs.append((mode,path,n,l,POLICIES[0],phase))
        if path!='wired':refs.append((mode,'wired',n,l,p,phase))
        if mode=='path':refs.append(('common',path,n,l,p,phase))
        if path=='shared5':refs.append((mode,'dual24',n,l,p,phase))
        if path in ['split5','share40','share60','ideal5']:refs.append((mode,'shared5',n,l,p,phase))
        if path in ['split5_20','ideal24','low24','high24']:refs.append((mode,'dual24',n,l,p,phase))
        for ref in refs:
            for j in [3,8,9]:
                delta=v[:,j]-results[ref][:,j]
                lo,hi=np.percentile(np.median(delta[idx],axis=1),[2.5,97.5])
                rows.append(dict(zip(keys,key),ref_init=ref[0],ref_path=ref[1],ref_policy=ref[4],
                    metric=METRICS[j],median_delta=np.median(delta),lo95=lo,hi95=hi))
    table(dest/'paired.csv',rows)
    dump(dest/'manifest.json',dict(status='completed',primary_trials=10800,sensitivity_trials=39600,
        seed_range=[4001,4100],design=DESIGN,access_mbps=rates,backhaul_mbps=svc['wall'],
        access_hash=sha(access/'phy_modes.csv'),backhaul_hash=sha(phy/'phy_modes.csv'),
        summary_hash=sha(dest/'summary.csv'),matches_to_prior_medians=checks,
        demand_hash=hashlib.sha256(sources.tobytes()).hexdigest(),bootstrap=2000,uncertain=sum(uncertain)))
    print('Verified',checks,'prior medians.',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=Path('data/two-hop'))
    ap.add_argument('--phy',type=Path,default=Path('data/phy'))
    ap.add_argument('--access',type=Path,default=Path('data/access-phy'))
    args=ap.parse_args()
    main(args.out,args.phy,args.access)
