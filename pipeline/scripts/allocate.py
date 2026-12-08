import pandas as pd, numpy as np, json, re
real=json.load(open('/home/claude/work/real.json')); meta=json.load(open('/home/claude/work/meta.json'))
contracts=json.load(open('/home/claude/work/contracts.json'))
SCOPE=list(real['programs'].keys())
icdp=meta['icd_by_prog']
x=pd.read_pickle('/home/claude/work/icd_sel.pkl').reset_index(drop=True)
x['supp']=x.n.eq('<5'); x['v']=np.where(x.supp,np.nan,pd.to_numeric(x.n,errors='coerce'))
# EAN -> substance service (in-scope) and program set
ean_svc={}; ean_name={}
for p,v in real['programs'].items():
    for e in v['eans']: ean_svc[e['ean']]=e['svc']; ean_name[e['ean']]=e['subst']
def progset(ean):
    s=set(meta['progs_by_ean'].get(ean,[]))
    sub=ean_name[ean].lower()[:6]
    for k,v in meta['subst_progs'].items():
        if k[:6]==sub: s|=set(v)
    for p,v in real['programs'].items():
        if any(e['ean']==ean for e in v['eans']): s.add(p)
    return sorted(s)
PS={e:progset(e) for e in x.ean.unique()}
def match(icd,p):
    codes=icdp.get(p,[])
    if p=='B.125.':
        return bool(re.match(r'^C44\.\d2$',icd)) or (icd.startswith('C44') and not re.match(r'^C44\.\d1$',icd))
    if p=='B.88.':
        return icd.startswith('C44') and not re.match(r'^C44\.\d2$',icd)
    return any(icd.startswith(c) or (len(icd)>=5 and c.startswith(icd)) for c in codes)
rows=[]
for (e,icd),g in x.groupby(['ean','icd']):
    ps=PS[e]
    M=[p for p in ps if match(icd,p)]
    for i in g.index: rows.append((i,tuple(M)))
x['M']=pd.Series(dict(rows))
x['inf']=x.M.map(len)>0
print('exclusive EANs:',[ (ean_name[e],PS[e]) for e in PS if len(PS[e])==1])
print('informative share by EAN (shared):')
for e in PS:
    if len(PS[e])>1:
        g=x[x.ean==e]; print(' ',ean_name[e],e,round(g.inf.mean(),2),len(g))
x.to_pickle('/home/claude/work/icd_M.pkl')
json.dump({k:v for k,v in PS.items()},open('/home/claude/work/ean_progs.json','w'))
