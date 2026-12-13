"""Supplementary offline experiments; historical field results remain unchanged."""
import argparse, csv, itertools, json, math, statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .rate_control import Policy, calibrate, gate, meets
from .rate_experiment import burst, trial, table, dump, settings
from .rate_sim import Simulator, FINAL, TUNING
from .collect import PROJECT_ROOT

SCENARIOS=(*FINAL,'competition-long','wall-switch','wall-switch-competition')
POLICIES=('adaptive','calibrated','conservative','tcp-reference','low-reference','floor-aimd','goodput-following','margin-adaptive','margin-fixed')
PAID={'adaptive','calibrated','conservative','goodput-following','margin-adaptive','margin-fixed'}

def link_mapping(loss, efficiency=.35):
    noise=-174+10*math.log10(80e6)+7
    snr=20-loss-noise
    upper=80*math.log2(1+10**(snr/10))
    return dict(path_loss_db=loss,noise_dbm=noise,snr_db=snr,shannon_mbps=upper,illustrative_service_mbps=min(260,efficiency*upper))

class StudySimulator(Simulator):
    def conditions(self,t):
        if self.scenario not in SCENARIOS[-3:]: return super().conditions(t)
        event=1/3<=t/self.horizon<2/3
        if self.scenario=='competition-long':
            return self.base, self.base*self.cfg['sim']['competing_fraction'] if event else 0
        return self.base*(self.cfg['study']['wall_ratio'] if event else 1), (.2*self.base if event and self.scenario=='wall-switch-competition' else 0)

class CalibrationSimulator(StudySimulator):
    def __init__(self,cfg,scenario,seed,cal_seed):
        super().__init__(cfg,scenario,seed)
        self.initial_conditions=super().conditions(0)
        self.seed=cal_seed
        if scenario=='missing': self.scenario='stable'
    def conditions(self,t): return self.initial_conditions

class StudyPolicy(Policy):
    def __init__(self,name,start,cfg):
        original={'goodput-following':'adaptive','margin-adaptive':'adaptive','margin-fixed':'calibrated'}
        super().__init__(original.get(name,name),start*(cfg['study']['margin'] if name.startswith('margin-') else 1),cfg)
        self.study_name=name
    def update(self,o):
        if self.study_name!='goodput-following': return super().update(o)
        if gate(o,self.cfg):
            self.clean=0
            return 'hold-invalid'
        if not meets(o,self.cfg):
            self.clean=0
            self.rate=max(self.cfg['rate_floor'],min(self.rate,.95*o.goodput))
            return 'follow-goodput'
        return super().update(o)

def calibration(cfg,scenario,seed):
    ix=(*SCENARIOS,*TUNING).index(scenario)
    eng=CalibrationSimulator(cfg,scenario,seed,100000+10000*ix+seed)
    rate,status,trace=calibrate(lambda x:burst(eng,x,cfg),cfg)
    return dict(scenario=scenario,seed=seed,rate=rate,status=status,probe_wall_s=eng.now(),probes=len(trace))

def evaluate(job, phase_audit=False):
    cfg,scenario,seed=job
    cfg=dict(cfg,windows=48 if scenario in SCENARIOS[-3:] else 24)
    cal=calibration(cfg,scenario,seed)
    summaries=[]
    for name in POLICIES:
        rows,s=trial(StudySimulator(cfg,scenario,seed),cfg,name,cal['rate'],scenario,seed,policy_factory=StudyPolicy)
        paid=name in PAID
        s['calibration_status']=cal['status'] if paid else 'not used'
        s['first_use_wall_mbps']=s['verified_wall_mbps']*s['wall_s']/(s['wall_s']+(cal['probe_wall_s'] if paid else 0))
        s['study_recovery_lag_s']=None
        if scenario in ('competition','missing',*SCENARIOS[-3:]):
            k=cfg['windows']//3
            before=[r for r in rows[:k] if not r['invalid']]
            target=.9*st.median(r['goodput_mbps'] for r in before) if before else None
            s['study_recovery_lag_s']=next((b['end']-2*k*cfg['slot_s'] for a,b in zip(rows[2*k:],rows[2*k+1:]) if target is not None and not a['invalid'] and not b['invalid'] and min(a['goodput_mbps'],b['goodput_mbps'])>=target),None)
        if phase_audit:
            # Diagnostics only. A long queue drain can displace later bursts past a nominal boundary.
            onset=cfg['windows']*cfg['slot_s']/3
            release=2*onset
            middle=[r for r in rows if onset<=r['start']<release]
            s['mid_started']=len(middle)
            s['mid_valid']=sum(not r['invalid'] for r in middle)
            mid_packets=sum(r['packets'] for r in middle)
            s['mid_model_loss_all_counted_pct']=(100*sum(r['lost'] for r in middle)/mid_packets
                                                 if mid_packets else None)
            before=[r['goodput_mbps'] for r in rows if r['end']<=onset and not r['invalid']]
            target=.9*st.median(before) if before else None
            s['elapsed_recovery_s']=next((b['end']-release for a,b in zip(rows,rows[1:])
                if a['start']>=release and target is not None and not a['invalid'] and not b['invalid']
                and min(a['goodput_mbps'],b['goodput_mbps'])>=target),None)
        summaries.append(s)
    return cal,summaries

def tune_job(job):
    cfg,step,beta,scenario,seed,initial=job
    cfg=dict(cfg,increase_mbps=step,decrease_factor=beta)
    _,s=trial(StudySimulator(cfg,scenario,seed),cfg,'adaptive',initial,scenario,seed,policy_factory=StudyPolicy)
    return dict(increase_mbps=step,decrease_factor=beta,scenario=scenario,seed=seed,goodput=s['verified_wall_mbps'],loss=s['loss_pct'])

