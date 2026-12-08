"""
Scan crops by page and word: the printed lines of a scan page that contain a word (ZWJ and ේ/ෝ length ignored; a
substring is enough), each with one line above and below, stacked into sheets.
usage: python3 crop2.py <bookId> <out dir> <label>:<scan>:<word>[:<max hits>[:<lines after>]] ...
"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pali-print'))
from diff import BOOK, OCR
from pdiff import k
SCANS = '/Volumes/2TB/node/pitaka.lk/bjt/newbooks'
ZW = re.compile('[​-‍]')
book, out = int(sys.argv[1]), sys.argv[2]; os.makedirs(out, exist_ok=True); parts = []
for arg in sys.argv[3:]:
    a = arg.split(':'); label, scan, word = a[0], int(a[1]), k(a[2]); mx = int(a[3]) if len(a) > 3 else 2; aft = int(a[4]) if len(a) > 4 else 1
    key = f'{book}/{BOOK[book][0]}{scan:03d}'; o = json.load(open(os.path.join(OCR, key + '.json'))); L = o['lines']
    hits = [i for i, l in enumerate(L) if word in k(ZW.sub('', l['text']))][:mx]
    if not hits: print(label, 'not found on', scan); continue
    img = os.path.join(SCANS, key + '.jpg'); W = int(subprocess.check_output(['magick', 'identify', '-format', '%w', img]).decode()); s = W / o['size'][0]
    groups = []
    for h in hits:
        if groups and h - groups[-1][-1] <= 2: groups[-1].append(h)
        else: groups.append([h])
    for g in groups:
        y1 = L[max(0, g[0] - 1)]['bbox'][1] - 8; y2 = L[min(len(L) - 1, g[-1] + aft)]['bbox'][3] + 8
        f = os.path.join(out, f'_{len(parts)}.png')
        subprocess.check_call(['magick', img, '-crop', f'{W}x{int((y2 - y1) * s)}+0+{int(max(0, y1) * s)}', '+repage', '-resize', '1400x>',
                               '-background', 'white', '-gravity', 'NorthWest', '-splice', '0x24', '-font', '/System/Library/Fonts/Helvetica.ttc',
                               '-pointsize', '19', '-fill', 'red', '-annotate', '+4+2', f'{label}  scan {scan}  "{a[2]}"', f])
        parts.append(f)
for i in range(0, len(parts), 6):
    subprocess.check_call(['magick', *parts[i:i + 6], '-append', '-quality', '85', os.path.join(out, f'sheet-{i // 6:02d}.jpg')])
for f in parts: os.remove(f)
print(len(parts), 'crops')
