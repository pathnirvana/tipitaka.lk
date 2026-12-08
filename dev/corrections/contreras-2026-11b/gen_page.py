import json, os, re, subprocess, sys
sys.path.insert(0, '.')
from analyze_lib import score
OUT = '/private/tmp/claude-501/-Volumes-2TB-node-tipitaka-lk/79b98154-2df3-43ec-8169-05ffef8ab371/scratchpad/page-nov'
os.makedirs(f'{OUT}/crops', exist_ok=True)
F = json.load(open('final.json'))
files = {}
for it in F:
    it['primaryCore'] = score(it['wrongSi'])
    for r in it['readings']:
        if r.get('crop'):
            name = f"{r['tid']}.jpg"
            dst = f'{OUT}/crops/{name}'
            if not os.path.exists(dst):
                subprocess.run(['magick', r['crop'], '-resize', '1100x>', '-quality', '72', dst], check=True)
            r['cropFile'] = name; files[f'crops/{name}'] = dst
        r.pop('crop', None)
    if it.get('checks'):
        it['checks']['occ'] = it['checks']['occ'][:40] + [dict(file='', ctx='', scan='', url='')] * 0
        it['checks']['nOcc'] = len(it['checks']['occ'])
# keep the full count of other places for the list caption
A = {a['id']: a for a in json.load(open('analysis.json'))}
for it in F:
    if it.get('checks'):
        full = len(A[it['id']]['others'])
        it['checks']['occ'] = it['checks']['occ'] + [None] * (full - len(it['checks']['occ']))
html = open('page-head.html').read() + '\n' + open('page-body.html').read().replace('__ITEMS__', json.dumps(F, ensure_ascii=False).replace('</', '<\\/'))
open(f'{OUT}/index.html', 'w').write(html)
json.dump(files, open(f'{OUT}/files.json', 'w'))
print(len(F), len(files), os.path.getsize(f'{OUT}/index.html'))
