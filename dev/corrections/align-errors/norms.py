"""The earlier frequency-based normalisation passes (dev/word-list/common-errors): wrong form -> mainWord, and the words judged correct."""
import glob, json, os, re
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'word-list', 'common-errors')
ZW = re.compile('[​-‍]')
def z(w): return ZW.sub('', w)
REPL, IGN = {}, {}   # zwj-stripped wrong -> [(mainWord, list)], word -> (mark, list)
for f in sorted(glob.glob(D + '/*-done-replacements.json')) + sorted(glob.glob(D + '/sinh-added-later/*.json')):
    n = os.path.basename(f).split('-')[0]
    for w, v in json.load(open(f)).items():
        if z(w) != z(v['mainWord']): REPL.setdefault(z(w), []).append((z(v['mainWord']), n, v.get('done')))
for f in ('pali-ignore.json', 'sinh-ignore.json', 'sinh-eeoo-ignore.json'):
    for w, v in json.load(open(os.path.join(D, f))).items(): IGN[z(w)] = (v, f.replace('-ignore.json', ''))
def normalised(print_w, typed_w):
    """the list entry by which a pass turned the print's word into the typed one, if any"""
    for m, n, done in REPL.get(z(print_w), []):
        if m == z(typed_w): return f'list {n}'
    return None
