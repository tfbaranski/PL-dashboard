import pandas as pd, numpy as np, json, re, math, unicodedata
W='/home/claude/work/'
real=json.load(open(W+'real.json')); PER=real['periods']; sp=json.load(open(W+'spend.json'))
cal=pd.read_pickle(W+'cal.pkl'); qa=pd.read_pickle(W+'qa.pkl'); raw=pd.read_pickle(W+'raw_centre.pkl')
cb=pd.read_pickle(W+'centres_base.pkl'); contr=pd.DataFrame(json.load(open(W+'contracts.json')))
OWN=['dolnośląskie','kujawsko-pomorskie','lubelskie','lubuskie','łódzkie','małopolskie','mazowieckie','opolskie','podkarpackie','podlaskie','pomorskie','śląskie','świętokrzyskie','warmińsko-mazurskie','wielkopolskie','zachodniopomorskie']
import re as _re
meta=json.load(open(W+'meta.json'))
def _act(p):
    v=real['programs'][p]
    return any(x['type']=='substancje' and 'BRAK' not in str(x['name']) and sum(nz(y) for y in (v['patients'].get(sv+'|17') or {'persons':[0]})['persons'][PER.index('2024H1'):] if True)>0 for sv,x in v['services'].items())
def nz(x): return float(x or 0)
def _key(c): return [int(t) if t.isdigit() else t for t in _re.findall(r'\d+|[A-Z]+',c[2:])]
PROGS=sorted([p for p in real['programs'] if _act(p) and set(cal[cal.prog==p].svc)],key=_key)+['RDTL']
LIMK=json.load(open(W+'limk.json'))
PROPER=['Crohna','Gauchera','Pompego','Hurler','Huntera','Lennoxa-Gastauta','Dravet',"Fabry'ego",'Wilsona','Cushinga','Castlemana','Merkla','Hodgkina','Waldenströma','Lebera','Turnera','Prader','Willi','Leśniowskiego','Friedreicha',"Alagille'a",'Duchennea','Lamberta-Eatona','Parkinsona','Ph']
def _sent(t):
    t=_re.sub(r'\s*\(ICD[^)]*\)\s*$','',str(t)).strip()
    t=t.lower(); t=t[:1].upper()+t[1:]
    t=_re.sub(r'\(([^) ]{1,10})\)',lambda m:'('+m.group(1).upper()+')',t).replace('(sga lub iugr)','(SGA lub IUGR)').replace('(tru, sle)','(TRU, SLE)').replace('(mdr/xdr)','(MDR/XDR)').replace('zzsk','ZZSK')
    t=_re.sub(r'\btypu ([a-z]|i{1,3}|iv|[0-9])\b',lambda m:'typu '+m.group(1).upper(),t)
    t=_re.sub(r'\b(a i b|a/b i b)\b',lambda m:m.group(1).upper().replace(' I ',' i '),t)
    for w in ['hbv','cmv','rs','igf-1','iga','ntrk','nf1','lca','rpe65','sega','gist','hiv','al','pnh','ahus','hs']:
        t=_re.sub(r'\b'+_re.escape(w)+r'\b',w.upper() if w not in ('iga',) else 'IgA',t)
    for w in PROPER: t=_re.sub(r'\b'+_re.escape(w.lower())+r'\b',w,t)
    return t
