"""
Typed Pāḷi against the print: a first decision for every deviation of diff.py, with the CST text as a third witness.

The typed reading and the print (OCR) reading are each put back into the typed words around them and looked up
in the CST text of the book (Devanāgarī, converted to Sinhala letters; spaces, punctuation and vowel length ignored).

  print   OCR and CST agree against the typed text      -> take the print
  typed   CST has the typed reading, not the OCR one    -> keep the typed text
  read    CST has both or neither                       -> the scan has to be read

usage: python3 dev/corrections/pali-print/decide.py <book>   -> <book>/decisions.json + a summary
"""
import collections, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CST = '/Volumes/2TB/node/critical/pali-sources/cst/deva master/%s.mul.xml'
FILES = {'khp': ['s0501m'], 'dhp': ['s0502m'], 'ud': ['s0503m'], 'iti': ['s0504m'], 'snp': ['s0505m'], 'vv': ['s0506m'], 'pv': ['s0507m'], 'thag': ['s0508m'], 'thig': ['s0509m'], 'bv': ['s0511m'], 'cp': ['s0512m'], 'ap': ['s0510m1', 's0510m2'], 'jat': ['s0513m', 's0514m'], 'jat-22': ['s0514m'], 'mn': ['s0515m'], 'nc': ['s0516m'], 'ps': ['s0517m'], 'nett': ['s0519m'], 'petk': ['s0520m'], 'vp-prj': ['vin01m'], 'vp-pct': ['vin02m1'], 'vp-mv': ['vin02m2'], 'vp-cv': ['vin02m3'], 'vp-pv': ['vin02m4'], 'dn-1': ['s0101m'], 'dn-2': ['s0102m'], 'dn-3': ['s0103m'], 'mn-1': ['s0201m'], 'mn-2': ['s0202m'], 'mn-3': ['s0203m'], 'sn-1': ['s0301m'], 'sn-2': ['s0302m'], 'sn-3': ['s0303m'], 'sn-4': ['s0304m'], 'sn-5': ['s0305m'], 'an-1': ['s0401m'], 'an-2': ['s0402m1'], 'an-3': ['s0402m2'], 'an-4': ['s0402m3'], 'an-5': ['s0403m1'], 'an-6': ['s0403m2'], 'an-7': ['s0403m3'], 'an-8': ['s0404m1'], 'an-9': ['s0404m2'], 'an-10': ['s0404m3'], 'an-11': ['s0404m4']}
DEVA = dict(zip('अआइईउऊएओकखगघङचछजझञटठडढणतथदधनपफबभमयरलवसहळंािीुूेो्', 'අආඉඊඋඌඑඔකඛගඝඞචඡජඣඤටඨඩඪණතථදධනපඵබභමයරලවසහළංාිීුූෙෝ'))


def exact(t):
    return re.sub(r'[^\u0d80-\u0dff]', '', re.sub(r'\{[^}]*\}', '', t))   # Sinhala letters only


def norm(t):
    return exact(t).replace('ූ', 'ු').replace('ී', 'ි').replace('ඊ', 'ඉ').replace('ඌ', 'උ')


def cst(book):
    out = []
    for n in FILES[book[3:] if book.startswith('kn-') else book]:   # the table is keyed without the kn- prefix
        f = CST % n
        if not os.path.exists(f): f = f.replace('.mul.', '.nrf.')   # Peṭakopadesa
        t = open(f, 'rb').read().decode('utf-16')
        t = t[t.find('<body'):]
        t = re.sub(r'<note>.*?</note>', '', t, flags=re.S)
        t = re.sub(r'<[^>]+>', ' ', t)
        out.append(''.join(DEVA.get(c, c) for c in t))
    return ' '.join(out)


def main():
    book = sys.argv[1]
    CX = exact(cst(book)); C = norm(CX)
    D = json.load(open(os.path.join(ROOT, book, 'deviations.json')))
    pages = collections.defaultdict(list)
    for d in D: pages[(d['file'], d['page'])].append(d)
    out, tally = [], collections.Counter()
    for d in D:
        if d['sort'] in ('space', 'edge'): continue   # ocr-noise is kept: in a small book the word counts say little
        # a block that only moved on the page (columns read in another order)
        sib = pages[(d['file'], d['page'])]
        if len(norm(d['typed'] + d['ocr'])) > 12 and (not d['typed'] or not d['ocr']):
            me = norm(d['typed'] or d['ocr'])
            if any(x is not d and me in norm(x['ocr'] if d['typed'] else x['typed']) for x in sib): tally['moved'] += 1; continue
        ev = {}
        for k in (6, 3, 1):
            b, a = ''.join(d['before'][-k:]), ''.join(d['after'][:k])
            ev[k] = (C.count(norm(b + d['typed'] + a)), C.count(norm(b + d['ocr'] + a)))
        ct, cp = next((ev[k] for k in (6, 3, 1) if any(ev[k])), (0, 0))
        if d['kind'] == 'num': dec = 'num'
        elif norm(d['typed']) == norm(d['ocr']):      # only vowel length differs: look it up with the length kept
            b, a = ''.join(d['before'][-1:]), ''.join(d['after'][:1])
            xt, xp = CX.count(exact(b + d['typed'] + a)), CX.count(exact(b + d['ocr'] + a))
            ev['x'] = (xt, xp)
            ft, fo = min(d['ft'] or [0]), min(d['fo'] or [0])
            dec = 'print' if (xp and not xt) or (not xt and fo >= 10 * max(ft, 1)) else 'typed' if (xt and not xp) or (not xp and ft >= 10 * max(fo, 1)) else 'read'
            dec += '-len'
        elif cp and not ct: dec = 'print'
        elif ct and not cp: dec = 'typed'
        elif cp > 5 * ct and cp >= 5: dec = 'print?'
        elif ct > 5 * cp and ct >= 5: dec = 'typed?'
        else: dec = 'read'
        tally[dec] += 1
        out.append(dict(d, cst=ev, dec=dec))
    json.dump(out, open(os.path.join(ROOT, book, 'decisions.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(C), dict(tally))
    print(collections.Counter((d['sort'], d['dec']) for d in out))


if __name__ == '__main__':
    main()
