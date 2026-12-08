# Źródła NFZ (Dysk: Claude/Dane NFZ) -> work/real.json, work/meta.json, work/contracts.json, work/refund.json
# Zastępuje parse_real.py / meta.py / contracts.py (pliki „Realizacja programów lekowych” nie są już używane).
import pandas as pd, numpy as np, json, re, unicodedata, openpyxl, warnings, glob, os
warnings.filterwarnings('ignore')
D = '/home/claude/data2/'; W = '/home/claude/work/'
PER = ['2016H1','2016','2017H1','2017','2018H1','2018','2019H1','2019','2020H1','2020','2021H1','2021','2022H1','2022','2023H1','2023','2024H1','2024','2025H1','2025','2026H1']
OKR = {p: (p[:4] + '_H1' if p.endswith('H1') else p + '_rok') for p in PER}
OW = ['dolnośląskie','kujawsko-pomorskie','lubelskie','lubuskie','łódzkie','małopolskie','mazowieckie','opolskie','podkarpackie','podlaskie','pomorskie','śląskie','świętokrzyskie','warmińsko-mazurskie','wielkopolskie','zachodniopomorskie']

def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'[^A-Z0-9 ]', ' ', s.replace('+', ' ').replace(',', ' '))
    return ' '.join(sorted(s.split()))

# ---------- raport „Programy lekowe” (stan na 30.11.2026) ----------
PLF = sorted(glob.glob(D + 'program_lekowy_*.xlsm'))[-1]  # najnowszy raport „Programy lekowe” (nazwa: program_lekowy_RRRR-MM-DD[_RRRR].xlsm)
CYEAR = re.findall(r'_(20\d\d)\.xlsm$', PLF)[0] if re.search(r'_(20\d\d)\.xlsm$', PLF) else PLF.split('program_lekowy_')[1][:4]
print('raport:', os.path.basename(PLF), 'rok umów', CYEAR)
wb = openpyxl.load_workbook(PLF, read_only=True, data_only=True)
def rows(name, hdr):
    out = []; h = None
    for r in wb[name].iter_rows(values_only=True):
        r = list(r)
        while r and r[0] is None and h is None and len(r) > 1 and r[1] != hdr and any(r): r = r[1:]
        if h is None:
            rr = [x for x in r]
            if hdr in rr:
                i = rr.index(hdr); h = rr[i:]; off = i
            continue
        r = r[off:]
        if any(v is not None for v in r): out.append(dict(zip(h, r)))
    return out
subst = rows('Substancje Czynne', 'Substancja czynna')
leki = rows('Leki', 'Nazwa handlowa')
progs = rows('Programy Lekowe', 'Pełna nazwa programu lekowego')
kontr = rows('Kontrakty', 'Oddział wojewódzki')
print('raport:', len(subst), len(leki), len(progs), len(kontr))
icd_by_prog = {}
for s in subst:
    for c in re.split(r'[;,]', str(s['ICD-10'] or '')):
        c = c.strip()
        if c: icd_by_prog.setdefault(s['Nr załącznika'], set()).add(c)
progs_by_ean = {str(l['EAN']).strip().lstrip('0').rjust(13, '0') if len(str(l['EAN']).strip()) > 13 else str(l['EAN']).strip():
                [x.strip() for x in str(l['Załączniki']).split(',') if x.strip()] for l in leki}
prog_names = {}
for p in progs:
    m = re.match(r'(B\.[\dA-Z\.]+?\.)\s+(.*)', str(p['Pełna nazwa programu lekowego']))
    if m: prog_names[m.group(1)] = m.group(2)
subst_progs = {}
for s in subst: subst_progs.setdefault(str(s['Substancja czynna']).lower(), set()).add(s['Nr załącznika'])
CODES = sorted(set(prog_names) | set(icd_by_prog), key=lambda c: [int(x) if x.isdigit() else x for x in re.findall(r'\d+|[A-Z]+', c[2:])])
json.dump({'icd_by_prog': {k: sorted(v) for k, v in icd_by_prog.items()}, 'progs_by_ean': progs_by_ean, 'prog_names': prog_names,
           'subst_progs': {k: sorted(v) for k, v in subst_progs.items()}, 'progs': progs}, open(W + 'meta.json', 'w'), ensure_ascii=False, default=str)
cat = {str(l['EAN']).strip(): str(l.get('format_category') or '') for l in leki}
ean_info = {str(l['EAN']).strip(): l for l in leki}