PNAME0={'B.54.':'Szpiczak plazmocytowy','B.12.FM.':'Chłoniaki B-komórkowe','B.59.':'Czerniak skóry lub błon śluzowych','B.128.':'Ostra porfiria wątrobowa (AHP)','B.129.':'Pierwotna hiperoksaluria typu 1','B.101.':'Zaburzenia lipidowe','B.157.':'Uogólniona miastenia','B.44.':'Ciężka postać astmy','B.156.':'Przewlekłe zapalenie nosa i zatok z polipami nosa','B.169.':'Zespół hipereozynofilowy (HES)','B.75.':'Układowe zapalenia naczyń','B.6.':'Rak płuca i międzybłoniak opłucnej','B.88.':'Rak podstawnokomórkowy skóry','B.125.':'Kolczystokomórkowy rak skóry','B.159.':'Rak szyjki macicy','B.162.':'Kardiomiopatia','B.170.':'Polineuropatia w dziedzicznej amyloidozie transtyretynowej (hATTR)','B.163.FM.':'Czerniak błony naczyniowej oka'}
PICD0={'B.54.':'C90.0','B.12.FM.':'C82, C83, C85','B.59.':'C43','B.128.':'E80.2','B.129.':'E74.8','B.101.':'E78.01, I21, I22, I25','B.157.':'G70.0','B.44.':'J45, J82','B.156.':'J32, J33','B.169.':'D72.11','B.75.':'M30.1, M31.3, M31.5–M31.8','B.6.':'C34, C45','B.88.':'C44','B.125.':'C44','B.159.':'C53','B.162.':'E85, I42.1','B.170.':'E85.1','B.163.FM.':'C69'}
INN={'KARFILZOMIB':'Karfilzomib','CARFILZOMIBUM':'Karfilzomib','IXAZOMIBUM':'Iksazomib','ELOTUZUMABUM':'Elotuzumab','DARATUMUMABUM':'Daratumumab','ISATUXIMABUM':'Izatuksymab','TECLISTAMABUM':'Teklistamab','ELRANATAMABUM':'Elranatamab','TALQUETAMABUM':'Talkwetamab','LENALIDOMIDUM':'Lenalidomid','POMALIDOMIDUM':'Pomalidomid','OBINUTUZUMABUM':'Obinutuzumab','IBRUTINIBUM':'Ibrutynib','ZANUBRUTINIBUM':'Zanubrutynib','TISAGENLECLEUCELUM':'Tisagenlecleucel','AXICABTAGENE':'Aksykabtagen cyloleucel','BREXUCABTAGENE':'Breksukabtagen autoleucel','POLATUZUMABUM':'Polatuzumab wedotyny','TAFASITAMABUM':'Tafasytamab','MOSUNETUZUMABUM':'Mosunetuzumab','EPCORITAMABUM':'Epkorytamab','GLOFITAMABUM':'Glofitamab','LONCASTUXIMABUM':'Lonkastuksymab tezyryny','PIXANTRONUM':'Piksantron','PIXANTRONI':'Piksantron','VEMURAFENIBUM':'Wemurafenib','DABRAFENIBUM':'Dabrafenib','TRAMETINIBUM':'Trametynib','COBIMETINIBUM':'Kobimetynib','GIVOSIRANUM':'Giwosiran','LUMASIRANUM':'Lumasiran','VUTRISIRANUM':'Wutrisiran','VUTRISIRAN':'Wutrisiran','ALIROCUMABUM':'Alirokumab','EVOLOCUMABUM':'Ewolokumab','INCLISIRANUM':'Inklisiran','LOMITAPIDUM':'Lomitapid','EFGARTIGIMODUM':'Efgartigimod alfa','RAVULIZUMABUM':'Rawulizumab','ROZANOLIXIZUMABUM':'Rozanoliksyzumab','EFGARTIGIMOD':'Efgartigimod alfa','ALIROCUMAB':'Alirokumab','EVOLOCUMAB':'Ewolokumab','INCLISIRAN':'Inklisiran','LOMITAPIDE':'Lomitapid','EFGARTIGIMOD ALFA':'Efgartigimod alfa','RAVULIZUMAB':'Rawulizumab','ROZANOLIXIZUMAB':'Rozanoliksyzumab','AVACOPANUM':'Awakopan','MEPOLIZUMABUM':'Mepolizumab','BENRALIZUMABUM':'Benralizumab','DUPILUMABUM':'Dupilumab','OMALIZUMABUM':'Omalizumab','TEZEPELUMABUM':'Tezepelumab','RITUXIMABUM':'Rytuksymab','TOCILIZUMABUM':'Tocilizumab','AVACOPAN':'Awakopan','MEPOLIZUMAB':'Mepolizumab','BENRALIZUMAB':'Benralizumab','DUPILUMAB':'Dupilumab','OMALIZUMAB':'Omalizumab','TEZEPELUMAB':'Tezepelumab','RITUXIMAB':'Rytuksymab','TOCILIZUMAB':'Tocilizumab','IPILIMUMABUM':'Ipilimumab','AFATYNIBUM':'Afatynib','NIVOLUMABUM':'Niwolumab','CRIZOTINIBUM':'Kryzotynib','OSIMERTINIBUM':'Ozymertynib','PEMBROLIZUMABUM':'Pembrolizumab','NINTEDANIBUM':'Nintedanib','ATEZOLIZUMABUM':'Atezolizumab','ALECTINIBUM':'Alektynib','BINIMETINIB':'Binimetynib','BRIGATINIB':'Brygatynib','ENCORAFENIBUM':'Enkorafenib','DURVALUMABUM':'Durwalumab','LORLATINIBUM':'Lorlatynib','CEMIPLIMABUM':'Cemiplimab','ENTRECTINIBUM':'Entrektynib','SOTORASIBUM':'Sotorasib','TREMELIMUMABUM':'Tremelimumab','TISLELIZUMABUM':'Tislelizumab','LAZERTINIB':'Lazertynib','SERPLULIMABUM':'Serplulimab','VISMODEGIBUM':'Wismodegib','MAVACAMTENUM':'Mawakamten','TAFAMIDISUM':'Tafamidis','TEBENTAFUSPUM':'Tebentafusp','AMIVANTAMABUM':'Amiwantamab'}
WL=['2024','II kw. 2024 – I kw. 2025','III kw. 2024 – II kw. 2025','IV kw. 2024 – III kw. 2025','2025','II kw. 2025 – I kw. 2026','III kw. 2025 – II kw. 2026']
WS=['W1','W2','W3','W4','W5','W6','W7']
PD1={'PEMBROLIZUMABUM','NIVOLUMABUM','ATEZOLIZUMABUM','DURVALUMABUM','CEMIPLIMABUM','TISLELIZUMABUM','SERPLULIMABUM'}
XS=pd.read_pickle(W+'icd_M.pkl'); XS['v']=pd.to_numeric(XS.n,errors='coerce')
_CH={e['ean'] for v in real['programs'].values() for e in v['eans'] if 'C' in str(e.get('cat',''))}
XS=XS[~((XS.M.map(len)==0)&XS.ean.isin(_CH)&XS.icd.str.match(r'^(C|D[0-4])')&~XS.icd.str.match(r'^(C77|C78|C79)'))]  # bez chemioterapii (katalog)
ALL=pd.read_pickle(W+'alloc_rows.pkl')
programs=[]
for p in PROGS[:-1]:
    v=real['programs'][p]; subs=[]
    for svc,s in v['services'].items():
        if not str(s['type']).startswith('substancje') or 'BRAK' in str(s['name']): continue
        if v.get('limited'):
            if cal[(cal.prog==p)&(cal.svc==svc)&(cal.ow<17)].pat.sum()<=0: continue
        else:
            pl=v['patients'].get(f'{svc}|17')
            if not pl or sum(nz(x) for x in pl['persons'][PER.index('2024H1'):])==0: continue  # bez substancji nieużywanych od 2024
        nm=str(s['name']); w0=nm.split(' ')[0]; lat=nm.split(' - ')[0].strip(); _en=[e.get('inn_en') for e in v['eans'] if e['svc']==svc and e.get('inn_en')]
        _en=max(set(_en),key=_en.count) if _en else ''
        inn=INN.get(w0) or INN.get(lat) or (_en[:1].upper()+_en[1:] if _en else ' '.join(re.sub(r'(?i)um$','',w) if len(w)>6 else w for w in re.sub(r'\s+A\s+\d.*$','',lat).title().split()))
        if ' + RELATLIMAB' in nm: inn='Niwolumab + relatlimab'
        if w0=='AMIVANTAMABUM': inn+=' s.c.' if ' SC ' in nm else ' i.v.'
        brands=sorted({e['name'] for e in v['eans'] if e['svc']==svc})
        eans=[{'ean':e['ean'],'name':e['name'],'dose':e['dose'],'pack':e['pack']} for e in v['eans'] if e['svc']==svc]
        if p=='B.6.' and w0 not in PD1: continue
        tli=str(s['type']).endswith('TLI')
        subs.append({'tli':tli,'svc':svc,'inn':inn,'brands':brands,'eans':eans,'unit':nm.split(' - ')[-1]})
    # order by latest patients desc
    if v.get('limited'):
        w7=cal[(cal.prog==p)&(cal.ow==17)&(cal.W=='W7')].set_index('svc').pat
        subs.sort(key=lambda s:-float(w7.get(s['svc'],0)))
    else:
        subs.sort(key=lambda s:-nz(v['patients'][f"{s['svc']}|17"]['persons'][PER.index('2025')])-nz(v['patients'][f"{s['svc']}|17"]['persons'][-1]))
    entry={'code':p,'name':_sent(meta['prog_names'].get(p) or v['names'][0].split(' - ',1)[-1]),'icd':PICD0.get(p) or ', '.join(meta['icd_by_prog'].get(p,[]))[:120],'full':v['names'][0].replace('LEKI W PROGRAMIE LEKOWYM - ','').replace('PROGRAM LEKOWY - ',''),'subs':subs,'file':v['file']}
    if v.get('limited'):
        # szac. refundacja 12 mies. (IX 2025–VIII 2026) przypisana do programu: wartość EAN × udział programu w pacjentach EAN (okno W7)
        sp12={}
        for s_ in subs:
            tot=0.0
            for e in v['eans']:
                if e['svc']!=s_['svc']: continue
                allr=XS[(XS.ean==e['ean'])&(XS.W=='W7')]; den=allr.v.fillna(1.5).sum()
                num=ALL[(ALL.ean==e['ean'])&(ALL.W=='W7')&(ALL.prog==p)].est.sum()
                if den>0: tot+=e['refund12']['value']*num/den
            sp12[s_['svc']]=round(tot)
        entry.update({'limited':True,'h1':v['h1_2026'],'e':LIMK[p]['e'],'spend12':sp12,'spend12_period':'IX 2025 – VIII 2026'})
    programs.append(entry)
