"""Bundle code, protocol, scene files, validation and evaluation data. usage: package.py <out dir> <docs dir>"""
import hashlib,zipfile,sys
from pathlib import Path
from plan import ROOT
def package(out,docs):
    z=out/'V13_RESULTS.zip'
    files={'code/'+p.relative_to(ROOT).as_posix():p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    files['scenes/rt_summary.json']=ROOT/'channels'/'rt_summary.json'
    for p in (ROOT/'scene_views').glob('*.svg'):files['scenes/'+p.name]=p
    for p in (ROOT/'channels').glob('G*_channel.json'):files['scenes/'+p.name]=p
    for d in docs.glob('*'):
        if d.is_file():files[d.name]=d
    for mode in('check','full'):
        base=out/mode
        for p in base.rglob('*'):
            if p.is_file() and not any(k.startswith('pending-') for k in p.relative_to(base).parts) and p.name!='log' and p.suffix in('.csv','.json','.md','.svg','.log'):
                files[('validation/' if mode=='check' else 'evaluation/')+p.relative_to(base).as_posix()]=p
    for p in out.glob('*.log'):files['logs/'+p.name]=p
    hashes={n:hashlib.sha256(f.read_bytes()).hexdigest() for n,f in files.items()}
    with zipfile.ZipFile(z,'w',8) as w:
        for n,f in files.items():w.write(f,n)
        w.writestr('SHA256SUMS',''.join(h+'  '+n+'\n' for n,h in hashes.items()))
    with zipfile.ZipFile(z) as w:
        if w.testzip() or not all(hashlib.sha256(w.read(n)).hexdigest()==h for n,h in hashes.items()):raise ValueError('archive validation')
    print(z,len(files),hashlib.sha256(z.read_bytes()).hexdigest())
if __name__=='__main__':package(Path(sys.argv[1]),Path(sys.argv[2]))
