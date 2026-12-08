"""
Evidence for the error flags of the Pāḷi↔Sinhala alignment (DPD-sinhala work/batch/*.errors.tsv).

For every flag of <prefix>*: the entry as it stands now, whether the flagged word is still there, and what the OCR of the
printed page (Pāḷi page and the facing Sinhala page) has at that place.

usage: python3 ev.py <prefix>     -> <prefix>/flags.json + a summary
"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pali-print'))
from diff import BOOK, TEXT, OCR, lev

BATCH = '/Volumes/2TB/node/misc-ai/DPD-sinhala/work/batch'
ZW = re.compile('[​-‍]')
def norm(s): return ZW.sub('', s)
def words(s): return re.findall('[඀-෿]+|\\d+', norm(re.sub(r'\{[^}]*\}', '', s)))

def flags(prefix):
    seen, out = set(), []
    for f in sorted(glob.glob(BATCH + '/*.errors.tsv')):
        for l in open(f).read().split('\n')[1:]:
            c = l.split('\t')
            if len(c) < 7 or not (c[0] == prefix or c[0].startswith(prefix + '-')): continue
            if tuple(c) in seen: continue
            seen.add(tuple(c)); out.append(dict(file=c[0], para=c[1], id=c[2], code=c[3], pali=c[4], sinh=c[5], note=c[6]))
    return out

def ocr_words(book, scan):
    prefix, _ = BOOK[book]
    f = os.path.join(OCR, str(book), f'{prefix}{scan:03d}.json')
    if not os.path.exists(f): return []
    out, carry = [], ''
    for l in json.load(open(f))['lines']:
        ws = words(l['text'])
        if not ws: continue
        if carry: ws[0] = carry + ws[0]; carry = ''
        if l['text'].rstrip().endswith('-') and not l['text'].rstrip().endswith('පෙ-'): carry = ws.pop()
        out += ws
    if carry: out.append(carry)
    return out

def near(w, ows):   # the closest OCR words to w
    best = sorted(set(ows), key=lambda o: lev(w, o))[:1]
    return [(o, lev(w, o)) for o in best]

def main(prefix):
    files, res = {}, []
    for it in flags(prefix):
        d = files.setdefault(it['file'], json.load(open(os.path.join(TEXT, it['file'] + '.json'))))
        pi, ei = map(int, it['para'].split(':'))
        page = d['pages'][pi]; off = BOOK[d['bookId']][1]
        it['pageNum'] = page['pageNum']; it['book'] = d['bookId']
        pe, se = page['pali']['entries'], page['sinh']['entries']
        it['ptext'] = pe[ei]['text'] if ei < len(pe) else None
        it['stext'] = se[ei]['text'] if ei < len(se) else None
        scan = page['pageNum'] + off
        it['scan'] = scan
        o = {'p': ocr_words(d['bookId'], scan), 's': ocr_words(d['bookId'], scan + 1)}
        # neighbours too: an entry can run over the page
        o2 = {'p': o['p'] + ocr_words(d['bookId'], scan + 2) + ocr_words(d['bookId'], scan - 2), 's': o['s'] + ocr_words(d['bookId'], scan + 3) + ocr_words(d['bookId'], scan - 1)}
        if it['code'] == 'ty':
            side = 'p' if it['pali'] else 's'
            bad, good = norm(it['pali'] or it['sinh']), norm(it['note'])
            cur = words(it['ptext' if side == 'p' else 'stext'] or '')
            it['side'] = side; it['still'] = bad in cur
            it['ocr_bad'] = o2[side].count(bad); it['ocr_good'] = o2[side].count(good)
            it['ocr_near'] = near(bad, o[side]) if o[side] else []
            it['same'] = bad == good
        res.append(it)
    os.makedirs(prefix, exist_ok=True)
    json.dump(res, open(f'{prefix}/flags.json', 'w'), ensure_ascii=False, indent=1)
    c = collections.Counter()
    for it in res:
        if it['code'] != 'ty': c[it['code']] += 1; continue
        k = 'ty-' + it['side'] + (' gone' if not it['still'] else ' same' if it['same'] else ' print=good' if it['ocr_good'] and not it['ocr_bad'] else ' print=bad' if it['ocr_bad'] and not it['ocr_good'] else ' both' if it['ocr_bad'] else ' neither')
        c[k] += 1
    for k, v in sorted(c.items()): print(v, k)

main(sys.argv[1])
