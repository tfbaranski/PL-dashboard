import pandas as pd, numpy as np, json, warnings
warnings.filterwarnings('ignore')
W='/home/claude/work/'
real=json.load(open(W+'real.json')); PER=real['periods']
cal=pd.read_pickle(W+'cal.pkl'); rr=pd.read_pickle(W+'raw_rdtl.pkl')
WS=['W1','W2','W3','W4','W5','W6','W7']; NQ=10
data=json.load(open('/home/claude/site/data.js'.replace('data.js','data.js')) if False else open('/dev/null')) if False else None
F=json.load(open(W+'fsvc.json'))  # (prog|svc)->f
def nz(x): return float(x or 0)
def pers(p,svc,ow,per):
    v=real['programs'][p]['patients'].get(f'{svc}|{ow}'); return nz(v['persons'][PER.index(per)]) if v else 0.0
def solve(T,Hs,f,wt):
    # T: 7 window targets, Hs: {qstart:value} half-year targets; NNLS with smoothing
    h=1+(f-1)/3
    rows=[];b=[];w=[]
    for i in range(7):
        r=np.zeros(NQ); r[i:i+4]=f/4; rows.append(r); b.append(T[i]); w.append(wt[i])
    for q0,v in Hs.items():
        r=np.zeros(NQ); r[q0:q0+2]=h/2; rows.append(r); b.append(v); w.append(4.0)
    A=np.array(rows)*np.sqrt(np.array(w))[:,None]; bb=np.array(b)*np.sqrt(np.array(w))
    lam=0.5*(f/4)**2
    Dm=np.zeros((NQ-2,NQ))
    for i in range(NQ-2): Dm[i,i:i+3]=[1,-2,1]
    A2=np.vstack([A,np.sqrt(lam)*Dm]); b2=np.concatenate([bb,np.zeros(NQ-2)])
    free=list(range(NQ)); x=np.zeros(NQ)
    for _ in range(NQ):
        sol,*_=np.linalg.lstsq(A2[:,free],b2,rcond=None)
        if (sol>=-1e-9).all(): x=np.zeros(NQ); x[free]=np.maximum(sol,0); break
        free.pop(int(np.argmin(sol)))
    return x
out=[]; check=[]
def centre_q(sub, Q_ow):
    # centre share of OW per window -> per quarter (mean over windows containing the quarter)
    tot=sub.groupby('W').pat.sum()
    res={}
    for prov,g in sub.groupby('prov'):
        sh=np.array([g[g.W==w].pat.sum()/tot.get(w,0) if tot.get(w,0)>0 else np.nan for w in WS])
        res[prov]=sh
    provs=list(res); M=np.array([res[p] for p in provs])  # n x 7
    Qs=np.zeros((len(provs),NQ))
    for q in range(NQ):
        ws=[w for w in range(7) if w<=q<=w+3]
        s=np.nanmean(M[:,ws],axis=1) if len(ws) else np.zeros(len(provs))
        s=np.nan_to_num(s); 
        if s.sum()>0: s=s/s.sum()
        Qs[:,q]=s*Q_ow[q]
    return provs,Qs
