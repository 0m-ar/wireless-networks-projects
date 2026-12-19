"""Validation gate (run on the validation cohort before evaluation): application of scenes, impairments, feedback suppression and flows."""
import csv,sys,json
from pathlib import Path
from plan import CH,scenes
d=Path(sys.argv[1])
A={(r['scene'],r['radio'],r['arm'],r['policy']):{k:float(v) for k,v in r.items() if k not in('scene','radio','arm','policy')} for r in csv.DictReader((d/'arms.csv').open())}
bad=[];log=[]
def need(c,msg):
    log.append(('OK  ' if c else 'FAIL')+' '+msg)
    if not c:bad.append(msg)
for s in scenes:
    att=CH[s]['physical_attenuation_db']
    for r in('fixed','minstrel'):
        h,w=A[s,r,'healthy','fixed'],A[s,r,'wall','fixed']
        need(h['offered']>30 and h['loss_pct']<10,f'{s} {r} healthy fixed: offered {h["offered"]:.2f} timely {h["t100"]:.2f} loss {h["loss_pct"]:.2f}%')
        need(A[s,r,'relay','fixed']['competing']>5,f'{s} {r} relay competing flow delivered {A[s,r,"relay","fixed"]["competing"]:.2f}')
        need(A[s,r,'external','fixed']['competing']>1,f'{s} {r} external competing flow delivered {A[s,r,"external","fixed"]["competing"]:.2f}')
        log.append(('INFO' if h['t100']>0.9*h['offered'] else 'WARN')+f' {s} {r} healthy fixed-policy timely share {h["t100"]/h["offered"]:.3f} of offered (a low share means the healthy baseline is itself delay-limited; reported, not an error)')
        need(h['competing']==0 and w['competing']==0,f'{s} {r} no stray competing traffic in healthy/wall')
        need(h['missing']==0,f'{s} {r} healthy has no missing reports')
        if att>25 and r=='fixed':need(w['t100']<0.9*h['t100'],f'{s} {r} strong attenuation ({att:.1f} dB) reduces timely delivery: {w["t100"]:.2f} vs {h["t100"]:.2f}')
    m=A[s,'fixed','missing','track']
    need(m['missing']>=5,f'{s} missing-feedback control: {m["missing"]:.0f} suppressed/missing reports')
    need(A[s,'fixed','hidden','track']['competing']>0.5,f'{s} hidden-terminal competing flow delivered')
    need(A[s,'fixed','mixed','track']['competing']>1,f'{s} mixed control competing flow delivered')
    need(A[s,'fixed','ext25','track']['competing']>1,f'{s} ext25 sensitivity flow delivered')
(d/'gate.log').write_text('\n'.join(log)+'\n')
print('\n'.join(l for l in log if l.startswith('FAIL')) or 'validation gate: all',len(log),'checks passed')
if bad:raise SystemExit('Validation gate failed: '+str(len(bad)))
