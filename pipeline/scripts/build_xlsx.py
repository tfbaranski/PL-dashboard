import json, re
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment

D = json.loads(open('/home/claude/site/data.js').read()[len('window.NFZ_DATA='):-1])
OUT = '/home/claude/work/Programy_lekowe_NFZ_dashboard.xlsx'

QL = ['I kw. 2024','II kw. 2024','III kw. 2024','IV kw. 2024','I kw. 2025','II kw. 2025','III kw. 2025','IV kw. 2025','I kw. 2026','II kw. 2026']
OWN = D['ow']
ALL_SUB, ALL_WOJ, ALL_CITY, ALL_CEN = 'Wszystkie substancje', 'Cała Polska', 'Wszystkie miasta', 'Wszystkie ośrodki'
FONT = 'Arial'
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_hdr = Font(name=FONT, size=10, bold=True, color='FFFFFF')
f_title = Font(name=FONT, size=16, bold=True)
f_sub = Font(name=FONT, size=10, color='555555')
f_kpi = Font(name=FONT, size=18, bold=True)
f_input = Font(name=FONT, size=10, bold=True, color='0000FF')
fill_hdr = PatternFill('solid', fgColor='2A78D6')
fill_input = PatternFill('solid', fgColor='FFF2CC')
fill_card = PatternFill('solid', fgColor='F3F6FB')
fill_sec = PatternFill('solid', fgColor='E8EEF7')
thin = Side(style='thin', color='C3C2B7')
box = Border(left=thin, right=thin, top=thin, bottom=thin)

def clean(s):
    return re.sub(r'[*?~]', '', str(s)).strip()
def short(s):
    return (s.replace('Spółka z Ograniczoną Odpowiedzialnością', 'sp. z o.o.')
             .replace('Samodzielny Publiczny Zakład Opieki Zdrowotnej', 'SPZOZ').replace('Spółka Akcyjna', 'S.A.'))

progs = D['programs']
plabel = [f"{p['code']} {p['name']}" if p['code'] != 'RDTL' else 'RDTL – wskazania spoza programów (ICD-10 poza zakresem)' for p in progs]
sublabel = [[s['inn'] + (' (TLI)' if s.get('tli') else '') for s in p['subs']] for p in progs]

# unique centre labels
cent = D['centres']
lab = {}
seen = defaultdict(int)
for i, c in enumerate(cent):
    base = clean(f"{short(c['name'])} — {c['city']}")
    seen[base] += 1
for i, c in enumerate(cent):
    base = clean(f"{short(c['name'])} — {c['city']}")
    lab[i] = base if seen[base] == 1 else f"{base} [{c['id']}]"

# --- centre spend estimate per (centre, prog, sub, quarter) from windows ---
def win_from_half(arr):
    ix = {h: i for i, h in enumerate(D['half'])}
    v = lambda h: arr[ix[h]] if h in ix else 0
    w1 = v('2024H1') + v('2024H2'); w3 = v('2024H2') + v('2025H1'); w5 = v('2025H1') + v('2025H2'); w7 = v('2025H2') + v('2026H1')
    return [w1, (w1 + w3) / 2, w3, (w3 + w5) / 2, w5, (w5 + w7) / 2, w7]
owtot = defaultdict(float); cw = defaultdict(float)
for ci, pi, si, w, pat, raw, m in D['rec']:
    ow = cent[ci]['ow']; owtot[(pi, si, ow, w)] += pat; cw[(ci, pi, si, w)] += pat
spw = {}
for pi, p in enumerate(progs):
    sp = D['spend'].get(p['code'], {})
    for si, s in enumerate(p['subs']):
        if s['svc'] in sp:
            for ow in range(16):
                spw[(pi, si, ow)] = win_from_half(sp[s['svc']].get(str(ow + 1), [0] * 21))

# --- fact rows ---
fact = []
for ci, pi, si, q, pat in D['qrec']:
    c = cent[ci]; w = q - 3; spend = None
    if w >= 0 and (pi, si, c['ow']) in spw:
        T = owtot.get((pi, si, c['ow'], w), 0)
        spend = spw[(pi, si, c['ow'])][w] * cw.get((ci, pi, si, w), 0) / T if T > 0 else 0
    fact.append([progs[pi]['code'], sublabel[pi][si], OWN[c['ow']], clean(c['city']), lab[ci], c['id'], QL[q], q + 1, round(pat, 2), round(spend) if spend is not None else None])
fact.sort(key=lambda r: (r[0], r[1], r[2], r[3], r[4], r[7]))
NF = len(fact) + 1

wb = Workbook()
ws = wb.active; ws.title = 'Dashboard'
wf = wb.create_sheet('Dane_kwartalne')
wsp = wb.create_sheet('Wydatki')
wo = wb.create_sheet('Ośrodki')
wk = wb.create_sheet('Kontrola')
wm = wb.create_sheet('Metodologia')
wl = wb.create_sheet('Listy')

