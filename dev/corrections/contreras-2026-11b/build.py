"""decisions-src.json + analysis + readings -> final.json (page items) and edits.json (token edits for the auto items)"""
import json, os, re, sys, glob
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/scripts')
from scans import key_of
from analyze_lib import score, conv

T = '/Volumes/2TB/node/tipitaka.lk'
S = '/private/tmp/claude-501/-Volumes-2TB-node-tipitaka-lk/79b98154-2df3-43ec-8169-05ffef8ab371/scratchpad/c3'
A = json.load(open('analysis.json'))
src = json.load(open('decisions-src.json'))
D, PUNCT, LOW, E, SIDE = src['D'], src['PUNCT'], src['LOW'], src['E'], src['SIDE']
R, TK = {}, {}
for f in ('readings.jsonl', 'readings2.jsonl'):
    if os.path.exists(f):
        for l in open(f):
            if l.strip():
                d = json.loads(l); R[d['tid']] = d
for f in ('tasks.json', 'tasks2.json'):
    if os.path.exists(f):
        for t in json.load(open(f)):
            TK[t['tid']] = t
BUSY = {'ap-kvu-1-2', 'ap-kvu-11', 'ap-kvu-15', 'ap-kvu-19', 'ap-kvu-2', 'ap-kvu-3', 'ap-kvu-5', 'ap-kvu-8', 'ap-kvu', 'ap-pat-1-12',
        'ap-pat-2-83', 'ap-pat-3', 'ap-pat', 'ap-vbh-10', 'ap-vbh-14', 'ap-vbh-17', 'ap-vbh-2', 'ap-vbh-6', 'ap-vbh'}  # the audio work's uncommitted files

texts = {}
def entry(f, p, e):
    texts.setdefault(f, json.load(open(f'{T}/public/static/text/{f}.json', encoding='utf-8')))
    return texts[f]['pages'][p]['pali']['entries'][e]['text']

def tok_at(f, p, e, ti):
    return list(re.finditer(r'\S+', entry(f, p, e)))[ti].group(0)

def ctx(f, p, e, ti, n=1, w=8):
    ts = entry(f, p, e).split()
    return ' '.join(ts[max(0, ti - w):ti]) + ' ⟦' + ' '.join(ts[ti:ti + n]) + '⟧ ' + ' '.join(ts[ti + n:ti + n + w])

def new_token(old, target, whole=False):
    """old token(s) with the reading replaced: keeps quotes, footnote marks and punctuation around the word"""
    o = old.replace('‍', '')
    if whole:  # target carries its own punctuation: keep only leading quotes and footnote marks
        lead = re.match(r'^[“‘"\[(]*', o).group(0)
        notes = ''.join(re.findall(r'\{\w+\}', o))
        return lead + target.replace('‍', '') + notes
    oc, nc = score(o), score(target)
    assert oc in o, (old, oc)
    return o.replace(oc, nc, 1)

SCAN = lambda k: f'https://pitaka.lk/bjt/newbooks/{k}.jpg'
crops = {}
for p in glob.glob(f'{S}/*.png'):
    m = re.match(r'(?:b\d+|r2_\d+)_([tu]\d+)', os.path.basename(p))
    if m:
        crops.setdefault(m.group(1), []).append(p)

def reading(tid):
    r, t = R.get(tid), TK[tid]
    k = key_of(t['file'], t['pidx'], 'pali')
    c = sorted(crops.get(tid, []), key=os.path.getmtime)
    return dict(tid=tid, file=t['file'], pidx=t['pidx'], e=t['e'], scan=k, url=SCAN(k), printed=(r or {}).get('printed', '?'),
                match=(r or {}).get('matches_digital', 'unclear'), note=(r or {}).get('note', ''), crop=c[-1] if c else None,
                ctx=ctx(t['file'], t['pidx'], t['e'], t['ti'], len(t['word'].split())))

out, edits = [], []
RAW = {'15b': 'කයාක්කයං', '19': 'වන්තදොසං', '117': 'පුත්තො’භිනික්ඛම්ම{7}', '122': 'මෙ’පරාධො’ත්ථි', '123': 'පමොදිතා’හං',
       '48/t193': 'ච පරං', '24/u35': 'දුක්ඛං'}
def add_edit(it_id, f, p, e, ti, n, to):
    old = ' '.join(tok_at(f, p, e, ti + k) for k in range(n))
    new = RAW.get(it_id) or to(old)
    if f in BUSY:
        return None
    ed = dict(item=it_id, file=f, pidx=p, e=e, ti=ti, n=n, frm=old, to=new, ctx=ctx(f, p, e, ti, n))
    edits.append(ed)
    return ed

