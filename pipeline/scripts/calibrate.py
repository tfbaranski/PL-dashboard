import pandas as pd, numpy as np, json
real=json.load(open('/home/claude/work/real.json')); PER=real['periods']
g=pd.read_pickle('/home/claude/work/raw_centre.pkl')
WS=['W1','W2','W3','W4','W5','W6','W7']
def pers(p,svc,ow,per):
    v=real['programs'][p]['patients'].get(f'{svc}|{ow}')
    if not v: return 0.0
    x=v['persons'][PER.index(per)]; return float(x or 0)
def is_sub(p,svc): return str(real['programs'][p]['services'][svc]['type']).startswith('substancje')
contr=json.load(open('/home/claude/work/contracts.json'))
OWN=['dolnośląskie','kujawsko-pomorskie','lubelskie','lubuskie','łódzkie','małopolskie','mazowieckie','opolskie','podkarpackie','podlaskie','pomorskie','śląskie','świętokrzyskie','warmińsko-mazurskie','wielkopolskie','zachodniopomorskie']
CV={}
for c in contr:
    if str(c['kind']).startswith('substancje'):
        k=(c['year'],c['prog'],OWN.index(c['ow'].lower())+1)
        CV.setdefault(k,{}); CV[k][c['prov']]=CV[k].get(c['prov'],0)+(c['total'] or 0)

recs=[]; qa=[]
LIMK={}
for p,v in real['programs'].items():
    if v.get('limited'):
        sub=g[g.prog==p]; h1=float(v['h1_2026']); w7=sub[sub.W=='W7'].est.sum()
        e=w7/h1 if h1>0 else 1.2; ec=min(max(e,1.05),1.6); k=ec*h1/w7 if w7>0 else 1.0
        LIMK[p]={'e_raw':round(e,3),'e':round(ec,3),'k':round(k,3)}
        for r in sub.itertuples(): recs.append((r.W,r.ow,r.prov,p,r.svc,r.est*k,r.est,'D'))
        for (w,svc),s in sub.groupby(['W','svc']).est.sum().items(): recs.append((w,17,'PL',p,svc,s*k,s,'P'))
        continue
    subs=[s for s in v['services'] if is_sub(p,s)]
    # program-wide annual/H1 ratio fallback
    for svc in subs:
        T={}
        for ow in range(1,18):
            Y24,H24,Y25,H25,H26=[pers(p,svc,ow,q) for q in ['2024','2024H1','2025','2025H1','2026H1']]
            T[ow]={'W1':Y24,'W5':Y25,'H24':H24,'H25':H25,'H26':H26,'Y24':Y24,'Y25':Y25}
        if sum(T[17][k] for k in ['Y24','Y25','H26','H25'])==0: continue
        # ratios at PL level
        pl=T[17]
        def evalid(Y,H):
            if H>0 and Y>0 and 1.0<=Y/H<=1.7: return Y/H
            return None
        def progmed(yk,hk):
            es=[evalid(pers(p,s,17,yk),pers(p,s,17,hk)) for s in subs]; es=[e for e in es if e]
            return float(np.median(es)) if es else 1.35
        r24=evalid(pl['Y24'],pl['H24']) or progmed('2024','2024H1')
        r25=evalid(pl['Y25'],pl['H25']) or progmed('2025','2025H1')
        for ow in range(1,18):
            T[ow]['W3']=max(T[ow]['H25']*r24, T[ow]['H25'], T[ow]['Y24']-T[ow]['H24'])
            T[ow]['W7']=max(T[ow]['H26']*r25, T[ow]['H26'], T[ow]['Y25']-T[ow]['H25'])
        # raw sums per OW per window
        sub=g[(g.prog==p)&(g.svc==svc)]
        raw=sub.groupby(['W','ow']).est.sum().to_dict()
        rawPL=sub.groupby('W').est.sum().to_dict()
        # interpolate even windows: PL first using raw trend and neighbour scale factors
        for ow in list(range(1,17))+[17]:
            for w,a,b in [('W2','W1','W3'),('W4','W3','W5'),('W6','W5','W7')]:
                r_w = rawPL.get(w,0) if ow==17 else raw.get((w,ow),0)
                r_a = rawPL.get(a,0) if ow==17 else raw.get((a,ow),0)
                r_b = rawPL.get(b,0) if ow==17 else raw.get((b,ow),0)
                ta,tb=T[ow][a],T[ow][b]
                if r_a>0 and r_b>0 and r_w>0 and ta>0 and tb>0:
                    est=r_w*0.5*(ta/r_a+tb/r_b)
                    lo,hi=min(ta,tb),max(ta,tb)
                    # keep within a band around neighbours (guards against noisy raw)
                    est=min(max(est,lo*0.85),hi*1.15)
                else:
                    est=0.5*(ta+tb)
                T[ow][w]=est
        # normalise OW targets so sum = PL target
        for w in WS:
            s=sum(T[ow][w] for ow in range(1,17)); tp=T[17][w]
            f=tp/s if s>0 else 0
            for ow in range(1,17): T[ow][w]*=f
        # allocate to centres
        for w in WS:
            for ow in range(1,17):
                t=T[ow][w]
                c=sub[(sub.W==w)&(sub.ow==ow)]
                s=c.est.sum()
                if t<=0:
                    if s>0: qa.append((p,svc,w,ow,'raw_without_target',s))
                    continue
                if s<=0:
                    yr='2025' if w in ('W1','W2','W3','W4','W5') else '2026'
                    cv=CV.get((yr,p,ow)) or CV.get(('2026' if yr=='2025' else '2025',p,ow))
                    if cv and sum(cv.values())>0:
                        tot=sum(cv.values())
                        for prov,val in cv.items(): recs.append((w,ow,prov,p,svc,t*val/tot,0.0,'K'))
                        qa.append((p,svc,w,ow,'contract_alloc',t))
                    else:
                        recs.append((w,ow,f'NA-{ow:02d}',p,svc,t,0.0,'N')); qa.append((p,svc,w,ow,'target_without_centres',t))
                    continue
                k=t/s
                for r in c.itertuples(): recs.append((w,ow,r.prov,p,svc,r.est*k,r.est,'D'))
                qa.append((p,svc,w,ow,'scale',k))
            recs.append((w,17,'PL',p,svc,T[17][w],rawPL.get(w,0),'P'))
json.dump(LIMK,open('/home/claude/work/limk.json','w')); print('limited:',LIMK)
out=pd.DataFrame(recs,columns=['W','ow','prov','prog','svc','pat','raw','meth'])
out.to_pickle('/home/claude/work/cal.pkl')
qa=pd.DataFrame(qa,columns=['prog','svc','W','ow','kind','val']); qa.to_pickle('/home/claude/work/qa.pkl')
# checks
c=out[out.ow<17].groupby(['prog','svc','W']).pat.sum(); plt=out[out.ow==17].set_index(['prog','svc','W']).pat
print('max abs diff centre-sum vs PL target:', float((c-plt).abs().max()))
print(qa.kind.value_counts())
sc=qa[qa.kind=='scale']; print('scale factor quantiles', sc.val.quantile([.05,.25,.5,.75,.95]).round(2).to_dict())
print(qa[qa.kind!='scale'].groupby(['prog','kind']).val.agg(['count','sum']).round(1))
t=out[out.ow==17].pivot_table(index=['prog','svc'],columns='W',values='pat').round(0)
print(t.to_string())

o=out[out.ow<17]
print((o.groupby(['prog','meth']).pat.sum()/o.groupby('prog').pat.sum()).round(3))
