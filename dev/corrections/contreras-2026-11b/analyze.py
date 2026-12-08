"""Dilhani's checks for every item of items.json:
  1. every occurrence of the wrong form in the BJT Pāḷi, with its scan page
  2. how CST reads the same place
  3. similar phrases in BJT: the word between the same neighbours elsewhere
  4. how often the wrong and the proposed form occur in BJT
-> analysis.json (items with: wrongSi, claimSi, primary, others, nWrong, nClaim, phrase, cst)
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
T = '/Volumes/2TB/node/tipitaka.lk'
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/pipeline')
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/scripts')
import cst_links as CL  # noqa: E402
from scans import key_of  # noqa: E402
import subprocess  # noqa: E402
ROMAN = '/Volumes/2TB/node/misc-ai/bjt-scans/pipeline/lib/roman.mjs'


def conv(strings, sinh=False):
    r = subprocess.run(['node', ROMAN] + (['--sinh'] if sinh else []), input=json.dumps(sorted(set(strings))),
                       capture_output=True, text=True, cwd=os.path.dirname(ROMAN), check=True)
    return json.loads(r.stdout)


def rcore(s):
    return re.sub(r'\{\w+\}', '', s).strip('“”‘’"\'.,:;!?–—-[](){}0123456789 ').lower()

SPUNCT = '“”‘’"\'.,:;!?–—-[](){}0123456789 '


def score(s):
    """Sinhala word for counting: no ZWJ, markup, footnote marks or punctuation"""
    s = re.sub(r'\{\w+\}', '', s.replace('‍', '').replace('**', '').replace('__', ''))
    return s.strip(SPUNCT)


items = json.load(open(os.path.join(HERE, 'items.json'), encoding='utf-8'))
SI = conv([x for it in items for x in (it['wrong'], it['claim'])], sinh=True)

# the corpus: every Pāḷi word of every text file
words = []  # (file, pidx, e, ti, core)
FILES = sorted(os.path.basename(f)[:-5] for f in glob.glob(f'{T}/public/static/text/*.json') if not os.path.basename(f).startswith('atta-'))
for f in FILES:
    d = json.load(open(f'{T}/public/static/text/{f}.json', encoding='utf-8'))
    for p, pg in enumerate(d['pages']):
        for e, en in enumerate(pg['pali']['entries']):
            for ti, t in enumerate(en['text'].split()):
                words.append((f, p, e, ti, score(t)))
cnt = Counter(w[4] for w in words)
at = {}
for i, w in enumerate(words):
    at[(w[0], w[1], w[2], w[3])] = i
print('corpus words', len(words), file=sys.stderr)

for it in items:
    it['wrongSi'], it['claimSi'] = SI[it['wrong']], SI[it['claim']]
    prim = [h for h in it['hits'] if h['pidx'] == it['pidx'] and h['e'] == it['ent']] or it['hits'][:1]
    it['primary'] = prim
    wc = [score(t) for t in prim[0]['tok'].split()]
    cc = [score(t) for t in it['claimSi'].split()]
    # 4. counts (one-word forms; for two words, the pair)
    def count(seq):
        if len(seq) == 1:
            return cnt[seq[0]]
        return sum(1 for i in range(len(words) - len(seq)) if words[i][4] == seq[0] and [words[i + k][4] for k in range(len(seq))] == seq)
    it['nWrong'], it['nClaim'] = count(wc), count(cc)
    # 1. every occurrence of the wrong form
    occ = []
    for i in range(len(words)):
        if words[i][4] == wc[0] and [words[i + k][4] for k in range(len(wc)) if i + k < len(words)] == wc:
            f, p, e, ti, _ = words[i]
            if any(h['pidx'] == p and h['e'] == e and h['ti'] == ti and f == it['file'] for h in prim):
                continue
            ctx = ' '.join(words[j][4] if j != i else '⟦' + ' '.join(wc) + '⟧' for j in range(max(0, i - 6), min(len(words), i + 7))
                           if words[j][:3] == words[i][:3] and not (i < j < i + len(wc)))
            occ.append(dict(file=f, pidx=p, e=e, ti=ti, ctx=ctx, scan=key_of(f, p, 'pali')))
    it['others'] = occ
    # 3. similar phrases: the word between the same neighbours elsewhere
    i0 = at[(it['file'], prim[0]['pidx'], prim[0]['e'], prim[0]['ti'])]
    prev = words[i0 - 1][4] if words[i0 - 1][:3] == words[i0][:3] else None
    i1 = i0 + len(wc)
    nxt = words[i1][4] if i1 < len(words) and words[i1][:3] == words[i0][:3] else None
    ph = {}
    for side, nb in (('prev', prev), ('next', nxt)):
        if not nb or len(nb) < 2:
            continue
        c = Counter()
        for i, w in enumerate(words):
            if w[4] != nb:
                continue
            j = i + 1 if side == 'prev' else i - len(wc)
            if 0 <= j < len(words) and words[j][:3] == w[:3]:
                c[' '.join(words[j + k][4] for k in range(len(wc)) if j + k < len(words))] += 1
        ph[side] = dict(nb=nb, forms=c.most_common(8))
    both = Counter()
    if prev and nxt:
        for i, w in enumerate(words):
            if w[4] == prev and i + 1 + len(wc) < len(words) and words[i + 1 + len(wc)][4] == nxt and words[i + 1 + len(wc)][:3] == w[:3]:
                both[' '.join(words[i + 1 + k][4] for k in range(len(wc)))] += 1
    ph['both'] = both.most_common(8)
    it['phrase'] = ph
    # 2. CST at the same place
    try:
        book, bname, lo, hi = CL.cst_range([it['key']])
        cs, notes = CL.cst_stream(book, lo, hi)
        ent = json.load(open(f'{T}/public/static/text/{it["file"]}.json', encoding='utf-8'))['pages'][prim[0]['pidx']]['pali']['entries'][prim[0]['e']]['text']
        toks = ent.split()
        win = toks[max(0, prim[0]['ti'] - 8): prim[0]['ti'] + len(wc) + 8]
        R = conv([score(t) for t in win if score(t)])
        br = [rcore(R[score(t)]) for t in win if score(t)]
        k_word = [score(t) for t in win if score(t)].index(wc[0]) if wc[0] in [score(t) for t in win] else None
        cw = [x[2] for x in cs]
        best, bi = 0, 0
        n = len(br)
        for s in range(0, max(1, len(cw) - n + 1)):
            r = SequenceMatcher(None, br, cw[s:s + n + 4], autojunk=False).ratio()
            if r > best:
                best, bi = r, s
        seg = cw[bi:bi + n + 4]
        sm = SequenceMatcher(None, br, seg, autojunk=False)
        mapped = None
        for tag, a1, a2, b1, b2 in sm.get_opcodes():
            if k_word is not None and a1 <= k_word < a2:
                mapped = (b1 + (k_word - a1 if tag == 'equal' else 0), b2 if tag != 'equal' else b1 + (k_word - a1) + len(wc))
        cst_words = seg
        mk = []
        for j, w in enumerate(cst_words):
            nt = notes.get(bi + j)
            mark = mapped and mapped[0] <= j < mapped[1]
            mk.append((w, mark, nt))
        cs_si = conv([w for w, *_ in mk] + [n[0] for *_, nt in mk if nt for n in nt], sinh=True)
        it['cst'] = dict(book=bname, ratio=round(best, 2),
                         text=' '.join(('⟦' + cs_si[w] + '⟧' if m else cs_si[w]) + (' {' + ', '.join(f'{cs_si[a]} ({b})' for a, b in nt) + '}' if nt else '')
                                       for w, m, nt in mk),
                         word=' '.join(cs_si[w] for w, m, _ in mk if m))
    except Exception as ex:  # noqa: BLE001
        it['cst'] = dict(error=repr(ex))
    print(it['id'], it['wrongSi'], it['nWrong'], it['claimSi'], it['nClaim'], len(it['others']), it['cst'].get('word'), it['cst'].get('ratio'), file=sys.stderr)

json.dump(items, open(os.path.join(HERE, 'analysis.json'), 'w'), ensure_ascii=False, indent=1)
