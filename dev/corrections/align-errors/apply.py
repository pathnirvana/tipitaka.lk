"""
The edits of <prefix>/edits.txt against the text: a dry run by default (every 'from' must be found; reports how often),
`apply` writes the text files.   usage: python3 apply.py <prefix> [auto|review|all] [apply]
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
    fl = json.load(open(f'{HERE}/{prefix}/flags.json')); out = []
    for l in open(f'{HERE}/{prefix}/edits.txt'):
        if l.startswith('#') or not l.strip(): continue
        n, lst, side, frm, to, ev = l.rstrip('\n').split('|')
        it = fl[int(n)]; out.append(dict(n=int(n), list=lst, side=side, frm=frm, to=to, ev=ev, file=it['file'], para=it['para'], page=it['pageNum'], code=it['code']))
    return out
def main():
    prefix = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'all'; write = 'apply' in sys.argv
    files = {}; bad = 0; res = []
    for e in load(prefix):
        if which != 'all' and e['list'] != which: continue
        d = files.setdefault(e['file'], json.load(open(os.path.join(TEXT, e['file'] + '.json'))))
        pi, ei = map(int, e['para'].split(':')); ent = d['pages'][pi]['pali' if e['side'] == 'p' else 'sinh']['entries'][ei]
        ms = list(pat(e['frm']).finditer(ent['text']))
        if len(ms) != 1 and not (len(ms) > 1 and e.get('first', True)):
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
LAST = {110, 147, 211, 376, 172}
ALL = {3}   # both occurrences
if __name__ == '__main__': main()