def hdr(sheet, row, cols, start=1):
    for j, h in enumerate(cols):
        c = sheet.cell(row=row, column=start + j, value=h); c.font = f_hdr; c.fill = fill_hdr
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

# ---------------- Dane_kwartalne ----------------
cols = ['Program', 'Substancja', 'Województwo', 'Miasto', 'Ośrodek', 'ID ośrodka', 'Kwartał', 'Nr kwartału', 'Pacjenci (szac.)', 'Wydatki NFZ 12 mies. do kwartału (szac., zł)']
hdr(wf, 1, cols)
for r in fact:
    wf.append(r)
for row in wf.iter_rows(min_row=2, max_row=NF):
    for c in row: c.font = f_norm
    row[8].number_format = '#,##0.0'; row[9].number_format = '#,##0'
wf.freeze_panes = 'A2'; wf.auto_filter.ref = f'A1:J{NF}'
for col, wdt in zip('ABCDEFGHIJ', [10, 26, 20, 20, 60, 12, 12, 10, 14, 20]): wf.column_dimensions[col].width = wdt

# ---------------- Wydatki (half-years) ----------------
HL = [h.replace('H1', ' I półr.').replace('H2', ' II półr.') for h in D['half']]
hdr(wsp, 1, ['Program', 'Substancja', 'Obszar'] + HL)
for pi, p in enumerate(progs):
    sp = D['spend'].get(p['code'], {})
    for si, s in enumerate(p['subs']):
        if s['svc'] not in sp: continue
        for ow in range(17):
            area = ALL_WOJ if ow == 16 else OWN[ow]
            vals = sp[s['svc']].get(str(ow + 1), [0] * 21)
            wsp.append([p['code'], sublabel[pi][si], area] + [round(v) for v in vals])
NS = wsp.max_row
for row in wsp.iter_rows(min_row=2, max_row=NS):
    for c in row: c.font = f_norm
    for c in row[3:]: c.number_format = '#,##0'
wsp.freeze_panes = 'D2'; wsp.column_dimensions['A'].width = 10; wsp.column_dimensions['B'].width = 26; wsp.column_dimensions['C'].width = 20
for j in range(4, 4 + 21): wsp.column_dimensions[L(j)].width = 14
wsp.cell(row=NS + 2, column=1, value='Źródło: pliki „Realizacja programów lekowych” NFZ; kwota refundacji substancji × udział jednostek rozliczonych w programie i województwie. II półrocze = rok − I półrocze.').font = f_sub

# ---------------- Listy ----------------
wl['A1'] = 'Programy'; wl['A1'].font = f_bold
for i, t in enumerate(plabel): wl.cell(row=2 + i, column=1, value=t)
NP = 1 + len(plabel)
wl['B1'] = 'Kwartały'; wl['B1'].font = f_bold
for i, q in enumerate(QL): wl.cell(row=2 + i, column=2, value=q)
wl['C1'] = 'Województwa'; wl['C1'].font = f_bold
for i, o in enumerate([ALL_WOJ] + OWN): wl.cell(row=2 + i, column=3, value=o)
# substances: E key(program code), F label
wl['E1'] = 'Program (klucz)'; wl['F1'] = 'Substancja'
r = 2
for pi, p in enumerate(progs):
    wl.cell(row=r, column=5, value=p['code']); wl.cell(row=r, column=6, value=ALL_SUB); r += 1
    for sl in sublabel[pi]:
        wl.cell(row=r, column=5, value=p['code']); wl.cell(row=r, column=6, value=sl); r += 1
# cities per program|woj : H key, I city
prog_cent = defaultdict(set)
for ci, pi, si, q, pat in D['qrec']:
    if pat > 0.05: prog_cent[pi].add(ci)
wl['H1'] = 'Klucz (program|woj)'; wl['I1'] = 'Miasto'
wl['K1'] = 'Klucz (program|woj|miasto)'; wl['L1'] = 'Ośrodek'
r1 = r2 = 2
for pi, p in enumerate(progs):
    cs = prog_cent[pi]
    for woj in [ALL_WOJ] + OWN:
        sel = [ci for ci in cs if woj == ALL_WOJ or OWN[cent[ci]['ow']] == woj]
        cities = sorted({clean(cent[ci]['city']) for ci in sel}, key=lambda s: s.lower())
        for city in [ALL_CITY] + cities:
            wl.cell(row=r1, column=8, value=f"{p['code']}|{woj}"); wl.cell(row=r1, column=9, value=city); r1 += 1
            cl = sorted([lab[ci] for ci in sel if city == ALL_CITY or clean(cent[ci]['city']) == city], key=lambda s: s.lower())
            for nm in [ALL_CEN] + cl:
                wl.cell(row=r2, column=11, value=f"{p['code']}|{woj}|{city}"); wl.cell(row=r2, column=12, value=nm); r2 += 1
for col, wdt in zip('ABCDEFGHIJKL', [55, 14, 22, 2, 14, 30, 2, 34, 22, 2, 50, 60]): wl.column_dimensions[col].width = wdt
LS_E, LS_H, LS_K = r - 1, r1 - 1, r2 - 1
wl.sheet_state = 'hidden'

