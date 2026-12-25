"""Recalque: app x GEO5 em todos os relatórios de uma sessão."""
import sys, glob, json, copy; sys.path.insert(0,'..')
from estaca import caso as C, conferir
from estaca.geo5 import pilecpt as P
S=sys.argv[1]; pat=sys.argv[2] if len(sys.argv)>2 else '*'
for f in sorted(glob.glob(f'{S}/v_{pat}.txt')):
    try: c=C.normalizar(json.load(open(f[:-3]+'json',encoding='utf8'))); g=P.ler_relatorio(open(f,encoding='utf-8-sig').read())
    except Exception as x: print(f,x); continue
    k=conferir.comparar(c,None,g)
    n=f.split('v_')[-1][:-4]
    print(n,'OK' if k['confere'] else ' | '.join(f"{l['nome']}: {l['app']:.3f} x {l['geo5']}" for l in k['linhas'] if not l['ok']))
