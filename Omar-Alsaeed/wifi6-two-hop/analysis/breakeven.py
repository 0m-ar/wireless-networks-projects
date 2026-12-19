"""Break-even event length for Track against D100. Post hoc, from archived tables only. No simulation, no change to any input.
N(T) = N(36) + g (T - 36), so T* = 36 - N/g.
N: whole-trial difference in timely payload (Mbit). g: steady difference (Mbit/s of wall time) in cycles that lie fully inside
the event after the two-cycle D100 cut has ended. D100 acts once, so a longer event adds cycles of this kind, if the path stays the same.
usage: python -X utf8 breakeven.py"""
import csv,collections,random,statistics as st
W=dict(wall=.5,relay=.25,external=.25); EV=36.; INF=float('inf')
def load(folder,key,ids):
    T,C={},collections.defaultdict(dict)
    f=lambda r:(tuple(r[c] for c in key),r['arm'],r['policy'],int(r['run']))
    for r in csv.DictReader(open(folder+'trials.csv',encoding='utf8')):
        if int(r['run']) in ids and r['arm'] in W and r['policy'] in('track','d100'): T[f(r)]=r
    for r in csv.DictReader(open(folder+'windows.csv',encoding='utf8')):
        if f(r) in T: C[f(r)][int(r['window'])]=r
    return T,C
def unit(T,C,c,a,i,last2=False):
    t,d=T[c,a,'track',i],T[c,a,'d100',i]; x,y=C[c,a,'track',i],C[c,a,'d100',i]
    G=(float(t['t100'])-float(d['t100']))*EV; N=(float(t['whole_t100'])-float(d['whole_t100']))*96
    on=int(t['onset_ms']); full=[k for k in range(16) if int(x[k]['event_packets'])==int(x[k]['attempts']) and int(y[k]['event_packets'])==int(y[k]['attempts'])]
    cuts=[k for k in range(16) if y[k]['reason']=='pulse']           # reason at decision k sets the rate of cycle k+1
    diff=lambda k:float(x[k]['timely100'])-float(y[k]['timely100'])
    # D100 without a cut: it stays at 50 for good, but Track may still act later, so the last two full cycles are used
    if not cuts: return dict(G=G,N=N,g=st.mean(map(diff,full[-2:])),lead=None,none=0)
    lead=max(cuts)+2; s=full[-2:] if last2 else [k for k in full if k>=lead]
    return dict(G=G,N=N,g=st.mean(map(diff,s)) if s else None,lead=6*lead+1-on/1000,none=int(not s))
def star(N,g): return EV-N/g if g>1e-9 else (INF if N<0 else None)
def analyse(T,C,c,ids,arms,last2=False):
    U={(a,i):unit(T,C,c,a,i,last2) for a in arms for i in ids}; tot=sum(arms.values()); w={a:v/tot for a,v in arms.items()}
    # a run whose alarm came too late to leave a steady cycle takes the mean of its condition, and is counted
    for a in arms:
        ok=[U[a,i]['g'] for i in ids if U[a,i]['g'] is not None]
        for i in ids:
            if U[a,i]['g'] is None: U[a,i]['g']=st.mean(ok) if ok else 0.
    v={k:[sum(w[a]*U[a,i][k] for a in arms) for i in ids] for k in('G','N','g')}
    n=len(ids); m={k:st.mean(v[k]) for k in v}; rng=random.Random(13013); B=[]; undef=0
    for _ in range(4000):
        j=[rng.randrange(n) for _ in range(n)]; z=star(sum(v['N'][q] for q in j)/n,sum(v['g'][q] for q in j)/n)
        if z is None: undef+=1; z=-INF
        B.append(z)
    B.sort(); leads=[U[k]['lead'] for k in U if U[k]['lead'] is not None]
    return dict(event=m['G'],outside=m['N']-m['G'],net=m['N'],slope=m['g'],star=star(m['N'],m['g']),lo=B[99],hi=B[3899],undef=undef,
        lead=st.mean(leads) if leads else None,never_differ=sum(abs(u['N'])<1e-9 and abs(u['G'])<1e-9 for u in U.values()),late_alarm=sum(u['none'] for u in U.values()),no_cut=sum(u['lead'] is None for u in U.values()),runs=len(U),
        naive=EV*(m['G']-m['N'])/m['G'] if m['G']>0 else None)
V13=load('../data/v13/',('scene','radio'),set(range(62001,62011))); V12=load('../data/v12/',('profile',),set(range(61001,61021)))
rows=[]
for study,(T,C),cells,ids in(('V13',V13,[(s,r) for r in('fixed','minstrel') for s in('G7','G8','G9','G10','G11')],range(62001,62011)),('V12',V12,[('G4',),('G5',),('G6',)],range(61001,61021))):
    for c in cells:
        for name,arms in[('weighted',W)]+[(a,{a:1}) for a in W]:
            r=analyse(T,C,c,list(ids),arms); r2=analyse(T,C,c,list(ids),arms,True)
            rows.append(dict(study=study,scene=c[0],radio=c[1] if len(c)>1 else 'fixed',condition=name,**r,star_last2=r2['star']))
with open('breakeven.csv','w',newline='',encoding='utf8') as h:
    o=csv.DictWriter(h,fieldnames=list(rows[0])); o.writeheader(); o.writerows({k:(round(v,4) if isinstance(v,float) and abs(v)!=INF else v) for k,v in r.items()} for r in rows)
f=lambda x,d=1:'  --' if x is None else('inf' if x==INF else '-inf' if x==-INF else f'{x:.{d}f}')
for r in rows: print(r['study'],r['scene'].ljust(3),r['radio'][:3],r['condition'][:8].ljust(8),'|event',f(r['event']).rjust(6),'out',f(r['outside']).rjust(7),'net',f(r['net']).rjust(7),'slope',f(r['slope'],2).rjust(6),'| T*',f(r['star']).rjust(6),f"[{f(r['lo'])}, {f(r['hi'])}]".ljust(16),'last2',f(r['star_last2']).rjust(6),'| lead',f(r['lead']),'naive',f(r['naive']),'late',r['late_alarm'],'nocut',r['no_cut'],'same',r['never_differ'],'/',r['runs'],'undef',r['undef'])