# ---------------- Ośrodki (helper) ----------------
hdr(wo, 1, ['Ośrodek', 'ID', 'Województwo', 'Miasto', 'Adres', 'W zakresie geografii', 'Pacjenci – wybrany kwartał', 'Pacjenci – kwartał wcześniej', 'Pacjenci – rok wcześniej', 'Wydatki 12 mies. (szac., zł)', 'Klucz rankingu'])
for i, c in enumerate(cent):
    rr = 2 + i
    wo.cell(row=rr, column=1, value=lab[i]); wo.cell(row=rr, column=2, value=c['id']); wo.cell(row=rr, column=3, value=OWN[c['ow']])
    wo.cell(row=rr, column=4, value=clean(c['city'])); wo.cell(row=rr, column=5, value=c['addr'])
    crit = "Dane_kwartalne!$A$2:$A${n},Dashboard!$Z$4,Dane_kwartalne!$B$2:$B${n},Dashboard!$Z$5,Dane_kwartalne!$E$2:$E${n},$A{r}".format(n=NF, r=rr)
    wo.cell(row=rr, column=6, value=f'=IF(AND(COUNTIF(C{rr},Dashboard!$Z$6)>0,COUNTIF(D{rr},Dashboard!$Z$7)>0,COUNTIF(A{rr},Dashboard!$Z$8)>0),1,0)')
    wo.cell(row=rr, column=7, value=f'=F{rr}*SUMIFS(Dane_kwartalne!$I$2:$I${NF},{crit},Dane_kwartalne!$H$2:$H${NF},Dashboard!$Z$9)')
    wo.cell(row=rr, column=8, value=f'=IF(Dashboard!$Z$9>1,F{rr}*SUMIFS(Dane_kwartalne!$I$2:$I${NF},{crit},Dane_kwartalne!$H$2:$H${NF},Dashboard!$Z$9-1),"")')
    wo.cell(row=rr, column=9, value=f'=IF(Dashboard!$Z$9>4,F{rr}*SUMIFS(Dane_kwartalne!$I$2:$I${NF},{crit},Dane_kwartalne!$H$2:$H${NF},Dashboard!$Z$9-4),"")')
    wo.cell(row=rr, column=10, value=f'=F{rr}*SUMIFS(Dane_kwartalne!$J$2:$J${NF},{crit},Dane_kwartalne!$H$2:$H${NF},Dashboard!$Z$9)')
    wo.cell(row=rr, column=11, value=f'=IF(G{rr}>=0.05,G{rr}+ROW()/10000000,0)')
NO = 1 + len(cent)
for row in wo.iter_rows(min_row=2, max_row=NO):
    for c in row: c.font = f_norm
    for c in row[6:9]: c.number_format = '#,##0.0'
    row[9].number_format = '#,##0'
for col, wdt in zip('ABCDEFGHIJK', [60, 10, 20, 18, 30, 12, 14, 14, 14, 16, 14]): wo.column_dimensions[col].width = wdt
wo.freeze_panes = 'B2'

# ---------------- Dashboard ----------------
ws.sheet_view.showGridLines = False
widths = {'A': 2, 'B': 30}
for j in range(3, 26): widths[L(j)] = 11.5
for k, v in widths.items(): ws.column_dimensions[k].width = v
ws['B1'] = 'Programy lekowe NFZ — pacjenci i wydatki płatnika'; ws['B1'].font = f_title
ws['B2'] = 'Pacjenci na terapii w kwartale (kraj → województwo → miasto → ośrodek), kalibrowani do realizacji programów NFZ; wydatki = refundacja leków przypisana do programu. Stan danych: II kw. 2026 / I półrocze 2026.'
ws['B2'].font = f_sub

sel = [('Program lekowy', plabel[0]), ('Produkt / substancja', ALL_SUB), ('Województwo', ALL_WOJ), ('Miasto', ALL_CITY), ('Ośrodek', ALL_CEN), ('Kwartał', QL[-1])]
for i, (t, v) in enumerate(sel):
    r = 4 + i
    ws.cell(row=r, column=2, value=t).font = f_bold
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=9)
    c = ws.cell(row=r, column=3, value=v); c.font = f_input; c.fill = fill_input; c.border = box
ws['K4'] = 'Wybierz wartości z list rozwijanych (żółte pola). Po zmianie programu wybierz ponownie substancję i geografię.'; ws['K4'].font = f_sub
ws['K5'] = '=IF(COUNTIFS(Listy!$E$2:$E${0},$Z$4,Listy!$F$2:$F${0},$C$5)=0,"⚠ Wybrana substancja nie należy do programu — wybierz z listy","")'.format(LS_E)
ws['K7'] = '=IF(COUNTIFS(Listy!$H$2:$H${0},$Z$4&"|"&$C$6,Listy!$I$2:$I${0},$C$7)=0,"⚠ Miasto spoza listy dla programu/województwa — wybierz z listy","")'.format(LS_H)
ws['K8'] = '=IF(COUNTIFS(Listy!$K$2:$K${0},$Z$4&"|"&$C$6&"|"&$C$7,Listy!$L$2:$L${0},$C$8)=0,"⚠ Ośrodek spoza listy dla wybranej geografii — wybierz z listy","")'.format(LS_K)
for a in ('K5', 'K7', 'K8'): ws[a].font = Font(name=FONT, size=10, bold=True, color='D03B3B')

