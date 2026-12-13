"""Independent checks of the archived trial file and scheduler invariants."""
import gzip,csv,json,hashlib,sys
from pathlib import Path
import numpy as np
from two_hop import step,efficiency,sha
D=Path(sys.argv[1] if len(sys.argv)>1 else 'data/two-hop')
manifest=json.loads((D/'manifest.json').read_text())
assert sha(D/'summary.csv')==manifest['summary_hash']
assert manifest['demand_hash']==json.loads(Path('data/cameras/manifest.json').read_text())['vbr_sha']
rng=np.random.default_rng(3701)
for frac in [0,.4,.5,.6]:
    a,b,x,ac,bh,load=[rng.uniform(lo,hi,10000) for lo,hi in [(0,4),(0,4),(0,16),(1,16),(7,14),(0,6)]]
    aa,bb,da,db,y,z=step(a,b,x,ac,bh,load,frac)
    assert np.allclose(aa+da+z,a+x) and np.allclose(bb+db+y,b+z)
    assert np.all(z<=ac+1e-9) and np.all(y+load<=bh+1e-9)
    if frac:assert np.all(z/ac+(y+load)/bh<=1+1e-9)
for p in [.02,.04,.08]:
    curve=[efficiency(n,p) for n in [4,8,16,24]]
    # Idle overhead can outweigh collisions at low n. Sum slot durations directly.
    from math import comb
    for n,f in zip([4,8,16,24],curve):
        prob=[comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
        assert 0<f<=1 and abs(f-prob[1]/(.02*prob[0]+sum(prob[1:])))<1e-12
with gzip.open(D/'trials.csv.gz','rt') as f, (D/'summary.csv').open() as g:
    trials=csv.reader(f);summary=csv.reader(g)
    tr=next(trials); su=next(summary)
    assert tr[9:]==su[7:]
    count=0
    for row in summary:
        group=[next(trials) for _ in range(100)]
        assert all(x[:6]==row[:6] for x in group) and [int(x[6]) for x in group]==list(range(4001,4101))
        a=np.array([x[9:] for x in group],dtype=float)
        assert np.isfinite(a).all() and a[:,:10].min()>=-1e-8
        assert np.max(np.abs(np.median(a,axis=0)-np.array(row[7:],float)))<1e-6
        d,cap,s,supp,la,lb,pa,pb,loss,y,delta=a.T
        assert np.allclose(s,y+la+lb+delta,rtol=0,atol=1e-7)
        assert np.allclose(supp,100*(1-s/d),atol=1e-7)
        assert np.allclose(loss,100*(la+lb)/s,atol=1e-7)
        assert np.allclose(pa,100*la/s,atol=1e-7)
        if row[1]=='wired':assert np.max(la)==0
        count+=1
    assert next(trials,None)==None and count==1512
print('Verified all 151,200 phase rows, 1,512 medians per metric and 40,000 scheduler draws.')