# ---------- kontrakty (arkusz Kontrakty, ten sam raport) ----------
out = []
for d in kontr:
    if not d.get('Oddział wojewódzki'): continue
    out.append({'year': CYEAR, 'ow': d['Oddział wojewódzki'], 'prov': str(d['Identyfikator świadczeniodawcy']), 'name': d['Nazwa świadczeniodawcy'],
                'city': d['Miasto'], 'street': d['Ulica'], 'zip': d['Kod pocztowy'], 'prog': d['Numer załącznika'], 'kind': d['Rodzaj'],
                'total': d['Sumaryczna kwota kontraktu'], 'months': [d.get(i) for i in range(1, 13)], 'updated': ''})
json.dump(out, open(W + 'contracts.json', 'w'), ensure_ascii=False, default=str)

# ---------- IV.3.2 (jednostki i osoby) ----------
L = pd.read_pickle(D + 'long.pkl') if os.path.exists(D + 'long.pkl') else pd.concat([pd.read_excel(f) for f in sorted(glob.glob(D + 'long/*.xlsx'))])
L = L[L.program_nr.notna() & L.program_nr.astype(str).str.match(r'^B\.')].copy(); L['program_nr'] = L.program_nr.astype(str).str.strip()
def code_of(nr):
    base = nr if nr.endswith('.') else nr + '.'
    base = re.sub(r'B\.0*(\d)', r'B.\1', base)
    c = [k for k in CODES if k == base or (k.startswith(base) and re.match(re.escape(base) + r'[A-Z]+\.$', k))]
    if base in c: return base
    return c[0] if c else base
L['code'] = L.program_nr.map(code_of)
L['ow'] = L.ow_kod.astype(int).replace(0, 17)
L['per'] = L.okres.map({v: k for k, v in OKR.items()})
L = L[L.per.notna()]
real = {}
for code, g in L.groupby('code'):
    svc = {}
    for r in g.sort_values('per').drop_duplicates('kod_swiadczenia', keep='last').itertuples():
        svc[r.kod_swiadczenia] = {'type': 'substancje' if r.typ == 'substancja' else 'procedury', 'name': str(r.nazwa_swiadczenia)}
    pat = {}
    piv_u = g.pivot_table(index=['kod_swiadczenia', 'ow'], columns='per', values='jednostki', aggfunc='sum')
    piv_p = g.pivot_table(index=['kod_swiadczenia', 'ow'], columns='per', values='liczba_osob', aggfunc='max')
    for (sv, ow), ru in piv_u.iterrows():
        rp = piv_p.loc[(sv, ow)] if (sv, ow) in piv_p.index else pd.Series(dtype=float)
        pat[f'{sv}|{ow}'] = {'units': [None if pd.isna(ru.get(p)) else float(ru.get(p)) for p in PER],
                             'persons': [None if pd.isna(rp.get(p)) else float(rp.get(p)) for p in PER]}
    names = [n for n in g.sort_values('per').program_nazwa.unique()][::-1]
    real[code] = {'services': svc, 'patients': pat, 'eans': [], 'names': names, 'file': 'IV.3.2 (sprawozdania NFZ)'}

# ---------- refundacja EAN (komunikaty DGL) ----------
REF = {}; SUB_LAT = {}; PROGSHARE = {}
for f in sorted(glob.glob(D + 'ref/*.xlsx')):
    per = os.path.basename(f)[:-5].replace('_Y', '').replace('_H1', 'H1')
    w = pd.ExcelFile(f)
    if 'Programy lekowe' in w.sheet_names:
        pl = pd.read_excel(f, sheet_name='Programy lekowe', dtype={'Kod EAN': str}); ch = pd.read_excel(f, sheet_name='Chemioterapia', dtype={'Kod EAN': str})
        for d_, k in [(pl, 'P'), (ch, 'C')]:
            d_ = d_[d_['Kod EAN'].notna()]
            for e, s, v in zip(d_['Kod EAN'], d_['Nazwa substancji'], d_['Kwota refundacji']):
                e = re.sub(r'^0(?=\d{13}$)', '', str(e).strip())
                if k == 'P': SUB_LAT[e] = s
                REF.setdefault(per, {}).setdefault(e, [0.0, 0.0])[0 if k == 'P' else 1] += float(v or 0)
    else:
        d_ = pd.read_excel(f, sheet_name=0, dtype=str)
        for e, v in zip(d_.iloc[:, 0], d_.iloc[:, -1]):
            if e is None or not re.match(r'^\d{8,14}$', str(e).strip()): continue
            e = re.sub(r'^0(?=\d{13}$)', '', str(e).strip())
            REF.setdefault(per, {}).setdefault(e, [0.0, 0.0])[0] += float(v or 0)  # tymczasowo jako P; podział niżej
