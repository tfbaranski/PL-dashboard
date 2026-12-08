import pandas as pd, numpy as np, json
real=json.load(open('/home/claude/work/real.json')); PER=real['periods']
x=pd.read_pickle('/home/claude/work/icd_M.pkl')
SCOPE=set(real['programs'])
ean_svc={}
for p,v in real['programs'].items():
    for e in v['eans']: ean_svc[e['ean']]=e['svc']
x['svc']=x.ean.map(ean_svc)
WPER={'W1':'2024','W2':'2024','W3':'2025H1','W4':'2025H1','W5':'2025','W6':'2025','W7':'2026H1'}
def rp(p,svc,ow,per):
    v=real['programs'][p]['patients'].get(f'{svc}|{ow}')
    if not v: return 0.0
    return float(v['persons'][PER.index(per)] or 0)
contr=json.load(open('/home/claude/work/contracts.json'))
has=set((c['prov'],c['prog']) for c in contr)
# informative distributions (incl. 'RDTL' = other primary / non-oncological codes)
import re as _re
REASSIGN=_re.compile(r'^(Z51|C77|C78|C79)')
x['key']=x.W+'|'+x.ean
x['reas']=(~x.inf)&x.icd.str.match(REASSIGN)
CHEMO_EAN={e['ean'] for v in real['programs'].values() for e in v['eans'] if 'C' in str(e.get('cat',''))}
x['chemo']=(~x.inf)&(~x.reas)&x.ean.isin(CHEMO_EAN)&x.icd.str.match(r'^(C|D[0-4])')   # leki z katalogu chemioterapii: rozpoznanie onkologiczne = chemioterapia, nie RDTL
def tgt(row_M,inf): return row_M if inf else ('RDTL',)
d0=x[x.inf | ~x.reas].copy()
d0['w']=d0.v.fillna(1.5)
d0['T']=[tuple(M) if i else (('CHEMO',) if c else ('RDTL',)) for M,i,c in zip(d0.M,d0.inf,d0.chemo)]
def dist(g):
    d={}
    for M,w in zip(g['T'],g.w):
        for p in M: d[p]=d.get(p,0)+w/len(M)
    s=sum(d.values()); return {k:v/s for k,v in d.items()}
cen={k:dist(g) for k,g in d0.groupby(['key','prov'])}
nat={k:dist(g) for k,g in d0.groupby('key')}
out=[]
for r in x.itertuples():
    owi=int(r.ow)
    if r.inf: base={p:1/len(r.M) for p in r.M}
    elif r.reas: base=dict(cen.get((r.key,r.prov)) or nat.get(r.key) or {'RDTL':1.0})
    elif r.chemo: continue
    else:
        out.append((r.W,owi,r.prov,'RDTL',r.svc,r.ean,r.icd,1.0,r.supp,r.v)); continue
    # refine in-scope competing weights (e.g. B.88 vs B.125) using OW realization & contract presence
    insc=[p for p in base if p in SCOPE]
    if len(insc)>1:
        ws={p:rp(p,r.svc,owi,WPER[r.W])*(1.0 if (r.prov,p) in has else 0.15)+1e-6 for p in insc}
        tot=sum(base[p] for p in insc); sw=sum(ws.values())
        for p in insc: base[p]=tot*ws[p]/sw
    for p,f in base.items():
        if (p in SCOPE or p=='RDTL') and f>0:
            out.append((r.W,owi,r.prov,p,r.svc,r.ean,r.icd,f,r.supp,r.v))
a=pd.DataFrame(out,columns=['W','ow','prov','prog','svc','ean','icd','f','supp','v'])
a['est']=a.f*a.v.fillna(1.5); a['lo1']=a.f*a.v.fillna(1.0); a['hi']=a.f*a.v.fillna(4.0)
a.to_pickle('/home/claude/work/alloc_rows.pkl')
ge=a.groupby(['W','ow','prov','prog','svc','ean']).agg(est=('est','sum'),hi=('hi','sum'),lo=('lo1','max'),nrows=('est','size'),nsupp=('supp','sum')).reset_index()
g=ge.groupby(['W','ow','prov','prog','svc']).agg(est=('est','max'),lo=('lo','max'),hi=('hi','sum'),nrows=('nrows','sum'),nsupp=('nsupp','sum')).reset_index()
g[g.prog=='RDTL'].to_pickle('/home/claude/work/raw_rdtl.pkl'); g=g[g.prog!='RDTL']; g.to_pickle('/home/claude/work/raw_centre.pkl')
print('RDTL rows',(a.prog=='RDTL').sum(), 'ICD top', a[a.prog=='RDTL'].icd.value_counts().head(15).to_dict())
# PL comparison
for W,per in [('W1','2024'),('W5','2025'),('W7','2026H1')]:
    print('==',W,per)
    s=g[g.W==W].groupby(['prog','svc'])[['est','lo','hi']].sum()
    for (p,svc),row in s.iterrows():
        t=rp(p,svc,17,per)
        nm=real['programs'][p]['services'].get(svc,{}).get('name','?')[:22]
        print(f'  {p:10s} {nm:22s} real={t:6.0f} est={row.est:7.0f} lo={row.lo:6.0f} hi={row.hi:7.0f} ratio={row.est/t if t else float("nan"):.2f}')
