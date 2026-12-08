import json,glob,re,unicodedata,difflib,sys
from items import ITEMS
T='/Volumes/2TB/node/tipitaka.lk/public/static/text/'
Z='‍'
def norm(s): return re.sub(r'\s+',' ',s.replace(Z,'').replace('‌','')).strip()
books={}
def load(b):
    if b in books: return books[b]
    ents=[]
    for f in sorted(glob.glob(T+b+'*.json')):
        name=f.split('/')[-1][:-5]
        if not (name==b or name.startswith(b+'-')): continue
        d=json.load(open(f))
        for pi,p in enumerate(d['pages']):
            for side in ('pali','sinh'):
                for e,en in enumerate(p[side]['entries']):
                    ents.append(dict(file=name,pi=pi,pageNum=p['pageNum'],side=side,e=e,text=en['text'],type=en.get('type'),bookId=d.get('bookId'),off=d.get('pageOffset')))
    books[b]=ents; return ents
out=[]
for it in ITEMS:
    ents=load(it['book']); q=norm(it['quote'])
    near=[x for x in ents if abs(x['pageNum']-it['page'])<=6]
    hits=sorted([x for x in near if q in norm(x['text'])],key=lambda x:abs(x['pageNum']-it['page']))
    how='exact'
    if not hits:
        # fuzzy: best window in nearby entries
        best=None
        for x in near:
            t=norm(x['text'])
            sm=difflib.SequenceMatcher(None,q,t,autojunk=False)
            blocks=[b for b in sm.get_matching_blocks() if b.size]
            if not blocks: continue
            a=max(0,blocks[0].b-blocks[0].a); 
            win=t[a:a+len(q)+10]
            r=difflib.SequenceMatcher(None,q,win,autojunk=False).ratio()
            # sliding refine
            for st in range(0,max(1,len(t)-len(q)+1),3):
                w=t[st:st+len(q)]
                rr=difflib.SequenceMatcher(None,q,w,autojunk=False).ratio()
                if rr>r: r=rr; win=w
            if not best or r>best[0]: best=(r,x,win)
        how='fuzzy'
        hits=[dict(best[1],ratio=round(best[0],2),win=best[2])] if best else []
    elsewhere=[(x['file'],x['pageNum']) for x in ents if q in norm(x['text']) and abs(x['pageNum']-it['page'])>6][:5]
    out.append(dict(it,how=how,hits=hits,elsewhere=elsewhere))
    h=hits[0] if hits else {}
    print(it['id'],it['book'],it['page'],how,len(hits),h.get('file'),h.get('pageNum'),h.get('side'),h.get('e'),h.get('ratio',''),'|',h.get('win','') if how=='fuzzy' else '')
json.dump(out,open('loc.json','w'),ensure_ascii=False,indent=1)