for it in A:
    iid = it['id']
    cat, target, reason = D.get(iid, ('auto', None, None))
    rd = [reading(t) for t in it['ptids']]
    printed = rd[0]['printed'] if rd else '?'
    if target == 'print':
        target = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]', '', printed)
    if cat == 'auto' and not reason:
        same = score(re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]', '', printed)) == score(it['claimSi'])
        reason = 'The print agrees with the email.' if same else 'The print differs from the email; the printed reading is applied.'
        if not same and iid not in PUNCT:
            target = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]', '', printed)
    if iid in LOW:
        reason += f' Read with {LOW[iid]}.'
    changes = []
    if cat == 'auto':
        for h in it['primary']:
            if iid in PUNCT:
                fn = lambda old: new_token(old, PUNCT[iid], whole=True)
            else:
                tg = target or it['claimSi']
                fn = lambda old, tg=tg: new_token(old, tg)
            ed = add_edit(iid, it['file'], h['pidx'], h['e'], h['ti'], h['n'], fn)
            if ed: changes.append(ed)
    # elsewhere occurrences (scanned)
    occ = []
    otids = set(it.get('otids', [])) | {t for t, x in TK.items() if t.startswith('u') and x.get('item') == iid}
    scanned = {(TK[t]['file'], TK[t]['pidx'], TK[t]['e'], TK[t]['ti']): t for t in otids}
    for o in it['others']:
        k = (o['file'], o['pidx'], o['e'], o['ti'])
        tid = scanned.get(k) or next((t for t in it['ptids'] if False), None)
        row = dict(file=o['file'], pidx=o['pidx'], e=o['e'], ctx=o['ctx'], scan=o['scan'], url=SCAN(o['scan']))
        if tid:
            row['reading'] = reading(tid)
        occ.append(row)
    out.append(dict(id=iid, cat=cat, ref=f"book {it['book']}, p. {it['page']}-{it['ent']}", key=it['key'], file=it['file'],
                    wrong=it['wrong'], claim=it['claim'], wrongSi=it['wrongSi'], claimSi=it['claimSi'], times=it['times'],
                    target=target, reason=reason, readings=rd, changes=changes,
                    checks=dict(occ=occ, nWrong=it['nWrong'], nClaim=it['nClaim'], cst=it['cst'], phrase=it['phrase'])))

# entries for the elsewhere occurrences whose print differs from the text
byid = {o['id']: o for o in out}
def elsewhere_entry(tid, cat, target, reason, parent):
    t = TK[tid]
    p = byid[parent]
    rd = reading(tid)
    changes = []
    if cat == 'auto':
        ed = add_edit(f'{parent}/{tid}', t['file'], t['pidx'], t['e'], t['ti'], len(t['word'].split()),
                      lambda old: new_token(old, target, whole=bool(re.search(r'[’.:,]', target)) and score(target) != target))
        if ed: changes.append(ed)
        else: cat, reason = 'review', reason + ' Not applied: this file has uncommitted audio work; apply after it is committed.'
    out.append(dict(id=f'{parent}/{tid}', parent=parent, cat=cat, ref=f"elsewhere: {t['file']} (scan {rd['scan'].split('/')[-1]})", key=t['file'],
                    file=t['file'], wrong=p['wrong'], claim=p['claim'], wrongSi=p['wrongSi'], claimSi=target or p['claimSi'],
                    target=target, reason=reason, readings=[rd], changes=changes, checks=None))
for tid, (cat, target, reason) in E.items():
    parent = next(o['id'] for o in out if tid in [r['tid'] for r in o['readings']] or any(x.get('reading', {}).get('tid') == tid for x in (o['checks'] or {}).get('occ', [])))
    elsewhere_entry(tid, cat, target, reason, parent)
# round 2 (suta:, dukkha, patisallīna): print differs and agrees with the item's correction -> auto; unclear -> review
for tid, t in TK.items():
    if not tid.startswith('u') or tid not in R:
        continue
    r, p = R[tid], byid[t['item']]
    pc = score(re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]', '', r['printed']))
    if r['matches_digital'] == 'yes':
        continue
    if r['matches_digital'] == 'no' and pc == score(p['claimSi']):
        tgt = {'21': 'සුතං:', '24': 'දුක්ඛං', '39': 'පතිසල්ලීණස්ස'}[t['item']]
        elsewhere_entry(tid, 'auto', tgt, 'The print has ' + r['printed'] + ' here too.', t['item'])
    else:
        elsewhere_entry(tid, 'review', None, f"The print reads {r['printed']} ({r['matches_digital']}): {r.get('note', '')}", t['item'])
for parent, frm, to, reason in SIDE:
    out.append(dict(id=f'{parent}/side-{frm}', parent=parent, cat='review', ref=f'next to #{parent}', key=byid[parent]['key'], file=byid[parent]['file'],
                    wrong='', claim='', wrongSi=frm, claimSi=to, target=to, reason=reason, readings=[], changes=[], checks=None))

json.dump(out, open('final.json', 'w'), ensure_ascii=False, indent=1)
json.dump(edits, open('edits.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(Counter(o['cat'] for o in out), len(edits))
