"""
Review page data for <prefix>: one item per proposed edit (auto / review) and per recorded gap of the book, each with
the text before and after, a crop of the printed lines, the CST passage for Pāḷi edits, and the reason.
usage: python3 artifact.py <prefix> <out dir>     -> <out dir>/items.json, <out dir>/crops/*.jpg
"""
import collections, difflib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pali-print'))
from diff import BOOK, OCR, TEXT
from pdiff import words, k
from view import links, find, tokenize
from apply import load, pat, LAST, ZW, zwj
SCANS = '/Volumes/2TB/node/pitaka.lk/bjt/newbooks'
ALIGN = os.path.join(HERE, '..', '..', 'alignments')
CSTF = '/Volumes/2TB/node/critical/pali-sources/cst/deva master/vin01m.mul.xml'
WORD = re.compile(r'\{[^}\n]+\}|[඀-෿‍]+(?:(?:\*\*|__)[඀-෿‍]+)*|\d+')
prefix, out = sys.argv[1], sys.argv[2]; os.makedirs(out + '/crops', exist_ok=True)
tree = json.load(open(os.path.join(HERE, '..', '..', '..', 'e2e', 'legacy', 'goldens', 'tree.json')))
by = collections.defaultdict(list)
for kk, v in tree.items(): by[v[5]].append((tuple(v[3]), kk, v[0]))
for f in by: by[f].sort()
def key(file, para):
    pos = tuple(map(int, para.split(':'))); best = (file, '')
    for st, kk, name in by.get(file, []):
        if st <= pos: best = (kk, name)
    return best
files = {}
def doc(f): return files.setdefault(f, json.load(open(os.path.join(TEXT, f + '.json'))))
def spans(text): return [(m.start(), m.end()) for m in WORD.finditer(text or '') if not m[0].startswith('{') and m[0].replace(ZW, '')]

# ---- the print: page-level alignment of the typed words with the OCR words
_pg = {}
def page_map(f, pi, side):
    if (f, pi, side) in _pg: return _pg[f, pi, side]
    d = doc(f); page = d['pages'][pi]; book = d['bookId']; scan = page['pageNum'] + BOOK[book][1] + (1 if side == 's' else 0)
    toks, start = [], {}
    for ei, e in enumerate(page['pali' if side == 'p' else 'sinh']['entries']):
        start[ei] = len(toks); toks += tokenize(e['text'])
    ow = []
    for sc in (scan, scan + 2):
        fn = os.path.join(OCR, str(book), f'{BOOK[book][0]}{sc:03d}.json')
        if not os.path.exists(fn): continue
        for l in json.load(open(fn))['lines']:
            if l['role'] == 'footnote': continue
            for w in words(l['text']): ow.append((w, sc, l['n']))
    sm = difflib.SequenceMatcher(None, [k(w) for w in toks], [k(w[0]) for w in ow], autojunk=False); mp = {}
    for b in sm.get_matching_blocks():
        for i in range(b.size): mp[b.a + i] = b.b + i
    _pg[f, pi, side] = (toks, start, ow, mp, book, scan); return _pg[f, pi, side]
def crop(name, f, para, side, t0, t1):
    """the printed lines that hold tokens t0..t1 of the entry; returns the scan key or None"""
    pi, ei = map(int, para.split(':')); toks, start, ow, mp, book, scan = page_map(f, pi, side)
    a, b = start[ei] + max(0, t0 - 2), start[ei] + t1 + 2
    lo = next((mp[i] for i in range(a, max(-1, a - 25), -1) if i in mp), None)
    hi = next((mp[i] for i in range(b, min(len(toks), b + 25)) if i in mp), None)
    if lo is None and hi is None: return None
    if lo is None: lo = hi
    if hi is None or hi < lo: hi = lo
    sc = ow[lo][1]; ln = sorted({w[2] for w in ow[lo:hi + 1] if w[1] == sc})
    kf = f'{book}/{BOOK[book][0]}{sc:03d}'; o = json.load(open(os.path.join(OCR, kf + '.json'))); L = {l['n']: l for l in o['lines']}
    ns = sorted(L); i0 = max(0, ns.index(ln[0]) - 1); i1 = min(len(ns) - 1, min(ns.index(ln[-1]), ns.index(ln[0]) + 8) + 1)
    y1 = L[ns[i0]]['bbox'][1] - 6; y2 = L[ns[i1]]['bbox'][3] + 6
    img = os.path.join(SCANS, kf + '.jpg'); W = int(subprocess.check_output(['magick', 'identify', '-format', '%w', img]).decode()); s = W / o['size'][0]
    subprocess.check_call(['magick', img, '-crop', f'{W}x{int((y2 - y1) * s)}+0+{int(max(0, y1) * s)}', '+repage', '-resize', '1000x>', '-quality', '76', f'{out}/crops/{name}.jpg'])
    return kf

