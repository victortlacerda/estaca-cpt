"""Leitura e conferência das entradas. Campo obrigatório que falta vira erro com o nome do campo na tela."""
from __future__ import annotations

import copy
import math

from . import tabelas as T
from .cone import Curva

METODOS = ("EN 1997-2", "NEN 6743", "LCPC", "Schmertmann")
SECOES = {"circular": ("circular", "Circular"), "retangular": ("rectangular", "Retangular"),
          "circular_alargada": ("round with enlarged base", "Circular com base alargada"),
          "retangular_alargada": ("rectangular with enlarged base", "Retangular com base alargada")}
MATERIAIS = {"concreto": ("concrete", "Concreto"), "aco": ("steel", "Aço"), "madeira": ("timber", "Madeira")}


class ErroCaso(ValueError):
    pass


def num(v, nome, minimo=None, estrito=False, opcional=False):
    if v is None or (isinstance(v, str) and not v.strip()):
        if opcional:
            return None
        raise ErroCaso(f"Falta preencher: {nome}")
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError:
        raise ErroCaso(f"{nome}: “{v}” não é um número") from None
    if not math.isfinite(x):
        raise ErroCaso(f"{nome}: valor inválido")
    if minimo is not None and (x < minimo or (estrito and x <= minimo)):
        raise ErroCaso(f"{nome}: tem de ser {'maior que' if estrito else 'no mínimo'} {minimo:g}")
    return x


def ler_cpt_texto(texto):
    """Tabela colada, arquivo de texto ou GEF: profundidade (m), qc (MPa) e, se houver, fs (kPa; no GEF, MPa)."""
    texto = str(texto)
    gef = "#EOH" in texto.upper()
    if gef:
        return _ler_gef(texto)
    pts = []
    for ln in texto.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        sep = ";" if ";" in ln else ("\t" if "\t" in ln else None)
        ps = [p.strip() for p in (ln.split(sep) if sep else ln.split()) if p.strip()]
        if len(ps) == 1 and "," in ln and "." in ln:
            ps = [p.strip() for p in ln.split(",")]
        try:
            v = [float(p.replace(",", ".")) for p in ps[:3]]
        except ValueError:
            continue
        if len(v) >= 2:
            pts.append(v)
    return pts


def _ler_gef(texto):
    """GEF: as colunas vêm de #COLUMNINFO (tipo 1 = comprimento, 2 = qc, 3 = fs, 11 = profundidade corrigida)."""
    cab, _, dados = texto.partition("#EOH")
    col, vazio, sep, fim = {}, {}, None, None
    for ln in cab.splitlines():
        chave, _, resto = ln.strip().lstrip("#").partition("=")
        ps = [p.strip() for p in resto.split(",")]
        chave = chave.strip().upper()
        if chave == "COLUMNINFO" and len(ps) >= 4:
            col[int(ps[3])] = (int(ps[0]) - 1, ps[1].lower())
        elif chave == "COLUMNVOID" and len(ps) >= 2:
            vazio[int(ps[0]) - 1] = float(ps[1])
        elif chave == "COLUMNSEPARATOR":
            sep = ps[0] or ","
        elif chave == "RECORDSEPARATOR":
            fim = ps[0]
    zc = col.get(11) or col.get(1)
    if zc is None or 2 not in col:
        raise ErroCaso("O arquivo GEF não informa as colunas de profundidade e qc")
    pts = []
    for ln in dados.splitlines()[1:]:
        if fim:
            ln = ln.replace(fim, " ")
        ps = [p for p in (ln.split(sep) if sep else ln.split()) if p.strip()]
        try:
            v = [float(p) for p in ps]
            usados = [zc[0], col[2][0]] + ([col[3][0]] if 3 in col else [])
            if any(i in vazio and v[i] == vazio[i] for i in usados):
                continue
            p = [abs(v[usados[0]]), max(0.0, v[usados[1]]) * (0.001 if col[2][1] == "kpa" else 1)]
            if 3 in col:
                p.append(max(0.0, v[usados[2]]) * (1 if col[3][1] == "kpa" else 1000))
            if not pts or p[0] > pts[-1][0]:
                pts.append(p)
        except (ValueError, IndexError):
            continue
    return pts


