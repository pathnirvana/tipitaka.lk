import json, sys
fl = json.load(open(sys.argv[1] + '/flags.json'))
for a in sys.argv[2:]:
    n = int(a); it = fl[n]
    print(f"### #{n} {it['code']} {it['file']} {it['para']} P[{it['pali']}] S[{it['sinh']}]")
    print('P:', (it['ptext'] or '')[:1500]); print('S:', (it['stext'] or '')[:1800]); print()
