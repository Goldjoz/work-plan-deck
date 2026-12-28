#!/usr/bin/env python3
"""בונה מצגת HTML אחת, שעובדת בלי אינטרנט, מקובץ plan.json. ספריות סטנדרטיות בלבד.

  python3 build.py plan.json -o deck.html            מצגת
  python3 build.py plan.json -o notes.html --review  אותה מצגת עם סרגל הערות והקלטה
  python3 build.py --builder -o builder.html         דף בנייה לדפדפן (כשאין הרצת קוד)
"""
import argparse, base64, json, mimetypes, os, re, sys
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, '..', 'assets', 'src')
rd = lambda n: open(os.path.join(SRC, n), encoding='utf-8').read()
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')

def inline_images(o, base, miss):
    """מחליף נתיב תמונה בקובץ המוטמע עצמו, כדי שהמצגת תישאר קובץ אחד"""
    if isinstance(o, dict): return {k: (img(v, base, miss) if k == 'src' and isinstance(v, str) else inline_images(v, base, miss)) for k, v in o.items()}
    if isinstance(o, list): return [inline_images(x, base, miss) for x in o]
    return o

def img(p, base, miss):
    if p.startswith('data:'): return p
    f = p if os.path.isabs(p) else os.path.join(base, p)
    if not os.path.isfile(f): miss.append(p); return ''
    return 'data:%s;base64,%s' % (mimetypes.guess_type(f)[0] or 'image/png', b64(f))

def clean(o):
    """שדות עבודה (_todo, _notes, _src) לא יוצאים למצגת: יכולות להיות בהם הערות מציג"""
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if not k.startswith('_')}
    return [clean(x) for x in o] if isinstance(o, list) else o

def heb(o, key=None):
    """גרש וגרשיים עבריים במקום סימני אינץ'. שום מילה לא משתנה"""
    if isinstance(o, str):
        if key in ('src', 'id', 'topic', 'icon', 'type', 'go', 'link', 'theme'): return o
        o = re.sub(r'(?<=[א-ת])"(?=[א-ת])', '״', o); return re.sub(r"(?<=[א-ת])'(?![א-ת])", '׳', o)
    if isinstance(o, list): return [heb(x, key) for x in o]
    if isinstance(o, dict): return {k: heb(v, k) for k, v in o.items()}
    return o

def shell_html():
    f = "@font-face{font-family:NSH;src:url(data:font/woff2;base64,%s) format('woff2');font-weight:100 900;font-stretch:62.5%% 100%%;unicode-range:%s}"
    fonts = f % (b64(os.path.join(SRC, 'font-latin.woff2')), 'U+0000-00FF,U+2013-2014,U+2018-201E,U+2022,U+2026,U+20AC,U+2212') + f % (b64(os.path.join(SRC, 'font-hebrew.woff2')), 'U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F')
    cover = 'data:image/jpeg;base64,' + b64(os.path.join(SRC, 'cover.jpg'))
    themes = json.loads(rd('themes.json').replace('COVERBG', cover)); engine = rd('engine.js').replace('/*MORE*/', rd('shell.js'))
    return ('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>/*TITLE*/</title><style>'
            + fonts + rd('style.css') + '/*XCSS*/</style></head><body><script>window.PLAN=/*PLAN*/null;window.THEMES=' + js(themes) + ';window.ICONS=' + js(json.loads(rd('icons.json')))
            + ';/*XJS*/</script><script>' + engine.replace('</script', '<\\/script') + '</script></body></html>')

def make(plan, review=False, tpl=None):
    t = tpl or shell_html(); m = plan.get('meta', {})
    title = re.sub(r'[<>&]', ' ', m.get('title', 'תוכנית עבודה') + (' – הערות' if review else ''))
    t = t.replace('/*TITLE*/', title, 1).replace('/*PLAN*/null', js(plan), 1)
    if review: t = t.replace('/*XCSS*/', rd('review.css'), 1).replace('/*XJS*/', rd('review.js').replace('</script', '<\\/script'), 1)
    return t

def main():
    a = argparse.ArgumentParser(); a.add_argument('plan', nargs='?'); a.add_argument('-o', '--out'); a.add_argument('--review', action='store_true'); a.add_argument('--builder', action='store_true'); a.add_argument('--theme'); a.add_argument('--keep-quotes', action='store_true'); a = a.parse_args()
    if a.builder:
        out = a.out or 'builder.html'
        h = rd('builder.html').replace('/*ENGINE*/null', js(shell_html()), 1).replace('/*RCSS*/null', js(rd('review.css')), 1).replace('/*RJS*/null', js(rd('review.js')), 1).replace('/*PROMPT*/null', js(open(os.path.join(HERE, '..', 'references', 'prompt-for-any-model.md'), encoding='utf-8').read()), 1)
        open(out, 'w', encoding='utf-8').write(h); print(out, '%d KB' % (len(h.encode()) // 1024)); return
    if not a.plan: sys.exit('חסר קובץ plan.json')
    plan = clean(json.load(open(a.plan, encoding='utf-8'))); base = os.path.dirname(os.path.abspath(a.plan)); miss = []
    m = plan.setdefault('meta', {}); m['logos'] = [dict(x, src=img(x['src'], base, miss)) if isinstance(x, dict) else {'src': img(x, base, miss)} for x in m.get('logos') or []]; m['logos'] = [x for x in m['logos'] if x['src']]
    plan = inline_images(plan, base, miss)
    if not a.keep_quotes: plan = heb(plan)
    if a.theme: plan['meta']['theme'] = a.theme
    out = a.out or os.path.splitext(a.plan)[0] + ('-notes' if a.review else '') + '.html'; h = make(plan, a.review); open(out, 'w', encoding='utf-8').write(h)
    for x in miss: print('אזהרה: תמונה לא נמצאה:', x)
    print(out, '%d KB' % (len(h.encode()) // 1024))
if __name__ == '__main__': main()
