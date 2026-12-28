#!/usr/bin/env python3
"""בודק את plan.json לפני הבנייה: מבנה, סכומים, ומספרים מול המקור.

  python3 check.py plan.json                          מבנה וסכומים
  python3 check.py plan.json --source work/source.md  וגם מה חסר ומה לא מופיע במקור
  python3 check.py plan.json --numbers numbers.md      מצילומים: השוואה לקריאה שנייה של המספרים

"שגיאה" = חייבים לתקן. "לבדוק" = מחליט אדם. אי אפשר לדעת מכאן אם המקור עצמו נכון.
"""
import argparse, json, os, re, sys
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); TYPES = {'list': 'items', 'tabs': 'tabs', 'gantt': 'groups', 'table': 'rows', 'cards': 'cards', 'groups': 'worlds', 'tiers': 'tiers', 'balance': 'columns', 'parts': 'rows', 'scenarios': 'scenarios', 'image': 'src', 'plate': 'title'}
arr = lambda x: [] if x is None else x if isinstance(x, list) else [x]
val = lambda c: c.get('v') if isinstance(c, dict) else c
def num(t):
    m = re.fullmatch(r'([-–−]?)([\d,]*\.?\d+)([-–]?)%?(?:מש["״]ח|מד["״]ס|K|M)?', re.sub(r'[\s*₪]', '', str(t if t is not None else '')))
    return None if not m else (-1 if m[1] or m[3] else 1) * float(m[2].replace(',', ''))
E, Q = [], []
def strings(o, key=None):
    if isinstance(o, dict):
        for k, v in o.items():
            if not k.startswith('_') and k not in ('src', 'id', 'icon', 'type', 'theme', 'topic', 'go', 'link', 'from', 'to', 'a', 'b', 'w', 'tier', 'series', 'label', 'brand', 'cols', 'tone'): yield from strings(v, k)
    elif isinstance(o, list):
        for x in o: yield from strings(x, key)
    elif isinstance(o, (str, int, float)) and not isinstance(o, bool): yield str(o)
def total(where, name, parts, tot):
    if '%' in str(tot): return  # אחוזים לא מסכמים
    p = [num(x) for x in parts if x not in (None, '')]; t = num(tot)
    if t is None or len(p) < 2 or any(x is None for x in p): return
    dec = max((len(str(x).split('.')[1]) if '.' in str(x) else 0) for x in map(str, [tot, *[y for y in parts if y not in (None, '')]])); s = sum(p); gap = abs(s - t)
    if gap > 1e-6: Q.append(f'{where}: סכום "{name}" הוא {round(s, 4):g}, וכתוב {tot}' + (' (ייתכן עיגול)' if dec and gap <= .5 * 10 ** -dec * len(p) + 1e-9 else ''))