def aggregate(summaries):
    records=[]
    for scenario,name in itertools.product(SCENARIOS,POLICIES):
        group=[s for s in summaries if s['scenario']==scenario and s['strategy']==name]
        rec=dict(scenario=scenario,strategy=name,n=len(group))
        for k in ('verified_wall_mbps','first_use_wall_mbps','loss_pct','phone_p95_ms','study_recovery_lag_s'):
            vals=[s[k] for s in group if s[k] is not None]
            q=st.quantiles(vals,n=4,method='inclusive') if len(vals)>1 else vals*3
            rec.update({k+'_median':st.median(vals) if vals else None,k+'_q1':q[0] if vals else None,k+'_q3':q[2] if vals else None,k+'_n':len(vals)})
        records.append(rec)
    return records

def field_reanalysis(out):
    root=PROJECT_ROOT/'data/field/session-20261128-134717/e2-paired-retry'
    res=[]
    for pair,name in itertools.product((1,2),('calibrated','adaptive')):
        with (root/f'pair-{pair}-{name}'/'windows.csv').open(newline='',encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
        for i,label in enumerate(('before','during','after')):
            part=[r for r in rows[i*8:(i+1)*8] if not r['invalid']]
            packets=sum(int(r['packets']) for r in part);lost=sum(int(r['lost']) for r in part)
            res.append(dict(pair=pair,strategy=name,phase=label,valid_windows=len(part),packets=packets,lost=lost,loss_pct=100*lost/packets if packets else None))
    table(out/'field_phase_reanalysis.csv',res)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--seeds',type=int,default=100);p.add_argument('--jobs',type=int,default=4);p.add_argument('--los-loss-db',type=float,default=65.51);p.add_argument('--wall-loss-db',type=float,default=90.19);p.add_argument('--efficiency',type=float,default=.35)
    a=p.parse_args()
    if not (a.seeds>=2 and a.jobs>=1 and 0<a.efficiency<=1 and a.wall_loss_db>a.los_loss_db>0):p.error('invalid inputs')
    cfg=settings(PROJECT_ROOT/'data/simulation/rate-v1/locked.json')
    clear=link_mapping(a.los_loss_db,a.efficiency);wall=link_mapping(a.wall_loss_db,a.efficiency)
    cfg['study']=dict(margin=.9,wall_ratio=wall['illustrative_service_mbps']/clear['illustrative_service_mbps'])
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(status='running',evaluation_seeds=list(range(1001,1001+a.seeds)),training_seeds=list(range(201,211)),scenarios=SCENARIOS,policies=POLICIES,locked_params={'increase_mbps':cfg['increase_mbps'],'decrease_factor':cfg['decrease_factor']},study=cfg['study'],propagation=dict(source='V2 presentation slide 10, rounded reported Sionna path losses; not rerun here',bandwidth_mhz=80,noise_figure_db=7,tx_dbm=20,efficiency=a.efficiency,cap_mbps=260,clear=clear,wall=wall),limitations=['abstract residual-service queue; not Wi-Fi MAC simulation','hypothetical path switch, not a field measurement','calibration uses independent noise per scenario/seed; policies share calibration within a trial','0.9 starting-rate margin, not confirmation guarantee','goodput following uses same clean-window increase'])
    dump(a.out/'manifest.json',manifest)
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        cal,summary=[],[]
        for i,(c,ss) in enumerate(ex.map(evaluate,((cfg,s,seed) for s in SCENARIOS for seed in range(1001,1001+a.seeds)),chunksize=2),1):
            cal.append(c);summary.extend(ss)
            if i%a.seeds==0: print('Evaluation scenarios:',i//a.seeds,'/',len(SCENARIOS),flush=True)
        table(a.out/'calibrations.csv',cal);table(a.out/'trials.csv',summary);table(a.out/'comparison.csv',aggregate(summary))
        init={(s,seed):calibration(cfg,s,seed)['rate'] for s in TUNING for seed in range(201,211)}
        tune=list(ex.map(tune_job,((cfg,step,beta,s,seed,init[s,seed]) for step,beta,s,seed in itertools.product((4,8,12,20,30),(.5,.65,.8,.9),TUNING,range(201,211))),chunksize=4))
    table(a.out/'sensitivity_trials.csv',tune)
    agg=[]
    for step,beta in itertools.product((4,8,12,20,30),(.5,.65,.8,.9)):
        g=[r for r in tune if (r['increase_mbps'],r['decrease_factor'])==(step,beta)]
        agg.append(dict(increase_mbps=step,decrease_factor=beta,n=len(g),goodput_mean=st.mean(r['goodput'] for r in g),loss_mean=st.mean(r['loss'] for r in g)))
    floor=.95*max(r['goodput_mean'] for r in agg)
    for r in agg:r['eligible']=r['goodput_mean']>=floor
    table(a.out/'sensitivity.csv',agg);field_reanalysis(a.out)
    manifest.update(status='completed',n_trials=len(summary),n_calibrations=len(cal),n_sensitivity_trials=len(tune),sensitivity_selection=min((r for r in agg if r['eligible']),key=lambda r:(r['loss_mean'],-r['goodput_mean'])))
    dump(a.out/'manifest.json',manifest);print('Completed',len(summary),'evaluation trials and',len(tune),'sensitivity trials',flush=True)
if __name__=='__main__':main()
