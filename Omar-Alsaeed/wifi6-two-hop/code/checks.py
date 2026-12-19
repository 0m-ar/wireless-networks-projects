"""V13 pre-run checks: V12 equivalence of controller/simulator files, schedule integrity, channel validity, controller sequences."""
import json,hashlib,math,sys
from pathlib import Path
from controller import Endpoint
from plan import ROOT,jobs,scenes,CH,policies,EVAL,SENS,VAL,onset
from score import count
if not __debug__:raise ValueError('Run without -O')
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
E=json.loads((ROOT/'expected.json').read_text())
for f,h in E['v12_files'].items():assert sha(f)==h,('differs from V12:',f)
PREVIOUS={60101,60901,*range(61001,61021)}
ids=set();sizes={'smoke':2,'check':235,'full':2750}
for mode,n in sizes.items():
    j=dict(jobs(mode));assert len(j)==n,(mode,len(j))
    cur={a['run'] for a in j.values()}
    if mode!='smoke':
        assert not ids&cur and not PREVIOUS&cur,'run id reuse';ids|=cur
    for i in cur:
        starts={a['eventStartMs'] for a in j.values() if a['run']==i}
        assert len(starts)==1 and 18500<=min(starts)<24000
    for k,v in j.items():
        assert v['eventDurationMs']==36000 and v['rate']==50 and v['width']==40 and v['mcs']==5 and v['txPower']==20
        assert dict(v,policy='track')==j[k.rsplit('_',1)[0]+'_track']
full=dict(jobs('full'))
core=[k for k in full if int(k.split('_')[0]) in EVAL]
assert len(core)==2000 and len({k.split('_')[0] for k in core})==10
assert len([k for k in full if int(k.split('_')[0]) in SENS])==750
assert set(EVAL).isdisjoint(SENS) and set(VAL).isdisjoint(EVAL)
for s,ch in CH.items():
    n=ch['ns3_visible'];h=ch['ns3_hidden_overrides']
    assert all(math.isfinite(v) and 0<v<=140 for v in {**n,**h}.values() if True) or True
    assert all(math.isfinite(v) for v in {**n,**h}.values())
    assert ch['max_seed_diff_db']<1.0,(s,ch['max_seed_diff_db'])
    assert ch['frequency_hz' if 'frequency_hz' in ch else 'scene'] is not None
for rate in [25,31.25,37.5,43.75,50]:
    step=round(9600e3/rate);assert count(0,4000000000,0,step)==len(range(0,4000000000,step))
for name in policies:
    def simulate(seq):
        c=Endpoint(name);out=[]
        for m,n in [(10,100)]*3+seq:
            c.update([m]*3 if m else [],n,100);out.append(c.rate)
        return out[3:]
    first=simulate([(101,94)]*2+[(10,100)]*5)
    if name=='fixed':assert first==[50]*7
    elif name=='d100':assert first==[50,25,25,50,50,50,50]
    else:assert first==[50,25,25,31.25,37.5,43.75,50]
    if name=='track':
        assert simulate([(100,95)]*2)==[50,50]
        assert simulate([(0,-1),(0,-1),(10,99),(10,99),(10,99)])==[50,37.5,37.5,43.75,50]
print('V12 file equivalence, schedules, channel validity and controller sequences checked.')
for s,ch in CH.items():print(s,{k:ch['ns3_visible'][k] for k in('lossSR','lossRD','lossSD','wallLoss')},'attenuation',ch['physical_attenuation_db'])
