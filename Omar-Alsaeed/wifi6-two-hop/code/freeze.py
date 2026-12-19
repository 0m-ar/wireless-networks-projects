"""Write freeze.json (hashes of every code, scene and channel input plus the job plan digest). Refuses to overwrite."""
import json,hashlib,sys
from pathlib import Path
from plan import ROOT,jobs
dst=ROOT/'freeze.json'
if dst.exists():raise SystemExit('freeze.json exists')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(ROOT.rglob('*')) if p.is_file() and p.name not in('SHA256SUMS','freeze.json') and '__pycache__' not in p.parts}
plans={m:hashlib.sha256(json.dumps(list(jobs(m)),sort_keys=True).encode()).hexdigest() for m in('check','full')}
dst.write_text(json.dumps(dict(version='V13',frozen_before_any_v13_ns3_evaluation=True,files=files,job_plan_digest=plans,counts={m:len(list(jobs(m))) for m in('check','full')},
    validation_ids=[62901],core_ids='62001-62010',sensitivity_ids='62101-62105',bootstrap=dict(seed=13013,resamples=4000,ranks=[100,3900])),indent=1))
print('frozen',len(files),'files')
