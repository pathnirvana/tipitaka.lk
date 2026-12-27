"""
Every Pāḷi edit of <prefix>/edits.txt against the earlier Pāḷi print pass (../pali-print/<book>/decisions.json and
changes.json): does it touch a word that pass changed, or a place where it kept the typed word?
usage: python3 prior.py <prefix>
"""
import collections, difflib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); prefix = sys.argv[1]; PP = f'{HERE}/../pali-print/{prefix}'
Z = re.compile('[​-‍]'); W = re.compile('[඀-෿]+')
def ws(t): return W.findall(Z.sub('', re.sub(r'\{[^}]*\}|\*\*|__', '', t or '')))
def diff(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False); o, n = [], []
    for t, i1, i2, j1, j2 in sm.get_opcodes():
        if t != 'equal': o += a[i1:i2]; n += b[j1:j2]
    return o, n
dec = json.load(open(PP + '/decisions.json')); ch = json.load(open(PP + '/changes.json')); fl = json.load(open(f'{HERE}/{prefix}/flags.json'))
byD, byC = collections.defaultdict(list), collections.defaultdict(list)
for d in dec: byD[d['file'], d['page'], d['entry']].append(d)
for c in ch: byC[c['file'], c['page'], c['entry']].append(c)
tot = collections.Counter()
for l in open(f'{HERE}/{prefix}/edits.txt'):
    if l.startswith('#') or not l.strip(): continue
    n, lst, side, frm, to, ev = l.rstrip('\n').split('|')
    if side != 'p': continue
    f, para = n.split('@') if '@' in n else (fl[int(n)]['file'], fl[int(n)]['para'])
    pi, ei = map(int, para.split(':')); old, new = diff(ws(frm.lstrip('*')), ws(to)); out = []; kind = 'no record'
    for c in byC.get((f, pi, ei), []):
        cb, ca = diff(ws(c['before']), ws(c['after']))
        if set(ca) & set(old) or set(cb) & set(new): out.append(f"    CHANGED by the print pass: {' '.join(cb) or '∅'} → {' '.join(ca) or '∅'}"); kind = 'touches a change'
    for d in byD.get((f, pi, ei), []):
        if (set(ws(d.get('typed', ''))) | set(ws(d.get('ocr', '')))) & (set(old) | set(new)):
            out.append(f"    looked at: typed «{d.get('typed')}» print «{d.get('ocr')}» → {d.get('dec')}")
            if kind == 'no record': kind = 'kept typed' if str(d.get('dec')).startswith('typed') else 'left open / print'
            elif kind == 'left open / print' and str(d.get('dec')).startswith('typed'): kind = 'kept typed'
    tot[lst, kind] += 1
    if out: print(f"#{n} [{lst}] {f} {para}: {' '.join(old) or '∅'} → {' '.join(new) or '∅'}"); print('\n'.join(out))
for k, v in sorted(tot.items()): print(v, *k)