# validations
dvs = [
    ('C4', f'=Listy!$A$2:$A${NP}'),
    ('C5', f'=OFFSET(Listy!$F$1,MATCH($Z$4,Listy!$E$2:$E${LS_E},0),0,COUNTIF(Listy!$E$2:$E${LS_E},$Z$4),1)'),
    ('C6', f'=Listy!$C$2:$C$18'),
    ('C7', f'=OFFSET(Listy!$I$1,MATCH($Z$4&"|"&$C$6,Listy!$H$2:$H${LS_H},0),0,COUNTIF(Listy!$H$2:$H${LS_H},$Z$4&"|"&$C$6),1)'),
    ('C8', f'=OFFSET(Listy!$L$1,MATCH($Z$4&"|"&$C$6&"|"&$C$7,Listy!$K$2:$K${LS_K},0),0,COUNTIF(Listy!$K$2:$K${LS_K},$Z$4&"|"&$C$6&"|"&$C$7),1)'),
    ('C9', '=Listy!$B$2:$B$11'),
]
for cell, f in dvs:
    dv = DataValidation(type='list', formula1=f, allow_blank=False, showDropDown=False)
    dv.error = 'Wybierz wartość z listy'; dv.errorTitle = 'Nieprawidłowa wartość'
    ws.add_data_validation(dv); dv.add(cell)

# hidden criteria (Z column)
ws['Y3'] = 'Kryteria (pomocnicze)'
ws['Z4'] = '=LEFT($C$4,FIND(" ",$C$4)-1)'
ws['Z5'] = f'=IF($C$5="{ALL_SUB}","*",$C$5)'
ws['Z6'] = f'=IF($C$6="{ALL_WOJ}","*",$C$6)'
ws['Z7'] = f'=IF($C$7="{ALL_CITY}","*",$C$7)'
ws['Z8'] = f'=IF($C$8="{ALL_CEN}","*",$C$8)'
ws['Z9'] = f'=MATCH($C$9,Listy!$B$2:$B$11,0)'
ws['Z10'] = f'=MATCH($Z$4,Listy!$E$2:$E${LS_E},0)+1'   # row in Listy of "Wszystkie substancje" for program
ws['Z11'] = f'=COUNTIF(Listy!$E$2:$E${LS_E},$Z$4)-1'   # number of substances
ws.column_dimensions['Y'].hidden = True; ws.column_dimensions['Z'].hidden = True

F = lambda col: f'Dane_kwartalne!${col}$2:${col}${NF}'
GEO = f'{F("A")},$Z$4,{F("C")},$Z$6,{F("D")},$Z$7,{F("E")},$Z$8'

# KPI cards row 11-13
kpis = [
    ('C', 'Pacjenci w wybranym kwartale', f'=SUMIFS({F("I")},{GEO},{F("B")},$Z$5,{F("H")},$Z$9)', '#,##0'),
    ('F', 'Zmiana kw/kw (pacjenci)', f'=IF($Z$9>1,C12-SUMIFS({F("I")},{GEO},{F("B")},$Z$5,{F("H")},$Z$9-1),"n/d")', '+#,##0;-#,##0;0'),
    ('I', 'Zmiana r/r (%)', f'=IF($Z$9>4,IFERROR(C12/SUMIFS({F("I")},{GEO},{F("B")},$Z$5,{F("H")},$Z$9-4)-1,"n/d"),"n/d")', '+0.0%;-0.0%;0.0%'),
    ('L', 'Wydatki NFZ 12 mies. do kwartału (zł)', f'=IF($Z$9>=4,SUMIFS({F("J")},{GEO},{F("B")},$Z$5,{F("H")},$Z$9),"dane od IV kw. 2024")', '#,##0'),
    ('O', 'Ośrodki z pacjentami (≥0,5)', f'=COUNTIF(Ośrodki!$G$2:$G${NO},">=0.5")', '#,##0'),
]
for col, t, f, fmt in kpis:
    ci = ws[col + '11'].column
    ws.merge_cells(start_row=11, start_column=ci, end_row=11, end_column=ci + 2)
    ws.merge_cells(start_row=12, start_column=ci, end_row=13, end_column=ci + 2)
    a = ws.cell(row=11, column=ci, value=t); a.font = Font(name=FONT, size=9, color='52514E'); a.fill = fill_card
    b = ws.cell(row=12, column=ci, value=f); b.font = f_kpi; b.fill = fill_card; b.number_format = fmt
    b.alignment = Alignment(horizontal='left', vertical='center')
    for rr in (11, 12, 13):
        for cc in range(ci, ci + 3): ws.cell(row=rr, column=cc).fill = fill_card
