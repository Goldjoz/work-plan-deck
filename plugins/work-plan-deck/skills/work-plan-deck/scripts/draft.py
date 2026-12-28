#!/usr/bin/env python3
"""טיוטה ראשונה של plan.json מתוך מה ש-extract.py קרא. חוסך הקלדה מחדש של פסי גאנט וטבלאות, וכך גם טעויות.

  python3 draft.py work/source.json -o plan.json

זו טיוטה: הפסים, הטבלאות והטקסטים במקומם, אבל נושאים, סוגי שקפים, אייקונים וקישורים עוד לא. מה שלא שובץ מחכה ב-_todo של כל שקף.
"""
import argparse, json, os, re, sys
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TOT = re.compile(r'^\s*(סה.{0,2}כ|סך|total)', re.I)
def split(t):
    """'כותרת – פירוט' או 'כותרת: פירוט' באותן מילים"""
    t = re.sub(r'\s+', ' ', t).strip(' •\t'); m = re.match(r'^(.{3,70}?)(?:\s+[–—-]\s+|:\s+)(.{12,})$', t); return dict(h=m.group(1), d=m.group(2)) if m else t
def pairs(tx):
    """כותרת מודגשת ומתחתיה פירוט (באותה תיבה או בתיבה צמודה) הופכות לפריט אחד"""
    L = []
    for e in tx:
        for i, (t, b, z) in enumerate(e.get('pp') or [[x, False, 0] for x in e['t'].split('\n') if x.strip()]): L.append((t, b, z, e['r'] or [0, 0, 0, 0], i))
    out = []; i = 0
    while i < len(L):
        t, b, z, r, _ = L[i]; j = None
        for k in range(i + 1, min(i + 12, len(L))):
            u, b2, z2, q, n2 = L[k]
            if not (b and not b2 or z > z2 > 0) or len(t) > 110: continue
            if (r == q and k == i + 1) or (r != q and n2 == 0 and abs(r[0] + r[2] - q[0] - q[2]) < 350000 and -120000 < q[1] - r[1] - r[3] < 260000): j = k; break
        if j is not None: out.append(dict(h=t.strip(' :–-'), d=L[j][0])); L.pop(j)
        else: out.append(split(t))
        i += 1
    return out
def table(rows, title, rtl=True):
    R = [[str(c or '').replace('\n', ' ').strip() for c in r] for r in rows]; R = [r for r in R if any(r)]
    if len(R) < 2: return None
    n = max(map(len, R)); R = [r + [''] * (n - len(r)) for r in R]; keep = [i for i in range(n) if any(r[i] for r in R)]; R = [[r[i] for i in keep] for r in R]
    if not rtl: R = [r[::-1] for r in R]
    s = dict(type='table', title=title, columns=R[0], rows=R[1:])
    if len(R) > 3 and any(TOT.match(c) for c in R[-1][:2]): s['total'] = s['rows'].pop()
    return s
def gantt(s):
    g = s['gantt']; B = sorted(g['bars'], key=lambda b: (b['y'], b['a'])); L = g['labels']; xs = sorted({l['x'] for l in L}); desc = []
    if len(xs) > 1:  # שתי עמודות בצד: החיצונית היא הנושא, הפנימית תיאור
        cut = max(zip(xs, xs[1:]), key=lambda p: p[1] - p[0]); out = [l for l in L if l['x'] >= cut[1]]; inn = [l for l in L if l['x'] <= cut[0]]
        if cut[1] - cut[0] > 600000 and len(out) >= 1 and len(inn) >= len(out): L, desc = out, inn
    lanes = []
    for b in B:
        q = next((l for l in lanes if abs(l[0]['y'] - b['y']) < max(90000, .45 * min(l[0].get('h', 0), b.get('h', 0))) and all(b['a'] >= c['b'] - .02 or b['b'] <= c['a'] + .02 for c in l)), None); q.append(b) if q else lanes.append([b])
    near = lambda M, y: min(range(len(M)), key=lambda i: 0 if M[i]['top'] <= y <= M[i]['top'] + M[i]['h'] else abs(M[i]['y'] - y)) if M else None
    G = [dict(name=l['t'], rows=[]) for l in L] or [dict(name=s['title'], rows=[])]; D = {}
    for l in lanes:
        y = sum(b['y'] for b in l) / len(l); i = near(L, y) or 0; N = len(g['periods']); row = []
        for b in sorted(l, key=lambda b: b['a']):
            op = b['open'] or b['b'] > N + .1; e = min(b['b'], N); o = dict(t=b['t'], a=b['a'], b=e)
            if b['a'] == int(b['a']) and e == int(e): o = {'t': b['t'], 'from': int(b['a']) + 1, 'to': int(e)}
            if op: o['open'] = True
            row.append(o)
        if desc:
            j = near(desc, y); k = (i, j)
            if k in D: D[k]['lanes'].append(row)
            else: D[k] = dict(desc=desc[j]['t'], lanes=[row]); G[i]['rows'].append(D[k])
        else: G[i]['rows'].append(row)
    r = dict(type='gantt', title=s['title'], periods=g['periods'], **({'tail': g['tail']} if g.get('tail') else {}), groups=[x for x in G if x['rows']]); em = [x['name'] for x in G if not x['rows']]
    return r, {b['t'] for b in B} | {l['t'] for l in g['labels']} | set(g['periods']) | {g.get('tail')}, em
