import sys,json,math; sys.path.insert(0,'..')
from estaca import caso as C, calculo as K, tabelas as T
alvo={'ex1':(812.24,851.78),'h0':(719.01,754.09),'nen':(845.54,886.32),'lcpc':(1041.52,1077.93)}
for n,al in alvo.items():
    c=C.normalizar(json.load(open(f'sessoes/s7/v_{n}.json',encoding='utf8'))); g=K.secao(c['estaca']); zt=c['h']; zb=zt+c['estaca']['L']
    for cp,A in zip(c['cpts'],al):
        cv=cp['curva']; zs={zt,zb}|{z for z in cv.z if zt<z<zb}|{k['z_base'] for k in c['camadas'] if zt<k['z_base']<zb}
        # cruzamento 2 MPa
        for extra in (False,True):
            Z=set(zs)
            if extra:
                for a,b in zip(sorted(zs),sorted(zs)[1:]):
                    qa,qb=cv(a),cv(b)
                    if (qa-2)*(qb-2)<0: Z.add(a+(b-a)*(2-qa)/(qb-qa))
            Z=sorted(Z)
            def p(z,ref):
                k=K.camada_em(c,ref); q=cv(z); a,l=T.alfa_s(c['metodo'],c['estaca']['tipo'],k['tipo'],q,(z-zt)/g['deq']); v=a*q*1000; return min(v,l) if l else v
            r={}
            r['no']=sum((b-a)*(p(a,a+1e-6)+p(b,b+1e-6))/2 for a,b in zip(Z,Z[1:]))
            r['cam']=sum((b-a)*(p(a,a+1e-6)+p(b,b-1e-6))/2 for a,b in zip(Z,Z[1:]))
            r['esq']=sum((b-a)*p(a,a+1e-6) for a,b in zip(Z,Z[1:]))
            r['dir']=sum((b-a)*p(b,b-1e-6) for a,b in zip(Z,Z[1:]))
            r['dirno']=sum((b-a)*p(b,b+1e-6) for a,b in zip(Z,Z[1:]))
            print(n,cp['nome'],extra,A,{k:round(v*g['O_fuste'],2) for k,v in r.items()})