def structure(P):
    m = P.get('meta') or {}
    if not m.get('title'): E.append('meta.title חסר')
    icons = set(json.load(open(os.path.join(HERE, '..', 'assets', 'src', 'icons.json')))); themes = json.load(open(os.path.join(HERE, '..', 'assets', 'src', 'themes.json')))
    if m.get('theme') and m['theme'] not in themes: E.append(f"סגנון לא מוכר: {m['theme']}. קיימים: {', '.join(themes)}")
    T = {t.get('id') or t.get('name') for t in arr(P.get('topics'))}; ids = Counter(); used = Counter(); gs = Counter(); PR0 = arr((P.get('timeline') or {}).get('periods')); allids = {s.get('id') for c in arr(P.get('chapters')) for s in arr(c.get('slides'))}
    if not arr(P.get('chapters')): E.append('אין פרקים (chapters)')
    def link(w, x):
        if x and x not in T and x not in allids: E.append(f'{w}: קישור ליעד שלא קיים: {x}')
    for c in arr(P.get('chapters')):
        for x in arr(c.get('_todo')): Q.append(f"פרק \"{c.get('title')}\": נשאר מהטיוטה ולא שובץ: {str(x)[:110]}")
        if not arr(c.get('slides')): Q.append(f"פרק בלי שקפים: {c.get('title')}")
        for i, s in enumerate(arr(c.get('slides')), 1):
            w = f"פרק \"{c.get('title')}\", שקף {i} ({s.get('title') or 'בלי כותרת'})"; t = s.get('type')
            if t not in TYPES: E.append(f'{w}: סוג לא מוכר: {t}'); continue
            if not s.get('title'): E.append(f'{w}: חסרה כותרת')
            if not s.get(TYPES[t]): E.append(f'{w}: חסר {TYPES[t]}'); continue
            if s.get('id'): ids[s['id']] += 1
            if s.get('topic'):
                used[s['topic']] += 1
                if s['topic'] not in T: E.append(f"{w}: הנושא \"{s['topic']}\" לא מוגדר ב-topics")
            if s.get('icon') and re.sub(r'(?<=[a-z])(?=[A-Z])', '-', s['icon'].removeprefix('Tb')).lower() not in icons: Q.append(f"{w}: אייקון לא קיים: {s['icon']} (ייבחר אחר)")
            if t == 'list' and len(s['items']) > 10: Q.append(f"{w}: {len(s['items'])} פריטים. מעל 10 הכתב קטן, כדאי לחלק")
            if t == 'tiers': [link(w, x.get('topic') or x.get('link')) for q in s['tiers'] for x in arr(q.get('items'))]
            if t == 'gantt':
                PR = arr(s.get('periods')) or PR0; N = len(PR); names = [p if isinstance(p, str) else p.get('name') for p in PR] + [p.get('short') for p in PR if isinstance(p, dict)]; gs[s.get('topic')] += not s.get('hidden'); L = 0
                if not N: E.append(f'{w}: אין תקופות (periods) בשקף או ב-timeline'); continue
                for g in s['groups']:
                    for r in arr(g.get('rows')):
                        lanes = [r] if isinstance(r, list) else r.get('lanes') or [arr(r.get('bars') or ([r] if r.get('t') else []))]
                        for ln in lanes:
                            L += 1; sp = []
                            for b in ln:
                                n = b.get('t') or b.get('name')
                                if not n: E.append(f"{w}: פס בלי טקסט בנושא {g.get('name')}"); continue
                                for k in ('from', 'to'):
                                    if isinstance(b.get(k), str) and b[k] not in names: E.append(f'{w}: תקופה לא מוכרת "{b[k]}" בפס "{n}"')
                                if any(isinstance(b.get(k), float) and b[k] != int(b[k]) for k in ('from', 'to')): E.append(f'{w}: בפס "{n}" יש שבר ב-from/to. לחצי תקופה משתמשים ב-a/b (נספר מ-0)')
                                ix = lambda x: x if isinstance(x, (int, float)) else names.index(x) % N + 1 if x in names else None
                                a = b['a'] if b.get('a') is not None else (ix(b.get('from')) or 0) - 1; z = b['b'] if b.get('b') is not None else ix(b['to']) if b.get('to') is not None else a + 1
                                if a is None or a < 0: E.append(f'{w}: לפס "{n}" חסרה התחלה (from)'); continue
                                if a >= N or (z or 0) > N + .01 and not b.get('open'): Q.append(f'{w}: הפס "{n}" יוצא מהתקופות (מוצג כנמשך)')
                                if z is not None and z <= a: E.append(f'{w}: הפס "{n}" מסתיים לפני שהתחיל')
                                sp.append((a, N + 1 if b.get('open') else z or a + 1, n))
                                if len(n) > 75: Q.append(f'{w}: טקסט ארוך בפס: {n[:50]}…')
                            sp.sort()
                            for p, q in zip(sp, sp[1:]):
                                if q[0] < p[1] - .02: E.append(f'{w}: שני פסים חופפים באותה שורה: "{p[2]}" ו"{q[2]}". להעביר אחד לשורה נפרדת')
                if L > 20: Q.append(f'{w}: {L} שורות בגאנט. מעל 20 הכתב קטן, כדאי לחלק לשני שקפים')
            if t == 'table':
                C = [x if isinstance(x, str) else x.get('h') for x in arr(s.get('columns'))]
                if not C: E.append(f'{w}: חסר columns'); continue
                for j, r in enumerate(s['rows'], 1):
                    if len(r) != len(C): E.append(f'{w}: בשורה {j} יש {len(r)} תאים ובכותרת {len(C)}')
                if not s.get('total') and len(s['rows']) > 2 and s['rows'][-1] and re.match(r'\s*(סה.{0,2}כ|total)', str(val(s['rows'][-1][0])), re.I): Q.append(f'{w}: שורת הסיכום כתובה ב-rows. להעביר ל-total, אחרת היא לא תודגש ולא תיבדק')
                k = next((k for k in range(len(C) - 1, 1, -1) if re.match(r'\s*(סה.{0,2}כ|total)', str(C[k] or ''), re.I)), None)
                if k and k >= 3 and not re.search('פער|הפרש|מקור', ' '.join(map(str, C[1:k]))):
                    for r in s['rows'] + ([s['total']] if s.get('total') else []):
                        if len(r) > k: total(w, f'השורה "{val(r[0])}"', [val(x) for x in r[1:k]], val(r[k]))
                if s.get('total'):
                    for k, h in enumerate(C):
                        if k and k < len(s['total']): total(w, h, [val(r[k]) if k < len(r) else None for r in s['rows']], val(s['total'][k]))
            if t == 'balance':
                for q in s['columns']:
                    if q.get('total'):
                        for k, v in enumerate(arr(q['total'].get('v'))): total(w, f"{q.get('title')} {arr(q.get('heads'))[k] if k < len(arr(q.get('heads'))) else ''}", [arr(x.get('v'))[k] if k < len(arr(x.get('v'))) else None for x in arr(q.get('rows'))], v)
            if t == 'parts':
                for r in s['rows']:
                    for x in arr(r.get('items')):
                        if x.get('total') is not None: total(w, x.get('name'), arr(x.get('v')), x['total'])
                        else: Q.append(f"{w}: ל-{x.get('name')} אין total. אם במקור כתוב סכום, להוסיף אותו; אם לא, המצגת לא תציג סכום")
                if s.get('total'): total(w, 'הרכיבים', [p.get('v') for p in arr(s.get('parts'))], s['total'].get('v'))
                for k, p in enumerate(arr(s.get('parts'))): total(w, p.get('k'), [arr(x.get('v'))[k] if k < len(arr(x.get('v'))) else None for r in s['rows'] for x in arr(r.get('items'))], p.get('v'))
            if t == 'scenarios':
                for x in s['scenarios']:
                    if x.get('total') is not None: total(w, x.get('name'), [p.get('v') for p in arr(x.get('parts'))], x['total'])
            for x in arr(s.get('_todo')): Q.append(f'{w}: נשאר מהטיוטה ולא שובץ: {str(x)[:110]}')
            if t == 'groups':
                n = sum(x.get('count', 1) for q in s['worlds'] for g in arr(q.get('groups')) for x in arr(g.get('items'))); tt = [num(x.get('v')) for x in arr(s.get('totals'))]
                if tt and None not in tt and n not in (tt[0], sum(tt)): Q.append(f'{w}: נספרו {n} פריטים, ובסיכומים כתוב {", ".join("%g" % x for x in tt)}')
    for i, n in ids.items():
        if n > 1: E.append(f'מזהה שקף כפול: {i}')
    linked = set(re.findall(r'"topic": "(.*?)"', json.dumps(P.get('chapters'), ensure_ascii=False)))
    for t in T - set(used) - linked: Q.append(f'נושא שמוגדר ואין לו שקף: {t}')
    for t, n in gs.items():
        if n > 2 and t: Q.append(f'לנושא {t} יש {n} שקפי גאנט. כדאי לשאול אם להסתיר חלק (hidden)')

