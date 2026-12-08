"""Parse list.txt and find each reported word in the BJT Pāḷi text.

Jorge's words are romanised from our text, so the entry tokens are romanised the same way and compared.
-> items.json: [{id, book, page, ent, key, wrong, claim, times, file, pidx, hits:[{pidx, e, tok, ti, ctx}], how}]
"""
import json, os, re, sqlite3, subprocess, sys
from rapidfuzz.distance import Levenshtein

T = '/Volumes/2TB/node/tipitaka.lk'
ROMAN = '/Volumes/2TB/node/misc-ai/bjt-scans/pipeline/lib/roman.mjs'
db = sqlite3.connect(f'{T}/db/text.db')
PUNCT = '“”‘’"\'.,:;!?–—-[](){}0123456789 '


def conv(strings, sinh=False):
    r = subprocess.run(['node', ROMAN] + (['--sinh'] if sinh else []), input=json.dumps(sorted(set(strings))),
                       capture_output=True, text=True, cwd=os.path.dirname(ROMAN), check=True)
    return json.loads(r.stdout)


def core(s):
    s = re.sub(r'\{\w+\}', '', s)
    return s.strip(PUNCT).lower()


_files = {}
def load(f):
    if f not in _files:
        _files[f] = json.load(open(f'{T}/public/static/text/{f}.json', encoding='utf-8'))
    return _files[f]


items = []
for n, line in enumerate(l for l in open(os.path.join(os.path.dirname(__file__), 'list.txt'), encoding='utf-8') if l.strip()):
    m = re.match(r'\s*book (\d+), p\. (\d+)-(\d+) \(([\w-]+)\): (.*)$', line)
    book, page, ent, key, rest = int(m[1]), int(m[2]), int(m[3]), m[4], m[5]
    for k, part in enumerate(rest.split('; ')):
        w, c = [x.strip() for x in part.split(' → ')]
        times = 1
        mm = re.search(r' x(\d+)', w)
        if mm:
            times, w = int(mm[1]), w.replace(mm[0], '')
        items.append(dict(id=f'{n + 1}' + ('abc'[k] if ';' in rest else ''), book=book, page=page, ent=ent, key=key,
                          wrong=w, claim=c, times=times))

fid = {}
for it in items:
    row = db.execute('select f.name, f.id from node n join file f on f.id=n.file_id where n.key=?', (it['key'],)).fetchone()
    it['file'] = row[0]
    fid[row[0]] = row[1]
    pg = db.execute('select page_idx from page where file_id=? and page_num=?', (row[1], it['page'])).fetchall()
    it['pidx'] = pg[0][0] if pg else None

# romanise every token of the pages concerned (and the next/previous page, in case the page number is off by one)
toks = set()
for it in items:
    pages = load(it['file'])['pages']
    for p in (it['pidx'] - 1, it['pidx'], it['pidx'] + 1):
        if 0 <= p < len(pages):
            for e in pages[p]['pali']['entries']:
                toks.update(e['text'].replace('‍', '').split())
R = conv(toks)

for it in items:
    pages = load(it['file'])['pages']
    want = [core(x) for x in it['wrong'].split()]
    found = []
    for pass_ in ('exact', 'fuzzy'):
        for p in sorted((it['pidx'], it['pidx'] - 1, it['pidx'] + 1), key=lambda p: abs(p - it['pidx'])):
            if not 0 <= p < len(pages):
                continue
            for ei, e in enumerate(pages[p]['pali']['entries']):
                ts = e['text'].replace('‍', '').split()
                for ti in range(len(ts) - len(want) + 1):
                    got = [core(R[t]) for t in ts[ti:ti + len(want)]]
                    ok = got == want if pass_ == 'exact' else \
                        Levenshtein.distance(' '.join(got), ' '.join(want)) <= max(1, len(' '.join(want)) // 6)
                    if ok:
                        found.append(dict(pidx=p, e=ei, ti=ti, n=len(want), tok=' '.join(ts[ti:ti + len(want)]),
                                          ctx=' '.join(ts[max(0, ti - 6):ti]) + ' ⟦' + ' '.join(ts[ti:ti + len(want)]) + '⟧ ' +
                                          ' '.join(ts[ti + len(want):ti + len(want) + 6])))
            if found:
                break
        if found:
            it['how'] = pass_
            break
    if not found:
        it['how'] = 'none'
    it['hits'] = found

json.dump(items, open(os.path.join(os.path.dirname(__file__), 'items.json'), 'w'), ensure_ascii=False, indent=1)
for it in items:
    flag = '' if it['how'] == 'exact' and len(it['hits']) == it['times'] and it['hits'][0]['e'] == it['ent'] else ' <<<'
    print(it['id'], it['file'], it['pidx'], it['ent'], it['wrong'], it['how'], len(it['hits']), it['times'],
          [(h['pidx'], h['e'], h['tok']) for h in it['hits']][:3], flag)
