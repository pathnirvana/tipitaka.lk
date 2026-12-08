"""
Evidence cards for the alignment error flags: for every flag the typed words around it on both sides (the Sinhala place
found through the alignment links), the same stretch as the print's OCR has it, word frequencies and the normalisation
lists.   usage: python3 view.py <prefix>   -> <prefix>/cards.json, <prefix>/cards.txt
"""
import difflib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pali-print'))
from diff import BOOK
from pdiff import ocr, k
from norms import REPL, IGN, z, normalised
ALIGN = os.path.join(HERE, '..', '..', 'alignments')
WL = os.path.join(HERE, '..', '..', 'word-list')
WORD = re.compile(r'\{[^}\n]+\}|[඀-෿‍]+(?:(?:\*\*|__)[඀-෿‍]+)*|\d+')
def tokenize(raw):
    out = []
    for m in WORD.finditer(raw or ''):
        if m[0].startswith('{') or not m[0].replace('‍', ''): continue
        out.append(re.sub('‍|\\*\\*|__', '', m[0]))
    return out
def freq(f):
    d = {}
    for l in open(os.path.join(WL, f)):
        c = l.rstrip('\n').split('\t')
        if len(c) >= 2 and c[1].isdigit(): d[z(c[0])] = int(c[1])
    return d
FS, FP = freq('word-list-sinh.txt'), freq('word-list-pali.txt')

def nums(s):
    out = []
    for p in s.split(','):
        if not p: continue
        a, _, b = p.partition('-'); out += range(int(a), int(b or a) + 1)
    return out
def links(rec):
    p2s, s2p = {}, {}
    for l in rec['L'].split(' | '):
        l = l.replace('~p', '').replace('~i', '').strip()
        if '>' not in l: continue
        a, b = l.split('>'); pa, sb = nums(a), nums(b)
        for p in pa: p2s.setdefault(p, []).extend(sb)
        for s in sb: s2p.setdefault(s, []).extend(pa)
    return p2s, s2p
def find(toks, phrase, hint=None):
    """token positions of the flagged words (they need not be adjacent)"""
    ws = [z(w) for w in phrase.split()]
    if not ws: return []
    for i in range(len(toks) - len(ws) + 1):
        if toks[i:i + len(ws)] == ws: return list(range(i, i + len(ws)))
    out, j = [], 0
    for w in ws:
        while j < len(toks) and toks[j] != w: j += 1
        if j < len(toks): out.append(j); j += 1
    return out
class Print:
    def __init__(self, book, scan, toks):
        self.ow = ocr(book, scan - 2) + ocr(book, scan) + ocr(book, scan + 2)
        sm = difflib.SequenceMatcher(None, [k(w) for w in toks], [k(w) for w in self.ow], autojunk=False)
        self.map = {}
        for m in sm.get_matching_blocks():
            for d in range(m.size): self.map[m.a + d] = m.b + d
        self.n = len(toks); self.cover = len(self.map) / max(len(toks), 1)
    def window(self, a, b):   # the print's words for typed tokens a..b
        lo = next((self.map[i] for i in range(a, -1, -1) if i in self.map), None)
        hi = next((self.map[i] for i in range(b, self.n) if i in self.map), None)
        if lo is None and hi is None: return '?'
        if lo is None: lo = max(0, hi - (b - a) - 3)
        if hi is None: hi = min(len(self.ow) - 1, lo + (b - a) + 3)
        if hi - lo > (b - a) + 40: return '? (no anchor)'
        return ' '.join(self.ow[lo:hi + 1])
def win(toks, pos, pad, mark=()):
    if not pos: return 0, -1, ''
    a, b = max(0, min(pos) - pad), min(len(toks) - 1, max(pos) + pad)
    return a, b, ' '.join(('[' + t + ']') if i in mark else t for i, t in enumerate(toks[a:b + 1], a))

def pdiffs(typed, pr):
    if pr.startswith('?'): return pr
    a, b = typed.split(), pr.split()
    sm = difflib.SequenceMatcher(None, [k(w) for w in a], [k(w) for w in b], autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'insert' and (i1 == 0 or i1 == len(a))): continue
        t, p = ' '.join(a[i1:i2]), ' '.join(b[j1:j2])
        if t.replace(' ', '') == p.replace(' ', ''): continue
        out.append(f"{t or '∅'}⇐{p or '∅'}")
    return ' ; '.join(out)

