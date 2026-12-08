"""
The flagged paragraphs against the print: typed entry (Pāḷi and Sinhala) aligned with the OCR words of its page and
the pages around it; lists where the two differ.   usage: python3 pdiff.py <prefix>  -> <prefix>/pdiff.json
"""
import difflib, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pali-print'))
from diff import BOOK, TEXT, OCR
ZW = re.compile('[​-‍]')
def words(s): return re.findall('[඀-෿]+|\\d+', ZW.sub('', re.sub(r'\{[^}]*\}', '', s)))
def k(w): return w.replace('ේ', 'ෙ').replace('ෝ', 'ො')
_c = {}
def ocr(book, scan):
    if (book, scan) in _c: return _c[book, scan]
    f = os.path.join(OCR, str(book), f'{BOOK[book][0]}{scan:03d}.json'); out = []; carry = ''
    if os.path.exists(f):
        for l in json.load(open(f))['lines']:
            if l['role'] == 'footnote': continue
            ws = words(l['text'])
            if not ws: continue
            if carry: ws[0] = carry + ws[0]; carry = ''
            t = l['text'].rstrip()
            if t.endswith('-') and not t.endswith('පෙ-'): carry = ws.pop()
            out += ws
        if carry: out.append(carry)
    _c[book, scan] = out; return out

def para(book, scan, text):
    tw = words(text); ow = ocr(book, scan - 2) + ocr(book, scan) + ocr(book, scan + 2)
    a, b = [k(w) for w in tw], [k(w) for w in ow]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ops = sm.get_opcodes(); blocks = [m for m in sm.get_matching_blocks() if m.size]
    if not blocks: return dict(cover=0, diffs=[])
    cover = sum(m.size for m in blocks) / max(len(a), 1)
    diffs = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == 'equal' or i1 == 0 and tag == 'insert' or i1 == len(a) and tag == 'insert': continue
        if tag == 'insert' and j2 - j1 > 12: continue
        diffs.append(dict(at=i1, typed=' '.join(tw[i1:i2]), print=' '.join(ow[j1:j2]), ctx=' '.join(tw[max(0, i1 - 3):i1])))
    return dict(cover=round(cover, 2), diffs=diffs)

def main(prefix):
    fl = json.load(open(f'{prefix}/flags.json')); out = {}
    for it in fl:
        key = it['file'] + ' ' + it['para']
        if key in out: continue
        out[key] = dict(p=para(it['book'], it['scan'], it['ptext'] or ''), s=para(it['book'], it['scan'] + 1, it['stext'] or ''))
    json.dump(out, open(f'{prefix}/pdiff.json', 'w'), ensure_ascii=False, indent=1)
    import collections
    c = collections.Counter()
    for it in fl:
        d = out[it['file'] + ' ' + it['para']]
        c[it['code'], 'S:' + ('lowcover' if d['s']['cover'] < .8 else 'diff' if d['s']['diffs'] else 'same'), 'P:' + ('lowcover' if d['p']['cover'] < .8 else 'diff' if d['p']['diffs'] else 'same')] += 1
    for x, v in sorted(c.items()): print(v, *x)
if __name__ == "__main__": main(sys.argv[1])