rr=pd.read_pickle(W+'raw_rdtl.pkl'); rr=rr[rr.est>0]
svcinn={s['svc']:s for pr in programs for s in pr['subs']}
rsubs=[]
for svc in rr.groupby('svc').est.sum().sort_values(ascending=False).index:
    if svc in svcinn: rsubs.append(dict(svcinn[svc]))
programs.append({'code':'RDTL','name':'wskazania spoza programów (ICD-10 poza zakresem)','icd':'poza zakresem programów','full':'','subs':rsubs,'file':'zestawienia ICD-10×EAN (bez kalibracji)'})
def yh(p,svc,y):
    a=real['programs'][p]['patients'].get(f'{svc}|17')
    if not a: return None
    Y=nz(a['persons'][PER.index(str(y))]); H=nz(a['persons'][PER.index(f'{y}H1')])
    H2=nz(a['persons'][PER.index(f'{y+1}H1')]) if f'{y+1}H1' in PER else 0
    if H>=20 and H2/H>1.3: return None   # silny wzrost: relacja rok/półrocze zawyżona
    return Y/H if H>=20 and 1.0<Y/H<1.75 else None
def fac(r): r=(r-1)/(3-r); return round(1+3*r,3)
allf=[]
for pr in programs:
    if pr['code']=='RDTL': continue
    for s_ in pr['subs']:
        v=yh(pr['code'],s_['svc'],2025) or yh(pr['code'],s_['svc'],2024)
        s_['f']=fac(v) if v else None
        if v: allf.append(s_['f'])
