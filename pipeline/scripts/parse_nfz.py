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

# ---------- zarządzenie Prezesa NFZ 75/2026/DGL (BAW): zał. 4 – ICD-10 programów, zał. 1m – katalog leków (GTIN -> kod substancji) ----------
import csv, docx
Z = D + 'nfz_zarz/'
def icd_list(t):
    t = str(t).upper().replace('W TYM:', ',').replace('W CAŁOŚCI', '').replace('I/LUB', ',').replace(';', ',')
    out = []
    for part in t.split(','):
        part = part.strip().replace(' ', '')
        part = re.sub(r'^([A-Z])\.', r'\1', part)
        m = re.match(r'^([A-Z])(\d{2})(?:\.(\d))?-([A-Z])?(\d{2})(?:\.(\d))?$', part)
        if m:  # zakres, np. Q20-Q24 lub J67.0-J67.9
            L_, a, a1, _, b, b1 = m.groups()
            if a1 is not None and b1 is not None and a == b:
                out += [f'{L_}{a}.{i}' for i in range(int(a1), int(b1) + 1)]
            else:
                out += [f'{L_}{i:02d}' for i in range(int(a), int(b) + 1)]
            continue
        if re.match(r'^[A-Z]\d{2}(\.\d{1,2})?$', part): out.append(part)
    return sorted(set(out))
icd_by_prog = {r['program']: icd_list(r['icd10']) for r in csv.DictReader(open(Z + 'zal4_wykaz_programow_ICD10.tsv', encoding='utf-8'), delimiter='\t')}
icd_by_prog = {k: v for k, v in icd_by_prog.items() if v}
GT = {}  # GTIN -> (kod substancji, nazwa łacińska)
_t = docx.Document(Z + 'zal1m_katalog_lekow.docx').tables[0]; _cur = None
for _r in _t.rows[3:]:
    c = [x.text.strip() for x in _r.cells]
    if re.match(r'5\.08\.0\d\.\d{7}', c[1]): _cur = (c[1], re.sub(r'\d+$', '', c[2]).strip())
    for g in re.findall(r'\d{13,14}', c[7]): GT[re.sub(r'^0(?=\d{13}$)', '', g)] = _cur
print('zał. 4: programy z ICD-10', len(icd_by_prog), '| zał. 1m: GTIN', len(GT))

# ---------- umowy: API „Umowy NFZ” (repozytorium nfz-kontrakty-pl, data/kontrakty.json) ----------
KJ = json.load(open(D + 'kontrakty.json', encoding='utf-8'))
CYEAR = str(KJ['meta'].get('year', 2026))
out = []
for d in KJ['rows']:
    out.append({'year': CYEAR, 'ow': d['Oddział wojewódzki'], 'prov': str(d['Identyfikator świadczeniodawcy']), 'name': d['Nazwa świadczeniodawcy'],
                'city': d['Miasto'], 'street': d['Ulica'], 'zip': d['Kod pocztowy'], 'prog': d['Numer załącznika'], 'kind': d['Rodzaj'],
                'total': d['Sumaryczna kwota kontraktu'], 'months': [d.get(str(i)) for i in range(1, 13)], 'updated': d.get('date_updated', '')})
json.dump(out, open(W + 'contracts.json', 'w'), ensure_ascii=False, default=str)
print('umowy (API NFZ):', len(out), 'wierszy, stan', KJ['meta'].get('generated'))
CODES = sorted(set(icd_by_prog) | {r['prog'] for r in out if r['prog']}, key=lambda c: [int(x) if x.isdigit() else x for x in re.findall(r'\d+|[A-Z]+', c[2:])])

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
    return 1.0
for p in PER:
    if p in REF and p not in split_per:
        for e, v in REF[p].items():
            s = prog_share(e); tot = v[0]; v[0] = tot * s; v[1] = tot * (1 - s)
json.dump({'per': list(REF), 'ref': {p: {e: v[0] for e, v in d.items() if v[0] > 0} for p, d in REF.items()}, 'sub_lat': SUB_LAT}, open(W + 'refund.json', 'w'))

# ---------- EAN -> świadczenie w programie: zał. 1m (GTIN -> kod substancji), dla EAN spoza bieżącego katalogu nazwa substancji z komunikatów DGL ----------
CHEM = {e for p_, d_ in REF.items() for e, v in d_.items() if v[1] > 0}
PROGREF = {e for p_, d_ in REF.items() for e, v in d_.items() if v[0] > 0}
def svc_sub(name): return norm(str(name).split(' - ')[0])
def fuzzy(a, b):
    a = a.replace('Y', 'I').replace('K', 'C'); b = b.replace('Y', 'I').replace('K', 'C')
    return a[:7] == b[:7]
all_eans = set(GT) | set(SUB_LAT)
for code, v in real.items():
    subs = {sv: svc_sub(x['name']) for sv, x in v['services'].items() if x['type'] == 'substancje'}
    if not subs: continue
    for e in all_eans:
        if e in GT:
            sv = GT[e][0]; lat = GT[e][1]
            if sv not in subs: continue
        else:
            lat = SUB_LAT[e]; n = norm(lat)
            cand = [sv for sv, s_ in subs.items() if s_ == n] or [sv for sv, s_ in subs.items() if fuzzy(s_, n)]
            if not cand: continue
            sv = cand[0]
        catc = ('B' if e in PROGREF or e in GT else '') + ('C' if e in CHEM else '')
        real[code]['eans'].append({'svc': sv, 'subst': lat, 'name': '', 'dose': '', 'pack': '', 'ean': e, 'cat': catc})
for v in real.values():
    chem = {e['svc'] for e in v['eans'] if 'C' in e['cat']}
    for e in v['eans']:
        if e['svc'] in chem and 'C' not in e['cat']: e['cat'] += 'C'
progs_by_ean = {}
for code, v in real.items():
    for e in v['eans']: progs_by_ean.setdefault(e['ean'], []).append(code)
prog_names = {c: re.sub(r'^(PROGRAM LEKOWY|LEKI W PROGRAMIE LEKOWYM|SUBSTANCJE CZYNNE W PROGRAMIE LEKOWYM)\s*-\s*(TLI\s*-\s*|TLK\s*-\s*)?', '', v['names'][0]) for c, v in real.items() if v['names']}
json.dump({'icd_by_prog': icd_by_prog, 'progs_by_ean': progs_by_ean, 'prog_names': prog_names, 'subst_progs': {}},
          open(W + 'meta.json', 'w'), ensure_ascii=False, default=str)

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
