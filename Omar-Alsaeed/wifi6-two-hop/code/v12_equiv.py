"""Reproduce archived V12 simulations with the V13 binary; every output file must be byte-identical (SHA-256 equal).
usage: python3 v12_equiv.py <v13 binary> <V12 code dir> <V12 raw dir> <scratch dir>"""
import sys,json,subprocess,hashlib,importlib.util,tempfile,concurrent.futures as cf
from pathlib import Path
b,v12code,raw,scratch=[Path(x).resolve() for x in sys.argv[1:5]]
spec=importlib.util.spec_from_file_location('v12plan',v12code/'plan.py');m=importlib.util.module_from_spec(spec);sys.path.insert(0,str(v12code));spec.loader.exec_module(m)
plan=dict(m.jobs('full'))
pick=['61001_G5_wall_track','61003_G4_relay_hard','61005_G6_external_simple','61007_G5_healthy_fixed','61011_G5_hidden_d100','61013_G5_mixed_track']
def one(key):
    d=Path(tempfile.mkdtemp(prefix='equiv-',dir=scratch))
    subprocess.run([str(b),'--out=run']+[f'--{k}={v}' for k,v in plan[key].items()],cwd=d,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    got={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.glob('run-*')}
    want=json.loads((raw/key/'hashes.json').read_text())
    return key,got==want
with cf.ThreadPoolExecutor(6) as p:res=list(p.map(one,pick))
for k,ok in res:print('V12 reproduction',k,'IDENTICAL' if ok else 'DIFFERENT')
if not all(ok for _,ok in res):raise SystemExit('V12 equivalence failed')
print('V12 equivalence: all',len(res),'reproduced byte-identically')
