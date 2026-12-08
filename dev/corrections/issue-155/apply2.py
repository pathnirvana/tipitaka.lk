import json, re
Z='‍'
T='/Volumes/2TB/node/tipitaka.lk/public/static/text/'
edits=[
 ('TLK-001','sn-1',24,'sinh',0,'පන්සියක් සතුල්ලපකායික','සත්සියක් සතුල්ලපකායික',1),
 ('TLK-002','sn-1-7',3,'sinh',9,'අසුන්දරිකභාරද්වාජ','අසුරින්දකභාරද්වාජ',1),
 ('TLK-012','sn-2-5',12,'sinh',3,'විනාශය පිණිස ගැප් ගණී','විනාශය පිණිස ගැබ් ගණී',1),
 ('TLK-014','sn-2-5',27,'sinh',7,'373. මහණෙනි, මෙහි මම','373. ඇවැත්නි, මෙහි මම',1),
 ('TLK-022','sn-4',5,'sinh',7,'පවත්නා රූ පිළිබඳ ව කවර කථා යැ','පවත්නා දහම් පිළිබඳ ව කවර කථා යැ',1),
 ('TLK-023','sn-4-1-12',21,'sinh',0,'චක්ඛුධාතුව ද මනවඩන රූප ද චක්ඛුවිඤ්ඤාණය ද ඇත. දුක්වේදනාවට','චක්ඛුධාතුව ද මන නොවඩන රූප ද චක්ඛුවිඤ්ඤාණය ද ඇත. දුක්වේදනාවට',1),
 ('TLK-024','sn-4-1-12',84,'sinh',6,'වෙසෙන්නහු අනුව වැගිරෙත් නම්','වෙසෙන්නහු අනුව නො වැගිරෙත් නම්',1),
 ('TLK-024','sn-4-1-12',85,'sinh',2,'වෙසෙන්නහු අනුව වැගිරෙත් නම්','වෙසෙන්නහු අනුව නො වැගිරෙත් නම්',1),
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
json.dump(log,open('applied-2.json','w'),ensure_ascii=False,indent=1)
print(len(log),'edits in',len(raw),'files')
