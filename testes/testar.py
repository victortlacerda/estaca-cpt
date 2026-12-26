"""Testes do cálculo manual com casos de conta fechada (qc constante) e conferência das entradas. Uso: python testes/testar.py"""
import copy
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from estaca import calculo, caso, desenho, tabelas as T  # noqa: E402

BASE = {"nome": "t", "metodo": "NEN 6743", "K": 0.8, "h": 0, "cpt_antes": False, "na": None,
        "estaca": {"secao": "circular", "tipo": "pre_cravada", "material": "concreto", "d": 0.4, "L": 10, "v": 0, "E": 30},
        "cpts": [{"nome": "A", "dh": 0, "pontos": [[0, 8, 40], [20, 8, 40]]}],
        "camadas": [{"nome": "s", "tipo": "areia", "gamma": 18, "gamma_sat": 20, "phi": 30}],
        "carga": {"Fsd": 500, "Fs": 400}, "verificacao": {"tipo": "FS", "FS": 2}}
feitos = 0


def perto(a, b, tol=1e-6):
    global feitos
    feitos += 1
    assert abs(a - b) <= tol * max(1, abs(b)), (a, b)


def rodar(**k):
    e = copy.deepcopy(BASE)
    for n, v in k.items():
        o, *r = n.split("__")
        if r:
            e[o][r[0]] = v
        else:
            e[o] = v
    c = caso.normalizar(e)
    return c, calculo.calcular(c)


def erra(txt, **k):
    global feitos
    feitos += 1
    try:
        rodar(**k)
    except caso.ErroCaso as x:
        assert txt in str(x), x
    else:
        raise AssertionError("devia dar erro: " + txt)


A, O = math.pi * .04, math.pi * .4
# qc constante: qI = qII = qIII = 8 MPa
_, r = rodar()
perto(r["ensaios"][0]["Rb"], 8000 * A)
perto(r["ensaios"][0]["Rs"], .010 * 8000 * O * 10)
perto(r["verif"]["FS"], (8000 * A + 800 * O) / 500)
# teto de 15 MPa na ponta e no fuste da areia
_, r = rodar(cpts=[{"nome": "A", "pontos": [[0, 30], [20, 30]]}])
perto(r["ensaios"][0]["Rb"], 15000 * A)
perto(r["ensaios"][0]["Rs"], .010 * 15000 * O * 10)
# LCPC: αp e αs da tabela, com teto
_, r = rodar(metodo="LCPC")
perto(r["ensaios"][0]["Rb"], .5 * 8000 * A)
perto(r["ensaios"][0]["Rs"], min(.010 * 8000, 80) * O * 10)
# Schmertmann: metade de K até 8 diâmetros
_, r = rodar(metodo="Schmertmann")
perto(r["ensaios"][0]["Rs"], .8 * 40 * O * (10 - 1.6))
# quadrada: s = 1; retangular com b = 2a: s = 0,80
_, r = rodar(estaca={"secao": "retangular", "tipo": "pre_cravada", "material": "concreto", "a": .4, "b": .4, "L": 10, "E": 30})
perto(r["ensaios"][0]["Rb"], 8000 * .16)
_, r = rodar(estaca={"secao": "retangular", "tipo": "pre_cravada", "material": "concreto", "a": .3, "b": .6, "L": 10, "E": 30})
perto(r["ensaios"][0]["Rb"], .8 * 8000 * .18)
# estados limites e EN com ξ de um ensaio
_, r = rodar(verificacao={"tipo": "LS", "gama_b": 1.5, "gama_s": 1.2})
perto(r["verif"]["Rd"], 8000 * A / 1.5 + 800 * O / 1.2)
_, r = rodar(verificacao={"tipo": "EN", "gama_b": 1.1, "gama_s": 1.1, "gama_cal": 1.0})
perto(r["verif"]["Rd"], (8000 * A + 800 * O) / 1.1 / 1.4)
# terreno acabado: sem água, χ = (z − h)/z
_, r = rodar(h=2)
perto(r["ensaios"][0]["curva"](20), 8 * .9)
# recalque: equilíbrio e encurtamento elástico
_, r = rodar()
s = r["recalque"]["servico"]
perto(s["F"], 400, 1e-4)
perto(s["w_el"], 1000 * 10 * (s["Fb"] + s["Fs"] / 2) / (30e6 * A))
# atrito negativo com camada deslizante
_, r = rodar(negativo={"usar": True, "nsf": 3, "psf": 4, "q": 100, "c_desl": 10})
perto(r["neg"]["F"], O * 3 * 10)
perto(r["ensaios"][0]["Rs"], 80 * O * 6)
_, r = rodar(negativo={"usar": True, "nsf": 3, "psf": 4})
perto(r["neg"]["F"], O * 3 * r["neg"]["linhas"][0]["kt"] * 18 * 1.5)
# entradas
erra("K", metodo="Schmertmann", K=None)
erra("PSF", negativo={"usar": True, "nsf": 3, "psf": 2})
erra("CPT", cpts=[])
erra("d: diâmetro", estaca__d=None)
erra("fs", metodo="Schmertmann", cpts=[{"nome": "A", "pontos": [[0, 8], [20, 8]]}])
# todas as estacas, solos, métodos e seções calculam e desenham
for m in caso.METODOS:
    for t in T.ESTACAS:
        for solo in T.SOLOS:
            c, r = rodar(metodo=m, estaca__tipo=t, camadas=[{"nome": "s", "tipo": solo, "gamma": 18, "gamma_sat": 20}])
            assert r["media"]["Rb"] > 0 and math.isfinite(r["verif"]["Rd"])
            feitos += 1
