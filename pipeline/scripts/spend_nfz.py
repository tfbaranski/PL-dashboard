# Wydatki NFZ na leki w programach: refundacja EAN (komunikaty DGL, arkusz „Programy lekowe”)
# zsumowana po substancji i rozdzielona na program × województwo wg jednostek rozliczonych (IV.3.2).
# Kilka kodów świadczeń tej samej substancji: podział między kody wg liczby osób (kraj).
import json, re, unicodedata
W = '/home/claude/work/'
real = json.load(open(W + 'real.json')); PER = real['periods']; R = real['programs']
rf = json.load(open(W + 'refund.json')); REF = rf['ref']; SUB = rf['sub_lat']
meta_leki = {}
YEARS = list(range(2016, 2027))
HALF = [f'{y}H{h}' for y in YEARS for h in (1, 2)][:-1]
def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'[^A-Z0-9 ]', ' ', s.replace('+', ' ').replace(',', ' '))
    return ' '.join(sorted(s.split()))
def fz(s): return s.replace('Y', 'I').replace('K', 'C')[:7]
# EAN -> substancja (łacina z raportów; uzupełnienie z przypisań EAN w programach)
ean_sub = {e: norm(s) for e, s in SUB.items()}
for v in R.values():
    for e in v['eans']:
        if e['ean'] not in ean_sub: ean_sub[e['ean']] = norm(e['subst'])
# refundacja wg substancji i półrocza (II półrocze = rok − I półrocze)
def per_val(p, e): return REF.get(p, {}).get(e, 0.0)
eans = set(e for p in REF for e in REF[p])
subref = {}
for e in eans:
    s = ean_sub.get(e)
    if not s: continue
    arr = subref.setdefault(s, [0.0] * len(HALF))
    for y in YEARS:
        h1 = per_val(f'{y}H1', e); arr[HALF.index(f'{y}H1')] += h1
        if y < 2026: arr[HALF.index(f'{y}H2')] += max(per_val(str(y), e) - h1, 0.0)
# jednostki i osoby wg (substancja, kod)
def split(a):
    out = []
    for y in YEARS:
        h1 = float(a[PER.index(f'{y}H1')] or 0); out.append(h1)
        if y < 2026: out.append(max(float(a[PER.index(str(y))] or 0) - h1, 0.0))
    return out
def pers_half(a):
    out = []
    for y in YEARS:
        h1 = float(a[PER.index(f'{y}H1')] or 0); out.append(h1)
        if y < 2026: out.append(max(float(a[PER.index(str(y))] or 0) - h1 * 0.0, 0.0))  # osoby w roku jako przybliżenie II półrocza
    return out
cells = {}  # sub -> list of (prog, svc, ow, units[], persons[])
svcsub = {}
for p, v in R.items():
    for sv, x in v['services'].items():
        if x['type'] != 'substancje': continue
        s = norm(str(x['name']).split(' - ')[0]); svcsub[(p, sv)] = s
        for ow in range(1, 17):
            k = f'{sv}|{ow}'
            if k in v['patients']:
                cells.setdefault(s, []).append((p, sv, ow, split(v['patients'][k]['units']), pers_half(v['patients'][k]['persons'])))
# dopasowanie substancji z refundacji do substancji świadczeń
keys = list(cells)
def tok(s): return {t.replace('Y','I').replace('K','C').replace('W','V')[:6] for t in s.split() if len(t) > 2 and t not in ('ALFA','ALPHA','AD','USUM','NORMALE','INIECTABILE','HUMANUM')}
def find(s):
    if s in cells: return s
    if 'OCTOCOG' in s: return next((k for k in keys if 'VIII' in k.split() and 'RECOMBINATE' in k), None)
    if 'NONACOG' in s: return next((k for k in keys if 'IX' in k.split() and 'RECOMBINATE' in k), None)
    c = [k for k in keys if fz(k) == fz(s)]
    if len(c) == 1: return c[0]
    ts = tok(s)
    c = [k for k in keys if tok(k) and (tok(k) <= ts or ts <= tok(k))]
    if len(c) == 1: return c[0]
    if c: return max(c, key=lambda k: len(tok(k) & ts))
    return None
spend = {}; unmapped = {}
for s, arr in subref.items():
    k = find(s)
    if not k:
        unmapped[s] = sum(arr[HALF.index('2025H1'):]); continue
    cl = cells[k]
    for i in range(len(HALF)):
        if arr[i] <= 0: continue
        bysvc = {}
        for (p, sv, ow, u, ps) in cl: bysvc.setdefault(sv, [0.0, 0.0]); bysvc[sv][0] += u[i]; bysvc[sv][1] += ps[i]
        totp = sum(b[1] for b in bysvc.values()) or sum(1 for b in bysvc.values() if b[0] > 0)
        for (p, sv, ow, u, ps) in cl:
            b = bysvc[sv]
            if b[0] <= 0 or u[i] <= 0: continue
            share_sv = (b[1] / totp) if sum(x[1] for x in bysvc.values()) > 0 else (1.0 / totp)
            val = arr[i] * share_sv * u[i] / b[0]
            spend.setdefault(p, {}).setdefault(sv, {}).setdefault(ow, [0.0] * len(HALF))[i] += val
for p in spend:
    for sv in spend[p]:
        tot = [0.0] * len(HALF)
        for ow, a in spend[p][sv].items():
            for i in range(len(HALF)): tot[i] += a[i]
        spend[p][sv][17] = tot
top = sorted(unmapped.items(), key=lambda x: -x[1])[:15]
print('refundacja bez dopasowania (2025H1+):', round(sum(unmapped.values()) / 1e6, 1), 'mln zł', [(k, round(v / 1e6, 1)) for k, v in top])
allr = sum(sum(a[HALF.index('2025H1'):]) for a in subref.values()); print('pokrycie:', round(1 - sum(unmapped.values()) / allr, 4))
json.dump({'half': HALF, 'spend': spend}, open(W + 'spend.json', 'w'))
for p, sv in [('B.6.', '5.08.09.0000148'), ('B.162.', '5.08.09.0000299'), ('B.54.', '5.08.09.0000261')]:
    print(p, sv, [round(x / 1e6, 1) for x in spend.get(p, {}).get(sv, {}).get(17, [0] * 21)[-6:]])
