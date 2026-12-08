"""<prefix>/review.md from planned.json (apply.py dry run) and dec.tsv: the auto list, the review list, the gaps, the ignored flags."""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); prefix = sys.argv[1]
tree = json.load(open(os.path.join(HERE, '..', '..', '..', 'e2e', 'legacy', 'goldens', 'tree.json')))
by = collections.defaultdict(list)
for k, v in tree.items(): by[v[5]].append((tuple(v[3]), k, v[0]))
for f in by: by[f].sort()
def key(file, para):
    pos = tuple(map(int, para.split(':'))); best = None
    for st, k, name in by.get(file, []):
        if st <= pos: best = (k, name)
    return best or (file, '')
fl = json.load(open(f'{HERE}/{prefix}/flags.json')); P = json.load(open(f'{HERE}/{prefix}/planned.json'))
dec = {}
for l in open(f'{HERE}/{prefix}/dec.tsv'):
    c = l.rstrip('\n').split('\t'); dec[int(c[0])] = c
edited = {e['n'] for e in P}
def link(it): k, name = key(it['file'], it['para']); return f"[{name}](https://pitaka.lk/main/{k}) p.{it['pageNum'] if 'pageNum' in it else it['page']}"
def cell(s): return s.replace('|', '\\|').replace('\n', ' ')
out = [f'# {prefix}: alignment error flags - for review', '']
for lst, title in (('auto', 'Auto list: the typed text departs from the print (print reading restored)'), ('review', 'Review list: errors of the book itself, and Pāḷi readings where print and CST differ')):
    rows = [e for e in P if e['list'] == lst]
    out += [f'## {title} ({len(rows)})', '', '| # | place | side | now | proposed | evidence |', '|--|--|--|--|--|--|']
    for e in rows: out.append(f"| {e['n']} | {link(e)} | {'Pāḷi' if e['side'] == 'p' else 'Sinhala'} | {cell(e['frm'])} | **{cell(e['to'])}** | {cell(e['ev'])} |")
    out.append('')
G = [(n, c) for n, c in sorted(dec.items()) if c[1] == 'G' and n not in edited]
out += [f'## Gaps in the book: Pāḷi words the printed Sinhala does not render (no change, {len(G)})', '', '| # | place | Pāḷi | note |', '|--|--|--|--|']
for n, c in G: out.append(f"| {n} | {link(fl[n])} | {cell(fl[n]['pali'])} | {cell(c[3].split('| SIDE')[0])} |")
T = {190: 'the Sinhala repeats the ඡන්දවාසිනී cycle; the Pāḷi is the ධනක්කීතා cycle', 220: 'third case: Sinhala අනාරම්භ වූ සපරික්කමන වූ ... සඟවෙසෙස්ඇවැත්; Pāḷi අනාරම්භං අපරික්කමනං ආපත්ති සඞ්ඝාදිසෙසෙන දුක්කටස්ස', 184: 'Sinhala lacks භෝගවාසිනී ද in the first pair (so in the print)', 187: 'as 184', 193: 'the 7th combination (න පතිගණ්හාති න වීමංසති පච්චාහරති) is not in the printed Sinhala', 261: 'ලාසෙන්තියාපි ගායන්ති / වාදෙන්ති are not in the printed Sinhala', 262: 'as 261', 148: 'තිරච්ඡානගතසඤ්ඤී is not in the printed Sinhala', 185: 'ඉත්ථන්නාමං සපරිදණ්ඩං බ්රූහි not rendered'}
out += ['', f'## Other errors of the printed Sinhala, no simple fix proposed ({len(T)})', '', '| # | place | note |', '|--|--|--|']
for n, t in sorted(T.items()): out.append(f"| {n} | {link(fl[n])} | {cell(t)} |")
rest = [n for n in sorted(dec) if n not in edited and dec[n][1] != 'G' and n not in T]
out += ['', f'## Ignored: false positives ({len(rest)})', '', 'Peyyāla and paragraph numbers, free renderings, translator additions (හෝ කරවා), old Sinhala forms (කාසසඟ, පිළින, යේ, උනු, කරණ), words on the ignore lists, paragraph boundaries that differ between the two sides in the book.', '', ', '.join(f"{n}" + (f" ({dec[n][3].split('| SIDE')[0].strip()})" if dec[n][3].split('| SIDE')[0].strip() and dec[n][1] in 'FCX' and len(dec[n][3]) < 60 else '') for n in rest)]
open(f'{HERE}/{prefix}/review.md', 'w').write('\n'.join(out) + '\n')
print(len([e for e in P if e['list']=='auto']), 'auto', len([e for e in P if e['list']=='review']), 'review', len(G), 'gaps', len(T), 'other', len(rest), 'ignored', 'flags covered:', len(edited | {n for n,_ in G} | set(T) | set(rest)))
