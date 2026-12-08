import json,re,sys
T='/Volumes/2TB/node/tipitaka.lk/public/static/text/'
Z='‍'
DRY='--write' not in sys.argv
loc={x['id']:x for x in json.load(open('loc.json'))}
# id, from, to, kind (typo = print has the right form / misprint = book misprint corrected), occurrence (None = must be unique)
E_=[
 ('D001','තාගිතයිති','නාගිතයිනි','typo'),
 ('D003','ගෙත හුන්නේ','ගෙන හුන්නේ','typo'),
 ('D004','දන්නේ තම මෙසේ','දන්නේ නම් මෙසේ','typo'),
 ('D005','ශරීරයත් හෝ මැ','ශරීරයත් හේ මැ','typo'),
 ('D006','අත් පුඟුලන්ගේ','අන් පුඟුලන්ගේ','typo'),
 ('D007','මෙසේ දකී නම්, මෙසේ දකී නම්','මෙසේ දනී නම්, මෙසේ දකී නම්','typo'),
 ('D008','කියන සුල්ලෝ ස,','කියන සුල්ලෝ ය,','typo'),
 ('D009','ලඉන්නේ','ලබන්නේ','typo'),
 ('D013','ඔහුව සතුට','ඔහුට සතුට','typo'),
 ('D014','මගෙක් තෙමෙන්නේ ද','මගෙක් නොවන්නේ ද','typo'),
 ('D015','මෙ පවත මට','මෙ පවත් මට','misprint'),
 ('D016','තවුදිසා','තවුතිසා','typo','all'),
 ('D017','දැන තෝ','දැන් තෝ','typo'),
 ('D017','යමකුට සළ කරනු','යමකුට සැළ කරනු','typo'),
 ('D018','වන්නේ නම,','වන්නේ නම්,','typo'),
 ('D019','පළ මු','පළමු','typo'),
 ('D020','කෙනෙකේ බමුණු','කෙනෙක් බමුණු','typo'),
 ('D021','බැහැරකෙකාට','බැහැරකොට','typo'),
 ('D022','න්යලෝධයෙනි','න්යග්'+Z+'රෝධයෙනි','typo'),
 ('D023','මඟණකු','මහණකු','typo'),
 ('D024','දදැන මුසවා','දැන මුසවා','typo'),
 ('D025','දැන දන මුසවා','දැන දැන මුසවා','typo'),
 ('D025','කැප වන දය','කැප වන දැය','typo'),
 ('D026','නටුවම්භ','නටුවම්හ','typo'),
 ('D027','ගෘහපති තෙතම යම්','ගෘහපති තෙම යම්','typo'),
 ('D028','අනුශාසන කරම්,','අනුශාසන කරමි,','typo'),
 ('D029','නුවණින් දන පසක්','නුවණින් දැන පසක්','typo'),
 ('D030','නුවණින් දෘන පසක්','නුවණින් දැන පසක්','typo'),
 ('D031','ස්පර්ග','ස්පර්ශ','typo'),
 ('D032','අතුරුදහන් අතුරුදහන් වී යැ’ සැළ','අතුරුදහන් වී යැ’ යි සැළ','typo'),
 ('D033','සක්විති වන කවර','සක්විති වත කවර','typo'),
 ('D034','වැඩීමට කිය කලැ','වැඩීමට ගිය කලැ','typo'),
 ('D035','දශවර්ෂ යුෂ්ක','දශවර්ෂායුෂ්ක','misprint'),
 ('D036','වඪකින්නාහ','වළකින්නාහ','typo'),
 ('D037','තෙවිසි විසි වසක්','තෙසිය විසි වසක්','typo'),
 ('D037','මිනිසුන්ගේ මිනිසුන්ගේ දරුවෝ','මිනිසුන්ගේ දරුවෝ','typo'),
 ('D038','දුක ස් මැඩැලියැ','දුක සේ මැඩැලියැ','typo'),
 ('D039','කැලයෙක්','කාලයෙක්','typo'),
 ('D040','යම බඳු','යම් බඳු','typo'),
 ('D041','යි කිය, පස්','යි කියා, පස්','typo'),
 ('D043','වීම් නමැ යෙහෙකැ','වීම් නම් යෙහෙකැ','typo'),
 ('D046','අහත්ය','අතත්ය','misprint'),
 ('D047','පංචකාරම','පංචකාම','typo'),
 ('D049','රො බොත්','රා බොත්','typo'),
 ('D050','පොකුණක් වෙත් ගියක්හු','පොකුණක් වෙත ගියක්හු','typo'),
 ('D051','පරලෝ ගි මාපියනට','පරලෝ ගිය මාපියනට','typo'),
 ('D052','හීන තෙ ඇති','හීන තෙද ඇති','typo','all'),
 ('D053','උන්නහු වෙ ඉඳුනේ','උන්නහු වෙත ඉඳුනේ','typo'),
 ('D055','හෝ නේ වී','හෝනේ වී','typo'),
 ('D056','ගිහජුකුළු','ගිජුකුළු','typo'),
 ('D057','දැන එයට කල්','දැන් එයට කල්','typo'),
 ('D058','රැක්කැ යුදු ද','රැක්කැ යුතු ද','typo'),
 ('D058','(රැක්ක යුතු ද)','(රැක්කැ යුතු ද)','misprint'),
 ('D058','නැත, තථාගතයන් වහන්සේ පිරිසිදු වාක්සමාචාර','නැත, තථාගතයන් වහන්සේ පිරිසිදු මනඃසමාචාර','misprint'),
 ('D060','මුහුකුරා සම්බෝධ්යඞ්ගය','මුහුකුරා යන උපේක්'+Z+'ෂා සම්බෝධ්යඞ්ගය','typo'),
 ('D061','නො නවැමෙයි.','නො නැමෙයි.','typo'),
 ('D062','එහි පහදී, එහි පහදී,','එහි පහදී,','typo'),
 ('D064','කාම වේනා ද','කාම වේදනා ද','typo'),
 ('D065','ඔහුට ඔහුට','ඔහුට','typo'),
 ('D066','ශික්ෂාවෙයි','ශික්ෂාවෙහි','typo'),
 ('D067','සිහි ඇත්ත නුවණින්','සිහි ඇත්තේ නුවණින්','typo'),
 ('D067','නො ම වයි,','නො ම වෙයි,','typo'),
 ('D068','සතාව කෙනෙක්','සත්'+Z+'ව කෙනෙක්','typo'),
 ('D069','හෝ වැ නො වඩයි','හෝ වැර නො වඩයි','typo'),
 ('D070','කිරීමඩ','කිරීමට','typo'),
 ('D072','අභිහායතනය','අභිභායතනය','typo'),
 ('D072a','අභිහායතනය','අභිභායතනය','typo'),
 ('D072b','අභිහායතනය','අභිභායතනය','typo'),
 ('D073','දිරමෙරලිය','දියමෙරලිය','typo'),
 ('D074','රූපප සංඥා','රූප සංඥා','typo'),
 ('D075','වීමේන,','වීමෙන්,','typo'),
 ('D076','වැදහෙට වදත්','වැදහෙව වදත්','typo'),
 ('D077','වෙන් නැ,','වෙන් වැ,','typo'),
 ('D078','නෙයෙක් ලාමක','නොයෙක් ලාමක','typo'),
 ('D078','තුවංතුව වාද (ඇනුම් බැණුම්), මුසාබිණුම්','තුවංතුවං වාද (ඇනුම් බැණුම්), කේලාම්, මුසාබිණුම්','typo'),
 ('D003a','ගෙත හුන්නේ','ගෙන හුන්නේ','typo'),
 ('D079','පස් වීවරණයන්','පස් නීවරණයන්','typo'),
 ('D080','අනඳ කෙරුන්','අනඳ තෙරුන්','typo'),
 ('D081','පිරිනිවෙන්නට ලක් යැ','පිරිනිවෙන්නට කල් යැ','typo'),
 ('D082','තොප විසින් ද අනුබද්ධ ය','තොප විසින් ද අනුබුද්ධ ය','typo','all'),
 ('D083','මනා කොට ඇත්තේ ය','මනා තොට ඇත්තේ ය','typo'),
 ('D084','දෙකෙද.','දෙකෙක.','typo'),
 ('D085','සිටුනා යේ කොට','සිටුනා සේ කොට','typo'),
 ('D086','බිහිටුවා','පිහිටුවා','typo'),
 ('D087','භෘග්යවතුන්','භාග්යවතුන්','typo'),
 ('D088','වැසි ශාකයෝ','වැසි ශාක්'+Z+'යයෝ','typo'),
 ('D089','පාමෙක්','පාමොක්','typo'),
 ('D090','ගැහැවිරුවන් පාමෙක්','ගැහැවිරුවන් පාමොක්','typo'),
 ('D091','දනගන්නමු','දැනගන්නමු','typo'),
 ('D092','එ කලා පන්සිළු','එ කලැ පන්සිළු','typo'),
 ('D093','මෙය දක,','මෙය දැක,','typo'),
 ('D094','භවතුන් බලය අඩ','භවතුන් බලා අඩ','typo'),
 ('D095','වහන්සේ දන් කොහි','වහන්සේ දැන් කොහි','typo'),
 ('D096','දල්වෙනුයේ','දැල්වෙනුයේ','typo'),
 ('D097','භිරුරස්','හිරුරස්','typo'),
 ('D098','මෙ බඳු වූ කායසමාචාරය සෙවිය යුතු යැ.','මෙ බඳු වූ කායසමාචාරය නො සෙවිය යුතු යැ.','misprint'),
 ('D099','ගම්කොළවරැ','ගම්කෙළවරැ','typo'),
 ('D102','ගැහාවියන්','ගැහැවියන්','typo'),
 ('D103','එව විටැ','එ විටැ','typo'),
 ('D104','ලද්දෙක් යම බඳු','ලද්දෙක් යම් බඳු','typo'),
 ('D106','පැමිණෙන්නාහු නම,','පැමිණෙන්නාහු නම්,','typo'),
 ('D107','කවරෙක් නම මෙය','කවරෙක් නම් මෙය','typo'),
 ('D107','වහන්සේ ට දන්වා','වහන්සේට දන්වා','typo'),
 ('D108','හො දක්නේ ද','නො දක්නේ ද','typo'),
 ('D109','කියන්නේ නම,','කියන්නේ නම්,','typo'),
 ('D110','මේ වෑය මය,','මේ වෑය ය,','misprint'),
 ('D111','පනිසියයකට','පන්සියයකට','typo'),
 ('D112','යම මහඟු','යම් මහඟු','typo'),
 ('D113','දල වන්නේ','දල් වන්නේ','typo'),
 ('D114','හිස වූ විමනකට','හිස් වූ විමනකට','typo'),
 ('D115','යාවකාලිකය','යාමකාලිකය','misprint'),
 ('D116','අප ද ගේ පැහැදීම','අපගේ ද පැහැදීම','typo'),
 ('D117','ඒ නිෂ්ඨාව පඤ්ච අරම් කොට නැති','ඒ නිෂ්ඨාව ප්'+Z+'රපඤ්ච අරම් කොට නැති','typo'),
]
# extra places: (id, file, pageNum, entry idx)
EXTRA={'D003a':('dn-1-11',512,2),'D072a':('dn-3-10',444,3),'D072b':('dn-3-10',444,5)}
def smap(orig):
    """stripped string and index map stripped->orig"""
    idx=[i for i,c in enumerate(orig) if c!=Z]
    return ''.join(orig[i] for i in idx),idx