med=float(np.median(allf)) if allf else 1.6
fsvc={}
for pr in programs:
    for s_ in pr['subs']:
        if pr['code']!='RDTL' and s_.get('f'): fsvc.setdefault(s_['svc'],s_['f'])
for pr in programs:
    for s_ in pr['subs']:
        if not s_.get('f'): s_['f']=fsvc.get(s_['svc'],round(med,3))
json.dump({f"{pr['code']}|{s_['svc']}":s_['f'] for pr in programs for s_ in pr['subs']},open(W+'fsvc.json','w'))
print('turnover f:',{pr['code']:[(s_['inn'],s_['f']) for s_ in pr['subs']] for pr in programs if pr['code']!='RDTL'})
# realization patients (annual + H1) per prog/svc/ow, plus diag-based unique
YRS=list(range(2016,2027))
def series(p,key):
    a=real['programs'][p]['patients'].get(key)
    if not a: return None
    Y=[nz(a['persons'][PER.index(str(y))]) if str(y) in PER else None for y in YRS]
    H=[nz(a['persons'][PER.index(f'{y}H1')]) for y in YRS]
    return {'Y':Y,'H':H}
rp={}
for pr in programs:
    p=pr['code']
    if p=='RDTL' or pr.get('limited'): continue
    rp[p]={}
    diag=[s for s,x in real['programs'][p]['services'].items() if s.startswith('5.08.08') and 'BRAK' not in str(x['name'])]
    for ow in range(1,18):
        o={}
        for s in pr['subs']:
            o[s['svc']]=series(p,f"{s['svc']}|{ow}") or {'Y':[0]*11,'H':[0]*11}
        # unique estimate
        dg=[series(p,f'{d}|{ow}') for d in diag]; dg=[d for d in dg if d]
        U={}
        for k in ['Y','H']:
            U[k]=[]
            for i in range(11):
                ss=sum((o[s['svc']][k][i] or 0) for s in pr['subs'])
                if len(pr['subs'])==1 or not dg: U[k].append(ss)
                else:
                    dd=sum((d[k][i] or 0) for d in dg)
                    U[k].append(min(ss,dd) if dd>0 else ss)
        o['_U']=U
        rp[p][ow]=o
