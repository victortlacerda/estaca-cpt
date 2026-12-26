"""Otimizador (opcional): varre a seção e o comprimento da estaca nas faixas que o usuário informou, com o mesmo cálculo manual da tela,
e compara três opções que passam em tudo. O programa não troca a estaca sozinho: quem escolhe é o usuário.

Folga de uma verificação = 1 − solicitação/limite. A folga da estaca é a da verificação mais apertada.
* econômica: menor volume;
* conservadora: maior folga (no empate, a de menor volume);
* equilibrada: na fronteira das estacas em que só se ganha folga com mais volume, o ponto mais afastado da reta que liga a econômica à
  conservadora. Dali em diante cada m³ a mais rende menos folga que a média da fronteira."""
from __future__ import annotations

import itertools
import math

from . import calculo
from .caso import ErroCaso, _estaca, num

MAX_COMB = 2000                                     # limite de tempo: cada estaca leva por volta de 25 ms
ROTULO = {"d": "d: diâmetro", "a": "a: largura", "b": "b: altura da seção", "db": "diâmetro da base alargada", "ab": "largura da base alargada",
          "bb": "altura da seção da base alargada", "L": "l: comprimento no solo"}
MEDIDAS = {"circular": ("d", "L"), "circular_alargada": ("d", "db", "L"), "retangular": ("a", "b", "L"), "retangular_alargada": ("a", "b", "ab", "bb", "L")}
PAR = {"b": "a", "bb": "ab"}


def faixa(o, k):
    """Valores de uma medida; None quando a faixa está vazia (a medida fica como na aba Estaca)."""
    if all(o.get(f"{k}_{x}") in (None, "") for x in ("min", "max", "passo")):
        return None
    a, b = (num(o.get(f"{k}_{x}"), f"Otimizador, {ROTULO[k]}, {n}", 0, True) for x, n in (("min", "mínimo"), ("max", "máximo")))
    if b < a:
        raise ErroCaso(f"Otimizador, {ROTULO[k]}: o máximo é menor que o mínimo")
    if b == a:
        return [a]
    p = num(o.get(f"{k}_passo"), f"Otimizador, {ROTULO[k]}, passo", 0, True)
    n = int((b - a) / p + 1e-6)
    if n >= MAX_COMB:
        raise ErroCaso(f"Otimizador, {ROTULO[k]}: o passo é pequeno demais para a faixa")
    return [round(a + i * p, 4) for i in range(n + 1)]


def _avaliar(c, e, tensao_adm):
    """Uma estaca: medidas, volume e a folga de cada verificação."""
    r = calculo.calcular({**c, "estaca": e})
    g, V, s, ens = r["geo"], r["verif"], r["recalque"]["servico"], r["ensaios"]
    hb = e["hb"] or 0.0
    F = c["Fs"] + (r["neg"]["F"] if r["neg"] else 0.0)
    t = {"estaca": {k: e[k] for k in MEDIDAS[e["secao"]]}, "volume": max(0.0, e["L"] + e["v"] - hb) * g["A_fuste"] + hb * g["A_base"],
         "F": V["F"], "Rd": V["Rd"], "FS": V.get("FS"), "w": s and s["w"], "alcance": not any(x["curto"] for x in ens),
         "tensao": None if e["material"] == "aco" else F / g["A_fuste"] / 1000, "folga_fraco": None}
    folgas = {"capacidade de carga": 1 - V["uso"]}
    if c["w_adm"]:
        folgas["recalque"] = 1 - s["w"] / c["w_adm"] if s else -math.inf
    if tensao_adm:
        folgas["tensão no fuste"] = 1 - t["tensao"] / tensao_adm
    if len(ens) > 1 and V["tipo"] != "EN":              # a EN 1997-2 já verifica o ensaio mais fraco, com ξ4
        v = c["verificacao"]
        fraco = min(x["R"] / v["FS"] if V["tipo"] == "FS" else x["Rb"] / v["gama_b"] + x["Rs"] / v["gama_s"] for x in ens)
        t["folga_fraco"] = 1 - V["F"] / fraco if fraco else -math.inf
    t["folgas"], t["folga"] = folgas, min(folgas.values())
    t["governa"] = min(folgas, key=folgas.get)
    return t


def fronteira(bons):
    """Estacas em que nenhuma outra tem folga igual ou maior com o mesmo volume ou menos."""
    f, melhor = [], -math.inf
    for t in sorted(bons, key=lambda t: (t["volume"], -t["folga"])):
        if t["folga"] > melhor + 1e-9:
            f.append(t)
            melhor = t["folga"]
    return f


