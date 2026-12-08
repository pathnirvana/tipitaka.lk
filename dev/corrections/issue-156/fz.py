import json,glob,sys,re
Z='‍'
files={f.split('/')[-1][:-5]:json.load(open(f)) for f in sorted(glob.glob('/Volumes/2TB/node/tipitaka.lk/public/static/text-apz/sn-*.json'))}
for q in sys.argv[1:]:
    tag,pat=q.split('=',1)
    n=0
    for fn,d in files.items():
        for pi,p in enumerate(d['pages']):
            for e,t in enumerate(p['entries']):
                t2=t.replace(Z,'')
                for m in re.finditer(pat,t2):
                    n+=1
                    if n<=4: print(tag,fn,pi,e,'…'+t2[max(0,m.start()-50):m.end()+60].replace('\n',' ')+'…')
    print(tag,'TOTAL',n)
