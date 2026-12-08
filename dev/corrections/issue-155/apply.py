import json, re
Z='‍'
T='/Volumes/2TB/node/tipitaka.lk/public/static/text/'
edits=[ # id, file, page, side, entry, from, to, count
 ('TLK-003','sn-1-7',13,'sinh',10,'අපචිති (අපචායනා) කටයුත්තන් විසින් අපචිති (අපචායනා) කටයුත්තන් විසින්','අපචිති (අපචායනා) කටයුත්තන් විසින්',1),
 ('TLK-004','sn-1-7',19,'sinh',11,'වදාළ ලක්හි','වදාළ කල්හි',1),
 ('TLK-009','sn-2',1,'sinh',0,'භාවනිරෝධය','භවනිරෝධය',1),
 ('TLK-010','sn-2-1-5',0,'sinh',9,'වඳී ද','විදී ද',1),
 ('TLK-005','sn-2-1-5',47,'pali',17,'උපාදානං','තණ්හං',2),
 ('TLK-006','sn-2-1-5',50,'pali',2,'87. තණ්හං','87. වෙදනං',1),
 ('TLK-011','sn-2-5',12,'sinh',2,'මහණෙ, එසෙයින්','මහණෙනි, එසෙයින්',1),
 ('TLK-013','sn-2-5',14,'sinh',1,'අන්තරාකාර ය','අන්තරාකර ය',1),
 ('TLK-007','sn-2-5',28,'pali',11,'අද්දසං භික්ඛුං','අද්දසං භික්ඛුනිං',1),
 ('TLK-015','sn-2-5',45,'sinh',11,'පිඬු පිණිස පිවිසෙහි','පිඬු පිණිස පිවිසෙයි',1),
 ('TLK-016','sn-3-2',11,'pali',4,'යො ඛො රාධ, අනිච්චං','යං ඛො රාධ, අනිච්චං',1),
 ('TLK-019','sn-3-7',47,'sinh',9,'සක්කච්ච්කාරී','සක්කච්චකාරී',1),
 ('TLK-017','sn-3-7',51,'sinh',9,'ගෝචර සක්කච්චකාරී','අභිනීහාර සක්කච්චකාරී',1),
 ('TLK-018','sn-3-7',51,'sinh',13,'ගෝචර සාතච්චකාරී','අභිනීහාර සාතච්චකාරී',1),
 ('TLK-020','sn-4-2',0,'pali',12,'250. තිස්සො','251. තිස්සො',1),
 ('TLK-021','sn-4-2',64,'pali',17,'මොග්ගල්ලානවත්තො','මොග්ගල්ලානවග්ගො',1),
]
raw={}
log=[]
for id_,f,pi,side,e,frm,to,n in edits:
    if f not in raw: raw[f]=open(T+f+'.json',encoding='utf-8').read()
    d=json.loads(raw[f])
    old=d['pages'][pi][side]['entries'][e]['text']
    pat=(Z+'?').join(map(re.escape,frm))
    k=len(re.findall(pat,old))
    assert k==n,(id_,k)
    new=re.sub(pat,to,old)
    jo=json.dumps(old,ensure_ascii=False); jn=json.dumps(new,ensure_ascii=False)
    seq=[en['text'] for p in d['pages'] for sd in p if sd in ('pali','sinh') for en in p[sd]['entries']]
    order=[(i,sd,j) for i,p in enumerate(d['pages']) for sd in p if sd in ('pali','sinh') for j in range(len(p[sd]['entries']))]
    ordinal=[t for t,o in zip(seq,order) if t==old and o<=(pi,side,e) or False]
    ordinal=sum(1 for t,o in zip(seq,order[:order.index((pi,side,e))]) if t==old)
    assert raw[f].count(jo)==seq.count(old),id_
    pos=-1
    for _ in range(ordinal+1): pos=raw[f].index(jo,pos+1)
    raw[f]=raw[f][:pos]+jn+raw[f][pos+len(jo):]
    log.append(dict(id=id_,file=f,page_idx=pi,side=side,entry=e,old=old,new=new))
for f,s in raw.items():
    json.loads(s); open(T+f+'.json','w',encoding='utf-8').write(s)
json.dump(log,open('applied.json','w'),ensure_ascii=False,indent=1)
print(len(log),'edits in',len(raw),'files')
