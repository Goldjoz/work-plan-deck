#!/usr/bin/env python3
"""קורא תוכנית עבודה מקובץ ומוציא את כל הטקסט, הטבלאות והגאנטים לקובץ אחד לקריאה.

  python3 extract.py plan.pptx [עוד קבצים] -o work/      pptx, xlsx, docx, pdf, csv, txt, md
  python3 extract.py talk.mp4 -o work/                   וידאו: תמונה לכל שקף שהתחלף (דורש ffmpeg)

יוצר work/source.md (לקריאה), work/source.json (אותו דבר, מובנה) ותמונות שהיו בקובץ.
ספריות סטנדרטיות בלבד. ל-PDF צריך pdftotext או pypdf.
"""
import argparse, csv, json, os, re, shutil, subprocess, sys, zipfile, posixpath
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
import xml.etree.ElementTree as ET
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'; PN = '{http://schemas.openxmlformats.org/presentationml/2006/main}'; RN = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'; W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'; S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
TIME = re.compile(r'רבעון|ינו|פבר|מרץ|מרס|אפר|מאי|יונ|יול|אוג|ספט|אוק|נוב|דצמ|\bQ[1-4]\b|חציון|(?:עד |סוף |^)20\d\d$|^[א-ד][׳\']? ?\d{0,2}$|שבוע')

def rels(z, part):
    p = posixpath.join(posixpath.dirname(part), '_rels', posixpath.basename(part) + '.rels')
    if p not in z.namelist(): return {}
    return {r.get('Id'): (posixpath.normpath(posixpath.join(posixpath.dirname(part), r.get('Target'))).lstrip('/') if r.get('TargetMode') != 'External' else r.get('Target'), r.get('Type', '').split('/')[-1]) for r in ET.fromstring(z.read(p))}

def ptext(tx):
    out = []
    for p in tx.iter(A + 'p'):
        t = ''.join((e.text or '') if e.tag == A + 't' else '\n' for e in p.iter() if e.tag in (A + 't', A + 'br')).strip()
        if t: out.append(t)
    return '\n'.join(out)

def paras(tx):
    """לכל פסקה: טקסט, מודגש, גודל. עוזר להבחין בין כותרת לפירוט"""
    L = []
    for p in tx.iter(A + 'p'):
        t = ''.join((x.text or '') if x.tag == A + 't' else ' ' for x in p.iter() if x.tag in (A + 't', A + 'br')).strip(); r = next((r.find(A + 'rPr') for r in p.findall(A + 'r') if r.find(A + 'rPr') is not None), None)
        if t: L.append([re.sub(r'[\u200e\u200f\u202a-\u202e]', '', t), r is not None and r.get('b') == '1', int(r.get('sz', 0)) if r is not None else 0])
    return L

def walk(tree, z, rel, ctx=(1, 0, 1, 0)):
    """כל הצורות, במיקום מוחלט, גם מתוך קבוצות"""
    sx, ox, sy, oy = ctx
    for e in tree:
        tag = e.tag.split('}')[1]
        xf = e.find('.//' + A + 'xfrm') if tag != 'graphicFrame' else e.find(PN + 'xfrm')
        def box(x):
            if x is None or x.find(A + 'off') is None: return None
            o, s = x.find(A + 'off'), x.find(A + 'ext'); return [ox + sx * int(o.get('x')), oy + sy * int(o.get('y')), sx * int(s.get('cx')), sy * int(s.get('cy'))]
        if tag == 'grpSp':
            g = e.find(PN + 'grpSpPr/' + A + 'xfrm')
            if g is not None and g.find(A + 'chOff') is not None:
                o, s, co, cs = (g.find(A + k) for k in ('off', 'ext', 'chOff', 'chExt')); kx = int(s.get('cx')) / max(1, int(cs.get('cx'))); ky = int(s.get('cy')) / max(1, int(cs.get('cy')))
                yield from walk(e, z, rel, (sx * kx, ox + sx * (int(o.get('x')) - kx * int(co.get('x'))), sy * ky, oy + sy * (int(o.get('y')) - ky * int(co.get('y')))))
            else: yield from walk(e, z, rel, ctx)
        elif tag == 'sp':
            t = e.find(PN + 'txBody'); ph = e.find('.//' + PN + 'ph'); nm = e.find('.//' + PN + 'cNvPr'); fill = e.find(PN + 'spPr/' + A + 'solidFill'); geom = e.find(PN + 'spPr/' + A + 'prstGeom')
            yield dict(k='s', t=ptext(t) if t is not None else '', pp=paras(t) if t is not None else [], r=box(xf), ph=ph.get('type', 'body') if ph is not None else None, name=nm.get('name') if nm is not None else '', filled=fill is not None or e.find(PN + 'spPr/' + A + 'gradFill') is not None, geom=geom.get('prst') if geom is not None else '')
        elif tag == 'graphicFrame':
            tb = e.find('.//' + A + 'tbl')
            if tb is not None: yield dict(k='t', r=box(xf), rows=[[ptext(c) for c in row.findall(A + 'tc')] for row in tb.findall(A + 'tr')], rtl=(tb.find(A + 'tblPr') is not None and tb.find(A + 'tblPr').get('rtl') == '1'))
            ch = [r for r in e.iter() if r.tag.endswith('}chart') and r.get(RN + 'id')]
            for c in ch:
                p = rel.get(c.get(RN + 'id'), (None,))[0]
                if p in z.namelist():
                    X = ET.fromstring(z.read(p)); C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'; pts = lambda n: [(v.text or '') for v in n.iter(C + 'v')] if n is not None else []
                    yield dict(k='c', r=box(xf), series=[dict(name=' '.join(pts(s.find(C + 'tx'))), cat=pts(s.find(C + 'cat')), val=pts(s.find(C + 'val'))) for s in X.iter(C + 'ser')])
        elif tag == 'pic':
            b = e.find('.//' + A + 'blip'); p = rel.get(b.get(RN + 'embed'), (None,))[0] if b is not None else None
            if p: yield dict(k='i', r=box(xf), src=p)

MON = 'ינו פבר מרץ|מרס אפר מאי יונ יול אוג ספט אוק נוב דצמ'.split()
def when(t):
    """מפתח כרונולוגי לכותרת תקופה: (שנה, חלק בשנה)"""
    y = re.search(r"(?:20)?(\d\d)(?!\d)", re.sub(r'(?:רבעון|חציון|שליש|Q|שבוע)\s*\d(?!\d)', '', t)); m = next((i for i, x in enumerate(MON) if re.search(x, t)), None)
    q = re.search(r"(?:רבעון|חציון|שליש)\s*([א-ד1-4])|Q([1-4])|^([א-ד])[׳']?(?:\s|$)", t.strip()); k = (q.group(1) or q.group(2) or q.group(3)) if q else None
    return (int(y.group(1)) if y else None, m if m is not None else ('אבגד'.find(k) if k in 'אבגד' else int(k)) if k else None)

def ltr_time(L):
    """האם הזמן מתקדם משמאל לימין. L מסודר מימין לשמאל"""
    K = [when(e['t']) for e in L]; up = down = 0
    for a, b in zip(K, K[1:]):
        P = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]; a, b = [x for x, _ in P], [y for _, y in P]
        up += b > a; down += b < a
    return down > up

