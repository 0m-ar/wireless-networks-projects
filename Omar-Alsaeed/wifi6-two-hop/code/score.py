"""V13 scoring: integrity checks, independent controller replay, paired estimates. Run with plain `python3` (no -O)."""
import csv,json,sys,math,statistics as st,random,itertools,collections
from pathlib import Path
from plan import ROOT,jobs,scenes,core_arms,control_arms,sens_arms,policies
from controller import Endpoint
from run import sha,INPUTS
if not __debug__:raise RuntimeError("Use Python without -O")
SEED=13013;RESAMPLES=4000;WEIGHTS={'wall':2,'relay':1,'external':1}   # /4, as in V12
TRIGGER=1.4032578298773737
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    if not rows:return
    cols=[];[cols.append(k) for r in rows for k in r if k not in cols]
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
def count(a,b,beg,step):
    return max(0,min((4000000000+step-1)//step,(b-beg+step-1)//step)-max(0,(a-beg+step-1)//step))
def pct(x,q):
    x=sorted(x);return x[min(len(x)-1,max(0,math.ceil(q*len(x))-1))] if x else float('nan')
def check(path,args,radio):
    digests=json.loads((path/'hashes.json').read_text())
    assert digests=={p.name:sha(p) for p in path.glob('run-*')} and len(digests)==5
    meta=json.loads((path/'run-meta.json').read_text())
    assert not meta['synthetic'] and meta['width']==40 and meta['sim_end_s']==99 and meta['test_only']==0
    assert meta['event_start_ms']==args['eventStartMs'] and meta['event_duration_ms']==36000
    assert all(abs(args['loss'+a+b]-v)<1e-8 for a,b,v in meta['matrix']) and len(meta['matrix'])==10
    assert meta['tx_power_dbm']==20
    assert len(meta['queues'])==5 and all(len(t['children'])==4 and all(c['type']=='ns3::FqCoDelQueueDisc' for c in t['children']) for t in meta['queues'])
    modes=meta['tx_modes']
    he=collections.defaultdict(int)
    for k,v in modes.items():
        n,mode,w,ss,gi=k.split('|')
        if mode.startswith('HeMcs') and int(n)<3 and w=='40':he[int(mode[5:])]+=v
    if radio=='fixed':
        assert all(not(k.split('|')[1].startswith('HeMcs') and int(k.split('|')[0])<3) or k.split('|')[1:]==['HeMcs5','40','1','3200'] for k in modes),'fixed radio used another HE mode'
        assert he[5]>0
    else:
        assert sum(he.values())>1000
    win,ctl,probes,diag=[read(path/f'run-{name}.csv') for name in ('windows','control','probes','diag')]
    assert not any(d['metric']=='data_psdu' and d['tx']=='0' and d['rx']=='2' and float(d['value'])>0 for d in diag),'direct S-D data'
    assert not any(d['metric']=='data_psdu' and d['tx']=='2' and d['rx']=='0' and float(d['value'])>0 for d in diag),'direct D-S data'
    assert len(win)==len(ctl)==16 and len(probes)==160
    ev=args['eventStartMs']*1000000
    c=Endpoint(args['policy']);history=[];base=[];evrtt=[];evprobes=0
    for i,(w,z) in enumerate(zip(win,ctl)):
        t=6000000000*i;start=t+1000000000;end=start+5950000000
        assert int(w['window'])==int(z['window'])==i and int(w['start_ns'])==start
        rate=c.rate
        assert float(z['rate'])==rate
        step=round(9600e3/rate)
        assert int(w['accepted'])==int(w['attempted'])==int(z['all_sent'])==math.ceil(4e9/step)
        assert int(z['event_sent'])==count(ev,ev+36000000000,t,step)
        assert int(w['at_snapshot'])<=int(w['at_decision'])<=int(w['at_window_end'])<=int(w['delivered_final'])==int(z['all_rx'])<=int(w['relay_accepted'])<=int(w['relay_received'])<=int(w['accepted'])
        for g in ('all','event'):
            counts=[int(z[g+'_'+a]) for a in ('50','100','200','rx','sent')]
            assert counts==sorted(counts) and min(counts)>=0
        for a in ('50','100','200','rx','sent'):assert int(z['event_'+a])<=int(z['all_'+a])
        rtts=[]
        for j,q in enumerate(probes[i*10:i*10+10]):
            assert int(q['window'])==i and int(q['probe'])==j and int(q['sent_ns'])==start+200000000+j*400000000
            inev=ev<=int(q['sent_ns'])-1000000000<ev+36000000000
            evprobes+=inev
            if q['arrived_ns'] and int(q['arrived_ns'])<=end:
                r=(int(q['arrived_ns'])-int(q['sent_ns']))/1e6;rtts.append(r)
                if inev:evrtt.append(r)
        if i<3:base.extend(rtts)
        r=st.median(rtts)/st.median(base) if i>=3 and len(rtts)>=3 and len(base)>=9 else -1
        n=-1
        if w['telemetry_arrived_ns'] and int(w['telemetry_arrived_ns'])<=end:
            assert int(w['telemetry_arrived_ns'])>=start+4800000000
            for col in w:
                if col.startswith('got_'):assert w[col]==w['sent_'+col[4:]]
            a,b=int(w['got_acked']),int(w['got_nacked'])
            if a+b:n=b/(a+b)
        assert math.isclose(r,float(z['ratio']),abs_tol=1e-11) and math.isclose(n,float(z['nack']),abs_tol=1e-12)
        rx=-1
        if w['report_arrived_ns'] and int(w['report_arrived_ns'])<=end:
            assert start+5000000000<=int(w['report_forwarded_ns'])<=int(w['report_arrived_ns'])
            assert w['report_sent']=='1' and w['report_value']==w['at_snapshot']
            rx=int(w['report_value'])
        assert int(z['source_report'])==rx
        assert bool(int(w['report_suppressed']))==(bool(args['suppressReport']) and ev<=t+5000000000<ev+36000000000)
        if w['report_suppressed']=='1':assert rx==-1 and w['report_sent']=='0'
        state=c.update(rtts,rx,int(w['attempted']))
        assert c.alarm==int(z['alarm']) and int(z['label'])==-1
        assert float(z['next_rate'])==c.rate and z['reason']==state,(path.name,i,state,z)
        history.append(dict(window=i,start_s=i*6,rate=rate,next_rate=c.rate,report=rx,attempts=int(w['attempted']),reason=state,
                        deficit_pct=100*(1-rx/int(w['attempted'])) if rx>=0 else '',rtt_ms=st.median(rtts) if len(rtts)>=3 else '',ratio=r,
                        timely100=int(z['all_100'])*.0016,delivered=int(z['all_rx'])*.0016,event_packets=int(z['event_sent'])))
    def total(k):return sum(int(z[k]) for z in ctl)
    sent=total('event_sent');rx=total('event_rx')
    bg=sum(meta[k][1] for k in ['relay_flow','external_flow'])
    h=9600/36e6
    after=[z for i,z in enumerate(ctl) if i*6000000000>=ev+36000000000]
    assert len(after)==6
    last=max([i+1 for i,z in enumerate(after) if float(z['rate'])<50]+[0])
    onset_w=ev//6000000000
    ratios=[x['ratio'] for x in history if x['ratio']!=-1]
    mc=sum(he.values())
    return dict(t100=total('event_100')*h,t50=total('event_50')*h,t200=total('event_200')*h,
             goodput=rx*h,offered=sent*h,loss_pct=100*(sent-rx)/sent,competing=bg*h,
             whole_t100=total('all_100')*9600/96e6,whole_t50=total('all_50')*9600/96e6,whole_t200=total('all_200')*9600/96e6,
             rtt_med=st.median(evrtt) if evrtt else float('nan'),rtt_p95=pct(evrtt,.95),probe_loss_pct=100*(1-len(evrtt)/evprobes) if evprobes else float('nan'),
             recovery_goodput=sum(int(z['all_rx']) for z in after[:4])*9600/24e6,
             post_low=sum(float(z['rate'])<50 for z in after),return_index=last,recovery_s=6*last,censored=int(last==6),
             changes=sum(x['rate']!=x['next_rate'] for x in history[:-1]),
             min_rate=min(x['rate'] for x in history),mean_rate=st.mean(x['rate'] for x in history),
             missing=sum(x['report']<0 for x in history),fallback=sum(x['reason']=='fallback' for x in history),
             alarmed=int(c.alarm>=0),alarm_window=c.alarm,alarm_lag_windows=(c.alarm-onset_w) if c.alarm>=0 else float('nan'),
             prealarm=int(0<=c.alarm<onset_w),max_ratio=max(ratios) if ratios else float('nan'),
             mcs_mean=sum(k*v for k,v in he.items())/mc,mcs_distinct=sum(v>=20 for v in he.values()),mcs_low_share=sum(v for k,v in he.items() if k<5)/mc),history,he

def score(root):
    config=json.loads((root/'freeze.json').read_text())
    mode=config['mode'];plan=dict(jobs(mode))
    assert plan==config['jobs'] and all(sha(ROOT/f)==v for f,v in config['inputs'].items())
    assert set(plan)=={f.name for f in (root/'raw').iterdir()}
    rows=[];logs=[];index={};paths={};modes=collections.defaultdict(lambda:collections.defaultdict(int))
    for key,a in plan.items():
        i,s,radio,arm,k=key.split('_')
        try:val,hist,he=check(root/'raw'/key,a,radio)
        except Exception as e:raise RuntimeError(key) from e
        index[i,s,radio,arm,k]=val
        for m,v in he.items():modes[radio,s][m]+=v
        meta=dict(run=i,scene=s,radio=radio,arm=arm,policy=k,onset_ms=a['eventStartMs'])
        rows.append(dict(**meta,**val))
        for item in hist:logs.append(dict(**meta,**item))
        paths.setdefault((i,s,radio,arm),[]).append(hist)
    # Observations must not differ across policies before their rates do (same seed, same events).
    for g in paths.values():
        for x,y in itertools.combinations(g,2):
            for u,v in zip(x,y):
                if u['rate']!=v['rate']:break
                assert all(u[k]==v[k] for k in ('rate','report','attempts','rtt_ms','ratio'))
    # Rate adaptation evidence over the whole cohort.
    for (radio,s),m in sorted(modes.items()):
        if radio=='minstrel':assert sum(v>=50 for v in m.values())>=2,('Minstrel used a single HE mode',s,dict(m))
    ids=sorted({r['run'] for r in rows})
    main_ids=[i for i in ids if i in {str(x) for x in range(62001,62011)}]
    grid=[(s,r) for s in scenes for r in ('fixed','minstrel')]
    arms=[];contrasts=[];blocks=[];sens=[];modetab=[]
    for (r,s),m in sorted(modes.items()):
        tot=sum(m.values());modetab.append(dict(radio=r,scene=s,**{f'mcs{k}':round(m.get(k,0)/tot,5) for k in range(12)}))
    metrics=[k for k in val if isinstance(val[k],(int,float))]
    def mean(xs):return st.mean(xs)
    # cell-level arm means
    for key in sorted({(s,r,a,k) for (i,s,r,a,k) in index}):
        s,r,a,k=key;xs=[index[i,s,r,a,k] for i in sorted({j for j in ids if (j,)+key in index})]
        arms.append(dict(scene=s,radio=r,arm=a,policy=k,n=len(xs),**{m:mean([x[m] for x in xs if x[m]==x[m]] or [float('nan')]) for m in metrics}))
    def boot(d,draws):
        n=len(d);z=sorted(sum(d[j] for j in dr)/n for dr in draws);return z[99],z[3899]
    drawcache={}
    def draws(n):
        if n not in drawcache:
            rng=random.Random(SEED);drawcache[n]=[[rng.randrange(n) for _ in range(n)] for _ in range(RESAMPLES)]
        return drawcache[n]
    def emit(out,scope,s,r,arm,pool_ids,get,ci_metrics):
        # get(i,policy)->dict of metrics for that ID; pool_ids ids in the cohort
        for ref in ('d100','hard','simple','fixed'):
            for m in metrics:
                d=[get(i,'track')[m]-get(i,ref)[m] for i in pool_ids]
                if any(x!=x for x in d):continue
                lo=hi=''
                if m in ci_metrics:lo,hi=boot(d,draws(len(d)))
                out.append(dict(scope=scope,scene=s,radio=r,arm=arm,ref=ref,metric=m,n=len(d),delta=mean(d),lo=lo,hi=hi,
                    win=sum(x>1e-10 for x in d),ties=sum(abs(x)<=1e-10 for x in d),loss=sum(x<-1e-10 for x in d)))
    CI={'t100','t50','t200','goodput','whole_t100','recovery_goodput','rtt_p95'}
    pool=main_ids if mode=='full' else ids
    for s,r in grid:
        if not pool:continue
        # weighted primary block (impairment arms only), as in V12
        for k in policies:
            for i in pool:
                x,y,z=[index[i,s,r,a,k] for a in ('wall','relay','external')]
                blocks.append(dict(run=i,scene=s,radio=r,policy=k,**{m:(2*x[m]+y[m]+z[m])/4 for m in metrics}))
        bl={(b['run'],b['policy']):b for b in blocks if b['scene']==s and b['radio']==r}
        emit(contrasts,'weighted-impairment',s,r,'weighted',pool,lambda i,k:bl[i,k],CI if mode=='full' else set())
        for a in core_arms:
            emit(contrasts,'core-arm',s,r,a,pool,lambda i,k,a=a:index[i,s,r,a,k],CI if mode=='full' else set())
    # sensitivity and controls (fixed radio, separate IDs, never pooled with core)
    if mode=='full':
        sid=[i for i in ids if i in {str(x) for x in range(62101,62106)}]
        for s in scenes:
            for a in tuple(sens_arms)+control_arms:
                emit(sens,'sensitivity-control',s,'fixed',a,sid,lambda i,k,a=a,s=s:index[i,s,'fixed',a,k],CI)
    if mode=='check':
        pass
    for name,t in [('trials',rows),('windows',logs),('arms',arms),('blocks',blocks),('contrasts',contrasts),('sensitivity_contrasts',sens),('mcs_use',modetab)]:write(root/(name+'.csv'),t)
    print('Verified',mode,len(rows),'simulations and',len(logs),'window decisions.')
    wk=[c for c in contrasts if c['scope']=='weighted-impairment' and c['metric']=='t100' and c['ref'] in('d100','hard','simple')]
    for c in wk:print(c['scene'],c['radio'],'track-'+c['ref'],round(c['delta'],4),c['lo'] if c['lo']=='' else round(c['lo'],4),c['hi'] if c['hi']=='' else round(c['hi'],4),f"{c['win']}/{c['ties']}/{c['loss']}")
if __name__=='__main__':score(Path(sys.argv[1]))
