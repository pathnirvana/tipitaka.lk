"""
After text corrections: re-hash the alignment records (dev/alignments/<file>.json) of the changed entries.

A record is re-hashed only when (1) its stored hashes match the entry texts of the last commit, i.e. the record was
fresh before the correction, and (2) the correction did not change the number of words on either side (tokenizer v1),
so every word number still points at the same word. Entries where words were added, removed, split or joined stay
stale and are listed: they have to be realigned by the DPD-sinhala side.

usage: python3 rehash.py <prefix> [apply] [base=<rev>]      (dry run without `apply`)
`base` is the commit whose text the records were made from (default HEAD). Needed when an earlier re-hash was lost
because the DPD-sinhala side wrote the folder again from the uncorrected text.
"""
import glob, hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WORD = re.compile(r'\{[^}\n]+\}|[඀-෿‍]+(?:(?:\*\*|__)[඀-෿‍]+)*|\d+')
def ntok(t): return sum(1 for m in WORD.finditer(t or '') if not m[0].startswith('{') and m[0].replace('‍', ''))
def h(s): return hashlib.sha1((s or '').encode()).hexdigest()[:12]
def main():
    prefix = sys.argv[1]; write = 'apply' in sys.argv; base = next((a[5:] for a in sys.argv if a.startswith('base=')), 'HEAD'); tot = dict(rehash=0, stale=0, other=0)
    for f in sorted(glob.glob(f'{ROOT}/public/static/text/{prefix}*.json')):
        name = os.path.basename(f)[:-5]; af = f'{ROOT}/dev/alignments/{name}.json'
        if not os.path.exists(af): continue
        new = json.load(open(f)); old = json.loads(subprocess.check_output(['git', '-C', ROOT, 'show', f'{base}:public/static/text/{name}.json']))
        lines = open(af).read().split('\n'); stale, done = [], []
        for i, l in enumerate(lines):
            m = re.match(r'\s*"(\d+):(\d+)": \{"ph":"([0-9a-f]*)","sh":"([0-9a-f]*)"', l)
            if not m: continue
            pi, ei = int(m[1]), int(m[2])
            def txt(d, side):
                es = d['pages'][pi][side]['entries']; return es[ei]['text'] if ei < len(es) else ''
            np_, ns = txt(new, 'pali'), txt(new, 'sinh')
            if m[3] == h(np_) and m[4] == h(ns): continue
            op, os_ = txt(old, 'pali'), txt(old, 'sinh')
            if not (m[3] == h(op) and m[4] == h(os_)): tot['other'] += 1; stale.append(f'{pi}:{ei}(stale before)'); continue
            if ntok(op) == ntok(np_) and ntok(os_) == ntok(ns):
                lines[i] = l.replace(f'"ph":"{m[3]}","sh":"{m[4]}"', f'"ph":"{h(np_)}","sh":"{h(ns)}"', 1); done.append(f'{pi}:{ei}'); tot['rehash'] += 1
            else: stale.append(f'{pi}:{ei}'); tot['stale'] += 1
        print(f'{name}: re-hashed {len(done)}; left stale {len(stale)}' + (': ' + ' '.join(stale) if stale else ''))
        if write and done: open(af, 'w').write('\n'.join(lines))
    print(tot, '' if write else '(dry run)')
main()