for sec, dim in (("circular_alargada", {"d": .4, "db": .6, "hb": .5}), ("retangular_alargada", {"a": .3, "b": .4, "ab": .5, "bb": .6, "hb": .5})):
    c, r = rodar(estaca={"secao": sec, "tipo": "franki", "material": "concreto", "L": 10, "E": 30, **dim})
    assert desenho.croqui(c, r)[0].endswith("</svg>") and len(desenho.modelo3d(c, r)["corpos"]) == 2
    feitos += 1
for p in (RAIZ / "exemplos").glob("*.json"):
    calculo.calcular(caso.normalizar(json.loads(p.read_text(encoding="utf-8"))))
    feitos += 1
# otimizador: fronteira e escolha com valores conhecidos; opções iguais ao cálculo normal; faixas erradas viram erro
from estaca import otimizador as O_
pts = [{"volume": v, "folga": f} for v, f in ((1, .1), (2, .5), (3, .6), (3, .4), (4, .55), (5, .7))]
f_ = O_.fronteira(pts)
assert [(t["volume"], t["folga"]) for t in f_] == [(1, .1), (2, .5), (3, .6), (5, .7)]
assert O_.equilibrada(f_)["volume"] == 2 and O_.equilibrada(f_[:2]) is None      # ganhos: 0,417 em 2 e 0,333 em 3
assert O_.equilibrada([{"volume": v, "folga": f} for v, f in ((1, 0), (2, .1), (3, 1))]) is None
for p in sorted((RAIZ / "exemplos").glob("*.json")):
    e_ = json.loads(p.read_text(encoding="utf-8"))
    m_ = "d" if e_["estaca"]["secao"] == "circular" else "a"
    B, L_ = e_["estaca"][m_], e_["estaca"]["L"]
    o_ = {f"{m_}_min": B, f"{m_}_max": B + .2, f"{m_}_passo": .1, "L_min": L_ - 2, "L_max": L_, "L_passo": 1, "iguais": True}
    x_ = O_.buscar(caso.normalizar(e_), o_)
    assert x_["combinacoes"] == 9 and x_["passam"] and x_["opcoes"][0]["nomes"][0] == "econômica"
    for q in x_["opcoes"]:
        d_ = {**e_, "estaca": {**e_["estaca"], **q["estaca"]["estaca"]}}
        r = calculo.calcular(caso.normalizar(d_))
        assert r["ok"]
        perto(q["estaca"]["Rd"], r["verif"]["Rd"])
        perto(q["estaca"]["folgas"]["recalque"], 1 - r["recalque"]["servico"]["w"] / e_["w_adm"])
        perto(q["estaca"]["volume"], r["geo"]["A_fuste"] * (d_["estaca"]["L"] + d_["estaca"]["v"]))
    assert min(t["volume"] for t in x_["por_secao"]) >= x_["opcoes"][0]["estaca"]["volume"] - 1e-9
    for ruim, trecho in (({}, "faixa"), ({"L_min": 9}, "máximo"), ({"L_min": 9, "L_max": 12}, "passo"), ({"L_min": 12, "L_max": 9, "L_passo": 1}, "menor"), ({"L_min": 9, "L_max": 90, "L_passo": .001}, "passo")):
        try:
            O_.buscar(caso.normalizar(e_), ruim)
        except caso.ErroCaso as x:
            assert trecho in str(x), x
            feitos += 1
        else:
            raise AssertionError(ruim)
print(f"{feitos} conferências certas")