def equilibrada(f):
    """Ponto da fronteira mais afastado da reta entre os extremos; None se nenhum fica acima dela."""
    if len(f) < 3:
        return None
    a, b = f[0], f[-1]
    ganho = [(t["folga"] - a["folga"]) / (b["folga"] - a["folga"]) - (t["volume"] - a["volume"]) / (b["volume"] - a["volume"]) for t in f]
    i = max(range(len(f)), key=ganho.__getitem__)
    return f[i] if ganho[i] > 1e-9 else None


def buscar(c, o):
    """c: caso normalizado; o: faixas {medida}_min, _max e _passo, iguais (seção quadrada), tensao_adm (MPa) e alem_cpt."""
    o = o or {}
    base, iguais = c["estaca"], bool(o.get("iguais"))
    medidas = [k for k in MEDIDAS[base["secao"]] if not (iguais and k in PAR)]
    fx = {k: v for k in medidas if (v := faixa(o, k)) is not None}
    if not fx:
        raise ErroCaso("Otimizador: informe a faixa (mínimo, máximo e passo) de pelo menos uma medida")
    tensao = num(o.get("tensao_adm"), "Otimizador, tensão admissível no fuste", 0, True, opcional=True)
    if tensao and base["material"] == "aco":
        raise ErroCaso("Otimizador: a tensão no fuste não vale para estaca de aço, porque o caso não informa a espessura da parede. Deixe o campo vazio.")
    n = math.prod(len(v) for v in fx.values())
    if n > MAX_COMB:
        raise ErroCaso(f"Otimizador: são {n} combinações e o limite é {MAX_COMB}; aumente os passos ou reduza as faixas")
    bons, fora, falhas = [], {}, {}

    def conta(d, k):
        d[k] = d.get(k, 0) + 1
    for vals in itertools.product(*fx.values()):
        e = {**base, **dict(zip(fx, vals))}
        if iguais:
            e.update({k: e[p] for k, p in PAR.items() if e.get(k) is not None})
        try:
            e = _estaca(e)
        except ErroCaso as x:
            conta(fora, str(x))
            continue
        if e["L"] <= 8 * calculo.secao(e)["Deq"]:
            conta(fora, "comprimento de até 8 diâmetros equivalentes da base (o GEO5 não aceita)")
            continue
        if c["psf"] and c["h"] + e["L"] <= c["psf"]:
            conta(fora, "ponta acima de PSF, sem atrito positivo")
            continue
        t = _avaliar(c, e, tensao)
        if not t["alcance"] and not o.get("alem_cpt"):
            conta(fora, "ponta funda demais para o alcance de algum ensaio CPT")
            continue
        ruins = [k for k, v in t["folgas"].items() if v < -1e-9]
        for k in ruins:
            conta(falhas, k)
        if not ruins:
            bons.append(t)
    r = {"combinacoes": n, "passam": len(bons), "fora": fora, "falhas": falhas, "opcoes": [], "por_secao": [], "pontos": [], "medidas": list(MEDIDAS[base["secao"]]),
         "aco": base["material"] == "aco", "tensao_adm": tensao, "sem_recalque": not c["w_adm"]}
    if not bons:
        return r
    f = fronteira(bons)
    for nome, t in (("econômica", f[0]), ("equilibrada", equilibrada(f)), ("conservadora", f[-1])):
        igual = next((q for q in r["opcoes"] if q["estaca"] is t), None) if t else None
        if igual:
            igual["nomes"].append(nome)
        elif t:
            r["opcoes"].append({"nomes": [nome], "estaca": t})
    for q in r["opcoes"]:                                # medida no fim da faixa: ampliar a faixa pode mudar a opção
        q["limite"] = [ROTULO[k] for k, v in fx.items() if len(v) > 1 and "conservadora" in q["nomes"] and q["estaca"]["estaca"][k] == v[-1]]
    menor = {}
    for t in bons:
        k = tuple(v for m, v in t["estaca"].items() if m != "L")
        if k not in menor or t["estaca"]["L"] < menor[k]["estaca"]["L"]:
            menor[k] = t
    r["por_secao"] = [menor[k] for k in sorted(menor)]
    na_frente = {id(t) for t in f}
    r["pontos"] = [[t["volume"], t["folga"], id(t) in na_frente, t["estaca"]] for t in sorted(bons, key=lambda t: t["volume"])]
    return r
