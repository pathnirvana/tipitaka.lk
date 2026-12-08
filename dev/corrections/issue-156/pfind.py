import json,glob,re,sys
from ctx import show
Z='‍'
T='/Volumes/2TB/node/tipitaka.lk/public/static/text/'
pref=sys.argv[1]; pat=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 0; cut=int(sys.argv[4]) if len(sys.argv)>4 else 300
for f in sorted(glob.glob(T+pref+'.json')):
    fn=f.split('/')[-1][:-5]; d=json.load(open(f))
    for pi,p in enumerate(d['pages']):
        for e,en in enumerate(p['pali']['entries']):
            if re.search(pat,en['text'].replace(Z,'')): print('>>',fn,pi,e); show(fn,pi,e,n,cut)