ws['C14'] = '=IF($Z$4="RDTL","RDTL: dane surowe z zestawień ICD-10×EAN (bez kalibracji); brak wydatków programowych.","Zakres: "&$C$4&" · "&$C$5&" · "&$C$6&" · "&$C$7&" · "&$C$8)'
ws['C14'].font = f_sub

# ---- Section 1: patients by quarter x substance ----
R0 = 16
ws.cell(row=R0, column=2, value='Pacjenci na terapii w kwartale — wg substancji').font = Font(name=FONT, size=12, bold=True)
NSUB = 10
hdr(ws, R0 + 1, ['Substancja'] + QL, start=2)
for i in range(NSUB):
    r = R0 + 2 + i
    ws.cell(row=r, column=2, value=f'=IF({i + 1}<=$Z$11,INDEX(Listy!$F:$F,$Z$10+{i + 1}),"")').font = f_norm
    for q in range(10):
        c = ws.cell(row=r, column=3 + q, value=f'=IF($B{r}="","",IF(OR($Z$5="*",$Z$5=$B{r}),SUMIFS({F("I")},{GEO},{F("B")},$B{r},{F("H")},{q + 1}),0))')
        c.number_format = '#,##0'; c.font = f_norm
rP = R0 + 2 + NSUB
ws.cell(row=rP, column=2, value=f'=IF($Z$11>{NSUB},"Pozostałe ("&($Z$11-{NSUB})&")","")').font = f_norm
rT = rP + 1
for q in range(10):
    col = L(3 + q)
    ws.cell(row=rT, column=3 + q, value=f'=SUMIFS({F("I")},{GEO},{F("B")},$Z$5,{F("H")},{q + 1})').number_format = '#,##0'
    ws.cell(row=rP, column=3 + q, value=f'=IF($B{rP}="","",{col}{rT}-SUM({col}{R0 + 2}:{col}{rP - 1}))').number_format = '#,##0'
    ws.cell(row=rT + 1, column=3 + q, value=('' if q == 0 else f'={col}{rT}-{L(2 + q)}{rT}')).number_format = '+#,##0;-#,##0;0'
ws.cell(row=rT, column=2, value='Razem').font = f_bold
ws.cell(row=rT + 1, column=2, value='Zmiana kw/kw').font = f_bold
for q in range(10):
    ws.cell(row=rT, column=3 + q).font = f_bold; ws.cell(row=rT + 1, column=3 + q).font = f_bold
    ws.cell(row=rT, column=3 + q).border = Border(top=thin)
ws.conditional_formatting.add(f'D{rT + 1}:L{rT + 1}', CellIsRule(operator='lessThan', formula=['0'], font=Font(name=FONT, bold=True, color='D03B3B')))
ws.conditional_formatting.add(f'D{rT + 1}:L{rT + 1}', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color='006300')))
ws.cell(row=rT + 2, column=2, value='Kwartały I–III 2024 są brzegowe (mniejsza precyzja). Pacjent leczony skojarzeniem liczony przy każdej substancji (konwencja NFZ).').font = f_sub

PALETTE = ['2A78D6', 'EB6834', '1BAF7A', 'EDA100', 'E87BA4', '008300', '6250D6', 'E34948', '4FB6D8', 'A35E2C', '9AA63A', '7A7A7A', 'B4B2AB']
ch = BarChart(); ch.type = 'col'; ch.grouping = 'stacked'; ch.overlap = 100
ch.title = 'Pacjenci w kwartale wg substancji'; ch.y_axis.title = 'Pacjenci'
data = Reference(ws, min_col=2, max_col=12, min_row=R0 + 2, max_row=rP)
ch.add_data(data, titles_from_data=True, from_rows=True)
ch.set_categories(Reference(ws, min_col=3, max_col=12, min_row=R0 + 1))
for k, s in enumerate(ch.series):
    s.graphicalProperties.solidFill = PALETTE[k % len(PALETTE)]; s.graphicalProperties.line.noFill = True
ch.gapWidth = 60; ch.height = 9; ch.width = 18
ch.roundedCorners = False; ch.legend.position = 'r'; ch.legend.overlay = False; ch.title.overlay = False
ch.y_axis.title.overlay = False; ch.x_axis.delete = False; ch.y_axis.delete = False; ch.y_axis.numFmt = '#,##0'
ch.y_axis.majorGridlines = ch.y_axis.majorGridlines
ws.add_chart(ch, f'N{R0}')

ch2 = BarChart(); ch2.type = 'col'; ch2.title = 'Zmiana liczby pacjentów kw/kw'
ch2.add_data(Reference(ws, min_col=4, max_col=12, min_row=rT + 1), from_rows=True, titles_from_data=False)
ch2.set_categories(Reference(ws, min_col=4, max_col=12, min_row=R0 + 1))
ch2.series[0].graphicalProperties.solidFill = '2A78D6'; ch2.series[0].invertIfNegative = False
ch2.legend = None; ch2.height = 7; ch2.width = 18; ch2.roundedCorners = False; ch2.title.overlay = False
ch2.x_axis.delete = False; ch2.y_axis.delete = False; ch2.y_axis.numFmt = '+#,##0;-#,##0;0'
ws.add_chart(ch2, f'N{R0 + 19}')

