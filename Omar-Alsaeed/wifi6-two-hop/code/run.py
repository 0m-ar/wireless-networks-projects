import json,sys,subprocess,os,hashlib,concurrent.futures as cf, time
from pathlib import Path
from plan import ROOT,jobs
INPUTS=['C.json','decision.hpp','v12-backhaul.cc','v11.hpp','v9_core.hpp','controller.py','plan.py','run.py']+['channels/%s_channel.json'%c for c in ['G7','G8','G9','G10','G11']]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(x):return json.dumps(x,sort_keys=True,indent=2)
def run(binary,folder,mode,workers):
    b=Path(binary).resolve(strict=True)
    out=Path(folder).resolve()
    data=out/'raw'
    data.mkdir(parents=True,exist_ok=True)
    schedule=dict(jobs(mode))
    def freeze():
        return dump(dict(binary=sha(b),inputs={f:sha(ROOT/f) for f in INPUTS},mode=mode,jobs=schedule))
    first=freeze()
    f=out/'freeze.json'
    if not f.exists():f.write_text(first)
    if first!=f.read_text():raise ValueError('Different build, plan, or data subset. Choose a new output directory.')
    def one(item):
        ident,params=item
        dst=data/ident
        if dst.exists():
            if json.loads((dst/'hashes.json').read_text())!={p.name:sha(p) for p in dst.glob('run-*')}:raise ValueError(ident)
            return ident
        import tempfile
        d=Path(tempfile.mkdtemp(prefix='pending-',dir=out))
        with (d/'log').open('w') as log:
            code=subprocess.run([str(b),'--out=run']+[f'--{k}={v}' for k,v in params.items()],cwd=d,stdout=log,stderr=subprocess.STDOUT).returncode
        if code!=0 or len(list(d.glob('run-*')))!=5:raise RuntimeError(ident+' '+str(d)+' '+(d/'log').read_text()[-500:])
        (d/'hashes.json').write_text(dump({p.name:sha(p) for p in d.glob('run-*')}))
        d.rename(dst)
        return ident
    t=time.monotonic()
    with cf.ThreadPoolExecutor(max_workers=int(workers)) as pool:
        for i,fut in enumerate(cf.as_completed([pool.submit(one,item) for item in schedule.items()]),1):
            print(i,len(schedule),fut.result(),round(time.monotonic()-t,1),flush=True)
    if freeze()!=first:raise ValueError('inputs changed')
if __name__=='__main__':run(*sys.argv[1:])