# spending half-years
spend={p:{s['svc']:{ow:[round(x) for x in sp['spend'][p][s['svc']].get(str(ow),[0]*21)] for ow in range(1,18)} for s in pr['subs'] if s['svc'] in sp['spend'].get(p,{})} for pr in programs for p in [pr['code']] if p!='RDTL'}
# centres
pa=pd.read_pickle(W+'prov_all.pkl').drop_duplicates('prov',keep='last')
pa['city']=pa.addr.map(lambda a:a.split(',')[-1].strip())
cb=pd.concat([cb,pa[~pa.prov.isin(cb.prov)]])
_k=contr.drop_duplicates('prov')
_k=pd.DataFrame({'prov':_k.prov,'name':_k['name'],'addr':_k.street.fillna('')+', '+_k['zip'].fillna('')+', '+_k.city.fillna(''),'city':_k.city,'ow':[f"{OWN.index(str(o).lower())+1:02d}" for o in _k.ow]})
cb=pd.concat([cb,_k[~_k.prov.isin(cb.prov)]])
_n=pd.DataFrame([{'prov':f'NA-{i:02d}','name':'OŚRODKI NIEUSTALONE (BRAK DANYCH ICD-10×EAN I UMÓW)','addr':'','city':'—','ow':f'{i:02d}'} for i in range(1,17)])
cb=pd.concat([cb,_n]).set_index('prov')
OVR={'140004595':('EŁK',None),'210021':('ŁÓDŹ',None),'20006256':('BYDGOSZCZ',None),'30007413':('LUBLIN',None)}  # brak adresu w danych NFZ: miasto z umowy lub stolica województwa
def ccity(c):
    c=re.sub(r'-(PSIE POLE|BAŁUTY|GRUNWALD|JEŻYCE|STARE MIASTO|WIDZEW|ŚRÓDMIEŚCIE|POLESIE|GÓRNA|FABRYCZNA|KRZYKI|NOWE MIASTO|WILDA|PODGÓRZE|NOWA HUTA|KROWODRZA)$','',c.strip())
    return c
