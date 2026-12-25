import sys,json,re; sys.path.insert(0,'..')
from estaca import caso as C, calculo as K
S,*ns=sys.argv[1:]
def f(x): return float(x.replace('.','').replace(',','.'))
for n in ns:
    t=open(f'{S}/v_{n}.txt',encoding='utf-8-sig').read(); e=json.load(open(f'{S}/v_{n}.json',encoding='utf8'))
    if '--sem' in sys.argv: pass
    c=C.normalizar(e); r=K.calcular(c)
    print('=====',n)
    i=t.find('Bearing capacity calculation'); b=t[i:]
    for x,b1 in zip(r['ensaios'],re.split(r'Intermediate results CPT - ',b)[1:]):
        v={m[0]:f(m[1]) for m in re.findall(r'\t([^\t\n]+?)\s*\t=\t([\d.,]+)',b1)}
        p=x['ponta']; print(x['nome'],'GEO5',v); print('   app Rs',round(x['Rs'],2),'Rb',round(x['Rb'],2),{k:(round(p[k],3) if isinstance(p[k],float) else p[k]) for k in p})
    j=b.find('Calculation of vertical pile bearing capacity - inter'); print(b[j:b.find('\t1\n')].replace('\t',' '))
    s=r['recalque']['servico']; print('app Rd',r['verif'],'s',s and {k:round(s[k],2) for k in s})