# udział programów dla EAN z okresów bez podziału (do I półr. 2020): wg najbliższego okresu z podziałem
split_per = [p for p in PER if p in REF and any(v[1] > 0 for v in REF[p].values())]
def prog_share(e):
    for p in split_per:
        v = REF[p].get(e)
        if v and v[0] + v[1] > 0: return v[0] / (v[0] + v[1])
    return 1.0 if e in SUB_LAT else (0.0 if 'C' in cat.get(e, '') and 'B' not in cat.get(e, '') else 1.0)
for p in PER:
    if p in REF and p not in split_per:
        for e, v in REF[p].items():
            s = prog_share(e); tot = v[0]; v[0] = tot * s; v[1] = tot * (1 - s)
json.dump({'per': list(REF), 'ref': {p: {e: v[0] for e, v in d.items() if v[0] > 0} for p, d in REF.items()}, 'sub_lat': SUB_LAT}, open(W + 'refund.json', 'w'))

# ---------- EAN -> świadczenie (substancja) w programie ----------
def svc_sub(name): return norm(str(name).split(' - ')[0])
def fuzzy(a, b):
    a = a.replace('Y', 'I').replace('K', 'C'); b = b.replace('Y', 'I').replace('K', 'C')
    return a[:7] == b[:7]
unmatched = []
for code, v in real.items():
    subs = {sv: svc_sub(x['name']) for sv, x in v['services'].items() if x['type'] == 'substancje'}
    if not subs: continue
    eans = [e for e, ps in progs_by_ean.items() if code in ps]
    for e in eans:
        lat = SUB_LAT.get(e); info = ean_info.get(e, {})
        cand = []
        if lat:
            n = norm(lat); cand = [sv for sv, s in subs.items() if s == n] or [sv for sv, s in subs.items() if fuzzy(s, n)]
        if not cand:
            n = norm(info.get('Substancja czynna', '')); cand = [sv for sv, s in subs.items() if fuzzy(s, n)]
        if not cand: unmatched.append((code, e, lat or info.get('Substancja czynna'))); continue
        if len(cand) > 1:  # kilka kodów tej samej substancji: droga podania / ostatnie użycie
            op = str(info.get('Opakowanie', '')).lower()
            sc = [sv for sv in cand if ' - SC - ' in v['services'][sv]['name']]
            if sc and ('podsk' in op or 'wstrzykiwacz' in op or 'ampułko' in op): cand = sc
            else:
                cand.sort(key=lambda sv: -float((v['patients'].get(sv + '|17') or {'persons': [0]})['persons'][-1] or 0))
        real[code]['eans'].append({'svc': cand[0], 'subst': lat or info.get('Substancja czynna'), 'name': str(info.get('Nazwa handlowa', '')),
                                   'dose': str(info.get('Opakowanie', '')), 'pack': '', 'ean': e, 'cat': cat.get(e, ''), 'inn_en': str(info.get('Substancja czynna') or '')})
for v in real.values():
    chem = {e['svc'] for e in v['eans'] if 'C' in e['cat']}
    for e in v['eans']:
        if e['svc'] in chem and 'C' not in e['cat']: e['cat'] += 'C'
print('EAN bez dopasowania:', len(unmatched), unmatched[:15])

# scalanie kodów tej samej substancji (osoby = max, jednostki = suma)
for v in real.values():
    by = {}
    for sv, x in v['services'].items():
        if x['type'] == 'substancje' and 'BRAK' not in str(x['name']): by.setdefault(str(x['name']).split(' - ')[0].strip(), []).append(sv)
    for nm, svs in by.items():
        if len(svs) < 2: continue
        keep = max(svs)
        for sv in svs:
            if sv == keep: continue
            for k in [k for k in list(v['patients']) if k.split('|')[0] == sv]:
                ow = k.split('|')[1]; src = v['patients'].pop(k)
                dst = v['patients'].setdefault(keep + '|' + ow, {'units': [None] * len(PER), 'persons': [None] * len(PER)})
                for i in range(len(PER)):
                    a, b = src['units'][i], dst['units'][i]; dst['units'][i] = None if a is None and b is None else (a or 0) + (b or 0)
                    a, b = src['persons'][i], dst['persons'][i]; dst['persons'][i] = None if a is None and b is None else max(a or 0, b or 0)
            for e in v['eans']:
                if e['svc'] == sv: e['svc'] = keep
            del v['services'][sv]
json.dump({'periods': PER, 'ow': OW, 'programs': real}, open(W + 'real.json', 'w'), ensure_ascii=False, default=str)
print('programy:', len(real), 'z substancjami:', sum(1 for v in real.values() if any(x['type'] == 'substancje' for x in v['services'].values())))
print('EAN przypisane:', sum(len(v['eans']) for v in real.values()))
