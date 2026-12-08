import json,sys,re
Z='‍'
T='/Volumes/2TB/node/tipitaka.lk/public/static/'
def load(f):
    return json.load(open(T+'text-apz/'+f+'.json')), json.load(open(T+'text/'+f+'.json'))
f=sys.argv[1]; pat=sys.argv[2]; w=int(sys.argv[3]) if len(sys.argv)>3 else 3
a,b=load(f)
for pi,p in enumerate(a['pages']):
    for e,t in enumerate(p['entries']):
        if re.search(pat,t.replace(Z,'')):
            print(f'== apz {f} p{pi} e{e}')
            for k in range(max(0,e-1),min(len(p['entries']),e+w)): print(f'  A{k}:',p['entries'][k][:400])
            if pi<len(b['pages']):
                pe=b['pages'][pi]['pali']['entries']
                print('  BJT pali page same idx:',' | '.join(x['text'][:60] for x in pe[:12]))