def coverage(P, f):
    src = open(f, encoding='utf-8').read(); src = re.sub(r'^(הערות דובר:.*|## גיליון:.*|תאים ממוזגים:.*|יש בגיליון תאים צבועים.*|- שורה \d+: from .*)$', '', src, flags=re.M); src = re.sub(r'^## (?:שקף|גיליון)[^\n]*\[מוסתר במקור\].*?(?=^## |\Z)', '', src, flags=re.M | re.S); C = Counter(l.strip() for l in src.split('\n')); rep = {l for l, n in C.items() if n > 3 and not l.startswith(('|', '#'))}; src = '\n'.join(l for l in src.split('\n') if l.strip() not in rep and not re.fullmatch(r'[-\s]*\d{1,3}\s*', l)); where = {}; at = ''
    for l in src.split('\n'):
        m = re.match(r'## ((?:שקף|עמוד) \d+|גיליון: .*)', l); at = m.group(1) if m else at
        for x in re.findall(r'(?<![\d.])\d[\d,]*(?:\.\d+)?', re.sub(r'^## .*?:', '', l)): where.setdefault(re.sub(r'\.0+$', '', x.replace(',', '')), at)
    src = re.sub(r'^\*\*גאנט.*?למאוחר.*?: (.*)$', lambda m: '- ' + re.sub(r'(^|, )\d+=', r'\1', m.group(1)), src, flags=re.M); src = re.sub(r'^- שורה y=.*?: (?:from|a) .*?: ', '- ', src, flags=re.M); src = re.sub(r'^(\*\*גאנט.*|תמונות.*|# מקור.*|## (שקף|עמוד) \d+:?|.*(?:frames|images|pages)/.*|(?:וידאו|הווידאו|משך).*|\(טבלה שמצוירת.*|נושאים בצד.*?: )', '', src, flags=re.M); pl = '\n'.join(strings(P))
    N = lambda t: Counter(re.sub(r'\.0+$', '', x.replace(',', '')) for x in re.findall(r'(?<![\d.])\d[\d,]*(?:\.\d+)?', t)); a, b = N(src), N(pl)
    new = [x for x in b if x not in a]; gone = [x for x in a if x not in b]
    if new: Q.append('מספרים שמופיעים בתוכנית ולא במקור (לוודא שלא נקראו לא נכון, ושלא חישבנו אותם לבד): ' + ', '.join(sorted(new, key=lambda x: float(x))[:60]))
    if gone: Q.append('מספרים מהמקור שלא נמצאים בתוכנית: ' + ', '.join(f'{x} ({where[x]})' if where.get(x) else x for x in sorted(gone, key=lambda x: float(x))[:80]))
    nz = lambda t: re.sub(r'[^א-תA-Za-z0-9]+', '', t); P_ = nz(pl); miss = []
    for l in re.split(r'[\n|]', src):
        l = re.sub(r'^[\s\-#*•]+', '', l).strip(); z = nz(l)
        if len(z) < 8 or z in P_: continue
        w = [nz(x) for x in l.split() if len(nz(x)) > 2]; r = sum(x in P_ for x in w) / max(1, len(w))
        if r < .75: miss.append((r, l))
    if miss: Q.append(f'טקסט במקור שלא נמצא בתוכנית ({len(miss)} קטעים):\n      ' + '\n      '.join(x[1][:130] for x in sorted(miss)[:40]))

