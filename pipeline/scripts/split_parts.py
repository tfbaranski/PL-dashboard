# Rozdział B.12.FM na części programu (I–V) — po build.py, nadpisuje site/data.js
import json, pandas as pd
from collections import defaultdict
P = '/home/claude/site/data.js'
D = json.loads(open(P).read()[len('window.NFZ_DATA='):-1])

CONFIGS = [
  ('B.12.FM.', 'Epkorytamab', 'C82', [
    ('B.12.FM.I.', 'B.12.FM. cz. I – chłoniak grudkowy (FL)', 'C82', {'Obinutuzumab', 'Mosunetuzumab', 'Epkorytamab'}),
    ('B.12.FM.II.', 'B.12.FM. cz. II – chłoniaki z dużych komórek B (DLBCL, HGBCL)', 'C83, C85', {'Polatuzumab wedotyny', 'Tafasytamab', 'Glofitamab', 'Lonkastuksymab tezyryny', 'Epkorytamab', 'Piksantron'}),
    ('B.12.FM.III.', 'B.12.FM. cz. III – chłoniak z komórek płaszcza (MCL)', 'C85.7 (C83.1)', {'Ibrutynib'}),
    ('B.12.FM.IV.', 'B.12.FM. cz. IV – chłoniak strefy brzeżnej (MZL)', 'C85.1, C85.7', {'Zanubrutynib'}),
    ('B.12.FM.V.', 'B.12.FM. cz. V – terapie CAR-T', 'C82, C83, C85', {'Aksykabtagen cyloleucel', 'Tisagenlecleucel', 'Breksukabtagen autoleucel', 'Lizokabtagen maraleucel'}),
  ]),
  ('B.162.', None, None, [
    ('B.162.ATTR.', 'B.162. cz. I – ATTR-CM', 'E85', {'Tafamidis', 'Akoramidis', 'Wutrisiran'}),
    ('B.162.oHCM.', 'B.162. cz. II – oHCM', 'I42.1', {'Mawakamten'}),
  ]),
]
for CODE, EPCO, FLP, PARTS in CONFIGS:
    pi = next(i for i, p in enumerate(D['programs']) if p['code'] == CODE)
    prog = D['programs'][pi]
    inn = [s['inn'] for s in prog['subs']]
    assert set(inn) <= set().union(*[p[3] for p in PARTS]), set(inn) - set().union(*[p[3] for p in PARTS])
    # udział C82 dla epkorytamabu: ośrodek×okno, fallback okno (kraj)
    epsvc = next((s['svc'] for s in prog['subs'] if s['inn'] == EPCO), None)
    a = pd.read_pickle('/home/claude/work/alloc_rows.pkl')
    a = a[(a.prog == CODE) & (a.svc == epsvc)].copy()
    a['fl'] = a.icd.str.startswith(FLP or 'X')
    a['w'] = a.v.fillna(1.5)
    def share(g): s = g.w.sum(); return float(g[g.fl].w.sum() / s) if s > 0 else None
    sc = {(str(k[0]), k[1]): share(g) for k, g in a.groupby(['prov', 'W'])}
    sw = {k: share(g) for k, g in a.groupby('W')}
    sall = share(a) if len(a) else 0.5
    W = D['windows'] if isinstance(D['windows'][0], str) else ['W%d' % (i + 1) for i in range(7)]
    WK = ['W%d' % (i + 1) for i in range(7)]
    cid = [c['id'] for c in D['centres']]
    def fl_share(ci, w):  # w = index okna 0..6
        v = sc.get((str(cid[ci]), WK[w]))
        return v if v is not None else (sw.get(WK[w]) if sw.get(WK[w]) is not None else sall)
    def fl_share_q(ci, q):  # kwartał q (0..9) — okna obejmujące kwartał: w in [q-3, q]
        ws = [w for w in range(7) if w <= q <= w + 3]
        return sum(fl_share(ci, w) for w in ws) / len(ws)
    # nowe programy
    newp = []; submap = {}  # (part idx, old sub idx) -> new sub idx
    for k, (code, name, icd, S) in enumerate(PARTS):
        subs = []
        for si, s in enumerate(prog['subs']):
            if s['inn'] in S:
                submap[(k, si)] = len(subs); subs.append(dict(s))
        newp.append({**{x: prog[x] for x in prog if x not in ('subs',)}, 'code': code, 'name': 'cz. ' + name.split(' cz. ', 1)[1], 'icd': icd, 'subs': subs, 'part_of': CODE})
    ri = next(i for i, p in enumerate(D['programs']) if p['code'] == 'RDTL')
    assert ri == len(D['programs']) - 1
    progs = D['programs'][:ri] + newp + [D['programs'][ri]]
    NEWI = {k: ri + k for k in range(len(PARTS))}; RNEW = ri + len(PARTS)
    def part_weights(si, fl):
        out = []
        for k, (code, name, icd, S) in enumerate(PARTS):
            if (k, si) not in submap: continue
            w = 1.0
            if inn[si] == EPCO: w = fl if k == 0 else 1 - fl
            out.append((k, w))
        return out
    rec = []
    for r in D['rec']:
        ci, p, si, w = r[0], r[1], r[2], r[3]
        if p == ri: rec.append([ci, RNEW] + r[2:]); continue
        rec.append(r)
        if p == pi:
            for k, wt in part_weights(si, fl_share(ci, w)):
                if wt > 0: rec.append([ci, NEWI[k], submap[(k, si)], w, round(r[4] * wt, 3), round(r[5] * wt, 3) if r[5] is not None else None, r[6]])
    qrec = []
    for r in D['qrec']:
        ci, p, si, q = r[0], r[1], r[2], r[3]
        if p == ri: qrec.append([ci, RNEW] + r[2:]); continue
        qrec.append(r)
        if p == pi:
            for k, wt in part_weights(si, fl_share_q(ci, q)):
                if wt > 0: qrec.append([ci, NEWI[k], submap[(k, si)], q, round(r[4] * wt, 3)])
    # wydatki: epkorytamab dzielony wg udziału pacjentów w województwie (okna → półrocza: udział z okna kończącego się w danym półroczu)
    sp = D['spend'][CODE]
    owpat = defaultdict(lambda: [0.0, 0.0])
    for r in D['qrec']:
        if r[1] == pi and inn[r[2]] == EPCO:
            o = D['centres'][r[0]]['ow']; f = fl_share_q(r[0], r[3])
            owpat[o][0] += r[4] * f; owpat[o][1] += r[4]
    for k, (code, name, icd, S) in enumerate(PARTS):
        D['spend'][code] = {}
        for si, s in enumerate(prog['subs']):
            if (k, si) not in submap or s['svc'] not in sp: continue
            if inn[si] != EPCO:
                D['spend'][code][s['svc']] = sp[s['svc']]; continue
            tot = [0.0, 0.0]; arr = {}
            for ow, vals in sp[s['svc']].items():
                o = int(ow) - 1
                if o < 16:
                    fl, t = owpat[o]; f = fl / t if t > 0 else 0.5
                    tot[0] += fl; tot[1] += t
                else:
                    f = tot[0] / tot[1] if tot[1] > 0 else 0.5
                f = f if k == 0 else 1 - f
                arr[ow] = [round(v * f) if v is not None else v for v in vals]
            D['spend'][code][s['svc']] = arr
    # rp / con / qa
    for c in D['centres']:
        if CODE in c.get('con', {}):
            for code, *_ in PARTS: c['con'][code] = c['con'][CODE]
        if CODE in c.get('conm', {}):
            for code, *_ in PARTS: c['conm'][code] = c['conm'][CODE]
    if isinstance(D.get('rp'), dict) and CODE in D['rp']:
        for code, *_ in PARTS: D['rp'][code] = D['rp'][CODE]
    for code, *_ in PARTS:
        if CODE in D['qa']: D['qa'][code] = D['qa'][CODE]
    D['programs'] = progs; D['rec'] = rec; D['qrec'] = qrec
    # kontrola: suma części = całość
    tot = defaultdict(float)
    for r in qrec:
        if r[3] == 9: tot[progs[r[1]]['code']] += r[4]
    print({k: round(v, 1) for k, v in tot.items() if k.startswith(CODE)}, 'suma części', round(sum(v for k, v in tot.items() if k.startswith(CODE) and k != CODE), 1))
    print(CODE, 'udzial ICD (czesc 1)', round(sall, 3))
    pass  # ('window.NFZ_DATA=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';')

# kolejność: części zaraz po programie nadrzędnym
old = D['programs']; order = []
for i, p in enumerate(old):
    if p.get('part_of'): continue
    order.append(i)
    order += [j for j, q in enumerate(old) if q.get('part_of') == p['code']]
remap = {o: n for n, o in enumerate(order)}
D['programs'] = [old[i] for i in order]
for r in D['rec']: r[1] = remap[r[1]]
for r in D['qrec']: r[1] = remap[r[1]]

open(P, 'w').write('window.NFZ_DATA=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';')
