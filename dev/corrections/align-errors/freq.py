"""
Pāḷi-side items of the review page: how often the present and the proposed word occur elsewhere in the BJT Pāḷi, and
the other places of the present word.   usage: python3 freq.py <page dir>   (updates <page dir>/items.json)
"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TEXT = os.path.join(HERE, '..', '..', '..', 'public', 'static', 'text')
out = sys.argv[1]; W = re.compile('[඀-෿]+')
def toks(t): return W.findall(re.sub(r'\{[^}]*\}|\*\*|__|‍', '', t))
tree = json.load(open(os.path.join(HERE, '..', '..', '..', 'e2e', 'legacy', 'goldens', 'tree.json')))
by = collections.defaultdict(list)
for k, v in tree.items(): by[v[5]].append((tuple(v[3]), k, v[0]))
for f in by: by[f].sort()
def key(file, pos):
    best = (file, '')
    for st, k, name in by.get(file, []):
        if st <= pos: best = (k, name)
    return best
idx = collections.defaultdict(list)   # word -> [(file, pi, ei, token index)]
ents = {}
for f in sorted(glob.glob(TEXT + '/*.json')):
    b = os.path.basename(f)[:-5]
    if b.startswith('atta-'): continue
    d = json.load(open(f))
    for pi, p in enumerate(d['pages']):
        for ei, e in enumerate(p['pali']['entries']):
            ts = toks(e['text']); ents[b, pi, ei] = (ts, p['pageNum'])
            for i, w in enumerate(ts): idx[w].append((b, pi, ei, i))
items = json.load(open(out + '/items.json')); n = 0
for it in items:
    it.pop('freq', None)
    if it['cat'] == 'gap' or it['side'] != 'p': continue
    a, b = toks(it['frm']), toks(it['to'])
    if len(a) != len(b): continue                       # words added or removed: a count of one word says nothing
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    if len(diff) != 1: continue
    wrong, right = diff[0]
    occ = idx.get(wrong, [])
    places = []
    for (f, pi, ei, i) in occ:
        ts, pg = ents[f, pi, ei]
        if f == it['file'] and pg == it['page'] and ' '.join(toks(it['a'])[-3:]) in ' '.join(ts[max(0, i - 4):i]): continue   # this very place
        k, name = key(f, (pi, ei))
        places.append(dict(file=f, key=k, name=name, page=pg, ctx=' '.join(ts[max(0, i - 6):i]) + ' ⟦' + wrong + '⟧ ' + ' '.join(ts[i + 1:i + 7])))
    it['freq'] = dict(wrong=wrong, right=right, nWrong=len(places), nRight=len(idx.get(right, [])), places=places[:40]); n += 1
    print(it['id'], it['cat'], wrong, len(places), '|', right, len(idx.get(right, [])))
json.dump(items, open(out + '/items.json', 'w'), ensure_ascii=False)
print(n, 'items with counts')