COORD=json.load(open('/home/claude/scripts/coords.json'))
OWC=[[51.08,16.4],[53.07,18.5],[51.22,22.9],[52.2,15.3],[51.6,19.4],[49.85,20.25],[52.35,21.1],[50.65,17.85],[49.95,22.2],[53.3,22.9],[54.2,17.9],[50.35,19.0],[50.75,20.8],[53.85,20.8],[52.3,17.2],[53.6,15.6]]
MISS=set()
def tc(s):
    keep={'SP','ZOZ','SPZOZ','SP.','Z','O.O.','II','III','IV','NFZ','PIB','MSWIA','ZSM','UCK','WSS','SPSK','USK','CSK','NZOZ','SA','S.A.','P.Z.O.Z.','SPZZOZ','W','I','IM.','UL.','NR','WCZ','CMUJ','UJ','UM','WUM','PUM','GUMED','ŚUM','IBP','PAN','SPSZOZ','SPWSZ','SZOZ','MZ','KCO','DCO','WCO','ŚCO'}
    small={'W','I','Z','IM.','NA','DO','OD','DLA','PO','ORAZ','NAD','ŚW.','UL.','PL.','AL.'}
    out=[]
    for i,w in enumerate(re.sub(r'\s+',' ',s).strip().split(' ')):
        if w in small and (i>0 or w in ('UL.','PL.','AL.')): out.append(w.lower())
        elif w in keep: out.append(w)
        elif re.fullmatch(r'[BCDFGHJKLMNPQRSTVWXZĆŁŃŚŹŻ]{2,5}\.?',w): out.append(w)
        else: out.append('-'.join(x[:1]+x[1:].lower() for x in w.split('-')))
    return ' '.join(out)
provs=sorted(set(cal[(cal.ow<17)&(cal.pat>0)].prov)|set(rr.prov))
centres=[]; pidx={}
city_count={}
for pv in provs:
    r=cb.loc[pv]; city=ccity(r.city); 
    if pv in OVR: city=OVR[pv][0]
    owi=int(r.ow)
    key=f"{city}|{owi}"; city_count[key]=city_count.get(key,0)+1
for pv in provs:
    r=cb.loc[pv]; city=ccity(r.city)
    if pv in OVR: city=OVR[pv][0]
    owi=int(r.ow); key=f"{city}|{owi}"
    if city in COORD: lat,lon=COORD[city]
    else: lat,lon=OWC[owi-1]; MISS.add(city)
    n=city_count[key]; k=sum(1 for c in centres if c['_k']==key)
    if n>1:
        ang=2*math.pi*k/n; rad=0.018+0.004*n
        lat+=rad*math.sin(ang); lon+=rad*math.cos(ang)/0.62
    cc=contr[contr.prov==pv]
    RC={}
    con={}
    for p in PROGS:
        z=cc[cc.prog==p]
        if len(z): con[p]={'2026':round(float(z[(z.year=='2026')&z.kind.astype(str).str.startswith('substancje')].total.fillna(0).sum()))}
    conm={}
    for p in PROGS:
        if not real['programs'].get(p,{}).get('limited'): continue
        z=cc[cc.prog==p]
        if len(z):
            conm[p]={y:{k:[round(sum(float(m[i] or 0) for m in z[(z.year==y)&(z.kind.str.startswith(kk))].months)) for i in range(12)] for k,kk in [('d','substancje'),('p','procedury')]} for y in ['2025','2026']}
    if pv in RC: con['RDTL']={y:round(RC[pv].get(y,0)) for y in ['2025','2026']}
    pidx[pv]=len(centres)
    centres.append({'id':pv,'name':tc(r['name']),'addr':tc(r.addr.rsplit(',',2)[0]) if r.addr else '','city':tc(city),'ow':owi-1,'lat':round(lat,4),'lon':round(lon,4),'con':con,'conm':conm,'_k':key})
