"""Caso com todos os solos, para ler do GEO5 os limites de αs, OCR e as reduções. Uso: python multi.py SESSAO"""
import sys, json, copy, time
from pathlib import Path
R = Path(__file__).resolve().parent; sys.path.insert(0, str(R.parent))
from estaca import caso as C
from estaca.geo5 import pilecpt as P, driver as G, trava
from estaca.geo5.tela import Tela
S = R / 'sessoes' / sys.argv[1]; S.mkdir(parents=True)
b = json.loads(sorted((R.parent / 'exemplos').glob('1_*.json'))[0].read_text(encoding='utf8')); m = b['camadas'][0]
def k(n, tipo, z, **x): return {**{a: v for a, v in m.items()}, "nome": n, "tipo": tipo, **x, "_z": z}
cam = [k('Silte', 'silte', 3), k('Turfa', 'turfa', 4), k('Argila', 'argila', 9), k('Cascalho fino', 'cascalho_fino', 11), k('Cascalho', 'cascalho', 12.5), k('Areia grossa', 'areia_grossa', None, ocr=3.0)]
ch = next(a for a in ('esp', 'espessura', 'h', 'e') if a in m); topo = 0
for x in cam:
    z = x.pop('_z'); x[ch] = None if z is None else z - topo; topo = z or topo
def qc(z): return .5 + z if z < 3 else 1.0 if z < 4 else .4 + 1.1 * (z - 4) if z < 9 else 8.0 if z < 11 else 14.0 if z < 12.5 else 10 + .3 * (z - 12.5)
pts = [[round(i * .2, 2), round(qc(i * .2), 3), round(10 + 6 * i * .2, 1)] for i in range(111)]
b['camadas'] = cam; b['cpts'] = [{**b['cpts'][0], 'nome': 'M1', 'pontos': pts}]
b['h'] = 0
VAR = [('en', 'EN 1997-2', 'helice'), ('nen', 'NEN 6743', 'helice'), ('lcpc', 'LCPC', 'helice'), ('lcpcB', 'LCPC', 'aco_cravada'), ('schm', 'Schmertmann', 'aco_cravada')]
with trava.usar(espera=14400):
    g = G.Geo5('pile_cpt')
    try:
        g.abrir(); t = Tela(g)
        for i, (n, met, tipo) in enumerate(VAR):
            e = copy.deepcopy(b); e['metodo'] = met; e['K'] = 1.0; e['estaca']['tipo'] = tipo; e['estaca']['material'] = 'aco' if 'aco' in tipo else 'concreto'
            c = C.normalizar(e); P.ajustes(t, c)
            if not i:
                P.perfil(t, c); P.solos(t, c); P.atribuir(t, c); P.ensaios(t, c, S); P.agua(t, c); P.cargas(t, c)
            P.geometria(t, c); t.ir('Bearing capacity'); time.sleep(1); t.ir('Settlement'); time.sleep(1)
            g.exportar_relatorio(S / f'v_{n}.txt'); (S / f'v_{n}.json').write_text(json.dumps(e, ensure_ascii=False), encoding='utf8'); print('ok', n, flush=True)
    finally:
        g.fechar()