# ---- CST
DEVA = dict(zip('अआइईउऊएओकखगघङचछजझञटठडढणतथदधनपफबभमयरलवसहळंािीुूेो्', 'අආඉඊඋඌඑඔකඛගඝඞචඡජඣඤටඨඩඪණතථදධනපඵබභමයරලවසහළංාිීුූෙෝ'))
raw = open(CSTF, 'rb').read().decode('utf-16'); raw = raw[raw.find('<body'):]
raw = re.sub(r'<note>.*?</note>', '', raw, flags=re.S); raw = re.sub(r'<[^>]+>', ' ', raw)
cst = re.findall('[඀-෿]+', ''.join(DEVA.get(c, c) for c in re.sub('[​-‍]', '', raw)))
def cn(w):   # comparison form: BJT nasal letters against CST, vowel length
    w = re.sub('\\*\\*|__|‍', '', w)
    return w.replace('ූ', 'ු').replace('ී', 'ි').replace('ඞ්', 'ං').replace('ඤ්', 'ං').replace('ණ්', 'ං').replace('න්', 'ං').replace('ම්', 'ං')
cidx = collections.defaultdict(list)
for i, w in enumerate(cst): cidx[cn(w)].append(i)
def cst_at(toks, t0, t1):
    lo, hi = max(0, t0 - 12), min(len(toks), t1 + 13); win = toks[lo:hi]; votes = collections.Counter()
    for j, w in enumerate(win):
        ps = cidx.get(cn(w), [])
        if 0 < len(ps) < 60:
            for p in ps: votes[(p - j) // 6] += 1
    if not votes: return None
    b, n = votes.most_common(1)[0]
    if n < 3: return None
    seg = cst[max(0, b * 6 - 6):b * 6 + len(win) + 12]
    sm = difflib.SequenceMatcher(None, [cn(w) for w in win], [cn(w) for w in seg], autojunk=False)
    bl = [m for m in sm.get_matching_blocks() if m.size]
    if not bl: return None
    s0, s1 = bl[0].b, bl[-1].b + bl[-1].size; same = set()
    for m in bl: same.update(range(m.b, m.b + m.size))
    # mark the CST words that stand against the edited typed words
    e0, e1 = t0 - lo, t1 - lo; a2b = {}
    for m in bl:
        for i in range(m.size): a2b[m.a + i] = m.b + i
    pre = max((b for a, b in a2b.items() if a < e0), default=s0 - 1) + 1; post = min((b for a, b in a2b.items() if a > e1), default=s1)
    if post - pre > (e1 - e0) + 12: pre, post = min((a2b[a] for a in range(e0, e1 + 1) if a in a2b), default=pre), max((a2b[a] for a in range(e0, e1 + 1) if a in a2b), default=pre - 1) + 1
    return ' '.join(('⟦' + w + '⟧') if (pre <= i < post) else w for i, w in enumerate(seg) if s0 <= i < s1)

# ---- items
EV = {'print': 'Typing slip: the print has the proposed word.'}
fl = json.load(open(f'{HERE}/{prefix}/flags.json')); items = []; seen = collections.Counter()
for e in load(prefix):
    d = doc(e['file']); pi, ei = map(int, e['para'].split(':')); sidek = 'pali' if e['side'] == 'p' else 'sinh'
    text = d['pages'][pi][sidek]['entries'][ei]['text']; ms = list(pat(e['frm']).finditer(text))
    m = ms[-1] if e['n'] in LAST else ms[0]
    sp = spans(text); ts = [i for i, (a, b) in enumerate(sp) if a < m.end() and b > m.start()] or [min(range(len(sp)), key=lambda i: abs(sp[i][0] - m.start()))]
    seen[e['n']] += 1; iid = f"{e['n']}" + ('' if seen[e['n']] == 1 else 'b')
    kf = crop(iid, e['file'], e['para'], e['side'], ts[0], ts[-1])
    kk, name = key(e['file'], e['para'])
    ev = e['ev'].strip(); reason = EV.get(ev, ev[0].upper() + ev[1:])
    if reason.startswith('Scan'): reason = 'Read on the scan' + reason[4:]
    if reason.startswith('Print'): reason = 'Typing slip: the print has the proposed word' + (reason[5:] or '.')
    it = dict(id=iid, cat=e['list'], side=e['side'], file=e['file'], key=kk, name=name, page=e['page'], frm=m.group(0), to=zwj(e['to'], e['side']),
              a=text[max(0, m.start() - 70):m.start()], b=text[m.end():m.end() + 70], reason=reason, scan=kf, crop=bool(kf))
    if e['side'] == 'p':
        toks = tokenize(text); c = cst_at(toks, ts[0], ts[-1]); it['cst'] = c if c and '⟦' in c else None
    items.append(it)
dec = {int(l.split('\t')[0]): l.rstrip('\n').split('\t') for l in open(f'{HERE}/{prefix}/dec.tsv')}
T = {190: 'The Sinhala repeats the ඡන්දවාසිනී cycle; the Pāḷi is the ධනක්කීතා cycle.', 220: 'Third case: the Sinhala has අනාරම්භ වූ සපරික්කමන වූ ... සඟවෙසෙස්ඇවැත්; the Pāḷi අනාරම්භං අපරික්කමනං, ආපත්ති සඞ්ඝාදිසෙසෙන දුක්කටස්ස.', 184: 'The Sinhala lacks භෝගවාසිනී ද in the first pair.', 187: 'The Sinhala lacks භෝගවාසිනී in the first pair.', 193: 'The seventh combination (න පතිගණ්හාති න වීමංසති පච්චාහරති, ආපත්ති දුක්කටස්ස) is not in the printed Sinhala.', 261: 'ලාසෙන්තියාපි ගායන්ති and ලාසෙන්තියාපි වාදෙන්ති are not in the printed Sinhala.', 148: 'තිරච්ඡානගතසඤ්ඤී is not in the printed Sinhala.', 185: 'ඉත්ථන්නාමං සපරිදණ්ඩං බ්රූහි is not rendered.'}
edited = {e['n'] for e in load(prefix)}; al = {}; cards = {c['n']: c for c in json.load(open(f'{HERE}/{prefix}/cards.json'))}
for n in sorted(dec):
    if n in edited or not (dec[n][1] == 'G' or n in T): continue
    f = fl[n]; a = al.setdefault(f['file'], json.load(open(os.path.join(ALIGN, f['file'] + '.json')))['paras'])
    pt, st = tokenize(f['ptext']), tokenize(f['stext']); p2s, s2p = links(a[f['para']]) if f['para'] in a else ({}, {})
    pp = find(pt, f['pali']); kf = None
    if pp:
        ss = [s for p in range(min(pp) - 3, max(pp) + 4) for s in p2s.get(p, [])]
        if ss: kf = crop(str(n), f['file'], f['para'], 's', min(ss), max(ss))
    kk, name = key(f['file'], f['para']); c = cards[n]
    items.append(dict(id=str(n), cat='gap', side='s', file=f['file'], key=kk, name=name, page=f['pageNum'], pali=f['pali'], P=c['P'], S=c['S'],
                      reason=T.get(n) or (dec[n][3].split('| SIDE')[0].strip().replace('not rendered', 'is not rendered in the printed Sinhala') + '.'), scan=kf, crop=bool(kf)))
json.dump(items, open(out + '/items.json', 'w'), ensure_ascii=False)
print(len(items), 'items', collections.Counter(i['cat'] for i in items), 'no crop:', [i['id'] for i in items if not i['crop']], 'no cst:', [i['id'] for i in items if i['side'] == 'p' and not i.get('cst')])
