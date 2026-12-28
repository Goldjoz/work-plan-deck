#!/usr/bin/env python3
"""מרכז קובצי הערות שחזרו מכמה אנשים לרשימה אחת לפי שקף, ומוציא את ההקלטות.

  python3 collect_notes.py *.zip -o notes/
  python3 collect_notes.py yossi.zip -o notes/ --transcript 1:yossi.txt    תמלול של הקלטה 1, שורות כמו "03:41 טקסט"

יוצר notes/notes.md, ולכל הקלטה קובץ קול ורשימה באיזה שקף היו בכל רגע.
"""
import argparse, json, os, re, sys, zipfile
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
mm = lambda t: '%d:%02d' % (int(t / 1000) // 60, int(t / 1000) % 60)
def at(log, t):
    c = None
    for x in log:
        if x.get('e') == 'slide' and x['t'] <= t + 400: c = x
    return c
def lines(f):
    out = []
    for l in open(f, encoding='utf-8-sig'):
        m = re.search(r'(?:(\d+):)?(\d{1,2}):(\d{2})(?:[.,]\d+)?', l[:40]); t = re.sub(r'\[cite.*?\]', '', re.sub(r'^[\s|*\[\(]*(?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d+)?[\s|*\]\)\-–:]*', '', l)).strip(' |\n')
        if t and not re.fullmatch(r'[:\-\s|]+', t): out.append(((int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3])) * 1000 if m else None, t))
    return out
def main():
    a = argparse.ArgumentParser(); a.add_argument('zips', nargs='+'); a.add_argument('-o', '--out', default='notes'); a.add_argument('--transcript', action='append', default=[], help='מספר הקלטה:קובץ'); a = a.parse_args(); os.makedirs(a.out, exist_ok=True); a.zips = [y for x in a.zips for y in (sorted(__import__('glob').glob(x)) if '*' in x else [x])]; by, L, rec, used = {}, [], [], []
    if a.transcript and len(a.zips) > 1: sys.exit('תמלול מצמידים לקובץ הערות אחד בכל פעם')
    tr = dict(x.split(':', 1) for x in a.transcript)
    for f in a.zips:
        z = zipfile.ZipFile(f); d = json.loads(z.read('notes.json')); who = d.get('name') or os.path.basename(f)
        for n in d['notes']:
            if n.get('text', '').strip(): by.setdefault((n['n'], n['title']), []).append((n.get('target') or n.get('detail') or '', n['text'].strip(), who, n.get('rec'), n.get('t')))
        for k in sorted({(i['n'], i['title']) for i in d.get('inks', [])}): by.setdefault(k, []).append(('', '(סימון בעט, בלי טקסט. צריך לשאול)', who, None, None))
        for r in d.get('recs', []):
            src = next((x for x in z.namelist() if x.startswith(f"recording-{r['id']}.")), None); base = re.sub(r'[\\/:*?"<>|]', '', who) + f" - הקלטה {r['id']}"; used = used + [base] if (base := base if base not in used else f'{base} ({used.count(base) + 1})') else used
            if src: open(os.path.join(a.out, base + os.path.splitext(src)[1]), 'wb').write(z.read(src))
            T = [f"{mm(x['t'])}  שקף {x['n']}: {x['title']}{' > ' + x['detail'] if x.get('detail') else ''}" if x['e'] == 'slide' else f"{mm(x['t'])}      {'לחץ על' if x['e'] == 'click' else 'הערה' if x['e'] == 'note' else 'ליד'}: {x.get('target') or x.get('no', '')}" for x in r['log']]; open(os.path.join(a.out, base + ' - איפה היו.txt'), 'w', encoding='utf-8').write('\n'.join(T)); rec.append(f"- {who}, הקלטה {r['id']}: {mm(r['dur'])} דקות, {'קובץ קול: ' + base + os.path.splitext(src)[1] if src else 'הקול חסר'}")
            if str(r['id']) in tr:
                X = lines(tr[str(r['id'])]); ts = [t for t, _ in X if t is not None]; ok = len(ts) > len(X) * .6
                if ok and max(ts) > r['dur'] * 1.03 + 3000: ok = False; print(f"אזהרה: התמלול מגיע ל-{mm(max(ts))} וההקלטה רק {mm(r['dur'])}. השעות בו לא נכונות ולא הסתמכתי עליהן. להצמיד לשקפים לפי התוכן ולפי 'איפה היו'")
                o, last = [], None
                for t, s in X:
                    c = at(r['log'], t) if ok and t is not None else None
                    if c and c['n'] != last: last = c['n']; o.append(f"\n## שקף {c['n']}: {c['title']}")
                    o.append(('- ' + (mm(t) + ' ' if ok and t is not None else '')) + s)
                open(os.path.join(a.out, base + ' - תמלול לפי שקפים.md'), 'w', encoding='utf-8').write('\n'.join(o))
    L.append(f'# הערות מ-{len(a.zips)} קבצים\n')
    for (n, t), v in sorted(by.items()): L.append(f'## שקף {n}: {t}'); L += [f"- **{w}**{f' (ליד: {g})' if g else ''}: {x}" for g, x, w, *_ in v]; L.append('')
    if rec: L += ['## הקלטות', *rec, '']
    open(os.path.join(a.out, 'notes.md'), 'w', encoding='utf-8').write('\n'.join(L)); print(os.path.join(a.out, 'notes.md'), sum(map(len, by.values())), 'הערות,', len(rec), 'הקלטות')
if __name__ == '__main__': main()
