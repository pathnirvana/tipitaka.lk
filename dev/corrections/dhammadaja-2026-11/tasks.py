import json,re,sys,subprocess,os
sys.path.insert(0,'/Volumes/2TB/node/misc-ai/bjt-scans/scripts'); import scans
T='/Volumes/2TB/node/tipitaka.lk/public/static/text/'
Z='‍'
def norm(s): return re.sub(r'\s+',' ',s.replace(Z,'').replace('‌','').replace('**','')).strip()
loc=json.load(open('loc.json'))
SKIP={'D063'}  # context only (same sentence as D064)
EXTRA={'D048':8,'D058':60,'D059':0,'D071':40,'D072':0,'D098':45,'D062':6,'D115':6,'D042':8,'D076':3,'D060':4}
files={}
tasks=[]
for it in loc:
    n=int(it['id'][1:])
    if n<15 or it['id'] in SKIP or EXTRA.get(it['id'])==0: continue
    h=it['hits'][0]
    d=files.setdefault(h['file'],json.load(open(T+h['file']+'.json')))
    page=d['pages'][h['pi']]; side=h['side']
    ents=[norm(e['text']) for e in page[side]['entries']]
    q=norm(it['quote']) if it['how']=='exact' else norm(h['win'])
    t=ents[h['e']]; i=t.find(q); assert i>=0,it['id']
    before=sum(len(x) for x in ents[:h['e']])+i; total=sum(len(x) for x in ents)
    f=(before+len(q)/2)/max(total,1)
    img=scans.img_path(it['key']); 
    W,H=map(int,subprocess.check_output(['magick','identify','-format','%w %h',img]).split())
    top,bot=0.06*H,0.95*H
    yc=top+f*(bot-top); half=0.15*H
    y0=int(max(0,yc-half)); y1=int(min(H,yc+half))
    out=f'crops/{it["id"]}.jpg'
    subprocess.check_call(['magick',img,'-crop',f'{W}x{y1-y0}+0+{y0}','+repage','-quality','92',out])
    pre=t[:i].split(' ')
    anchor=' '.join([w for w in pre if w][-4:])
    nwords=len(q.split(' '))+2+EXTRA.get(it['id'],0)
    if len(anchor)<8:  # quote starts the entry
        anchor=None
    tasks.append(dict(id=it['id'],crop=os.path.abspath(out),page=os.path.abspath(img) if not img.startswith('/') else img,anchor=anchor,first=' '.join(q.split(' ')[:2]),n=nwords,f=round(f,2)))
json.dump(tasks,open('tasks.json','w'),ensure_ascii=False,indent=1)
print(len(tasks))
