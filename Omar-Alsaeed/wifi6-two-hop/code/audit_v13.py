"""Read-only search of prior run records for the V13 run IDs. usage: python3 audit_v13.py <root>..."""
import csv,json,os,re,sys
NEW={62901,62999}|set(range(62001,62011))|set(range(62101,62106))
KEYS={'run','run_id','runid','seed','rng_run','rngrun'}
SKIP={'rt_env','V13_dev','V13','v13','cmake-cache','node_modules','__pycache__','src','utils','doc','examples','bindings','.cache'}
hits=[];seen={'csv':0,'json':0,'log':0}
def walk(x,f):
    if isinstance(x,dict):
        for k,v in x.items():
            if k.lower() in KEYS and str(v).isdigit() and int(v) in NEW:hits.append((f,k,v))
            walk(v,f)
    elif isinstance(x,list):
        for v in x:walk(v,f)
for root in sys.argv[1:]:
    for d,dirs,files in os.walk(root):
        dirs[:]=[n for n in dirs if n not in SKIP and not n.startswith('.tmp')]
        for n in files:
            f=os.path.join(d,n)
            try:
                if re.search(r'(?<!\d)(629(01|99)|620(0[1-9]|10)|6210[1-5])(?!\d)',n):hits.append((f,'filename',n))
                if n.endswith('.json') and os.path.getsize(f)<20_000_000 and not re.search(r'schedule|plan|jobs|freeze',n):
                    walk(json.load(open(f,encoding='utf-8',errors='replace')),f);seen['json']+=1
                elif n.endswith('.csv') and not re.search(r'schedule|template|events|jobs',n):
                    r=csv.reader(open(f,newline='',errors='replace'));head=[h.lower() for h in next(r,[])]
                    idx=[i for i,h in enumerate(head) if h in KEYS]
                    for row in r:
                        for i in idx:
                            if i<len(row) and row[i].isdigit() and int(row[i]) in NEW:hits.append((f,head[i],row[i]));break
                    seen['csv']+=1
                elif n.endswith('.log') and os.path.getsize(f)<20_000_000:
                    t=open(f,errors='replace').read()
                    for mm in re.finditer(r'(?:--(?:run|RngRun|seed)[= ]|RngRun=)(\d+)',t):
                        if int(mm.group(1)) in NEW:hits.append((f,'cmd',mm.group(1)))
                    seen['log']+=1
            except Exception:pass
print('files parsed',seen,'hits',len(hits))
for h in hits[:20]:print(h)