# ---- Section 2: spending half-years (PL / województwo) ----
S0 = rT + 4
HSEL = list(range(D['half'].index('2020H1'), 21))
ws.cell(row=S0, column=2, value='Wydatki NFZ na leki w programie — półrocza (zł) · zakres: kraj lub wybrane województwo').font = Font(name=FONT, size=12, bold=True)
hdr(ws, S0 + 1, ['Substancja'] + [HL[h] for h in HSEL], start=2)
AREA = f'IF($C$6="{ALL_WOJ}","{ALL_WOJ}",$C$6)'
for i in range(NSUB + 1):
    r = S0 + 2 + i
    if i < NSUB:
        ws.cell(row=r, column=2, value=f'=B{R0 + 2 + i}').font = f_norm
    else:
        ws.cell(row=r, column=2, value=f'=B{rP}').font = f_norm
    for j, h in enumerate(HSEL):
        hc = L(4 + h)  # column in Wydatki
        if i < NSUB:
            f = f'=IF($B{r}="","",IF(OR($Z$5="*",$Z$5=$B{r}),SUMIFS(Wydatki!${hc}$2:${hc}${NS},Wydatki!$A$2:$A${NS},$Z$4,Wydatki!$B$2:$B${NS},$B{r},Wydatki!$C$2:$C${NS},{AREA}),0))'
        else:
            f = f'=IF($B{r}="","",{L(3 + j)}{S0 + 3 + NSUB}-SUM({L(3 + j)}{S0 + 2}:{L(3 + j)}{r - 1}))'
        c = ws.cell(row=r, column=3 + j, value=f); c.number_format = '#,##0'; c.font = f_norm
rST = S0 + 2 + NSUB + 1
ws.cell(row=rST, column=2, value='Razem').font = f_bold
for j, h in enumerate(HSEL):
    hc = L(4 + h)
    c = ws.cell(row=rST, column=3 + j, value=f'=SUMIFS(Wydatki!${hc}$2:${hc}${NS},Wydatki!$A$2:$A${NS},$Z$4,Wydatki!$B$2:$B${NS},$Z$5,Wydatki!$C$2:$C${NS},{AREA})')
    c.number_format = '#,##0'; c.font = f_bold; c.border = Border(top=thin)
ws.cell(row=rST + 1, column=2, value='Wybór miasta/ośrodka nie zmienia tej tabeli (NFZ raportuje wydatki do poziomu województwa). Szacunek dla ośrodka: kafelek „Wydatki NFZ 12 mies.” i tabela ośrodków. RDTL: brak wydatków programowych.').font = f_sub
ch3 = BarChart(); ch3.type = 'col'; ch3.grouping = 'stacked'; ch3.overlap = 100; ch3.title = 'Wydatki NFZ na leki — półrocza (zł)'
ch3.add_data(Reference(ws, min_col=2, max_col=2 + len(HSEL), min_row=S0 + 2, max_row=S0 + 2 + NSUB), titles_from_data=True, from_rows=True)
ch3.set_categories(Reference(ws, min_col=3, max_col=2 + len(HSEL), min_row=S0 + 1))
for k, s in enumerate(ch3.series):
    s.graphicalProperties.solidFill = PALETTE[k % len(PALETTE)]; s.graphicalProperties.line.noFill = True
ch3.gapWidth = 50; ch3.height = 9; ch3.width = 26; ch3.roundedCorners = False; ch3.legend.position = 'r'; ch3.legend.overlay = False
ch3.title.overlay = False; ch3.x_axis.delete = False; ch3.y_axis.delete = False; ch3.y_axis.numFmt = '#,##0,,"  mln"'
ws.add_chart(ch3, f'B{rST + 3}')

# ---- Section 3: voivodeships ----
V0 = rST + 23
ws.cell(row=V0, column=2, value='Województwa — pacjenci w wybranym kwartale (program i substancja; bez filtra geografii)').font = Font(name=FONT, size=12, bold=True)
hdr(ws, V0 + 1, ['Województwo', 'Pacjenci', 'Rok wcześniej', 'Zmiana r/r', 'Udział'], start=2)
BASE = f'{F("A")},$Z$4,{F("B")},$Z$5'
for i, o in enumerate(OWN):
    r = V0 + 2 + i
    ws.cell(row=r, column=2, value=o).font = f_norm
    ws.cell(row=r, column=3, value=f'=SUMIFS({F("I")},{BASE},{F("C")},$B{r},{F("H")},$Z$9)').number_format = '#,##0'
    ws.cell(row=r, column=4, value=f'=IF($Z$9>4,SUMIFS({F("I")},{BASE},{F("C")},$B{r},{F("H")},$Z$9-4),"")').number_format = '#,##0'
    ws.cell(row=r, column=5, value=f'=IFERROR(C{r}/D{r}-1,"")').number_format = '+0.0%;-0.0%;0.0%'
    ws.cell(row=r, column=6, value=f'=IFERROR(C{r}/C${V0 + 18},"")').number_format = '0.0%'
