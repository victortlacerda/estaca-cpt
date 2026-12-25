"""Compara o cálculo próprio com o relatório do GEO5 Pile CPT."""
from __future__ import annotations

import copy

from . import calculo

TOL = 1.0                                                    # %
E_GEO5 = {"concreto": 20.0, "aco": 210.0, "madeira": 15.0}   # GPa: valores fixos do Pile CPT, que não pede E


def comparar(c, r, geo):
    linhas, fora = [], []

    def par(nome, a, b, casas=2, abs_=None):
        """abs_: o relatório do GEO5 arredonda na última casa que mostra."""
        if a is None or b is None:
            return
        abs_ = 1.01 * 10 ** -casas if abs_ is None else abs_
        dif = 0.0 if abs(a - b) < 1e-12 else 100 * (a - b) / b if b else 0.0
        ok = abs(a - b) <= abs_ or abs(dif) <= TOL
        linhas.append({"nome": nome, "app": a, "geo5": b, "dif": dif, "casas": casas, "ok": ok})
        if not ok:
            fora.append(nome)
    k = copy.copy(c)
    k["estaca"] = {**c["estaca"], "E": E_GEO5[c["estaca"]["material"]]}
    g = calculo.calcular(k, geo5=True)
    for x, y in zip(g["ensaios"], geo["ensaios"]):
        p, n = x["ponta"], x["nome"]
        if c["metodo"] in ("EN 1997-2", "NEN 6743"):
            for ch, s in (("qI", "qc,I"), ("qII", "qc,II"), ("qIII", "qc,III")):
                par(f"{n}: {s} (MPa)", p[ch], y[ch])
        par(f"{n}: pressão na ponta (kPa)", 1000 * p["p"], y["p"])
        par(f"{n}: ponta Rb (kN)", x["Rb"], y["Rb"])
        par(f"{n}: fuste Rs (kN)", x["Rs"], y["Rs"])
    V = g["verif"]
    if V["tipo"] == "FS":
        par("Resistência média (kN)", g["media"]["R"], geo["Rd"])
        par("Fator de segurança", V["FS"], geo["FS"])
    else:
        par("Resistência de projeto Rd (kN)", V["Rd"], geo["Rd"])
    if g["neg"]:
        par("Atrito negativo Fs,nk (kN)", g["neg"]["F"], geo["Fnk"])
    s = g["recalque"]["servico"]
    if s:
        par("Carga de serviço no fuste (kN)", s["Fs"], geo["Fs"])
        par("Carga de serviço na ponta (kN)", s["Fb"], geo["Fb"])
        par("Recalque da ponta (mm)", s["w_ponta"], geo["w_ponta"], 1, 0.15)
        par("Encurtamento elástico (mm)", s["w_el"], geo["w_el"], 1, 0.15)
        par("Recalque do topo (mm)", s["w"], geo["w"], 1, 0.2)
    nota = f"Tolerância de {TOL:.0f} % ou do arredondamento do relatório do GEO5, que mostra o recalque com uma casa (até 0,2 mm)."
    if abs(k["estaca"]["E"] - c["estaca"]["E"]) > 1e-9:
        nota += f" O GEO5 não pede o módulo da estaca: nesta comparação o encurtamento usa E = {k['estaca']['E']:.0f} GPa, o valor fixo dele."
    if c["h"] > 0:
        nota += " O GEO5 reduz o qc pela escavação só na ponta; nesta comparação o fuste segue a mesma regra. A memória reduz também no fuste, como diz a ajuda do programa, a favor da segurança."
    if g["neg"]:
        nota += " O GEO5 soma o atrito negativo só na carga do recalque; nesta comparação o fator de segurança segue a mesma regra. A memória soma também na verificação da capacidade, a favor da segurança."
    return {"linhas": linhas, "fora": fora, "confere": not fora, "nota": nota}
