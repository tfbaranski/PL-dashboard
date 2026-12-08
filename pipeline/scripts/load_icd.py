import pandas as pd, glob, re, json
W={'2024':'W1','2024kwII_IV_2025kwI':'W2','2024kwIII_IV_2025kwI_II':'W3','2024kwIV_2025kwI_III':'W4','2025kwI_IV':'W5','2025kwII_IV_2026kwI':'W6','2025kwIII_IV_2026kwI_II':'W7'}
dfs=[]
for f in glob.glob('/home/claude/data/zip1/*/*.csv'):
    tag=re.search(r'EAN_(.+)\.csv',f).group(1)
    d=pd.read_csv(f,sep=';',dtype=str,encoding='utf-8')
    d['W']=W[tag]; dfs.append(d.drop(columns=[c for c in ['ROKR'] if c in d]))
d=pd.concat(dfs)
d.columns=['ow','prov','name','addr','icd','ean','n','W']
d['ean']=d.ean.str.strip().str.replace(r'^0(?=\d{13}$)','',regex=True)
real=json.load(open('/home/claude/work/real.json'))
eans={}
for p,v in real['programs'].items():
    for e in v['eans']: eans.setdefault(e['ean'],set()).add((p,e['svc'],e['subst'],e['name']))
x=d[d.ean.isin(eans)].copy()
print(len(d),len(x)); print(d.n.value_counts().head(5))
x.to_pickle('/home/claude/work/icd_sel.pkl'); d[['ow','prov','name','addr']].drop_duplicates().to_pickle('/home/claude/work/prov_all.pkl')
for e,s in eans.items():
    y=x[x.ean==e]
    if len(y)==0: continue
    print(e, sorted(s)[0][3], [t[0] for t in s], 'rows',len(y), 'ICD:', y.groupby('icd').size().sort_values(ascending=False).head(8).to_dict())
