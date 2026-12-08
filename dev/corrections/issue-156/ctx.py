import json,sys
Z='‍'
T='/Volumes/2TB/node/tipitaka.lk/public/static/'
C={}
def L(f):
    if f not in C: C[f]=(json.load(open(T+'text-apz/'+f+'.json')),json.load(open(T+'text/'+f+'.json')))
    return C[f]
def show(f,pi,e,n=0,cut=500):
    a,b=L(f)
    for k in range(e-n,e+n+1):
        if 0<=k<len(a['pages'][pi]['entries']):
            print(f'  [{f} p{pi} e{k}]')
            print('   APZ:',a['pages'][pi]['entries'][k][:cut])
            print('   PLI:',b['pages'][pi]['pali']['entries'][k]['text'][:cut])
            print('   BJT:',b['pages'][pi]['sinh']['entries'][k]['text'][:cut])
if __name__=='__main__':
    its=json.load(open('items.json'))
    ids=sys.argv[1].split(',')
    cut=int(sys.argv[2]) if len(sys.argv)>2 else 400
    for it in its:
        if it['id'] in ids:
            print('#####',it['id'],'| given:',it['given'][:200],'| should:',it['should'][:300])
            for h in it['hits'][:6]: show(*h,cut=cut)