def sub(orig,frm,to,occ):
    s,idx=smap(orig); frm=frm.replace(Z,'')
    pos=[m.start() for m in re.finditer(re.escape(frm),s)]
    if occ=='all': assert pos,('none',frm)
    else: assert len(pos)==1,(len(pos),frm)
    tos=to.replace(Z,'')
    a=0
    while a<min(len(frm),len(tos)) and frm[a]==tos[a]: a+=1
    b=0
    while b<min(len(frm),len(tos))-a and frm[-1-b]==tos[-1-b]: b+=1
    # middle of `to` with its ZWJs: cut by counting non-ZWJ chars
    def cut(t,n0,n1):
        out='';k=0
        for c in t:
            if c==Z:
                if n0<k<=n1 and out: out+=c
                continue
            if n0<=k<n1: out+=c
            k+=1
        return out
    mid=cut(to,a,len(tos)-b)
    for p in reversed(pos):
        s0=p+a; s1=p+len(frm)-b
        o0=idx[s0] if s0<len(idx) else len(orig)
        o1=idx[s1] if s1<len(idx) else len(orig)
        if s0==s1: o0=o1=idx[s0] if s0<len(idx) else len(orig)
        orig=orig[:o0]+mid+orig[o1:]
        s,idx=smap(orig)
    return orig
