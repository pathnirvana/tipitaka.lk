"""
The edits of <prefix>/edits.txt against the text: a dry run by default (every 'from' must be found; reports how often),
`apply` writes the text files. With <prefix>/decisions.json (the proofreader's choices, {"<item>": {"choice", "value", "note"}})
a review edit is made only where the choice is `apply`, or `custom` with a value; an auto edit unless it is `skip`.   usage: python3 apply.py <prefix> [auto|review|all] [apply]
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = os.path.join(HERE, '..', '..', '..', 'public', 'static', 'text')
ZW = '‍'
def pat(s): return re.compile((ZW + '?').join(re.escape(c) for c in s.replace(ZW, '')))
PAIRS = set(json.load(open(os.path.join(HERE, 'zwj-pairs.json'))))   # consonant pairs the Sinhala side types with a ZWJ (ක්‍ෂ ත්‍ථ ර්‍ම ්‍ය ්‍ර ...)
def zwj(s, side):
    s = s.replace(ZW, '')
    return re.sub('([\u0d9a-\u0dc6])\u0dca(?=([\u0d9a-\u0dc6]))', lambda m: m[0] + (ZW if m[1] + m[2] in PAIRS else ''), s) if side == 's' else s
def splice(text, m, frm, to, side):
    """replaces only the letters that differ, so the ZWJs of the unchanged letters stay as typed"""
    p = 0
    while p < min(len(frm), len(to)) and frm[p] == to[p]: p += 1
    q = 0
    while q < min(len(frm), len(to)) - p and frm[-1 - q] == to[-1 - q]: q += 1
    raw = m.group(0); idx = [i for i, c in enumerate(raw) if c != ZW] + [len(raw)]   # raw offset of each letter
    a = m.start() + idx[p]; b = m.start() + (idx[len(frm) - q] if q else len(raw))
    mid = zwj(to[p:len(to) - q], side)
    return text[:a] + mid + text[b:], a, a + len(mid) + (m.end() - b)

def load(prefix):
    fl = json.load(open(f'{HERE}/{prefix}/flags.json')); out = []; docs = {}
    for l in open(f'{HERE}/{prefix}/edits.txt'):
        if l.startswith('#') or not l.strip(): continue
        n, lst, side, frm, to, ev = l.rstrip('\n').split('|')
        every = frm.startswith('*'); frm = frm.lstrip('*')
        if '@' in n:   # a place without a flag of its own: file@page:entry
            f, para = n.split('@'); d = docs.setdefault(f, json.load(open(os.path.join(TEXT, f + '.json'))))
            out.append(dict(n=n, list=lst, side=side, frm=frm, to=to, ev=ev, file=f, para=para, page=d['pages'][int(para.split(':')[0])]['pageNum'], code='ty', every=every))
        else:
            it = fl[int(n)]; out.append(dict(n=int(n), list=lst, side=side, frm=frm, to=to, ev=ev, file=it['file'], para=it['para'], page=it['pageNum'], code=it['code'], every=every))
    return out
def tables(prefix):
    f = f'{HERE}/{prefix}/book.json'; c = json.load(open(f)) if os.path.exists(f) else {}
    return set(c.get('last', [])), set(c.get('all', []))
def decided(prefix, edits):
    f = f'{HERE}/{prefix}/decisions.json'
    if not os.path.exists(f): return edits
    D = json.load(open(f)); out = []; left = []
    for e in edits:
        d = D.get(str(e['n']), {}); c = d.get('choice')
        if e['list'] == 'auto': ok = c != 'skip'
        else:
            ok = c == 'apply' or (c == 'custom' and bool(d.get('value')))
            if ok and c == 'custom': e['to'] = d['value']
        (out if ok else left).append(e)
    if left: print('not applied by decision:', ' '.join(f"#{e['n']}" for e in left))
    return out
def main():
    prefix = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'all'; write = 'apply' in sys.argv
    files = {}; bad = 0; res = []; LAST, ALL = tables(prefix)
    for e in decided(prefix, [e for e in load(prefix) if which in ('all', e['list'])]):
        d = files.setdefault(e['file'], json.load(open(os.path.join(TEXT, e['file'] + '.json'))))
        pi, ei = map(int, e['para'].split(':')); ent = d['pages'][pi]['pali' if e['side'] == 'p' else 'sinh']['entries'][ei]
        ms = list(pat(e['frm']).finditer(ent['text']))
        if e['every'] and ms:
            e['before'] = ent['text'][max(0, ms[0].start() - 40):ms[0].end() + 40]
            for m in reversed(ms): ent['text'] = splice(ent['text'], m, e['frm'].replace(ZW, ''), e['to'].replace(ZW, ''), e['side'])[0]
            e['after'] = ent['text'][max(0, ms[0].start() - 40):ms[0].end() + 40]; e['times'] = len(ms); res.append(e); continue
        if not ms:
            bad += 1; print('NOT FOUND' if not ms else f'{len(ms)} TIMES', e['n'], e['file'], e['para'], e['frm'][:50]); continue
        m = ms[-1] if e['n'] in LAST else ms[0]
        if e['n'] in ALL and len(ms) > 1: ent['text'] = splice(ent['text'], ms[1], e['frm'].replace(ZW, ''), e['to'].replace(ZW, ''), e['side'])[0]
        if len(ms) > 1: print(f'  note: #{e["n"]} "{e["frm"][:30]}" occurs {len(ms)} times, taking the', 'last' if e['n'] in LAST else 'first')
        new, a, b = splice(ent['text'], m, e['frm'].replace(ZW, ''), e['to'].replace(ZW, ''), e['side'])
        e['before'] = ent['text'][max(0, m.start() - 40):m.end() + 40]; e['after'] = new[max(0, m.start() - 40):b + 40]
        ent['text'] = new; res.append(e)
    json.dump(res, open(f'{HERE}/{prefix}/planned.json', 'w'), ensure_ascii=False, indent=1)
    print(len(res), 'edits ok,', bad, 'failed')
    if write and not bad:
        for f, d in files.items(): open(os.path.join(TEXT, f + '.json'), 'w').write(json.dumps(d, ensure_ascii=False, indent=4))
        print('written', list(files))
if __name__ == '__main__': main()