def main(prefix):
    fl = json.load(open(f'{prefix}/flags.json')); al = {}; cards = []; cache = {}
    for n, it in enumerate(fl):
        a = al.setdefault(it['file'], json.load(open(os.path.join(ALIGN, it['file'] + '.json')))['paras'])
        rec = a.get(it['para']); pt, st = tokenize(it['ptext']), tokenize(it['stext'])
        p2s, s2p = links(rec) if rec else ({}, {})
        key = it['file'] + ' ' + it['para']
        if key not in cache: cache[key] = (Print(it['book'], it['scan'], pt), Print(it['book'], it['scan'] + 1, st))
        PP, SP = cache[key]
        c = dict(n=n, file=it['file'], para=it['para'], page=it['pageNum'], code=it['code'], flagP=it['pali'], flagS=it['sinh'], note=it['note'], cover=[round(PP.cover, 2), round(SP.cover, 2)])
        ppos, spos = find(pt, it['pali']), find(st, it['sinh'])
        if it['code'] == 'ty' and it['pali'] and not ppos and spos == []: spos = find(st, it['pali'])
        c['found'] = bool(ppos or spos)
        if ppos and not spos:   # the Sinhala place: where the neighbouring Pāḷi words are rendered
            nb = [s for p in range(min(ppos) - 3, max(ppos) + 4) for s in p2s.get(p, [])]
            own = [s for p in ppos for s in p2s.get(p, [])]
            spos_w = own or nb; smark = set(own)
        else: spos_w, smark = spos, set(spos)
        if spos and not ppos:
            nb = [p for s in range(min(spos) - 3, max(spos) + 4) for p in s2p.get(s, [])]
            own = [p for s in spos for p in s2p.get(s, [])]
            ppos_w = own or nb; pmark = set(own)
        else: ppos_w, pmark = ppos, set(ppos)
        pad = 3 if it['code'] == 'ty' else 5
        a1, b1, c['P'] = win(pt, ppos_w, pad, pmark); a2, b2, c['S'] = win(st, spos_w, pad, smark)
        c['Pprint'] = PP.window(a1, b1) if b1 >= 0 else ''; c['Sprint'] = SP.window(a2, b2) if b2 >= 0 else ''
        if it['code'] == 'ty':
            bad, good = z(it['pali'] or it['sinh']), z(it['note']); F = FP if it['pali'] else FS
            c['freq'] = [F.get(bad, 0), F.get(good, 0)]
            t = []
            if bad in IGN: t.append('ignore-list:' + IGN[bad][0])
            if bad in REPL: t.append('list:bad→' + '/'.join(m for m, _, _ in REPL[bad]))
            if good in REPL: t.append('list:good→' + '/'.join(m for m, _, _ in REPL[good]))
            if any(bad == m for v in REPL.values() for m, _, _ in v): t.append('bad-is-a-mainWord')
            c['lists'] = t; c['still'] = it['still']
        cards.append(c)
    json.dump(cards, open(f'{prefix}/cards.json', 'w'), ensure_ascii=False, indent=1)
    with open(f'{prefix}/cards.txt', 'w') as f:
        for c in cards:
            f.write(f"#{c['n']} {c['code']} {c['file']} {c['para']} p{c['page']} | P[{c['flagP']}] S[{c['flagS']}]" + (f" → {c['note']}" if c['note'] else '') + (f" freq{c['freq']} {' '.join(c['lists'])}{'' if c['still'] else ' GONE'}" if c['code'] == 'ty' else '') + ('' if c['found'] else ' NOTFOUND') + '\n')
            for lab in ('P', 'S'):
                if not c[lab] or (c['code'] == 'ty' and ((lab == 'P') != bool(c['flagP']))): continue
                f.write(f"  {lab}: {c[lab]}\n")
                d = pdiffs(c[lab].replace('[', '').replace(']', ''), c[lab + 'print'])
                if d: f.write(f"  {lab}print≠: {d}\n")
    print(len(cards), 'cards;', sum(1 for c in cards if not c['found']), 'not found')
if __name__ == "__main__": main(sys.argv[1])
