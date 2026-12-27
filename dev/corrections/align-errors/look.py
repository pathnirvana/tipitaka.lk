"""
Second evidence pass, one block per flag: the printed lines nearest to the flagged words (OCR, with line confidence),
the CST passage for the Pāḷi, and how often the flagged word and the suggested one occur in the BJT (this book / all).
usage: python3 look.py <prefix> [n ...]     -> <prefix>/look.txt (or stdout for the given numbers)
"""
import collections, difflib, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pali-print'))
from diff import BOOK, OCR, TEXT
from pdiff import k
CSTD = '/Volumes/2TB/node/critical/pali-sources/cst/deva master/'
ZW = re.compile('[​-‍]'); W = re.compile('[඀-෿]+')
def toks(t): return W.findall(ZW.sub('', re.sub(r'\{[^}]*\}|\*\*|__', '', t or '')))
DEVA = dict(zip('अआइईउऊएओकखगघङचछजझञटठडढणतथदधनपफबभमयरलवसहळंािीुूेो्', 'අආඉඊඋඌඑඔකඛගඝඞචඡජඣඤටඨඩඪණතථදධනපඵබභමයරලවසහළංාිීුූෙෝ'))
def cn(w): return w.replace('ූ', 'ු').replace('ී', 'ි').replace('ඞ්', 'ං').replace('ඤ්', 'ං').replace('ණ්', 'ං').replace('න්', 'ං').replace('ම්', 'ං')
def cst_words(f):
    raw = open(CSTD + f, 'rb').read().decode('utf-16'); raw = raw[raw.find('<body'):]
    raw = re.sub(r'<note>.*?</note>', '', raw, flags=re.S); raw = re.sub(r'<[^>]+>', ' ', raw)
    return W.findall(''.join(DEVA.get(c, c) for c in ZW.sub('', raw)))
def best(win, seq, key, centre):
    """the stretch of seq that matches the typed window best; returns (start, end, score)"""
    a = [key(w) for w in win]; idx = collections.defaultdict(list)
    for i, w in enumerate(seq): idx[key(w)].append(i)
    votes = collections.Counter()
    for j, w in enumerate(a):
        ps = idx.get(w, [])
        if len(ps) < 40:
            for p in ps: votes[p - j] += 1
    if not votes: return None
    cand = collections.Counter()
    for off, v in votes.items():
        for d in range(-3, 4): cand[off + d] += v
    off, v = max(cand.items(), key=lambda x: (x[1], -abs(x[0])))
    lo = max(0, off - 2); hi = min(len(seq), off + len(win) + 3)
    return lo, hi, v
_o = {}
def ocr_lines(book, scan):
    if (book, scan) not in _o:
        f = os.path.join(OCR, str(book), f'{BOOK[book][0]}{scan:03d}.json'); out = []
        if os.path.exists(f):
            for l in json.load(open(f))['lines']: out.append((l['n'], l['role'], l['conf'], l['text'], l.get('raw')))
        _o[book, scan] = out
    return _o[book, scan]