def slides(S, meta, keep_hidden=False):
    C, cur = [], None; from collections import Counter
    rep = Counter(x for s in S for x in {e['t'] for e in s['E'] if e['k'] == 's' and e['t']}); rep = {t for t, n in rep.items() if len(S) > 6 and n > max(3, len(S) * .25)}; low = Counter(x for s in S for x in {e['t'] for e in s['E'] if e['k'] == 's' and e['t'] and e['r'] and e['r'][1] > 6150000 and len(e['t']) < 60}); rep |= {t for t, n in low.items() if n > 1}
    body = lambda s: [e for e in s['E'] if e['k'] == 's' and e['t'] and '‹#›' not in e['t'] and e['t'] not in rep and not re.fullmatch(r'\d{1,3}', e['t'].strip()) and e['t'].replace('\n', ' ') != s['title'] and e.get('ph') not in ('sldNum', 'ftr', 'dt')]
    bare = lambda s: not s['gantt'] and not s['notes'] and not any(e['k'] in 'tc' for e in s['E']) and sum(len(e['t']) for e in body(s)) < 70
    sub = Counter(e['t'] for s in S if bare(s) for e in body(s)); sub = {t for t, n in sub.items() if n > 1}  # כתובית שחוזרת בשקפי פתיחה
    def ch(t):
        nonlocal cur; cur = dict(title=t, slides=[]); C.append(cur)
    for s in S:
        E = s['E']; tx = body(s); tb = [e for e in E if e['k'] == 't']; out = []; todo = []
        if s['hidden'] and not keep_hidden: print(f"שקף {s['n']} ({s['title']}) מוסתר במקור ולא נכנס. להכניס: --hidden"); continue
        if s is S[0] and bare(s):
            for t in [x.strip() for e in tx for x in e['t'].split('\n') if x.strip()]:
                k = 'date' if not meta['date'] and re.search(r'(?:19|20)\d\d|\d{1,2}[./]\d', t) and len(t) < 40 and not re.search(r'[-–]\s*20\d\d', t) else 'subtitle' if not meta['subtitle'] else 'org' if not meta['org'] else None
                if k: meta[k] = t
                else: print(f'טקסט בשער שלא שובץ: {t}')
            meta['title'] = meta['title'] or s['title']; continue
        if bare(s) and all(e['t'] in sub for e in tx) and not s['images']: ch(s['title']); continue
        if not tx and not tb and not s['gantt'] and s['images'] and not any(e['k'] == 'c' for e in E): print(f"שקף {s['n']} ({s['title']}): רק תמונה ({', '.join(s['images'][:3])}). לקרוא אותה, או להכניס כ-image")
        if not cur: ch('פתיחה')
        used = {cur['title']}; tx = [e for e in tx if e['t'].replace('\n', ' ') != cur['title']]
        if s['gantt']:
            s['gantt']['bars'] = [b for b in s['gantt']['bars'] if b['t'] not in {t.replace('\n', ' ') for t in rep}]; r, used, em = gantt(s); out.append(r); todo += [f'נושא בצד בלי פסים: {x}' for x in em]
        for e in tb:
            r = table(e['rows'], s['title'], e['rtl']); r and out.append(r)
        tx = [e for e in tx if e['t'].replace('\n', ' ') not in used]; tx.sort(key=lambda e: (round((e['r'] or [0, 0])[1] / 250000), -(e['r'] or [0])[0])); ln = [x.strip() for e in tx for x in e['t'].split('\n') if x.strip()]
        if out: todo += ln
        elif ln: out.append(dict(type='list', title=s['title'], items=pairs(tx)))
        for e in E:
            if e['k'] == 'c' and e['series'] and e['series'][0]['cat']:
                Z = e['series']; out.append(dict(type='table', title=s['title'], columns=['', *[z['name'] for z in Z]], rows=[[c, *[z['val'][i] if i < len(z['val']) else '' for z in Z]] for i, c in enumerate(Z[0]['cat'])], chart=dict(type='bar', label=0, series=list(range(1, len(Z) + 1)))))
        for i, r in enumerate(out):
            r['_src'] = s['n']
            if r['type'] == 'gantt':  # "דרישה: 7.4 | מקורות: 6.3" מתחת לגאנט
                for t in list(todo):
                    q = [re.match(r'\s*(.{2,40}?)\s*:\s*([-\d.,%]+)\s*$', x) for x in re.split(r'\s*\|\s*|\s{3,}', t)]
                    if len(q) > 1 and all(q): r['metrics'] = r.get('metrics', []) + [dict(k=m.group(1), v=m.group(2)) for m in q]; todo.remove(t)
            if s['hidden']: r['hidden'] = True
            if i == 0 and todo: r['_todo'] = todo
            if i == 0 and s['notes']: r['_notes'] = s['notes']
        cur['slides'] += out
    return [c for c in C if c['slides']]
