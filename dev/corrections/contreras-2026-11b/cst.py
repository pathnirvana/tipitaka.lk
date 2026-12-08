"""CST at the place of each item: find the CST passage by its rarer words (any mūla book), align the BJT window with it
and mark the CST counterpart of the reported word. Updates analysis.json in place (it['cst'])."""
import json, math, os, re, sqlite3, sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
T = '/Volumes/2TB/node/tipitaka.lk'
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/pipeline')
import cst_links as CL  # noqa: E402
from analyze_lib import conv, rcore, score  # noqa: E402

cst = sqlite3.connect('/Volumes/2TB/node/cst/db/text.db')
paras = []  # (book name, idx, tokens, notes)
inv = defaultdict(set)
for bname, idx, txt in cst.execute("SELECT b.name, p.idx, p.text FROM para p JOIN book b ON b.id = p.book_id WHERE b.name LIKE '%.mul' ORDER BY b.id, p.idx"):
    toks = [CL.nig(w) for w in CL.cst_tokens(txt)]
    paras.append((bname, idx, toks, CL.cst_notes(txt)))
    for w in set(toks):
        inv[w].add(len(paras) - 1)
N = len(paras)
print('cst paras', N, file=sys.stderr)

PREF = [('vp-prj', ('vin01m',)), ('vp-mv', ('vin02m2',)), ('mn-', ('s020',)), ('an-', ('s040',)), ('kn-khp', ('s0501',)),
        ('kn-dhp', ('s0502',)), ('kn-ud', ('s0503',)), ('kn-snp', ('s0505',)), ('kn-vv', ('s0506',)), ('kn-pv', ('s0507',)),
        ('kn-thag', ('s0508',)), ('kn-mn', ('s0515', 's0516')), ('kn-ap', ('s0510',))]
items = json.load(open(os.path.join(HERE, 'analysis.json'), encoding='utf-8'))
texts = {}
wins = {}
for it in items:
    f = it['file']
    texts.setdefault(f, json.load(open(f'{T}/public/static/text/{f}.json', encoding='utf-8')))
    p = it['primary'][0]
    toks = [score(t) for t in texts[f]['pages'][p['pidx']]['pali']['entries'][p['e']]['text'].split()]
    nw = len(it['primary'][0]['tok'].split())
    lo = max(0, p['ti'] - 10)
    win = [t for t in toks[lo:p['ti'] + nw + 10]]
    k = p['ti'] - lo
    wins[it['id']] = (win, k, nw)
R = conv({t for w, _, _ in wins.values() for t in w if t})

for it in items:
    win, k, nw = wins[it['id']]
    br = [CL.nig(rcore(R[t])) if t else '' for t in win]
    ctxw = [w for j, w in enumerate(br) if w and not (k <= j < k + nw)]
    sc = Counter()
    for w in set(ctxw):
        if w in inv and len(inv[w]) < N / 20:
            idf = math.log(N / len(inv[w]))
            for pi in inv[w]:
                sc[pi] += idf
    pref = next((v for kp, v in PREF if it['key'].startswith(kp)), ())
    for pi in list(sc):
        if paras[pi][0].startswith(pref) and pref:
            sc[pi] *= 1.6
    best = None
    cands = [pi for pi, _ in sc.most_common(400) if pref and paras[pi][0].startswith(pref)][:5]
    for pi in cands + [pi for pi, _ in sc.most_common(3) if pi not in cands]:
        bonus = 0.08 if pref and paras[pi][0].startswith(pref) else 0
        seq = paras[pi - 1][2] + paras[pi][2] + (paras[pi + 1][2] if pi + 1 < N else []) if pi > 0 else paras[pi][2]
        off = len(paras[pi - 1][2]) if pi > 0 else 0
        n = len(br)
        for s in range(0, max(1, len(seq) - n + 1)):
            r = SequenceMatcher(None, br, seq[s:s + n + 3], autojunk=False).ratio() + bonus
            if not best or r > best[0]:
                best = (r, pi, max(0, s - 4) - off, seq[max(0, s - 4):s + n + 7])
    if not best:
        it['cst'] = dict(error='not found')
        continue
    r, pi, s, seg = best
    sm = SequenceMatcher(None, br, seg, autojunk=False)
    mapped = set()
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        for j in range(k, k + nw):
            if a1 <= j < a2:
                if tag == 'equal':
                    mapped.add(b1 + j - a1)
                elif b2 > b1:
                    mapped.add(max(range(b1, b2), key=lambda b: SequenceMatcher(None, br[j], seg[b]).ratio()))
    bname, idx, ptoks, notes = paras[pi]
    words = []
    for j, w in enumerate(seg):
        pos = s + j  # position in paragraph pi (may be negative: the previous one)
        nt = notes.get(pos) if 0 <= pos < len(ptoks) else None
        words.append((w, j in mapped, nt))
    it['cst'] = dict(book=bname, para=idx, ratio=round(min(r, 1), 2), _w=words)

S = conv({w for it in items for w, *_ in it['cst'].get('_w', [])} |
         {a for it in items for *_, nt in it['cst'].get('_w', []) if nt for a, _ in nt}, sinh=True)
for it in items:
    c = it['cst']
    if '_w' not in c:
        continue
    ws = c.pop('_w')
    c['text'] = ' '.join(('⟦' + S[w] + '⟧' if m else S[w]) + (' {' + ', '.join(f'{S[a]} ({b})' for a, b in nt) + '}' if nt else '') for w, m, nt in ws)
    c['word'] = ' '.join(S[w] for w, m, _ in ws if m)
    c['notes'] = [f'{S[a]} ({b})' for w, m, nt in ws if m and nt for a, b in nt]
    print(it['id'], it['wrongSi'], '|', c['word'], c['notes'], c['ratio'], c['book'], file=sys.stderr)
json.dump(items, open(os.path.join(HERE, 'analysis.json'), 'w'), ensure_ascii=False, indent=1)
