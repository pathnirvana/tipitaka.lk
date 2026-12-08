import json, os, sys
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/scripts')
from scans import key_of, fetch
sys.path.insert(0, '.')
from analyze_lib import conv
T = '/Volumes/2TB/node/tipitaka.lk'
A = {a['id']: a for a in json.load(open('analysis.json'))}
old = {(t['file'], t['pidx'], t['e'], t['ti']) for t in json.load(open('tasks.json'))}
texts = {}
def ent(f, p, e):
    texts.setdefault(f, json.load(open(f'{T}/public/static/text/{f}.json')))
    return texts[f]['pages'][p]['pali']['entries'][e]['text']
tasks = []
for iid, filt in (('21', None), ('24', None), ('39', 'kn-ud')):
    for o in A[iid]['others']:
        k = (o['file'], o['pidx'], o['e'], o['ti'])
        if k in old or (filt and o['file'] != filt): continue
        old.add(k)
        toks = ent(*k[:3]).split(); ti = o['ti']
        t = dict(tid=f'u{len(tasks)}', item=iid, file=o['file'], pidx=o['pidx'], e=o['e'], ti=ti, image=fetch(key_of(o['file'], o['pidx'], 'pali')),
                 word=toks[ti], occurrence=f"{sum(1 for x in toks[:ti] if x == toks[ti]) + 1} of {toks.count(toks[ti])} in this paragraph",
                 paragraph_start=' '.join(toks[:8]), context=' '.join(toks[max(0, ti - 10):ti]) + ' ⟦' + toks[ti] + '⟧ ' + ' '.join(toks[ti + 1:ti + 11]))
        try:
            nx = key_of(o['file'], o['pidx'] + 1, 'pali'); t['image_next_page'] = fetch(nx) if nx != key_of(o['file'], o['pidx'], 'pali') else None
        except Exception: t['image_next_page'] = None
        tasks.append(t)
R = conv({t['context'] for t in tasks})
for t in tasks: t['context_roman'] = R[t['context']]
json.dump(tasks, open('tasks2.json', 'w'), ensure_ascii=False, indent=1)
S = '/private/tmp/claude-501/-Volumes-2TB-node-tipitaka-lk/79b98154-2df3-43ec-8169-05ffef8ab371/scratchpad/c3'
tasks.sort(key=lambda t: t['image'])
for n in range(3):
    b = tasks[n * len(tasks) // 3:(n + 1) * len(tasks) // 3]
    json.dump([{k: t[k] for k in ('tid','image','image_next_page','paragraph_start','context','context_roman','word','occurrence')} for t in b], open(f'{S}/batch2_{n}.json', 'w'), ensure_ascii=False, indent=1)
    print(n, len(b))
from collections import Counter
print(Counter(t['item'] for t in tasks), Counter(t['file'] for t in tasks).most_common(30))
