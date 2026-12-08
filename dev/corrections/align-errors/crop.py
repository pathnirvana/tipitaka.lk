"""
Scan crops for flags that have to be read on the print: the printed lines that hold the flagged stretch, stacked into sheets.
usage: python3 crop.py <prefix> <out dir> <n>[p|s] ...      (side defaults to the flag's own side, else Sinhala)
"""
import difflib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pali-print'))
from diff import BOOK, OCR
from pdiff import words, k
from view import tokenize, find, links
SCANS = '/Volumes/2TB/node/pitaka.lk/bjt/newbooks'
ALIGN = os.path.join(HERE, '..', '..', 'alignments')

def ocr_lines(book, scan):
    f = os.path.join(OCR, str(book), f'{BOOK[book][0]}{scan:03d}.json'); out = []
    if not os.path.exists(f): return out, None
    o = json.load(open(f))
    for l in o['lines']:
        if l['role'] == 'footnote': continue
        for w in words(l['text']): out.append((w, scan, l['n'], l['bbox']))
    return out, o['size']

def main():
    prefix, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    fl = json.load(open(f'{prefix}/flags.json')); parts = []; al = {}
    for arg in sys.argv[3:]:
        m = re.fullmatch(r'(\d+)([ps]?)', arg); n = int(m[1]); it = fl[n]
        side = m[2] or ('p' if it['code'] == 'ty' and it['pali'] else 's')
        toks = tokenize(it['ptext'] if side == 'p' else it['stext'])
        a = al.setdefault(it['file'], json.load(open(os.path.join(ALIGN, it['file'] + '.json')))['paras'])
        p2s, s2p = links(a[it['para']]) if it['para'] in a else ({}, {})
        own = find(toks, it['pali'] if side == 'p' else it['sinh'])
        if not own:   # through the links from the other side
            ot = tokenize(it['stext'] if side == 'p' else it['ptext']); op = find(ot, it['sinh'] if side == 'p' else it['pali'])
            mp = s2p if side == 'p' else p2s
            own = [x for o in op for x in mp.get(o, [])] or [x for o in range(min(op or [0]) - 3, max(op or [0]) + 4) for x in mp.get(o, [])]
        if not own: print(n, 'no place'); continue
        base = it['scan'] + (1 if side == 's' else 0); ow = []; size = None
        for sc in (base - 2, base, base + 2):
            w, s = ocr_lines(it['book'], sc); ow += w; size = size or s
        sm = difflib.SequenceMatcher(None, [k(w) for w in toks], [k(w[0]) for w in ow], autojunk=False)
        mp = {}
        for b in sm.get_matching_blocks():
            for d in range(b.size): mp[b.a + d] = b.b + d
        lo = next((mp[i] for i in range(max(0, min(own) - 2), -1, -1) if i in mp), None)
        hi = next((mp[i] for i in range(min(len(toks) - 1, max(own) + 2), len(toks)) if i in mp), None)
        if lo is None or hi is None or hi - lo > 80: print(n, 'no anchor', lo, hi); continue
        sel = ow[lo:hi + 1]; scan = sel[0][1]; ls = [w for w in sel if w[1] == scan]
        y1 = min(w[3][1] for w in ls) - 45; y2 = max(w[3][3] for w in ls) + 45
        key = f'{it["book"]}/{BOOK[it["book"]][0]}{scan:03d}'; img = os.path.join(SCANS, key + '.jpg')
        o = json.load(open(os.path.join(OCR, key + '.json')))
        W = int(subprocess.check_output(['magick', 'identify', '-format', '%w', img]).decode()); s = W / o['size'][0]
        f = os.path.join(out, f'_{n}{side}.png')
        subprocess.check_call(['magick', img, '-crop', f'{W}x{int((y2 - y1) * s)}+0+{int(max(0, y1) * s)}', '+repage', '-resize', '1400x>',
                               '-background', 'white', '-gravity', 'NorthWest', '-splice', '0x26', '-font', '/System/Library/Fonts/Helvetica.ttc',
                               '-pointsize', '20', '-fill', 'red', '-annotate', '+4+2', f'#{n}{side} {it["file"]} {it["para"]} scan {scan}' + (' (continues on next page)' if any(w[1] != scan for w in sel) else ''), f])
        parts.append(f)
    for i in range(0, len(parts), 5):
        subprocess.check_call(['magick', *parts[i:i + 5], '-append', '-quality', '85', os.path.join(out, f'sheet-{i // 5:02d}.jpg')])
    for f in parts: os.remove(f)
    print(len(parts), 'crops')
main()
