import json, sys, re
sys.path.insert(0, '/Volumes/2TB/node/misc-ai/bjt-scans/scripts')
import scans, os
ZWJ='‍'
items = [
 ('TLK-001','sn-1','පන්සියක් සතුල්ලපකායික'),
 ('TLK-002','sn-1-7','අසුන්දරිකභාරද්වාජ'),
 ('TLK-003','sn-1-7','අපචිති (අපචායනා) කටයුත්තන් විසින් අපචිති (අපචායනා)'),
 ('TLK-004','sn-1-7','වදාළ ලක්හි'),
 ('TLK-008','sn-2','(ෂ ෂ්ඨායතනයද)'),
 ('TLK-009','sn-2','භාවනිරෝධය'),
 ('TLK-010','sn-2-1-5','වඳී ද'),
 ('TLK-005','sn-2-1-5','75. [යෙ හි කෙචි -පෙ-] උපාදානං'),
 ('TLK-006','sn-2-1-5','87. තණ්හං භික්ඛවෙ'),
 ('TLK-011','sn-2-5','මහණෙ, එසෙයින්'),
 ('TLK-012','sn-2-5','ගැප් ගණී'),
 ('TLK-013','sn-2-5','අන්තරාකාර ය'),
 ('TLK-014','sn-2-5','373. මහණෙනි, මෙහි මම ගිජුකුළු'),
 ('TLK-007','sn-2-5','අද්දසං භික්ඛුං වෙහාසං ගච්ඡන්තිං'),
 ('TLK-015','sn-2-5','පිඬු පිණිස පිවිසෙහි'),
 ('TLK-016','sn-3-2','යො ඛො රාධ, අනිච්චං'),
 ('TLK-019','sn-3-7','සක්කච්ච්කාරී'),
 ('TLK-017','sn-3-7','ගෝචර සක්කච්චකාරී සූත්රය'),
 ('TLK-018','sn-3-7','ගෝචර සාතච්චකාරී සූත්රය'),
 ('TLK-022','sn-4','පවත්නා රූ පිළිබඳ ව කවර කථා යැ'),
 ('TLK-023','sn-4-1-12','චක්ඛුධාතුව ද මනවඩන රූප ද චක්ඛුවිඤ්ඤාණය ද ඇත. දුක්වේදනාවට'),
 ('TLK-024','sn-4-1-12','වෙසෙන්නහු අනුව වැගිරෙත් නම්'),
 ('TLK-020','sn-4-2','250. තිස්සො ඉමා භික්ඛවෙ වෙදනා. කතමා තිස්සො: සුඛා වෙදනා දුක්ඛා'),
 ('TLK-021','sn-4-2','මොග්ගල්ලානවත්තො පඨමො.'),
]
out=[]
for id_, f, s in items:
    d = json.load(open(f'/Volumes/2TB/node/tipitaka.lk/public/static/text/{f}.json'))
    hits=[]
    for pi,p in enumerate(d['pages']):
        for side in ('pali','sinh'):
            for e,en in enumerate(p[side]['entries']):
                t=en['text'].replace(ZWJ,'')
                if s.replace(ZWJ,'') in t:
                    hits.append(dict(pi=pi,side=side,e=e,key=scans.key_of(f,pi,side),text=en['text']))
    out.append(dict(id=id_,file=f,search=s,hits=hits))
    print(id_, f, [(h['pi'],h['side'],h['e'],h['key']) for h in hits])
json.dump(out,open('loc.json','w'),ensure_ascii=False,indent=1)
