import json, re
from collections import defaultdict
T = '/Volumes/2TB/node/tipitaka.lk/public/static/text'
E = json.load(open('edits-dilhani.json'))
by = defaultdict(list)
for e in E: by[(e['file'], e['pidx'], e['e'])].append(e)
files = defaultdict(list)
for k, es in by.items(): files[k[0]].append((k, es))
n = 0
for f, groups in files.items():
    path = f'{T}/{f}.json'
    raw = open(path, encoding='utf-8').read()
    d = json.loads(raw)
    for (f_, p, ei), es in groups:
        old = d['pages'][p]['pali']['entries'][ei]['text']
        spans = list(re.finditer(r'\S+', old))
        new = old
        for e in sorted(es, key=lambda x: -x['ti']):
            a, b = spans[e['ti']].start(), spans[e['ti'] + e['n'] - 1].end()
            assert new[a:b] == e['frm'], (e, new[a:b])
            new = new[:a] + e['to'] + new[b:]
            n += 1
        jo, jn = json.dumps(old, ensure_ascii=False), json.dumps(new, ensure_ascii=False)
        assert raw.count(jo) == 1, (f, p, ei, raw.count(jo))
        raw = raw.replace(jo, jn)
    json.loads(raw)
    open(path, 'w', encoding='utf-8').write(raw)
print('applied', n, 'edits in', len(files), 'files')