rVT = V0 + 18
ws.cell(row=rVT, column=2, value='Polska').font = f_bold
ws.cell(row=rVT, column=3, value=f'=SUM(C{V0 + 2}:C{V0 + 17})').number_format = '#,##0'
ws.cell(row=rVT, column=4, value=f'=IF($Z$9>4,SUM(D{V0 + 2}:D{V0 + 17}),"")').number_format = '#,##0'
ws.cell(row=rVT, column=5, value=f'=IFERROR(C{rVT}/D{rVT}-1,"")').number_format = '+0.0%;-0.0%;0.0%'
for c in range(3, 6): ws.cell(row=rVT, column=c).font = f_bold
ws.conditional_formatting.add(f'C{V0 + 2}:C{V0 + 17}', ColorScaleRule(start_type='min', start_color='F3F6FB', end_type='max', end_color='2A78D6'))

# ---- Section 4: top centres ----
T0 = V0
ws.cell(row=T0, column=8, value='Ośrodki — ranking w wybranym kwartale (zakres geografii z filtrów)').font = Font(name=FONT, size=12, bold=True)
hdr(ws, T0 + 1, ['#', 'Ośrodek', '', '', '', '', 'Miasto', 'Pacjenci', 'Zmiana kw/kw', 'Zmiana r/r', 'Wydatki 12 mies. (zł, szac.)'], start=8)
ws.merge_cells(start_row=T0 + 1, start_column=9, end_row=T0 + 1, end_column=13)
NTOP = 30
for k in range(NTOP):
    r = T0 + 2 + k
    ws.cell(row=r, column=8, value=f'=IF(LARGE(Ośrodki!$K$2:$K${NO},{k + 1})>0,{k + 1},"")').font = f_norm
    m = f'MATCH(LARGE(Ośrodki!$K$2:$K${NO},{k + 1}),Ośrodki!$K$2:$K${NO},0)'
    ok = f'LARGE(Ośrodki!$K$2:$K${NO},{k + 1})>0'
    ws.merge_cells(start_row=r, start_column=9, end_row=r, end_column=13)
    ws.cell(row=r, column=9, value=f'=IF({ok},INDEX(Ośrodki!$A$2:$A${NO},{m}),"")').font = f_norm
    ws.cell(row=r, column=14, value=f'=IF({ok},INDEX(Ośrodki!$D$2:$D${NO},{m}),"")').font = f_norm
    ws.cell(row=r, column=15, value=f'=IF({ok},INDEX(Ośrodki!$G$2:$G${NO},{m}),"")').number_format = '#,##0'
    ws.cell(row=r, column=16, value=f'=IF({ok},IFERROR(O{r}-INDEX(Ośrodki!$H$2:$H${NO},{m}),""),"")').number_format = '+#,##0;-#,##0;0'
    ws.cell(row=r, column=17, value=f'=IF({ok},IFERROR(O{r}/INDEX(Ośrodki!$I$2:$I${NO},{m})-1,""),"")').number_format = '+0.0%;-0.0%;0.0%'
    ws.cell(row=r, column=18, value=f'=IF({ok},INDEX(Ośrodki!$J$2:$J${NO},{m}),"")').number_format = '#,##0'
ws.cell(row=T0 + 2 + NTOP, column=8, value='Pełna lista: arkusz „Ośrodki” (kolumny G–J przeliczają się wg filtrów). Liczby ośrodków to szacunki — wartości <10 traktować orientacyjnie.').font = f_sub
ws.freeze_panes = 'A10'

# ---------------- Kontrola ----------------
wk['A1'] = 'Kontrola: pacjenci z kwartałów vs realizacja NFZ (kraj, pokazane substancje)'; wk['A1'].font = Font(name=FONT, size=12, bold=True)
hdr(wk, 3, ['Program', 'Okres', 'Pacjenci NFZ (realizacja)', 'Model (z kwartałów)', 'Różnica %'])
LBL = {'2024': 'rok 2024', '2025': 'rok 2025', '2024H1': 'I półr. 2024', '2025H1': 'I półr. 2025', '2026H1': 'I półr. 2026'}
r = 4
for p in progs:
    for per, real, mod in sorted(D['qcheck'].get(p['code'], []), key=lambda x: ['2024H1', '2024', '2025H1', '2025', '2026H1'].index(x[0])):
        wk.append([p['code'], LBL[per], real, mod, f'=IFERROR(D{r}/C{r}-1,"")'])
        wk.cell(row=r, column=5).number_format = '+0.0%;-0.0%;0.0%'; wk.cell(row=r, column=3).number_format = '#,##0'; wk.cell(row=r, column=4).number_format = '#,##0'
        r += 1