LIMK=json.load(open(W+'limk.json'))
for p,v in real['programs'].items():
    c=cal[cal.prog==p]
    if v.get('limited'):
        e=LIMK[p]['e']; r_=(e-1)/(3-e); f=1+3*r_; h=1+r_
        Qsum=np.zeros(NQ)
        w7tot=c[(c.ow==17)&(c.W=='W7')].pat.sum()
        for svc in c.svc.unique():
            cs=c[c.svc==svc]
            T={ow:[cs[(cs.ow==ow)&(cs.W==w)].pat.sum() for w in WS] for ow in range(1,18)}
            Hs=float(v['h1_2026'])*T[17][6]/w7tot if w7tot>0 else 0
            Qpl=solve(T[17],{8:Hs},f,[1]*7); Qsum+=Qpl
            Qow={ow:solve(T[ow],{},f,[1]*7) for ow in range(1,17) if sum(T[ow])>0}
            S=sum(Qow.values())
            for ow in Qow: Qow[ow]=np.where(S>0,Qow[ow]*Qpl/np.where(S>0,S,1),0)
            for ow,Q in Qow.items():
                provs,Qs=centre_q(cs[(cs.ow==ow)&(cs.pat>0)],Q)
                for prov,row in zip(provs,Qs):
                    for qq in range(NQ):
                        if row[qq]>0.005: out.append((prov,p,svc,qq,round(float(row[qq]),2)))
        check.append((p,'_ALL','2026H1',float(v['h1_2026']),h*Qsum[8:10].mean()))
        F.update({f'{p}|{s}':round(f,3) for s in c.svc.unique()})
        continue
    for svc in c.svc.unique():
        f=F.get(f'{p}|{svc}',1.8)
        cs=c[c.svc==svc]
        T={ow:[cs[(cs.ow==ow)&(cs.W==w)].pat.sum() for w in WS] for ow in range(1,18)}
        Hn={}
        for key,q0 in [('2024H1',0),('2025H1',4),('2026H1',8)]:
            plh=pers(p,svc,17,key); s=sum(pers(p,svc,ow,key) for ow in range(1,17))
            Hn[key]=(q0,plh,(plh/s) if s>0 else 0)
        wt=[4,0.3,0.3,0.3,4,0.3,0.3]
        Qpl=solve(T[17],{q0:v for q0,v,_ in Hn.values()},f,wt)
        Qow={}
        for ow in range(1,17):
            if sum(T[ow])<=0: continue
            Qow[ow]=solve(T[ow],{q0:pers(p,svc,ow,k)*fac for k,(q0,_,fac) in Hn.items()},f,wt)
        S=sum(Qow.values())
        for ow in Qow: Qow[ow]=np.where(S>0,Qow[ow]*Qpl/np.where(S>0,S,1),0)
        for ow,Q in Qow.items():
            provs,Qs=centre_q(cs[(cs.ow==ow)&(cs.pat>0)],Q)
            for prov,row in zip(provs,Qs):
                for q in range(NQ):
                    if row[q]>0.005: out.append((prov,p,svc,q,round(float(row[q]),2)))
        h=1+(f-1)/3
        for key,(q0,plh,_) in Hn.items():
            if plh>0: check.append((p,svc,key,plh,h*Qpl[q0:q0+2].mean()))
        for key,w in [('2024',0),('2025',4)]:
            y=pers(p,svc,17,key)
            if y>0: check.append((p,svc,key,y,f*Qpl[w:w+4].mean()))
# RDTL: raw windows, no realization
rr=rr[rr.est>0]
for svc in rr.svc.unique():
    f=F.get(f'B.6.|{svc}') or next((F[k] for k in F if k.endswith(svc)),1.8)
    cs=rr[rr.svc==svc].rename(columns={'est':'pat'})
    for ow in cs.ow.unique():
        g=cs[cs.ow==ow]; T=[g[g.W==w].pat.sum() for w in WS]
        Q=solve(T,{},f,[1]*7)
        provs,Qs=centre_q(g,Q)
        for prov,row in zip(provs,Qs):
            for q in range(NQ):
                if row[q]>0.005: out.append((prov,'RDTL',svc,q,round(float(row[q]),2)))
pd.DataFrame(out,columns=['prov','prog','svc','q','pat']).to_pickle(W+'qcal.pkl'); json.dump(F,open(W+'fsvc_q.json','w'))
ck=pd.DataFrame(check,columns=['prog','svc','per','real','model']); ck['err%']=((ck.model/ck.real-1)*100).round(1)
ck.to_pickle(W+'qcheck.pkl')
print(ck.groupby('per')['err%'].describe()[['count','mean','min','max']])
agg=ck.groupby(['prog','per'])[['real','model']].sum(); agg['err%']=((agg.model/agg.real-1)*100).round(1); print(agg)
