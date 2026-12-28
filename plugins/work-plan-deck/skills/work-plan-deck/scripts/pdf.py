#!/usr/bin/env python3
"""מצגת HTML ל-PDF, עמוד לכל שקף. דורש Chrome, Chromium או Edge מותקן (או playwright).

  python3 pdf.py deck.html -o deck.pdf            בעיצוב המלא
  python3 pdf.py deck.html -o deck.pdf --light    רקע לבן, חסכוני בדיו
בלי דפדפן בשורת הפקודה: פותחים את המצגת ולוחצים Ctrl+P.
"""
import argparse, os, shutil, subprocess, sys, pathlib
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
a = argparse.ArgumentParser(); a.add_argument('html'); a.add_argument('-o', '--out'); a.add_argument('--light', action='store_true'); a.add_argument('--hidden', action='store_true', help='כולל שקפים נסתרים'); a = a.parse_args()
out = a.out or os.path.splitext(a.html)[0] + '.pdf'; url = pathlib.Path(a.html).resolve().as_uri() + '#print' + ('-light' if a.light else '') + ('-hidden' if a.hidden else '')
cands = ['google-chrome', 'chromium', 'chromium-browser', 'chrome', 'msedge', r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
exe = next((shutil.which(c) or (c if os.path.isfile(c) else None) for c in cands if shutil.which(c) or os.path.isfile(c)), None)
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': exe} if exe else {}), args=['--no-sandbox']); g = b.new_page(viewport={'width': 1920, 'height': 1080}); g.goto(url); g.wait_for_selector('body[data-ready=print]', state='attached', timeout=180000); g.pdf(path=out, prefer_css_page_size=True, print_background=True); b.close()
except ImportError:
    if not exe: sys.exit('לא נמצא דפדפן. פותחים את המצגת ולוחצים Ctrl+P')
    subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--window-size=1920,1080', '--virtual-time-budget=60000', '--no-pdf-header-footer', '--print-to-pdf=' + os.path.abspath(out), url], check=True, stderr=subprocess.DEVNULL)
print(out, '%d KB' % (os.path.getsize(out) // 1024))