def _cpt(k, e, com_atrito):
    nome = str(e.get("nome") or f"CPT{k}").strip()
    pts = e.get("pontos")
    if isinstance(pts, str):
        pts = ler_cpt_texto(pts)
    if not pts or len(pts) < 2:
        raise ErroCaso(f"{nome}: o ensaio precisa de pelo menos duas leituras de profundidade e qc")
    out, ant = [], -1.0
    for p in pts:
        z, q = num(p[0], f"{nome}, profundidade", 0), num(p[1], f"{nome}, qc", 0)
        f = num(p[2], f"{nome}, fs", 0) if len(p) > 2 and p[2] is not None else None
        if f is None and com_atrito:
            raise ErroCaso(f"{nome}: o método de Schmertmann usa o atrito lateral fs; falta fs em {z:g} m")
        if z <= ant:
            raise ErroCaso(f"{nome}: as profundidades têm de crescer (veja {z:g} m)")
        ant = z
        out.append([z, q, f or 0.0])
    dh = num(e.get("dh") or 0, f"{nome}, cota da boca do ensaio")
    return {"nome": nome, "dh": dh, "pontos": out, "curva": Curva([p[0] + dh for p in out], [p[1] for p in out]),
            "atrito": Curva([p[0] + dh for p in out], [p[2] for p in out])}


def _estaca(e):
    r = {}
    for k, op, rot in (("secao", SECOES, "a seção da estaca (Pile cross-section)"), ("tipo", T.ESTACAS, "o tipo de estaca (Type of pile)"),
                       ("material", MATERIAIS, "o material (Pile material)")):
        if e.get(k) not in op:
            raise ErroCaso("Escolha " + rot)
        r[k] = e[k]
    circ, alarg = r["secao"].startswith("circular"), r["secao"].endswith("alargada")
    for k, rot, usar in (("d", "d: diâmetro da estaca", circ), ("a", "a: lado da estaca", not circ), ("b", "b: lado da estaca", not circ),
                         ("db", "Diâmetro da base alargada", circ and alarg), ("ab", "Lado a da base alargada", not circ and alarg),
                         ("bb", "Lado b da base alargada", not circ and alarg), ("hb", "Altura da base alargada", alarg)):
        r[k] = num(e.get(k), rot, 0, True) if usar else None
    r["L"] = num(e.get("L"), "l: comprimento da estaca no solo", 0, True)
    r["v"] = num(e.get("v") or 0, "v: altura da cabeça acima do terreno acabado")
    r["E"] = num(e.get("E"), "E: módulo de elasticidade da estaca (GPa)", 0, True)
    r["alfa_p"] = num(e.get("alfa_p"), "αp: coeficiente da ponta", 0, opcional=True)
    if alarg:
        if r["hb"] > r["L"]:
            raise ErroCaso("A base alargada é mais alta que o comprimento da estaca")
        if circ and r["db"] < r["d"] or not circ and (r["ab"] < r["a"] or r["bb"] < r["b"]):
            raise ErroCaso("A base alargada tem de ser maior que o fuste")
    return r


