#!/usr/bin/env python3
"""חותך צילום לחלקים מוגדלים, לקריאת טבלאות וכתב קטן. דורש ffmpeg או Pillow.

  python3 zoom.py work/frames/012.jpg                 ארבעה רבעים חופפים, כל אחד מוגדל פי 2
  python3 zoom.py work/frames/012.jpg --grid 3x2      שלוש עמודות, שתי שורות
"""
import argparse, os, shutil, subprocess, sys
for _s in (sys.stdout, sys.stderr): getattr(_s, 'reconfigure', lambda **k: 0)(encoding='utf-8', errors='replace')  # חלונות
a = argparse.ArgumentParser(); a.add_argument('images', nargs='+'); a.add_argument('--grid', default='2x2'); a.add_argument('-o', '--out', default=None); a = a.parse_args(); C, R = map(int, a.grid.lower().split('x'))
for f in a.images:
    d = a.out or os.path.join(os.path.dirname(f) or '.', 'zoom'); os.makedirs(d, exist_ok=True); b = os.path.splitext(os.path.basename(f))[0]
    for r in range(R):
        for c in range(C):  # c=0 הוא הצד הימני
            o = os.path.join(d, f'{b}-{r + 1}{c + 1}.jpg'); w, h = 1 / C + (.06 if C > 1 else 0), 1 / R + (.06 if R > 1 else 0); x = min(max(0, 1 - (c + 1) / C - .03), 1 - w); y = min(max(0, r / R - .03), 1 - h)
            if shutil.which('ffmpeg'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vf', f'crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},scale=iw*2:-2:flags=lanczos,unsharp=5:5:0.6', '-q:v', '2', o])
            else:
                try: from PIL import Image
                except ImportError: sys.exit('צריך ffmpeg או Pillow')
                I = Image.open(f).convert('RGB'); W, H = I.size; q = I.crop((int(x * W), int(y * H), int((x + w) * W), int((y + h) * H))); q.resize((q.width * 2, q.height * 2), Image.LANCZOS).save(o, quality=93)
            print(o)
