"""Post-scoring tables and figures from the validated CSVs. Standard library only. usage: analysis.py <mode dir>"""
import csv,json,sys,statistics as st
from pathlib import Path
from plan import CH,scenes,ROOT
TRIG=1.4032578298773737
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def num(x):
    try:return float(x)
    except:return float('nan')
def f(x,d=2):
    return '' if x in('',None) or x!=x else f'{float(x):+.{d}f}'
def write(p,rows):
    cols=[];[cols.append(k) for r in rows for k in r if k not in cols]
    with p.open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=cols);w.writeheader();w.writerows(rows)
def main(d):
    d=Path(d);T=read(d/'trials.csv');C=read(d/'contrasts.csv');A=read(d/'arms.csv')
    # link budget (reference and impaired R-D), noise from kTB + 7 dB NF at 40 MHz
    noise=-174+10*__import__('math').log10(40e6)+7
    lb=[]
    for s in scenes:
        n=CH[s]['ns3_visible']
        for link in ('SR','RD','SD'):
            lb.append(dict(scene=s,link=link,state='reference',loss_db=n['loss'+link],rx_dbm=20-n['loss'+link],snr_db=20-n['loss'+link]-noise))
        lb.append(dict(scene=s,link='RD',state='impaired',loss_db=n['wallLoss'],rx_dbm=20-n['wallLoss'],snr_db=20-n['wallLoss']-noise))
    write(d/'link_budget.csv',lb)
    # diagnostics: severity, alarms, false alarms, ratio margin, mcs
    dg=[]
    def arm(s,r,a,k):return next((x for x in A if x['scene']==s and x['radio']==r and x['arm']==a and x['policy']==k),None)
    for s in scenes:
        for r in('fixed','minstrel'):
            row=dict(scene=s,radio=r,attenuation_db=CH[s]['physical_attenuation_db'])
            for k in('fixed','d100','track','hard','simple'):
                h=arm(s,r,'healthy',k);w=arm(s,r,'wall',k)
                if h:row[f'healthy_alarm_rate_{k}']=h['alarmed'];row[f'healthy_max_ratio_{k}']=h['max_ratio']
                if w:row[f'wall_alarm_rate_{k}']=w['alarmed'];row[f'wall_t100_{k}']=w['t100'];row[f'wall_rtt_p95_{k}']=w['rtt_p95'];row[f'wall_mcs_mean_{k}']=w['mcs_mean']
            hs=[float(t['max_ratio']) for t in T if t['scene']==s and t['radio']==r and t['arm']=='healthy' and t['max_ratio']!='nan']
            if hs:row['healthy_ratio_max_over_runs']=max(hs);row['trigger']=TRIG
            dg.append(row)
    write(d/'diagnostics.csv',dg)
    # markdown tables
    out=['# Automatic tables (scene level; no pooling across scenes)\n']
    wk=[c for c in C if c['scope']=='weighted-impairment' and c['metric']=='t100']
    out.append('## Primary: weighted 36 s event timely payload (100 ms), track minus comparator, Mbit/s\n')
    out.append('|Scene|Radio|Attenuation dB|vs d100 [95% paired interval] W/T/L|vs hard|vs simple|\n|---|---|---:|---|---|---|')
    for s in scenes:
        for r in('fixed','minstrel'):
            cells=[]
            for ref in('d100','hard','simple'):
                c=next((x for x in wk if x['scene']==s and x['radio']==r and x['ref']==ref),None)
                cells.append(f"{f(c['delta'],3)} [{f(c['lo'],3)}, {f(c['hi'],3)}] {c['win']}/{c['ties']}/{c['loss']}" if c else '')
            out.append(f"|{s}|{r}|{CH[s]['physical_attenuation_db']:.1f}|"+'|'.join(cells)+'|')
    for m,title in [('whole_t100','Whole-trial timely payload (96 s, 100 ms)'),('recovery_goodput','Goodput over first four fully post-event cycles'),('goodput','Eventual event goodput'),('t50','Event timely payload at 50 ms'),('t200','Event timely payload at 200 ms'),('rtt_p95','Event RTT p95 (ms)'),('loss_pct','Event packet loss (percentage points)')]:
        out.append(f'\n## {title}: track minus comparator (weighted impairments)\n|Scene|Radio|vs d100|vs hard|vs simple|\n|---|---|---|---|---|')
        for s in scenes:
            for r in('fixed','minstrel'):
                cells=[]
                for ref in('d100','hard','simple'):
                    c=next((x for x in C if x['scope']=='weighted-impairment' and x['metric']==m and x['scene']==s and x['radio']==r and x['ref']==ref),None)
                    cells.append((f"{f(c['delta'],3)} [{f(c['lo'],3)}, {f(c['hi'],3)}]" if c['lo']!='' else f(c['delta'],3)) if c else '')
                out.append(f'|{s}|{r}|'+'|'.join(cells)+'|')
    out.append('\n## Per-scenario timely payload at 100 ms: track minus comparator\n|Scene|Radio|Arm|vs d100|vs hard|vs simple|\n|---|---|---|---|---|---|')
    for s in scenes:
        for r in('fixed','minstrel'):
            for a in('healthy','wall','relay','external'):
                cells=[]
                for ref in('d100','hard','simple'):
                    c=next((x for x in C if x['scope']=='core-arm' and x['metric']=='t100' and x['scene']==s and x['radio']==r and x['arm']==a and x['ref']==ref),None)
                    cells.append(f"{f(c['delta'],3)} [{f(c['lo'],3)}, {f(c['hi'],3)}] {c['win']}/{c['ties']}/{c['loss']}" if c else '')
                out.append(f'|{s}|{r}|{a}|'+'|'.join(cells)+'|')
    # policy means
    out.append('\n## Policy means by scene, radio and arm (event timely 100 ms / eventual goodput / loss % / RTT p95 ms / whole-trial timely / post-event goodput / rate changes)\n|Scene|Radio|Arm|Policy|t100|goodput|loss%|rttp95|whole|post4|changes|alarm|\n|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for a in A:
        if a['scene'] in scenes:
            out.append(f"|{a['scene']}|{a['radio']}|{a['arm']}|{a['policy']}|{num(a['t100']):.2f}|{num(a['goodput']):.2f}|{num(a['loss_pct']):.2f}|{num(a['rtt_p95']):.1f}|{num(a['whole_t100']):.2f}|{num(a['recovery_goodput']):.2f}|{num(a['changes']):.2f}|{num(a['alarmed']):.2f}|")
    (d/'TABLES.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
    # figures
    figs(d,wk)
    print('analysis written to',d)
OK={'d100':'#0072B2','hard':'#E69F00','simple':'#009E73'}
def figs(d,wk):
    cells=[(s,r) for s in scenes for r in('fixed','minstrel')]
    allv=[num(c['lo']) for c in wk if c['lo']!='']+[num(c['hi']) for c in wk if c['hi']!='']
    if not allv:return
    lo,hi=min(allv+[0])-.5,max(allv+[0])+.5
    W,H,L,T=760,60+len(cells)*34+50,150,40
    X=lambda v:L+(v-lo)/(hi-lo)*(W-L-30)
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>',
       '<text x="10" y="20" font-weight="bold">Track minus comparator: weighted event timely payload (100 ms), Mbit/s, 95% paired bootstrap interval</text>']
    for t in range(int(lo)-1,int(hi)+2):
        if lo<=t<=hi:o.append(f'<line x1="{X(t):.1f}" y1="{T}" x2="{X(t):.1f}" y2="{H-40}" stroke="{"#444" if t==0 else "#e5e5e5"}"/><text x="{X(t)-6:.1f}" y="{H-24}" fill="#555">{t}</text>')
    for i,(s,r) in enumerate(cells):
        y=T+20+i*34
        o.append(f'<text x="8" y="{y+4}" fill="#222">{s} {r} ({CH[s]["physical_attenuation_db"]:.0f} dB)</text>')
        for j,ref in enumerate(('d100','hard','simple')):
            c=next((x for x in wk if x['scene']==s and x['radio']==r and x['ref']==ref),None)
            if not c:continue
            yy=y-8+j*8;dl=num(c['delta'])
            if c['lo']!='':o.append(f'<line x1="{X(num(c["lo"])):.1f}" y1="{yy}" x2="{X(num(c["hi"])):.1f}" y2="{yy}" stroke="{OK[ref]}" stroke-width="2"/>')
            o.append(f'<circle cx="{X(dl):.1f}" cy="{yy}" r="3.5" fill="{OK[ref]}"/>')
    for j,ref in enumerate(OK):
        o.append(f'<circle cx="{L+j*110}" cy="{H-8}" r="4" fill="{OK[ref]}"/><text x="{L+j*110+8}" y="{H-4}">vs {ref}</text>')
    o.append('</svg>');(d/'fig_primary_dotplot.svg').write_text('\n'.join(o),encoding='utf-8')
    # heatmap: whole-trial delta by cell and comparator (diverging blue/orange, neutral mid)
    wt=[c for c in (x for x in csv.DictReader((d/'contrasts.csv').open())) if c['scope']=='weighted-impairment' and c['metric']=='whole_t100']
    m=max([abs(num(c['delta'])) for c in wt]+[.01])
    def col(v):
        a=min(1,abs(v)/m);b=(0,114,178) if v>0 else (213,94,0)
        return '#%02x%02x%02x'%tuple(int(255+(x-255)*a) for x in b)
    W2=520;o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W2} {60+len(cells)*28+30}" width="{W2}" height="{60+len(cells)*28+30}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>',
              '<text x="10" y="20" font-weight="bold">Track minus comparator: whole-trial (96 s) timely payload, Mbit/s</text>']
    for j,ref in enumerate(('d100','hard','simple')):o.append(f'<text x="{190+j*100}" y="46" fill="#222">vs {ref}</text>')
    for i,(s,r) in enumerate(cells):
        y=56+i*28;o.append(f'<text x="10" y="{y+17}">{s} {r}</text>')
        for j,ref in enumerate(('d100','hard','simple')):
            c=next((x for x in wt if x['scene']==s and x['radio']==r and x['ref']==ref),None)
            if c:v=num(c['delta']);o.append(f'<rect x="{180+j*100}" y="{y}" width="96" height="24" fill="{col(v)}" stroke="#fff"/><text x="{228+j*100}" y="{y+16}" text-anchor="middle" fill="#111">{v:+.2f}</text>')
    o.append('</svg>');(d/'fig_whole_trial_heatmap.svg').write_text('\n'.join(o),encoding='utf-8')
if __name__=='__main__':main(sys.argv[1])