docs={};log=[]
def doc(f):
    if f not in docs: docs[f]=json.load(open(T+f+'.json'))
    return docs[f]
def run(id_,f,pi,side,e,frm,to,kind,occ=None):
    d=doc(f); en=d['pages'][pi][side]['entries'][e]; old=en['text']
    try: new=sub(old,frm,to,occ)
    except AssertionError as x: print('FAIL',id_,f,d['pages'][pi]['pageNum'],e,x.args); return
    en['text']=new
    log.append(dict(id=id_,kind=kind,file=f,page_idx=pi,pageNum=d['pages'][pi]['pageNum'],side=side,entry=e,frm=frm,to=to,old=old,new=new))
for row in E_:
    id_,frm,to,kind=row[:4]; occ=row[4] if len(row)>4 else None
    if id_ in EXTRA:
        f,pn,e=EXTRA[id_]; d=doc(f); pi=[i for i,p in enumerate(d['pages']) if p['pageNum']==pn][0]; side='sinh'
    else:
        h=loc[id_]['hits'][0]; f,pi,side,e=h['file'],h['pi'],h['side'],h['e']
    run(id_,f,pi,side,e,frm,to,kind,occ)
# MN 11: ෙය transposition, pp.158-162
d=doc('mn-1-2')
for pi,p in enumerate(d['pages']):
    if 158<=p['pageNum']<=162:
        for e,en in enumerate(p['sinh']['entries']):
            old=en['text']; new=re.sub(r'(?<=[ක-ෆ])ෙය(?=හි|න්|ක්)',lambda m:'යෙ',old)
            new=new.replace('හයෙකින්','හෙයකින්')
            if new!=old:
                n=len(re.findall(r'(?<=[ක-ෆ])ෙය(?=හි|න්|ක්)',old))
                en['text']=new; log.append(dict(id='D118',kind='typo',file='mn-1-2',page_idx=pi,pageNum=p['pageNum'],side='sinh',entry=e,frm=f'ෙය ×{n}',to='යෙ',old=old,new=new))
print(len(log),'edits', {k:sum(1 for l in log if l['kind']==k) for k in ('typo','misprint')})
if not DRY:
    for f,dd in docs.items():
        raw=open(T+f+'.json',encoding='utf-8').read()
        for l in [l for l in log if l['file']==f]:
            pass
        # rewrite via string replacement of each changed entry to keep file formatting
        orig=json.loads(raw)
        for pi,p in enumerate(dd['pages']):
            for side in ('pali','sinh'):
                for e,en in enumerate(p[side]['entries']):
                    o=orig['pages'][pi][side]['entries'][e]['text']
                    if o!=en['text']:
                        jo=json.dumps(o,ensure_ascii=False); jn=json.dumps(en['text'],ensure_ascii=False)
                        assert raw.count(jo)==1,(f,pi,e,raw.count(jo))
                        raw=raw.replace(jo,jn)
        assert json.loads(raw)==dd
        open(T+f+'.json','w',encoding='utf-8').write(raw)
    json.dump(log,open('applied.json','w'),ensure_ascii=False,indent=1)
    print('written',len(docs),'files')
else:
    json.dump(log,open('planned.json','w'),ensure_ascii=False,indent=1)