for row in wk.iter_rows(min_row=4, max_row=r - 1):
    for c in row: c.font = f_norm
wk['A' + str(r + 1)] = 'Model: półrocze = (1+r) × średnia kwartalna, rok = (1+3r) × średnia kwartalna; r z relacji rok / I półrocze w realizacji NFZ.'
wk['A' + str(r + 1)].font = f_sub
for col, wdt in zip('ABCDE', [12, 16, 22, 20, 12]): wk.column_dimensions[col].width = wdt

# ---------------- Metodologia ----------------
txt = [
    ('Metodologia i źródła', 'h'),
    ('Źródła (NFZ)', 's'),
    ('• Realizacja programów lekowych (pliki B.6, B.44, B.59, B.75, B.88, B.101, B.125, B.128, B.129, B.156, B.157, B.159, B.162, B.163.FM, B.169, B.170, B.54, B.12.FM): liczba osób i jednostki wg substancji, województwa, półrocza i roku; kwota refundacji wg EAN.', ''),
    ('• Liczba pacjentów z danym rozpoznaniem ICD-10, u których zastosowano lek o danym kodzie EAN (Otwarte Dane NFZ): 7 kroczących okien 4-kwartalnych, 2024 … III kw. 2025–II kw. 2026; wartości 1–4 utajnione jako „<5”.', ''),
    ('• Raport „Programy lekowe” NFZ (11.2025, 11.2026): przypisanie EAN→program, kody ICD-10, umowy ośrodków; umowy RDTL.', ''),
    ('Przypisanie do programów', 's'),
    ('• Wiersz ośrodek×ICD-10×EAN przypisany wg zgodności ICD-10 z programami, w których refundowany jest dany EAN. Z51.x i przerzuty C77–C79 dzielone proporcjonalnie do pewnych rozpoznań ośrodka. Pozostałe kody spoza zakresu → RDTL (bez kalibracji, bez wydatków programowych). Leki z katalogu chemioterapii (np. rytuksymab) z rozpoznaniem onkologicznym → chemioterapia (pominięte).', ''),
    ('• Pacjent ośrodka dla substancji = maksimum po kodach EAN; „<5” = 1,5 (najlepsza zgodność z realizacją na poziomie województw).', ''),
    ('• B.6: pokazano wyłącznie leki PD-1/PD-L1 (pembrolizumab, niwolumab, atezolizumab, durwalumab, cemiplimab, tislelizumab, serplulimab).', ''),
    ('Kalibracja i kwartały', 's'),
    ('• Okna 4-kwartalne skalibrowane do realizacji NFZ (rok 2024, rok 2025, I półrocza) w każdym województwie; suma ośrodków = realizacja.', ''),
    ('• 10 kwartałów (I kw. 2024–II kw. 2026) wyznaczonych nieujemną metodą najmniejszych kwadratów z oknami i półroczami NFZ (zgodność ±1–2%, patrz arkusz Kontrola). Zmiany kw/kw liczone na poziomie województw; ośrodek otrzymuje udział w kwartale województwa równy jego udziałowi w oknach obejmujących kwartał (różnice okien w pojedynczym ośrodku są zaburzone przez próg „<5”).', ''),
    ('Wydatki', 's'),
    ('• Kwota refundacji substancji × udział jednostek rozliczonych w programie i województwie (zgodne z arkuszem „koszty” NFZ za I półrocze 2026; rytuksymab ×1,17 i dupilumab w B.156 ×1,035 skorygowane do NFZ). II półrocze = rok − I półrocze.', ''),
    ('• Wydatki ośrodka (12 mies. do kwartału) = wydatki województwa × udział ośrodka w pacjentach substancji — szacunek.', ''),
    ('Ograniczenia', 's'),
    ('• Kwartały I–III 2024 brzegowe; w latach wprowadzenia leku model rotacji mniej trafny. Wartości ośrodków to szacunki; małe liczby (<10) orientacyjnie.', ''),
    ('• Tebentafusp (B.163.FM) w pliku realizacji jako „substancje_TLI” (Fundusz Medyczny) — oznaczony (TLI).', ''),
    ('Wersja webowa (z mapą): https://claude.ai/artifact/ADos5WwAmwLbL5ynBrx7Wy', ''),
]
for i, (t, k) in enumerate(txt):
    c = wm.cell(row=1 + i, column=1, value=t)
    c.font = Font(name=FONT, size=14 if k == 'h' else 10, bold=k in ('h', 's'))
    c.alignment = Alignment(wrap_text=True, vertical='top')
wm.column_dimensions['A'].width = 140

for sh in [ws, wk, wm]:
    for row in sh.iter_rows():
        for c in row:
            if c.font is None or c.font.name != FONT:
                c.font = Font(name=FONT, size=c.font.size if c.font else 10, bold=c.font.bold if c.font else False, color=c.font.color if c.font else None)
wb.active = 0
wb.save(OUT)
print('saved', OUT, 'fact rows', len(fact), 'listy', LS_E, LS_H, LS_K)