def second(P, f):
    """קריאה שנייה של צילומים, שורה מול שורה (הפורמט ב-references/photos-and-video.md):
    012: 14.2 9.8 24            מספרים, שורה לכל שורה בטבלה
    013 פתיחת שנה: 1-2 3-3 4-4+  גאנט: פסים של נושא אחד, + = נמשך, 0~1.5 = גבולות של חצי תקופה"""
    NUM = r'(?<![\d.])\d[\d,]*(?:\.\d+)?'; N = lambda t: [re.sub(r'\.0+$', '', x.replace(',', '')) for x in re.findall(NUM, t)]; nz = lambda t: re.sub(r'[^א-תA-Za-z0-9]+', '', t or ''); A = {}; G = {}
    for l in open(f, encoding='utf-8'):
        m = re.match(r'\s*[-*]?\s*(?:[\w/]+/)?0*(\d+)(?:\.jpg)?\s*([^:\d][^:]*)?:(.*)', l)
        if not m: continue
        k, name, t = m.group(1), (m.group(2) or '').strip(), m.group(3); br = re.findall(r'(\d+(?:\.\d+)?)([-~])(\d+(?:\.\d+)?)(\+?)', t)
        if name and br: G.setdefault(k, {}).setdefault(nz(name), []).extend((float(a) - (c == '-'), float(b), o == '+') for a, c, b, o in br)
        else: A.setdefault(k, []).append(N(t))
    used = set()
    for c in arr(P.get('chapters')):
        for s in arr(c.get('slides')):
            K = [re.sub(r'\.jpg$', '', str(x).split('/')[-1]).lstrip('0') for x in arr(s.get('_src'))]; w = f"צילום {'+'.join(K)} ({s.get('title')})"; Z = '. לפתוח את התמונה מוגדלת ולהכריע'
            if not K: Q.append(f"לשקף \"{s.get('title')}\" אין _src, ולכן לא הושווה לקריאה השנייה"); continue
            used |= set(K); q = {k: v for k, v in s.items() if k not in ('num', 'periods', 'tail', 'title', 'sub', 'tab', 'columns', 'heads')}; mine = N('\n'.join(strings(q)))
            if s.get('type') == 'groups': mine += ['1'] * sum(1 for x in arr(s.get('worlds')) for g in arr(x.get('groups')) for i in arr(g.get('items')) if 'count' not in i)
            rows = [r for k in K for r in A.get(k, [])]; a, b = Counter(x for r in rows for x in r), Counter(mine)
            if not rows and mine: Q.append(f'{w}: יש מספרים, ואין שורה בקריאה השנייה')
            elif a != b: Q.append(f'{w}: ' + '; '.join(filter(None, [a - b and 'בקריאה השנייה ולא בתוכנית: ' + ', '.join((a - b).elements()), b - a and 'בתוכנית ולא בקריאה השנייה: ' + ', '.join((b - a).elements())])) + Z)
            elif s.get('type') == 'table':
                R = [N('\n'.join(str(val(x)) for x in r if val(x) is not None)) for r in s['rows'] + ([s['total']] if s.get('total') else [])]; R = [r for r in R if r]
                for r in R:
                    if r not in rows: Q.append(f"{w}: אותם מספרים, אבל לא באותה שורה או באותו סדר: {' '.join(r)}{Z}")
            if s.get('type') == 'gantt':
                H = {k: v for x in K for k, v in G.get(x, {}).items()}
                for g in s['groups']:
                    B = []
                    for r in arr(g.get('rows')):
                        for ln in [r] if isinstance(r, list) else r.get('lanes') or [arr(r.get('bars'))]:
                            for x in ln:
                                fr, to = x.get('from'), x.get('to')
                                if x.get('a') is not None or isinstance(fr, (int, float)): B.append((float(x['a'] if x.get('a') is not None else fr - 1), float(x['b'] if x.get('b') is not None else to if isinstance(to, (int, float)) else (fr or x.get('a', 0) + 1)), bool(x.get('open'))))
                    h = H.get(nz(g.get('name')))
                    if h is None: Q.append(f"{w}: הפסים של \"{g.get('name')}\" לא נקראו פעם שנייה"); continue
                    sh = lambda L: ' '.join(('%g-%g' % (a + 1, b) if a == int(a) and b == int(b) else '%g~%g' % (a, b)) + ('+' if o else '') for a, b, o in sorted(L))
                    if sorted(h) != sorted(B): Q.append(f"{w}, {g.get('name')}: בקריאה השנייה {sh(h)}, בתוכנית {sh(B)}{Z}")
    miss = [k for k in {**A, **G} if k not in used]
    if miss: Q.append('צילומים שנקראו ואין להם שקף בתוכנית: ' + ', '.join(miss))

def main():
    a = argparse.ArgumentParser(); a.add_argument('plan'); a.add_argument('--source'); a.add_argument('--numbers', help='קריאה שנייה של המספרים מצילומים'); a = a.parse_args()
    try: P = json.load(open(a.plan, encoding='utf-8'))
    except json.JSONDecodeError as e: sys.exit(f'שגיאה: הקובץ אינו JSON תקין, שורה {e.lineno}: {e.msg}')
    structure(P)
    if a.source: coverage(P, a.source)
    if a.numbers: second(P, a.numbers)
    for x in E: print('שגיאה:', x)
    for x in Q: print('לבדוק:', x)
    n = sum(len(arr(c.get('slides'))) for c in arr(P.get('chapters'))); print(f'{n} שקפי תוכן, {len(E)} שגיאות, {len(Q)} דברים לבדיקה'); sys.exit(1 if E else 0)
if __name__ == '__main__': main()