for c in centres: del c['_k']
# centre records
pi={p:i for i,p in enumerate(PROGS)}
svci={p:{s['svc']:i for i,s in enumerate(pr['subs'])} for pr in programs for p in [pr['code']]}
rawk=raw.set_index(['W','prov','prog','svc']).est.to_dict()
rec=[]; skipped=0
for r in cal[(cal.ow<17)&(cal.pat>0.01)].itertuples():
    if r.svc not in svci[r.prog]: skipped+=1; continue
    if r.prov not in pidx: skipped+=1; continue
    rec.append([pidx[r.prov],pi[r.prog],svci[r.prog][r.svc],WS.index(r.W),round(r.pat,2),round(float(rawk.get((r.W,r.prov,r.prog,r.svc),0)),1),{'D':0,'K':1,'N':1}[r.meth]])
for r in rr.itertuples():
    if r.svc not in svci['RDTL'] or r.prov not in pidx: skipped+=1; continue
    rec.append([pidx[r.prov],pi['RDTL'],svci['RDTL'][r.svc],WS.index(r.W),round(r.est,2),round(r.est,1),2])
print('records',len(rec),'skipped',skipped)
qc=pd.read_pickle(W+'qcal.pkl'); qrec=[]
for r in qc.itertuples():
    if r.svc not in svci[r.prog] or r.prov not in pidx: continue
    qrec.append([pidx[r.prov],pi[r.prog],svci[r.prog][r.svc],int(r.q),round(r.pat,2)])
ck=pd.read_pickle(W+'qcheck.pkl')
qcheck={}
for pr in programs:
    p=pr['code']
    if p=='RDTL': continue
    svcs={s_['svc'] for s_ in pr['subs']}
    if pr.get('limited'): svcs={'_ALL'}
    g=ck[(ck.prog==p)&ck.svc.isin(svcs)].groupby('per')[['real','model']].sum()
    qcheck[p]=[[k,round(float(v.real)),round(float(v.model))] for k,v in g.iterrows()]
print('qrec',len(qrec))
# QA per program
qa_out={}
for p in PROGS[:-1]:
    if real['programs'][p].get('limited'):
        c=cal[(cal.prog==p)&(cal.ow<17)]
        qa_out[p]={'limited':True,'e_raw':LIMK[p]['e_raw'],'e':LIMK[p]['e'],'k':LIMK[p]['k'],'n_centres':int(c[(c.pat>0.5)&(c.W=='W7')].prov.nunique()),'h1':real['programs'][p]['h1_2026']}
        continue
    s=qa[(qa.prog==p)&(qa.kind=='scale')].val
    c=cal[(cal.prog==p)&(cal.ow<17)]
    qa_out[p]={'scale_med':round(float(s.median()),2),'scale_p10':round(float(s.quantile(.1)),2),'scale_p90':round(float(s.quantile(.9)),2),
               'share_contract':round(float(c[c.meth=='K'].pat.sum()/c.pat.sum()),3),'n_centres':int(c[c.pat>0.5].prov.nunique()),
               'raw_dropped':round(float(qa[(qa.prog==p)&(qa.kind=='raw_without_target')].val.sum()),1)}
data={'ow':OWN,'years':YRS,'half':sp['half'],'windows':WL,'programs':programs,'rp':rp,'spend':spend,'centres':centres,'rec':rec,'qrec':qrec,'qcheck':qcheck,'qa':qa_out,
      'generated':'2026-12-08'}
s=json.dumps(data,ensure_ascii=False,separators=(',',':'))
open('/home/claude/site/data.js','w').write('window.NFZ_DATA='+s+';')
print('size KB',len(s)//1024, 'centres',len(centres)); print('brak współrzędnych:',len(MISS),sorted(MISS)[:200])