def guess_gantt(E, mirrored=False):
    """כותרות תקופה בשורה אחת + מלבנים מתחתן = גאנט. מחזיר לכל פס from/to בתקופות"""
    hd = [e for e in E if e['k'] == 's' and e['r'] and e['t'] and len(e['t']) < 26 and TIME.search(e['t'].strip())]; best = []
    for h in hd:
        row = [x for x in hd if abs((x['r'][1] + x['r'][3] / 2) - (h['r'][1] + h['r'][3] / 2)) < max(h['r'][3], 1) * .6]
        if len(row) > len(best): best = row
    if len(best) < 3: return None
    best.sort(key=lambda e: -(e['r'][0] + e['r'][2] / 2))
    if not mirrored and ltr_time(best):  # ציר זמן משמאל לימין: הופכים את הציור וקוראים שוב
        g = guess_gantt([dict(e, r=[-e['r'][0] - e['r'][2], *e['r'][1:]]) if e.get('r') else e for e in E], True); return g and dict(g, ltr=True)
    c = [e['r'][0] + e['r'][2] / 2 for e in best]; gaps = sorted(a - b for a, b in zip(c, c[1:])); step = gaps[len(gaps) // 2]
    if step <= 0: return None
    # גבולות העמודות: לפי הכותרות עצמן אם הן צמודות, אחרת לפי האמצע ביניהן
    tight = all(abs(p['r'][0] - (q['r'][0] + q['r'][2])) < step * .12 for p, q in zip(best, best[1:])); ed = [best[0]['r'][0] + best[0]['r'][2]] + [e['r'][0] for e in best] if tight else [c[0] + step / 2] + [(p + q) / 2 if abs(p - q - step) < step * .1 else p - step / 2 for p, q in zip(c, c[1:])] + [2 * c[-1] - ((c[-2] + c[-1]) / 2 if abs(c[-2] - c[-1] - step) < step * .1 else c[-2] - step / 2)]
    def pos(x):
        for i in range(len(ed) - 1):
            if x >= ed[i + 1]: return i + (ed[i] - x) / max(1, ed[i] - ed[i + 1])
        return len(ed) - 1 + (ed[-1] - x) / step
    right = ed[0]; y0 = max(e['r'][1] + e['r'][3] for e in best); ltr = False
    bars = []; solid = sum(1 for e in E if e['k'] == 's' and e['t'] and e['filled']) > 3
    for e in E:
        if e['k'] != 's' or not e['r'] or not e['t'] or e in best or e['r'][1] < y0 - e['r'][3] * .3: continue
        a = pos(e['r'][0] + e['r'][2]); b = pos(e['r'][0])
        if a < -.35 or b - a < .12 or a > len(c) + .9 or not (e['filled'] if solid else e['geom']) or re.fullmatch(r'[\d.,%\s]+', e['t']): continue
        q = lambda v: round(v) if abs(v - round(v)) < .1 else round(v * 20) / 20
        bars.append(dict(t=e['t'].replace('\n', ' '), a=max(0, q(a)), b=q(b), open=b > len(c) + .15 or 'Arrow' in e['geom'] or 'homePlate' in e['geom'], y=round(e['r'][1] + e['r'][3] / 2), h=round(e['r'][3])))
    if len(bars) < 2: return None
    side = [dict(t=e['t'].replace('\n', ' '), y=round(e['r'][1] + e['r'][3] / 2), top=round(e['r'][1]), h=round(e['r'][3]), x=round(e['r'][0] + e['r'][2] / 2)) for e in E if e['k'] == 's' and e['r'] and e['t'] and not re.fullmatch(r'\s*\d{1,3}\s*', e['t']) and e['r'][0] + e['r'][2] / 2 > right and e['r'][1] > y0 - e['r'][3] * .3]
    PN_ = [e['t'].replace('\n', ' ') for e in best]; tail = None
    if len(PN_) > 3 and re.fullmatch(r'\s*(20)?\d\d\s*', PN_[-1]) and not any(re.fullmatch(r'\s*(20)?\d\d\s*', x) for x in PN_[:-1]):  # "2032" אחרי ארבעה רבעונים
        tail = PN_.pop().strip(); N = len(PN_)
        for b in bars: b['open'] = b['open'] or b['b'] > N + .1; b['b'] = min(b['b'], N) if b['b'] <= N + .1 else b['b']
    return dict(tail=tail, periods=PN_, bars=sorted(bars, key=lambda b: (round(b['y'] / 60000), b['a'])), labels=sorted(side, key=lambda s: s['y']))

def pptx(f, out):
    z = zipfile.ZipFile(f); pr = ET.fromstring(z.read('ppt/presentation.xml')); R = rels(z, 'ppt/presentation.xml'); S_ = []
    for i, s in enumerate(pr.iter(PN + 'sldId'), 1):
        part = R[s.get(RN + 'id')][0]; X = ET.fromstring(z.read(part)); rel = rels(z, part); E = list(walk(X.find('.//' + PN + 'spTree'), z, rel)); title = next((e['t'] for e in E if e['k'] == 's' and e['ph'] in ('title', 'ctrTitle') and e['t']), '')
        if not title:
            c = [e for e in E if e['k'] == 's' and e['t'] and e['r']]; title = min(c, key=lambda e: e['r'][1])['t'].split('\n')[0] if c else ''
        note = ''
        for p, t in rel.values():
            if t == 'notesSlide' and p in z.namelist(): note = '\n'.join(ptext(b) for sp in ET.fromstring(z.read(p)).iter(PN + 'sp') if (sp.find('.//' + PN + 'ph') is not None and sp.find('.//' + PN + 'ph').get('type') == 'body') for b in sp.findall(PN + 'txBody'))
        im = []
        for e in E:
            if e['k'] == 'i' and e['src'] in z.namelist():
                n = os.path.basename(e['src']); d = os.path.join(out, 'images'); os.makedirs(d, exist_ok=True); open(os.path.join(d, n), 'wb').write(z.read(e['src'])); im.append('images/' + n)
        S_.append(dict(n=i, title=title.replace('\n', ' '), hidden=X.get('show') == '0', E=E, gantt=guess_gantt(E), notes=note, images=im))
    return S_

def tbl(rows, rtl_reversed=False):
    rows = [[str(c).replace('\n', ' / ').replace('|', '\\|') for c in r] for r in rows if any(str(c).strip() for c in r)]
    if not rows: return ''
    n = max(map(len, rows)); rows = [r + [''] * (n - len(r)) for r in rows]; return '\n'.join(['| ' + ' | '.join(rows[0]) + ' |', '|' + '---|' * n] + ['| ' + ' | '.join(r) + ' |' for r in rows[1:]])

def md_pptx(S_):
    from collections import Counter
    cn = Counter(x for s in S_ for x in set(s['images'])); common = {x for x, n in cn.items() if len(S_) > 5 and n > len(S_) * .4}
    L = ['תמונות שחוזרות ברוב השקפים, כנראה סמלים או רקע: ' + ', '.join(sorted(common)), ''] if common else []
    for s in S_:
        L.append(f"## שקף {s['n']}: {s['title']}" + (' [מוסתר במקור]' if s['hidden'] else ''))
        if s['gantt']:
            g = s['gantt']; L.append(f"**גאנט, זוהה לפי מיקום הצורות. צריך לוודא מול תמונת השקף.** תקופות מהמוקדם למאוחר{' (במקור הזמן מצויר משמאל לימין)' if g.get('ltr') else ''}: {', '.join(f'{i+1}={p}' for i, p in enumerate(g['periods']))}{' | אחרי הסוף: ' + g['tail'] if g.get('tail') else ''}"); L.append('נושאים בצד (מלמעלה למטה): ' + ' | '.join(x['t'] for x in g['labels']))
            L += [f"- שורה y={b['y'] // 60000}: {'from %d to %d' % (b['a'] + 1, b['b']) if b['a'] == int(b['a']) and b['b'] == int(b['b']) else 'a %g, b %g' % (b['a'], b['b'])}{' [נמשך]' if b['open'] else ''}: {b['t']}" for b in g['bars']]
        inb = {b['t'] for b in s['gantt']['bars']} | {b['t'] for b in s['gantt']['labels']} | set(s['gantt']['periods']) if s['gantt'] else set()
        for e in sorted([e for e in s['E'] if e['k'] != 'i'], key=lambda e: (round((e['r'] or [0, 0])[1] / 250000), -(e['r'] or [0])[0])):
            if e['k'] == 's' and e['t'] and '‹#›' not in e['t'] and e['t'] != s['title'] and e['t'].replace('\n', ' ') not in inb: L.append('- ' + e['t'].replace('\n', '\n  '))
            if e['k'] == 't': L += [''] + (['(טבלה שמצוירת משמאל לימין: העמודה הימנית במקור היא האחרונה כאן)'] if not e['rtl'] and len(e['rows'][0]) > 1 else []) + [tbl(e['rows']), '']
            if e['k'] == 'c': L += [f"- תרשים, סדרה {x['name']}: " + ', '.join(f'{a}={b}' for a, b in zip(x['cat'], x['val'])) for x in e['series']]
        im = [x for x in s['images'] if x not in common and not x.endswith('.svg')]
        if im: L.append('תמונות: ' + ', '.join(im[:12]) + (f' ועוד {len(im) - 12}' if len(im) > 12 else ''))
        if s['notes']: L.append('הערות דובר: ' + s['notes'].replace('\n', ' / '))
        L.append('')
    return '\n'.join(L)

def xstyles(z):
    """לכל סגנון תא: האם תאריך, האם אחוז (וכמה ספרות), האם צבוע"""
    if 'xl/styles.xml' not in z.namelist(): return []
    X = ET.fromstring(z.read('xl/styles.xml')); fm = {n.get('numFmtId'): n.get('formatCode') for n in X.iter(S + 'numFmt')}; fl = []
    for q in X.iter(S + 'fill'):
        c = q.find(S + 'patternFill/' + S + 'fgColor'); p = q.find(S + 'patternFill'); solid = p is not None and p.get('patternType') == 'solid' and c is not None; k = (c.get('rgb') or 't' + str(c.get('theme')) + str(c.get('tint') or '') or c.get('indexed')) if solid else ''; fl.append('' if k in ('FFFFFFFF', '00FFFFFF', 't0') else k)
    O = []; xs = X.find(S + 'cellXfs')
    for x in xs if xs is not None else []:
        i = int(x.get('numFmtId') or 0); code = fm.get(str(i), ''); bare = re.sub(r'"[^"]*"|\[.*?\]|\\.', '', code); O.append((14 <= i <= 22 or 45 <= i <= 47 or bool(re.search(r'[ymdYMD]', bare)) and '0' not in bare, len(bare.split('.')[1].rstrip('%')) if '%' in bare and '.' in bare else 2 if i == 10 else 0 if i == 9 or '%' in bare else None, fl[int(x.get('fillId') or 0)] if int(x.get('fillId') or 0) < len(fl) else ''))
    return O

def xlsx(f):
    import datetime
    z = zipfile.ZipFile(f); ST = xstyles(z); ss = [''.join(t.text or '' for t in si.iter(S + 't')) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []; R = rels(z, 'xl/workbook.xml'); out = []
    for sh in ET.fromstring(z.read('xl/workbook.xml')).iter(S + 'sheet'):
        X = ET.fromstring(z.read(R[sh.get(RN + 'id')][0])); rows = []; painted = {}
        for r in X.iter(S + 'row'):
            row = {}; ri = len(rows)
            for c in r.findall(S + 'c'):
                m = re.match(r'([A-Z]+)', c.get('r') or 'A'); i = 0
                for ch in m.group(1): i = i * 26 + ord(ch) - 64
                v = c.find(S + 'v'); t = c.get('t'); x = ss[int(v.text)] if t == 's' and v is not None else ''.join(q.text or '' for q in c.iter(S + 't')) if t == 'inlineStr' else (v.text if v is not None else '')
                f0 = c.find(S + 'f')
                if f0 is not None and not x: x = '=' + (f0.text or '') + ' (נוסחה בלי ערך שמור)'
                if t in (None, 'n') and x and x[0] != '=':
                    try:
                        y = float(x); x = f'{y:.10g}'; sty = ST[int(c.get('s') or 0)] if int(c.get('s') or 0) < len(ST) else (False, None, '')
                        if sty[0] and 1 < y < 80000: x = (datetime.datetime(1899, 12, 30) + datetime.timedelta(days=y)).strftime('%d.%m.%Y')
                        elif sty[1] is not None: x = f'{y * 100:.{sty[1]}f}%'
                    except ValueError: pass
                row[i] = x or ''; k = ST[int(c.get('s') or 0)][2] if int(c.get('s') or 0) < len(ST) else ''
                if k: painted.setdefault(ri, {})[i - 1] = k
            rows.append([row.get(i, '') for i in range(1, max(row, default=0) + 1)])
        merged = [m.get('ref') for m in X.iter(S + 'mergeCell')]; out.append(dict(name=sh.get('name'), state=sh.get('state', '') if 'idden' in sh.get('state', '') else '', rows=rows, merged=merged, painted=painted, gantt=xgantt(rows, painted, merged)))
    return out

def colored(s):
    """צבע שאומר משהו: לא שורת כותרת ולא פסי רקע לכל הרוחב"""
    X = [x for r, x in s['painted'].items() if r and not (len(set(x.values())) == 1 and len(x) >= max(2, len([c for c in s['rows'][r] if str(c).strip()])))] if s['rows'] else []; n = sum(map(len, X)); return n > 5 or n > 1 and len({k for x in X for k in x.values()}) > 1

def xgantt(rows, painted, merged):
    """גאנט באקסל: שורת תקופות, ומתחתיה תאים צבועים ברצף"""
    H = next((i for i, r in enumerate(rows[:12]) if sum(bool(TIME.search(str(c).strip())) and len(str(c)) < 16 for c in r) >= 3), None)
    if H is None: return None
    C = [i for i, c in enumerate(rows[H]) if TIME.search(str(c).strip()) and len(str(c)) < 16]; bars = []
    def ref(m):
        q = re.match(r'([A-Z]+)(\d+):([A-Z]+)(\d+)$', m); n = lambda s: __import__('functools').reduce(lambda a, ch: a * 26 + ord(ch) - 64, s, 0) - 1; return (int(q[2]) - 1, n(q[1]), int(q[4]) - 1, n(q[3])) if q else None
    MG = [x for x in map(ref, merged) if x]
    for i in range(H + 1, len(rows)):
        r = rows[i]; k = painted.get(i, {}); lab = [str(c).strip() for c in r[:C[0]] if str(c).strip()] or ['']; run = None
        for n, c in enumerate(C + [None]):
            col = k.get(c, '') if c is not None else ''; tx = str(r[c]).strip() if c is not None and c < len(r) else ''
            if run and (not col or col != run['k'] or tx): bars.append(run); run = None
            if col and not run: run = dict(row=i, k=col, a=n, b=n + 1, t=tx, lab=lab)
            elif col: run['b'] = n + 1
            if c is not None and tx and not col:
                g = next((m for m in MG if m[0] <= i <= m[2] and m[1] == c), None); bars.append(dict(row=i, k='', a=n, b=n + 1 + (sum(1 for x in C if g[1] < x <= g[3]) if g else 0), t=tx, lab=lab))
    return dict(periods=[str(rows[H][c]).strip() for c in C], bars=bars) if len([b for b in bars if b['k'] or b['b'] - b['a'] > 1]) >= 2 else None

def docx(f):
    z = zipfile.ZipFile(f); L = []; txt = lambda e: ''.join((t.text or '') if t.tag == W + 't' else ' ' for t in e.iter() if t.tag in (W + 't', W + 'tab', W + 'br')).strip()
    for e in ET.fromstring(z.read('word/document.xml')).find(W + 'body'):
        if e.tag == W + 'p':
            t = txt(e); st = e.find(W + 'pPr/' + W + 'pStyle'); lv = re.search(r'(\d)$', st.get(W + 'val')) if st is not None and re.match(r'(?i)heading|כותרת|\d$', st.get(W + 'val')) else None
            if t: L.append(('#' * min(5, int(lv.group(1)) + 1) + ' ' if lv else '- ' if e.find(W + 'pPr/' + W + 'numPr') is not None else '') + t)
        elif e.tag == W + 'tbl': L += ['', tbl([[txt(c) for c in r.findall(W + 'tc')] for r in e.findall(W + 'tr')]), '']
    return '\n'.join(L)

def pdf(f, out):
    if shutil.which('pdftotext'): t = subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout.split('\f')
    else:
        try: from pypdf import PdfReader
        except ImportError: return 'אין כאן כלי לקריאת PDF. אפשר להמיר לתמונות ולקרוא אותן.'
        t = [p.extract_text() or '' for p in PdfReader(f).pages]
    if shutil.which('pdftoppm'): d = os.path.join(out, 'pages'); os.makedirs(d, exist_ok=True); subprocess.run(['pdftoppm', '-r', '80', '-png', f, os.path.join(d, 'p')], stderr=subprocess.DEVNULL)
    t = [re.sub('[\u200e\u200f\u202a-\u202e\u2066-\u2069]', '', x) for x in t]
    return '\n'.join(f'## עמוד {i}\n{x.strip()}\n' for i, x in enumerate(t, 1) if x.strip()) + ('' if any(x.strip() for x in t) else '\nאין טקסט ב-PDF. זו סריקה: קוראים את התמונות בתיקייה pages.\n')

def ff():
    if not shutil.which('ffmpeg'): sys.exit('לווידאו צריך ffmpeg. בלעדיו: לבקש מהמשתמש לעצור בכל שקף ולצלם מסך, או לשלוח את הקובץ המקורי')

def sheets(d, n, out):
    """גיליונות של 9 תמונות, לסקירה מהירה לפני קריאה בגודל מלא"""
    os.makedirs(out, exist_ok=True); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-start_number', '1', '-i', os.path.join(d, '%03d.jpg'), '-vf', 'scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2,tile=3x3:padding=6', '-q:v', '4', os.path.join(out, 'sheet-%02d.jpg')])

def video(f, out):
    """תמונה אחת לכל שקף. משווה דגימות קטנות אחרי נרמול בהירות, ולכן תנודות חשיפה של הטלפון לא נחשבות שקף חדש, ושינוי של שורה בטבלה כן"""
    ff(); W, H, R = 160, 90, 4; raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-an', '-vf', f'fps={R},scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout; n = len(raw) // (W * H)
    if not n: sys.exit(f'לא הצלחתי לקרוא תמונות מ-{f}')
    def norm(i):
        b = raw[i * W * H:(i + 1) * W * H]; m = sum(b) / len(b); sd = (sum((x - m) ** 2 for x in b) / len(b)) ** .5 or 1; return [(x - m) / sd for x in b]
    def dist(a, b): v = sorted(map(abs, map(float.__sub__, a, b))); k = len(v) // 12; return sum(v[-k:]) / k
    D = [0.0]; p = norm(0)
    for i in range(1, n): q = norm(i); D.append(dist(p, q)); p = q
    def around(i): v = sorted(D[max(1, i - 8):i] + D[i + 1:i + 9]) or [0]; return v[len(v) // 2]
    cut = [i for i in range(1, n) if D[i] > .16 and D[i] > 2.2 * around(i) and D[i] == max(D[max(1, i - 2):i + 3])]; T = []; s = 0
    for c in cut + [n]:
        if c - s >= 2 or c == n and not T: T.append((s / R, max(s / R, (c - 1) / R - .2)))
        s = c
    d = os.path.join(out, 'frames'); os.makedirs(d, exist_ok=True); [os.remove(os.path.join(d, x)) for x in os.listdir(d) if x.endswith('.jpg')]
    for k in range(0, len(T), 60):  # סוף הקטע: המצלמה כבר התייצבה והאנימציה נגמרה
        ex = '+'.join(f'gte(t,{t:.2f})*(isnan(prev_t)+lt(prev_t,{t:.2f}))' for _, t in T[k:k + 60]); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-an', '-vf', f"select='{ex}'", '-fps_mode', 'vfr', '-q:v', '2', '-start_number', str(k + 1), os.path.join(d, '%03d.jpg')])
    N = len([x for x in os.listdir(d) if x.endswith('.jpg')]); sheets(d, N, os.path.join(out, 'sheets')); mm = lambda t: f'{int(t) // 60}:{int(t) % 60:02d}'
    return '\n'.join([f'וידאו: {N} תמונות, אחת לכל פעם שהשקף התחלף. סקירה: sheets/. קריאה: כל תמונה בגודל מלא. אותו שקף יכול להופיע פעמיים.', ''] + [f'- frames/{i:03d}.jpg  מוצג {mm(a)} עד {mm(b)}' for i, (a, b) in enumerate(T[:N], 1)])

def images(L, out):
    """צילומי מסך או צילומים של מסך: ממוספרים לפי שם הקובץ, מומרים ל-jpg כשאפשר"""
    d = os.path.join(out, 'pages'); os.makedirs(d, exist_ok=True); nat = lambda p: [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', os.path.basename(p))]; O = ['צילומים. סקירה: sheets/. קריאה: כל תמונה בגודל מלא. הסדר הוא לפי שמות הקבצים, לוודא מול מספרי השקפים.', '']
    for i, f in enumerate(sorted(L, key=nat), 1):
        t = os.path.join(d, f'{i:03d}.jpg'); ok = shutil.which('ffmpeg') and subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-frames:v', '1', '-q:v', '2', t]).returncode == 0
        if not ok:
            try: from PIL import Image, ImageOps; ImageOps.exif_transpose(Image.open(f)).convert('RGB').save(t, quality=93); ok = True
            except Exception: ok = False
        if not ok: t = os.path.join(d, f'{i:03d}' + os.path.splitext(f)[1].lower()); shutil.copy(f, t)
        O.append(f'- pages/{os.path.basename(t)}  ({os.path.basename(f)})' + ('' if ok or not f.lower().endswith('.heic') else '  לא הומר מ-HEIC. לבקש מהמשתמש JPG'))
    if shutil.which('ffmpeg'): sheets(d, len(L), os.path.join(out, 'sheets'))
    return '\n'.join(O)

def rtext(f):
    b = open(f, 'rb').read()
    for e in ('utf-8-sig', 'utf-16' if b[:2] in (b'\xff\xfe', b'\xfe\xff') else 'cp1255', 'latin-1'):
        try: return b.decode(e)
        except UnicodeDecodeError: pass

def main():
    a = argparse.ArgumentParser(); a.add_argument('files', nargs='+'); a.add_argument('-o', '--out', default='work'); a = a.parse_args(); os.makedirs(a.out, exist_ok=True); M, J = [], []
    IM = ('.png', '.jpg', '.jpeg', '.webp', '.heic', '.bmp', '.gif'); pics = [f for f in a.files if f.lower().endswith(IM)]
    for f in a.files:
        if not os.path.isfile(f): sys.exit(f'הקובץ לא נמצא: {f}')
        if not os.path.getsize(f): sys.exit(f'הקובץ ריק: {f}')
    if pics: d = images(pics, a.out); M.append('# מקור: צילומים\n\n' + d); J.append(dict(file='צילומים', image=True))
    for f in a.files:
        if f in pics: continue
        x = os.path.splitext(f)[1].lower(); M.append(f'# מקור: {os.path.basename(f)}\n')
        if x in ('.pptx', '.potx', '.ppsx'): d = pptx(f, a.out); M.append(md_pptx(d)); J.append(dict(file=f, slides=d))
        elif x in ('.xlsx', '.xlsm'): d = xlsx(f); J.append(dict(file=f, sheets=d)); M += [f"## גיליון: {s['name']}{' [מוסתר במקור]' if s['state'] else ''}\n\n{tbl(s['rows'])}\n" + (f"תאים ממוזגים: {', '.join(s['merged'][:40])}\n" if s['merged'] else '') + ('**גאנט, זוהה לפי תאים צבועים. צריך לוודא מול הקובץ.**\n' + '\n'.join(f"- שורה {b['row'] + 1}: from {b['a'] + 1} to {b['b']}: {' / '.join(b['lab'])}{': ' + b['t'] if b['t'] else ''}" for b in s['gantt']['bars']) + '\n' if s['gantt'] else 'יש בגיליון תאים צבועים. ייתכן שהצבע אומר משהו (גאנט, סטטוס), והוא לא מופיע בטקסט. לבקש צילום של הגיליון.\n' if colored(s) else '') for s in d]
        elif x == '.docx': d = docx(f); M.append(d); J.append(dict(file=f, text=d))
        elif x == '.pdf': d = pdf(f, a.out); M.append(d); J.append(dict(file=f, text=d))
        elif x in ('.csv', '.tsv'): r = list(csv.reader(rtext(f).splitlines(), delimiter='\t' if x == '.tsv' else ',')); M.append(tbl(r)); J.append(dict(file=f, rows=r))
        elif x in ('.txt', '.md'): d = rtext(f); M.append(d); J.append(dict(file=f, text=d))
        elif x in ('.mp4', '.mov', '.webm', '.mkv', '.avi', '.m4v'): d = video(f, a.out); M.append(d); J.append(dict(file=f, frames=d))
        else: print('לא יודע לקרוא', f, '. קבצים ישנים (ppt, xls, doc) צריך לשמור קודם בפורמט חדש')
    open(os.path.join(a.out, 'source.md'), 'w', encoding='utf-8').write('\n'.join(M)); json.dump(J, open(os.path.join(a.out, 'source.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    g = sum(1 for j in J for s in j.get('slides', []) if s['gantt']); print(os.path.join(a.out, 'source.md'), '%d תווים' % sum(map(len, M)), '| גאנטים שזוהו: %d' % g if g else '')
if __name__ == '__main__': main()
