import json, os, sys
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/scripts')
from scans import key_of, img_path, fetch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_lib import conv
T = '/Volumes/2TB/node/tipitaka.lk'
A = json.load(open('analysis.json'))
SKIP_OTHERS = {'9', '11', '12', '24', '39', '40', '105', '15b', '137', '138'}  # valid words elsewhere / not about the word
texts = {}
def ent(f, p, e):
    texts.setdefault(f, json.load(open(f'{T}/public/static/text/{f}.json')))
    return texts[f]['pages'][p]['pali']['entries'][e]['text']
tasks, seen = [], {}
def add(item, f, p, e, ti, n, kind):
    k = (f, p, e, ti)
    if k in seen:
        seen[k]['items'].append(item['id']); return seen[k]['tid']
    toks = ent(f, p, e).split()
    nth = sum(1 for x in toks[:ti] if x == toks[ti])
    t = dict(tid=f't{len(tasks)}', items=[item['id']], kind=kind, file=f, pidx=p, e=e, ti=ti,
             image=fetch(key_of(f, p, 'pali')), word=' '.join(toks[ti:ti + n]),
             occurrence=f'{nth + 1} of {sum(1 for x in toks if x == toks[ti])} in this paragraph',
             paragraph_start=' '.join(toks[:8]),
             context=' '.join(toks[max(0, ti - 10):ti]) + ' ⟦' + ' '.join(toks[ti:ti + n]) + '⟧ ' + ' '.join(toks[ti + n:ti + n + 10]))
    try:
        nx = key_of(f, p + 1, 'pali'); t['image_next_page'] = fetch(nx) if nx != key_of(f, p, 'pali') else None
    except Exception: t['image_next_page'] = None
    tasks.append(t); seen[k] = t; return t['tid']
done_words = set()
for it in A:
    it['ptids'] = [add(it, it['file'], h['pidx'], h['e'], h['ti'], h['n'], 'reported') for h in it['primary']]
for it in A:
    it['otids'] = []
    if it['id'] in SKIP_OTHERS or it['wrongSi'] in done_words: continue
    if 0 < len(it['others']) <= 20:
        done_words.add(it['wrongSi'])
        it['otids'] = [add(it, o['file'], o['pidx'], o['e'], o['ti'], len(it['primary'][0]['tok'].split()), 'elsewhere') for o in it['others']]
json.dump(A, open('analysis.json', 'w'), ensure_ascii=False, indent=1)
R = conv({t['context'] for t in tasks})
for t in tasks: t['context_roman'] = R[t['context']]
json.dump(tasks, open('tasks.json', 'w'), ensure_ascii=False, indent=1)
print(len(tasks), sum(t['kind'] == 'elsewhere' for t in tasks))
