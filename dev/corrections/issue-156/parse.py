import re, json, glob
Z='‍'
body=open('issue.md').read()
items=[]
for blk in re.split(r'\n- \[ \] ', body)[1:]:
    m=re.match(r'\*\*(PLA-\d+)\*\*',blk); 
    g=lambda k:(re.search(rf'- {k}: (.*)',blk) or [None,''])[1]
    s=re.search(r'- Search text: `(.*?)`',blk)
    items.append(dict(id=m[1],head=blk.split('\n')[0][:200],given=g('As given'),should=g('Should be'),search=s[1] if s else ''))
json.dump(items,open('items.json','w'),ensure_ascii=False,indent=1)
files={f.split('/')[-1][:-5]:json.load(open(f)) for f in glob.glob('/Volumes/2TB/node/tipitaka.lk/public/static/text-apz/sn-*.json')}
def find(s):
    s=s.replace(Z,'')
    out=[]
    for fn,d in sorted(files.items()):
        for pi,p in enumerate(d['pages']):
            for e,t in enumerate(p['entries']):
                if s in t.replace(Z,''): out.append((fn,pi,e))
    return out
for it in items:
    s=re.sub(r'<[^>]*>','',it['search']).strip()
    it['hits']=find(s) if s and not s.startswith('para=') else []
    print(it['id'],len(it['hits']),it['hits'][:6],'|',s[:50])
json.dump(items,open('items.json','w'),ensure_ascii=False,indent=1)