def printed(book, scan, win, c0, c1):
    """OCR lines that hold the typed window win; c0..c1 = flagged tokens inside win"""
    res = None
    for sc in (scan, scan + 2, scan - 2):
        seq = []
        for n, role, conf, text, raw in ocr_lines(book, sc):
            for w in toks(text): seq.append((w, n))
        b = best(win, [w for w, _ in seq], k, (c0 + c1) // 2)
        if b and (res is None or b[2] > res[0]): res = (b[2], sc, seq, b)
    if not res or res[0] < 2: return None
    v, sc, seq, (lo, hi, _) = res
    sm = difflib.SequenceMatcher(None, [k(w) for w in win], [k(w) for w, _ in seq[lo:hi]], autojunk=False)
    mp = {}
    for m in sm.get_matching_blocks():
        for i in range(m.size): mp[m.a + i] = lo + m.b + i
    pre = max((mp[i] for i in mp if i < c0), default=None); post = min((mp[i] for i in mp if i > c1), default=None)
    own = [mp[i] for i in range(c0, c1 + 1) if i in mp]
    a = pre if pre is not None else (min(own) if own else lo); b = post if post is not None else (max(own) if own else hi - 1)
    between = ' '.join(w for w, _ in seq[(pre + 1 if pre is not None else a):(post if post is not None else b + 1)])
    ln = sorted({n for _, n in seq[a:b + 1]})
    lines = [(n, role, conf, text, raw) for n, role, conf, text, raw in ocr_lines(book, sc) if ln and ln[0] <= n <= ln[-1]][:6]
    return dict(scan=sc, score=v, between=between, same=bool(own) and len(own) == c1 - c0 + 1, lines=lines)

def main():
    prefix = sys.argv[1]; only = [int(x) for x in sys.argv[2:]]
    cfg = json.load(open(f'{HERE}/{prefix}/book.json')); cst = [w for f in cfg['cst'] for w in cst_words(f)]
    fl = json.load(open(f'{HERE}/{prefix}/flags.json')); cards = json.load(open(f'{HERE}/{prefix}/cards.json'))
    cnt = {'p': collections.Counter(), 's': collections.Counter()}; own = {'p': collections.Counter(), 's': collections.Counter()}
    for f in sorted(glob.glob(TEXT + '/*.json')):
        b = os.path.basename(f)[:-5]
        if b.startswith('atta-'): continue
        for p in json.load(open(f))['pages']:
            for s, kk in (('p', 'pali'), ('s', 'sinh')):
                for e in p[kk]['entries']:
                    ts = toks(e['text']); cnt[s].update(ts)
                    if b == prefix or b.startswith(prefix + '-'): own[s].update(ts)
    out = []
    def sub(full, win):
        for i in range(len(full) - len(win) + 1):
            if full[i:i + len(win)] == win: return i
        return None
    for c in cards:
        n = c['n']
        if only and n not in only: continue
        it = fl[n]; ty = c['code'] == 'ty'; fs = ('p' if c['flagP'] else 's') if ty else None
        bad = ZW.sub('', c['flagP'] or c['flagS']); good = ZW.sub('', c['note'])
        o = [f"#{n} {c['code']} {c['file']} {c['para']} p{c['page']} | P[{c['flagP']}] S[{c['flagS']}]" + (f" → {c['note']}" if c['note'] else '')]
        for side in ('p', 's'):
            s = c['P' if side == 'p' else 'S']
            if not s or (ty and side != fs and not only): continue
            ws = s.split(); mark = [i for i, w in enumerate(ws) if w.startswith('[')]; win = [ZW.sub('', w.strip('[]')) for w in ws]
            c0, c1 = (min(mark), max(mark)) if mark else (len(win) // 2, len(win) // 2)
            if len(win) > 16 and not only:
                lo = max(0, c0 - 6); hi = min(len(win), c1 + 7); ws, win, c0, c1 = ws[lo:hi], win[lo:hi], c0 - lo, c1 - lo
            pr = printed(it['book'], it['scan'] + (1 if side == 's' else 0), win, c0, c1)
            tag = ''
            if pr and ty:
                bt = pr['between']; tag = ' =TYPED' if k(bt) == k(bad) else ' =GOOD' if k(bt.replace(' ', '')) == k(good.replace(' ', '')) or k(bt) == k(good) else ' OTHER'
            o.append(f"  {side.upper()}: {' '.join(ws)}")
            if pr:
                cf = min((l[2] for l in pr['lines']), default=0)
                o.append(f"  {side.upper()}print «{pr['between']}»{tag} conf {cf:.2f} scan {pr['scan']}")
                if not ty or tag != ' =GOOD' or only:
                    for ln, role, conf, text, raw in pr['lines'][:4]: o.append(f"      {'fn ' if role == 'footnote' else ''}{text}" + (f"   [raw: {raw}]" if raw else ''))
            else: o.append(f"  {side.upper()}print: not found")
            if side == 'p':
                full = toks(it['ptext']); i = sub(full, win)
                w2 = full[max(0, i - 8):i + len(win) + 8] if i is not None else win; d0 = (i - max(0, i - 8)) if i is not None else 0
                b = best(w2, cst, cn, 0)
                if b and b[2] >= 3:
                    seg = cst[b[0]:b[1]]; sm = difflib.SequenceMatcher(None, [cn(w) for w in w2], [cn(w) for w in seg], autojunk=False); mp = {}
                    for m in sm.get_matching_blocks():
                        for j in range(m.size): mp[m.a + j] = m.b + j
                    pre = max((mp[j] for j in mp if j < d0 + c0), default=-1); post = min((mp[j] for j in mp if j > d0 + c1), default=len(seg))
                    o.append(f"  CST «{' '.join(seg[pre + 1:post])}»  ({' '.join(seg[max(0, pre - 3):post + 4])})")
                else: o.append('  CST: not found')
        if ty:
            o.append(f"  count {bad}: book {own[fs][bad]} / all {cnt[fs][bad]}" + ''.join(f";  {g}: book {own[fs][g]} / all {cnt[fs][g]}" for g in good.split()) + (f"  {' '.join(c['lists'])}" if c.get('lists') else ''))
        out.append('\n'.join(o))
    txt = '\n'.join(out) + '\n'
    if only: print(txt)
    else: open(f'{HERE}/{prefix}/look.txt', 'w').write(txt); print(len(out), 'blocks')
main()
