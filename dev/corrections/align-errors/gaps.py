"""
Proposals for the book gaps: reads <prefix>/gaps.txt (n|from|to|why), checks that every `from` occurs exactly once in
the typed Sinhala entry, and adds frm / to / why to the gap items of the review page.
usage: python3 gaps.py <prefix> [<page dir>]      (without a page dir: check only)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pali-print'))
from diff import TEXT
from apply import pat, splice, ZW

def load(prefix):
    fl = json.load(open(f'{HERE}/{prefix}/flags.json')); out = {}; docs = {}; bad = 0
    for l in open(f'{HERE}/{prefix}/gaps.txt'):
        if l.startswith('#') or not l.strip(): continue
        n, frm, to, why = l.rstrip('\n').split('|'); f = fl[int(n)]; pi, ei = map(int, f['para'].split(':'))
        d = docs.setdefault(f['file'], json.load(open(os.path.join(TEXT, f['file'] + '.json'))))
        text = d['pages'][pi]['sinh']['entries'][ei]['text']; ms = list(pat(frm).finditer(text))
        if len(ms) != 1: print(f'#{n}: `from` found {len(ms)} times'); bad += 1; continue
        m = ms[0]; new, a, end = splice(text, m, frm.replace(ZW, ''), to.replace(ZW, ''), 's')
        out[n] = dict(frm=m.group(0), to=new[m.start():end], why=why, file=f['file'], para=f['para'])
    return out, bad

if __name__ == '__main__':
    prefix = sys.argv[1]; props, bad = load(prefix); print(len(props), 'proposals,', bad, 'not placed')
    if len(sys.argv) > 2 and not bad:
        fn = sys.argv[2] + '/items.json'; items = json.load(open(fn)); miss = []
        for it in items:
            if it['cat'] != 'gap': continue
            p = props.get(it['id'])
            if p: it.update(frm=p['frm'], to=p['to'], why=p['why'])
            else: miss.append(it['id'])
        json.dump(items, open(fn, 'w'), ensure_ascii=False); print('gaps without a proposal:', miss)