def normalizar(e):
    e = copy.deepcopy(e)
    c = {k: str(e.get(k) or "").strip() for k in ("nome", "obra", "autor")}
    c["nome"] = c["nome"] or "Estaca"
    if e.get("metodo") not in METODOS:
        raise ErroCaso("Escolha o método de análise (Analysis type)")
    c["metodo"] = m = e["metodo"]
    c["K"] = num(e.get("K"), "K: correlação do atrito lateral (Schmertmann)", 0, True, opcional=m != "Schmertmann")
    c["estaca"] = _estaca(e.get("estaca") or {})
    c["h"] = num(e.get("h") or 0, "h: profundidade do terreno acabado", 0)
    c["cpt_antes"] = e.get("cpt_antes") is not False
    c["cpts"] = [_cpt(i, x, m == "Schmertmann") for i, x in enumerate(e.get("cpts") or [], 1)]
    if not c["cpts"]:
        raise ErroCaso("Informe pelo menos um ensaio CPT")
    if len({x["nome"] for x in c["cpts"]}) != len(c["cpts"]):
        raise ErroCaso("Dois ensaios CPT têm o mesmo nome")
    c["na"] = num(e.get("na"), "Nível d'água (GWT)", 0, opcional=True)
    c["camadas"], z, ls = [], 0.0, e.get("camadas") or []
    if not ls:
        raise ErroCaso("Informe pelo menos uma camada de solo (Profile, Soils)")
    neg = e.get("negativo") or {}
    c["nsf"] = c["psf"] = c["c_desl"] = None
    c["q"] = 0.0
    if neg.get("usar"):
        c["nsf"] = num(neg.get("nsf"), "NSF: fim da zona de atrito negativo", 0, True)
        c["psf"] = num(neg.get("psf"), "PSF: início do atrito positivo", 0, True)
        c["q"] = num(neg.get("q") or 0, "F: sobrecarga no terreno", 0)
        c["c_desl"] = num(neg.get("c_desl"), "Coesão da camada deslizante", 0, opcional=True)
        if c["psf"] < c["nsf"]:
            raise ErroCaso("PSF tem de ficar na profundidade de NSF ou abaixo dela")
    for i, x in enumerate(ls, 1):
        n = str(x.get("nome") or f"Camada {i}").strip()
        ult = i == len(ls)
        esp = num(x.get("espessura"), f"{n}, espessura", 0, True, opcional=ult)
        if x.get("tipo") not in T.SOLOS:
            raise ErroCaso(f"{n}: escolha o tipo de solo")
        ga, gs = num(x.get("gamma"), f"{n}, γ", 0, True), num(x.get("gamma_sat"), f"{n}, γsat", 0, True)
        if gs < ga:
            raise ErroCaso(f"{n}: γsat tem de ser maior ou igual a γ")
        c["camadas"].append({"nome": n, "tipo": x["tipo"], "espessura": esp, "gamma": ga, "gamma_sat": gs, "z_topo": z, "z_base": math.inf if ult else z + esp,
                             "phi": num(x.get("phi"), f"{n}, φ", 0, opcional=not (neg.get("usar") and c["c_desl"] is None)),
                             "ocr": num(x.get("ocr") or 1, f"{n}, OCR", 1), "alfa_s": num(x.get("alfa_s"), f"{n}, αs", 0, opcional=True)})
        z += esp or 0
    if len({x["nome"] for x in c["camadas"]}) != len(c["camadas"]):
        raise ErroCaso("Duas camadas têm o mesmo nome")
    g = e.get("carga") or {}
    c["Fsd"], c["Fs"] = num(g.get("Fsd"), "Fs,d: carga de projeto", 0, True), num(g.get("Fs"), "Fs: carga de serviço", 0, True)
    v = e.get("verificacao") or {}
    if v.get("tipo") not in ("FS", "LS", "EN"):
        raise ErroCaso("Escolha a verificação (Verification methodology)")
    r = {"tipo": v["tipo"], "xi3": None, "xi4": None, "rigida": bool(v.get("rigida"))}
    if v["tipo"] == "FS":
        r["FS"] = num(v.get("FS"), "SFb: fator de segurança", 0, True)
    elif v["tipo"] == "LS":
        r["gama_b"], r["gama_s"] = num(v.get("gama_b"), "γb: ponta", 0, True), num(v.get("gama_s"), "γs: fuste", 0, True)
    else:
        for k, rot in (("gama_b", "γb: ponta"), ("gama_s", "γs: fuste"), ("gama_cal", "γcal: incerteza do modelo")):
            r[k] = num(v.get(k), rot, 0, True)
        if v.get("xi_modo") == "informado":
            r["xi3"], r["xi4"] = num(v.get("xi3"), "ξ3", 0, True), num(v.get("xi4"), "ξ4", 0, True)
    c["verificacao"] = r
    c["k_rec"] = num(e.get("k_rec") or 1, "k: redução da curva carga-recalque (de 1 a 3)", 1)
    if c["k_rec"] > 3:
        raise ErroCaso("k: redução da curva carga-recalque: o GEO5 aceita de 1 a 3")
    c["w_adm"] = num(e.get("w_adm"), "Recalque admissível", 0, True, opcional=True)
    from .calculo import secao
    if c["estaca"]["L"] <= 8 * secao(c["estaca"])["Deq"]:
        raise ErroCaso("O comprimento da estaca no solo tem de passar de 8 diâmetros equivalentes da base (regra do GEO5 para a zona da ponta)")
    return c