def text(t):
    """docx, pdf, md: כותרות הופכות לפרקים ולשקפים, רשימות וטבלאות לתוכן"""
    C = []; cur = None; sl = None; T = []
    def flush():
        nonlocal T
        if T and cur is not None:
            r = table([[c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', x.strip().strip('|'))] for x in T if not re.match(r'^\|[\s\-|:]+\|$', x)], (sl or cur)['title']); r and cur['slides'].append(r)
        T = []
    for x in t.split('\n'):
        if x.startswith('|'):
            if cur is None: cur = dict(title='התוכנית', slides=[]); C.append(cur)
            T.append(x); continue
        flush(); m = re.match(r'^(#+)\s+(.*)', x); x = x.strip()
        if m:
            if len(m.group(1)) <= 2 or cur is None: cur = dict(title=m.group(2), slides=[]); C.append(cur); sl = None
            else: sl = dict(type='list', title=m.group(2), items=[]); cur['slides'].append(sl)
        elif x:
            if cur is None: cur = dict(title='התוכנית', slides=[]); C.append(cur)
            if sl is None: sl = dict(type='list', title=cur['title'], items=[]); cur['slides'].append(sl)
            sl['items'].append(split(re.sub(r'^[-*•]\s*', '', x)))
    flush()
    for c in C: c['slides'] = [s for s in c['slides'] if s.get('items') or s.get('rows')]
    return [c for c in C if c['slides']]
def main():
    a = argparse.ArgumentParser(); a.add_argument('source'); a.add_argument('-o', '--out', default='plan.json'); a.add_argument('--hidden', action='store_true', help='להכניס גם מה שמוסתר במקור'); a = a.parse_args(); C = []; meta = dict(title='', subtitle='', org='', date='', year='', topicWord='נושא', topicPlural='הנושאים')
    if os.path.exists(a.out): sys.exit(f'{a.out} כבר קיים. לבחור שם אחר כדי לא לדרוס עבודה')
    for j in json.load(open(a.source, encoding='utf-8')):
        if j.get('slides'):
            C += slides(j['slides'], meta, a.hidden); meta['title'] = meta['title'] or j['slides'][0]['title']
        elif j.get('sheets'):
            nm = os.path.splitext(os.path.basename(j['file']))[0]; meta['title'] = meta['title'] or nm; L = []
            for q in j['sheets']:
                if q['state'] and not a.hidden: print(f"גיליון {q['name']} מוסתר במקור ולא נכנס. להכניס: --hidden"); continue
                g = q.get('gantt')
                if g:
                    G = {}
                    for b in g['bars']:
                        lab = b['lab']; grp = lab[0] if len(lab) > 1 else q['name']; G.setdefault(grp, {}).setdefault(b['row'], []).append({'t': b['t'] or lab[-1] or '[?]', 'from': b['a'] + 1, 'to': b['b']})
                    L.append(dict(type='gantt', title=q['name'], periods=g['periods'], groups=[dict(name=k, rows=list(v.values())) for k, v in G.items()], _todo=['גאנט שנקרא מצבעי תאים. להשוות לקובץ']))
                else:
                    r = table(q['rows'], q['name'])
                    if r: L.append(r)
            if L: C.append(dict(title=nm, slides=L))
        elif j.get('rows'): r = table(j['rows'], os.path.splitext(os.path.basename(j['file']))[0]); C += [dict(title=r['title'], slides=[r])] if r else []; meta['title'] = meta['title'] or (r or {}).get('title', '')
        elif isinstance(j.get('text'), str): C += text(j['text']); meta['title'] = meta['title'] or os.path.splitext(os.path.basename(j['file']))[0]
    if not C: sys.exit('אין מה לבנות ממנו טיוטה (צילומים או וידאו?). לכתוב את plan.json ידנית לפי references/plan-format.md')
    per = {}
    for c in C:
        for s in c['slides']:
            if s.get('periods'): k = json.dumps(s['periods'], ensure_ascii=False); per[k] = per.get(k, 0) + 1
    P = dict(meta=meta, timeline=dict(periods=json.loads(max(per, key=per.get))) if per else {}, topics=[], chapters=C)
    for c in C:
        for s in c['slides']:
            if s.get('periods') == P['timeline'].get('periods'):
                s.pop('periods', None)
                if s.get('tail') and P['timeline'].setdefault('tail', s['tail']) == s['tail']: s.pop('tail')
    json.dump(P, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); S = [s for c in C for s in c['slides']]; K = {}
    for s in S: K[s['type']] = K.get(s['type'], 0) + 1
    print(f"{a.out}: {len(C)} פרקים, {len(S)} שקפים ({', '.join(f'{v} {k}' for k, v in K.items())}), {sum(len(s.get('_todo', [])) for s in S)} קטעים שלא שובצו"); print('פרקים: ' + ' | '.join(f"{c['title']} ({len(c['slides'])})" for c in C)[:1500])
if __name__ == '__main__': main()
