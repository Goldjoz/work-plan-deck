#!/usr/bin/env python3
"""מצלם כל שקף ומדפיס בדיקה עצמית (צפיפות, טקסט שלא נכנס). דורש playwright ודפדפן.

  python3 shots.py deck.html -o shots/ [--only 3,7,12] [--sheet]    --sheet: גיליון אחד עם כל השקפים (דורש Pillow)
בלי playwright: פותחים את המצגת בדפדפן, ובמסוף כותבים  await APP.check()
"""
import argparse, os, pathlib, shutil, sys
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
a = argparse.ArgumentParser(); a.add_argument('html'); a.add_argument('-o', '--out', default='shots'); a.add_argument('--only'); a.add_argument('--sheet', action='store_true'); a = a.parse_args()
try: from playwright.sync_api import sync_playwright
except ImportError: sys.exit('אין playwright. לפתוח את המצגת בדפדפן ולעבור על השקפים בעין')
os.makedirs(a.out, exist_ok=True); exe = next((shutil.which(c) for c in ('google-chrome', 'chromium', 'chromium-browser') if shutil.which(c)), None); F = []
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': exe} if exe else {}), args=['--no-sandbox']); g = b.new_page(viewport={'width': 1600, 'height': 900}); g.on('pageerror', lambda e: print('שגיאת קוד:', str(e)[:300])); g.goto(pathlib.Path(a.html).resolve().as_uri()); g.wait_for_selector('body[data-ready]', state='attached'); g.wait_for_timeout(900)
    g.add_style_tag(content='#ov{display:none!important}')  # חלון הפתיחה של גרסת ההערות
    N = g.evaluate('APP.SL.length')
    for n in [int(x) for x in a.only.split(',')] if a.only else range(1, N + 1):
        k = g.evaluate(f"APP.SL[{n - 1}].type==='tabs'?APP.SL[{n - 1}].tabs.length:1")
        for i in range(k):
            g.evaluate(f'APP.go({n},{i if k > 1 else "null"},{{cut:1}})'); g.wait_for_timeout(300); g.evaluate('document.getAnimations().forEach(a=>{try{a.finish()}catch(e){}})'); g.wait_for_timeout(120); f = os.path.join(a.out, f'{n:03d}' + (f'-{i + 1}' if k > 1 else '') + '.jpg'); g.screenshot(path=f, type='jpeg', quality=82); F.append(f)
    R = g.evaluate('APP.check()'); print(f'{N} שקפים, {len(F)} תמונות, {len(R)} בעיות'); [print(f"  שקף {r['n']} ({r['title']}): {r['problem']}") for r in R]
if a.sheet:
    from PIL import Image
    for s in range(0, len(F), 12):
        I = Image.new('RGB', (3 * 806, 4 * 456), '#888')
        for i, f in enumerate(F[s:s + 12]): I.paste(Image.open(f).resize((800, 450)), (i % 3 * 806 + 3, i // 3 * 456 + 3))
        I.save(os.path.join(a.out, f'sheet-{s // 12 + 1}.jpg'), quality=85)
