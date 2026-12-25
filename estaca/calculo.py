"""Cálculo próprio da estaca a partir de ensaios CPT, com as hipóteses do GEO5 Pile CPT (tensões em MPa no cone, kPa e kN no resto)."""
from __future__ import annotations

import math

from . import cone, tabelas as T

GAMA_W = 10.0


def secao(e):
    """Áreas, perímetros e diâmetros equivalentes do fuste e da base."""
    circ = e["secao"].startswith("circular")
    alarg = e["secao"].endswith("alargada")
    if circ:
        df = e["d"]
        A1, O1 = math.pi * df ** 2 / 4, math.pi * df
        D = e["db"] if alarg else df
        Ab, Ob, Deq, razao = math.pi * D ** 2 / 4, math.pi * D, D, 0.0
    else:
        a, b = sorted((e["a"], e["b"]))
        A1, O1 = a * b, 2 * (a + b)
        ba, bb = sorted((e["ab"], e["bb"])) if alarg else (a, b)
        Ab, Ob, razao = ba * bb, 2 * (ba + bb), bb / ba
        Deq = math.sqrt(4 * ba * min(bb, 1.5 * ba) / math.pi)      # EN 1997-2 (D.7): lado maior limitado a 1,5a
    return {"A_fuste": A1, "O_fuste": O1, "A_base": Ab, "O_base": Ob, "Deq": Deq, "deq": math.sqrt(4 * A1 / math.pi), "razao": razao,
            "circular": circ, "alargada": alarg, "h_base": e.get("hb") or 0.0}


def beta(H, Deq, deq):
    """Coeficiente β da base alargada pelas faixas do gráfico da ajuda (H: altura da base alargada)."""
    x, y = (Deq / deq) ** 2, H / Deq
    if x <= 1 + 1e-9 or y >= 2:
        return 1.0
    c9 = T.interp([(1.0, 0.0), (1.1, 0.0), (1.2, 0.45), (1.3, 0.62), (1.5, 0.84), (1.7, 1.0), (2.0, 1.2), (2.25, 1.30), (2.5, 1.35), (3.0, 1.38)], x)
    c8 = T.interp([(1.64, 0.0), (2.0, 0.26), (2.25, 0.38), (2.5, 0.49), (3.0, 0.54)], x)
    return 0.9 if y >= c9 else 0.8 if y >= c8 else 0.7


def camada_em(c, z):
    return next((k for k in c["camadas"] if z < k["z_base"] - 1e-9), c["camadas"][-1])


def tensao_efetiva(c, z):
    s, na = 0.0, c["na"] if c["na"] is not None else math.inf
    for k in c["camadas"]:
        a, b = k["z_topo"], min(k["z_base"], z)
        if b <= a:
            break
        seco = max(0.0, min(b, na) - a)
        s += k["gamma"] * seco + (k["gamma_sat"] - GAMA_W) * (b - a - seco)
    return s


def reduzir(c, cpt):
    """Ensaio feito no terreno original e escavação até o terreno acabado: qc cai com o alívio de tensão, χ = (σz − σd + σCPT)/σz."""
    if c["h"] <= 0:
        return cpt
    sd, s0 = tensao_efetiva(c, c["h"]), tensao_efetiva(c, max(0.0, cpt["curva"].z[0]))

    def chi(z):
        s = tensao_efetiva(c, max(0.0, z))
        return min(1.0, max(0.0, (s - sd + s0) / s)) if s > 0 else 0.0
    f = [chi(z) for z in cpt["curva"].z]
    return {**cpt, "curva": cone.Curva(cpt["curva"].z, [a * b for a, b in zip(cpt["curva"].v, f)]), "atrito": cpt["atrito"], "chi": cone.Curva(cpt["curva"].z, f)}


def nos(c, qc, topo, base, extra=()):
    """Nós do fuste, como no GEO5: leituras do ensaio, mudanças de camada e os pontos em que qc cruza 2 MPa."""
    zs = sorted({topo, base} | {z for z in extra if topo < z < base} | {z for z in qc.z if topo < z < base} | {k["z_base"] for k in c["camadas"] if topo < k["z_base"] < base})
    out = [zs[0]]
    for a, b in zip(zs, zs[1:]):
        if b - a < 1e-7:
            continue
        u, v = qc(a), qc(b)
        if (u - 2) * (v - 2) < 0:
            out.append(a + (b - a) * (2 - u) / (v - u))
        out.append(b)
    return out


def ponta(c, cpt, g, zb):
    """Pressão máxima na ponta em um ensaio (MPa) e as parcelas."""
    e, m = c["estaca"], c["metodo"]
    solo = camada_em(c, zb + 1e-6)
    gran = solo["tipo"] in T.GRANULARES
    qc = cpt["curva"]
    D = g["Deq"]
    r = {"solo": solo["nome"], "tipo": solo["tipo"], "s": 1.0, "beta": 1.0, "red_ocr": 1.0}
    if m in ("EN 1997-2", "NEN 6743"):
        lim = 2.0 if e["tipo"] == "helice" and c["cpt_antes"] else None
        k = cone.koppejan(qc, zb, D, limite_iii=lim)
        r.update(k)
        r["alfa_p"] = e["alfa_p"] if e["alfa_p"] is not None else T.ESTACAS[e["tipo"]][4]
        r["s"] = 1.0 if g["circular"] else T.interp(T.FORMA_S, g["razao"])
        r["beta"] = beta(g["h_base"], D, g["deq"]) if g["alargada"] else 1.0
        p = r["alfa_p"] * r["beta"] * r["s"] * k["media"]
        if gran and solo["ocr"] > 2:
            r["red_ocr"] = 0.67 if solo["ocr"] <= 4 else 0.50
        r["p_sem_teto"] = p * r["red_ocr"]
        r["p"] = min(r["p_sem_teto"], 15.0)
    elif m == "LCPC":
        k = cone.lcpc(qc, zb, D)
        r.update(k)
        r["alfa_p"] = e["alfa_p"] if e["alfa_p"] is not None else T.alfa_p_lcpc(e["tipo"], solo["tipo"], k["qeq"])
        r["p"] = r["p_sem_teto"] = r["alfa_p"] * k["qeq"]
    else:
        k = cone.koppejan(qc, zb, D)
        r.update(k)
        q1, q2 = (k["qI"] + k["qII"]) / 2, k["qIII"]
        qu = (q1 + q2) / 2
        r["alfa_p"] = e["alfa_p"] if e["alfa_p"] is not None else T.alfa_p_lcpc(e["tipo"], solo["tipo"], qu)
        if gran:                                   # gráfico de Schmertmann: OCR 1; 2 a 4; 6 a 10
            r["red_ocr"] = T.interp([(1, 1.0), (2, 2 / 3), (4, 2 / 3), (6, 0.5)], solo["ocr"])
        r.update(q1=q1, q2=q2, qupr=qu)
        r["p_sem_teto"] = r["alfa_p"] * qu * r["red_ocr"]
        r["p"] = min(r["p_sem_teto"], 15.0) if gran else r["p_sem_teto"]
    r["R"] = r["p"] * 1000 * g["A_base"]
    return r


def fuste(c, cpt, g, zt, zb):
    """Atrito do fuste em um ensaio: p em cada nó, com αs da camada logo abaixo dele, e média entre nós vizinhos."""
    e, m = c["estaca"], c["metodo"]
    d = g["deq"]
    topo = max(zt, c["psf"] or 0.0)                       # com atrito negativo, só abaixo do nível PSF

    def no(z):
        k, q, fs, prof, lim = camada_em(c, z + 1e-6), cpt["curva"](z), cpt["atrito"](z), (z - zt) / d, None
        if m == "Schmertmann":
            if k["tipo"] in T.GRANULARES:
                al = k["alfa_s"] if k["alfa_s"] is not None else c["K"] * (0.5 if prof < 8 - 1e-9 else 1.0)
            elif k["alfa_s"] is not None:
                al = k["alfa_s"]
            else:
                al = 0.0 if k["tipo"] == "turfa" else T.interp(T.TOMLINSON["aco" if e["material"] == "aco" else "outros"], fs)
            return {"alfa": al, "p": al * fs, "teto": None, "qc": q, "fs": fs}
        al, lim = T.alfa_s(m, e["tipo"], k["tipo"], q, prof)
        if k["alfa_s"] is not None:
            al = k["alfa_s"]
        p = al * (min(q, 15.0) if m != "LCPC" and k["tipo"] in T.GRANULARES else q) * 1000
        return {"alfa": al, "p": p if lim is None else min(p, lim), "teto": lim, "qc": q, "fs": fs}
    out, R = [], 0.0
    oito = (zt + 8 * d - 1e-6, zt + 8 * d) if m == "Schmertmann" else ()             # K passa de 0,5 para 1 a 8 diâmetros
    zs = nos(c, cpt["curva"], topo, zb, oito) if topo < zb else []
    ns = [no(z) for z in zs]
    for a, b, u, v in zip(zs, zs[1:], ns, ns[1:]):
        p = (u["p"] + v["p"]) / 2
        dR = p * g["O_fuste"] * (b - a)                    # o GEO5 usa o perímetro do fuste também na altura da base alargada
        R += dR
        out.append({"a": a, "b": b, "solo": camada_em(c, (a + b) / 2)["nome"], "qc": (u["qc"] + v["qc"]) / 2, "fs": (u["fs"] + v["fs"]) / 2, "alfa": u["alfa"], "p": p,
                    "teto": u["teto"], "dR": dR, "acum": R})
    return {"fatias": out, "R": R}


def por_camada(fat, luva=False):
    """Resumo do fuste por camada, para o quadro da memória."""
    out = []
    for f in fat:
        if not out or out[-1]["solo"] != f["solo"]:
            out.append({"solo": f["solo"], "a": f["a"], "b": f["b"], "L": 0.0, "qc": 0.0, "fs": 0.0, "p": 0.0, "R": 0.0})
        u, h = out[-1], f["b"] - f["a"]
        u["b"] = f["b"]
        u["L"] += h
        u["qc"] += f["qc"] * h
        u["fs"] += f["fs"] * h
        u["p"] += f["p"] * h
        u["R"] += f["dR"]
    for u in out:
        u["qc"] /= u["L"]
        u["p"] /= u["L"]
        u["fs"] /= u["L"]
        ref = u["fs"] if luva else 1000 * u["qc"]
        u["alfa"] = u["p"] / ref if ref else 0.0
    return out


def atrito_negativo(c, g, zt):
    """Fs,nk = O·Σ h·f, com f = K0·tan δ·σ'v (δ = 0,75φ e K0·tan δ no mínimo 0,25), limitado por c na camada deslizante."""
    if not c["nsf"]:
        return None
    linhas, F, cd = [], 0.0, c["c_desl"]
    for k in c["camadas"]:
        a, b = max(k["z_topo"], zt), min(k["z_base"], c["nsf"])
        if b - a <= 1e-9:
            continue
        kt = max(0.25, (1 - math.sin(math.radians(k["phi"]))) * math.tan(math.radians(0.75 * k["phi"])))
        m = min(b, max(a, c["na"])) if c["na"] is not None else b               # a tensão muda de inclinação no nível d'água
        sv = area = 0.0
        for u, v in ((a, m), (m, b)):
            if v - u < 1e-9:
                continue
            p, q = tensao_efetiva(c, u) + c["q"], tensao_efetiva(c, v) + c["q"]
            sv += (p + q) / 2 * (v - u)
            f = kt * (p + q) / 2
            area += (f if cd is None else min(f, cd)) * (v - u)
        linhas.append({"solo": k["nome"], "a": a, "b": b, "kt": kt, "sv": sv / (b - a), "f": area / (b - a), "F": g["O_fuste"] * area})
        F += linhas[-1]["F"]
    return {"linhas": linhas, "F": F}


def divisor(c, V, n):
    """Divisor das resistências antes de entrar nos gráficos de recalque, como no GEO5: ξ3 na EN 1997-2, 1/ξ na NEN 6743 e k em qualquer caso."""
    f = c["k_rec"]
    if V["tipo"] == "EN":
        f *= V["xi3"]
    if c["metodo"] == "NEN 6743":
        f /= T.xi_nen(n)
    return f


def recalque(c, g, Rb, Rs, Fs, L, div=1.0, livre=0.0):
    """Curva carga-recalque pelos gráficos da NEN 6743 e recalque para a carga de serviço.

    livre: trecho de cima sem atrito positivo (atrito negativo até PSF), onde a força é a da cabeça."""
    Rb, Rs = Rb / div, Rs / div
    k = T.ESTACAS[c["estaca"]["tipo"]][7]
    EA = c["estaca"]["E"] * 1e6 * g["A_fuste"]            # E em GPa

    def inv(tab, w):
        t = [(y, x) for x, y in tab]
        return T.interp(t, w)

    def forcas(w):                                        # w em mm
        return Rb * inv(T.BASE[k], 100 * w / (1000 * g["Deq"])) / 100, Rs * inv(T.FUSTE[k], w) / 100
    lim = max(0.01 * T.BASE[k][-1][1] * g["Deq"] * 1000, T.FUSTE[k][-1][1])

    def ponto(w):
        fb, fs = forcas(w)
        we = 1000 * (L * (fb + fs / 2) + livre * fs / 2) / EA    # força média no fuste: topo Fb + Fs, ponta Fb
        return {"F": fb + fs, "Fb": fb, "Fs": fs, "w_ponta": w, "w_el": we, "w": w + we}
    n = 200
    curva = [ponto(lim * (i / n) ** 2) for i in range(n + 1)]
    curva[0].update(F=0.0, Fb=0.0, Fs=0.0, w_el=0.0, w=0.0)
    r = {"curva": curva, "lim": lim, "servico": None}
    if Fs <= curva[-1]["F"]:
        a, b = 0.0, lim
        for _ in range(60):
            m = (a + b) / 2
            a, b = (m, b) if ponto(m)["F"] < Fs else (a, m)
        r["servico"] = ponto(b)
    return r


def calcular(c, geo5=False):
    """geo5: na conferência, o fuste usa o qc sem a redução da escavação, como faz o Pile CPT, e a verificação deixa de fora o
    atrito negativo, que o Pile CPT só soma no recalque."""
    e = c["estaca"]
    g = secao(e)
    zt, zb = c["h"], c["h"] + e["L"]
    ens = []
    for cru in c["cpts"]:
        cp = reduzir(c, cru)
        pb = ponta(c, cp, g, zb)
        fu = fuste(c, cru if geo5 else cp, g, zt, zb)
        fim = cp["pontos"][-1][0] + cp["dh"]
        ens.append({"nome": cp["nome"], "curva": cp["curva"], "chi": cp["chi"](zb) if "chi" in cp else None, "ponta": pb, "fuste": fu, "camadas": por_camada(fu["fatias"], c["metodo"] == "Schmertmann"), "Rb": pb["R"], "Rs": fu["R"], "R": pb["R"] + fu["R"],
                    "curto": zb + 4 * g["Deq"] > fim + 1e-6 and c["metodo"] != "LCPC" or zb + 1.5 * g["Deq"] > fim + 1e-6, "fim": fim})
    n = len(ens)
    media = {k: sum(x[k] for x in ens) / n for k in ("Rb", "Rs", "R")}
    neg = atrito_negativo(c, g, zt)
    v, V = c["verificacao"], {"tipo": c["verificacao"]["tipo"]}
    F = c["Fsd"] + (neg["F"] if neg and not geo5 else 0.0)
    if v["tipo"] == "FS":
        V.update(Rd=media["R"] / v["FS"], FS=media["R"] / F, FS_min=v["FS"], ok=media["R"] / F >= v["FS"] - 1e-9)
    elif v["tipo"] == "LS":
        V["Rd"] = media["Rb"] / v["gama_b"] + media["Rs"] / v["gama_s"]
        V["ok"] = F <= V["Rd"] + 1e-9
    else:
        x3, x4 = T.xi(n) if v["xi3"] is None else (v["xi3"], v["xi4"])
        if v["rigida"]:
            x3, x4 = max(1.0, x3 / 1.1), max(1.0, x4 / 1.1)
        Rcd = [x["Rb"] / v["gama_b"] + x["Rs"] / v["gama_s"] for x in ens]
        m1, m2 = min(Rcd) / x4, sum(Rcd) / n / x3
        V.update(xi3=x3, xi4=x4, Rcd=Rcd, por_min=m1, por_med=m2, Rd=min(m1, m2) / v["gama_cal"])
        V["ok"] = F <= V["Rd"] + 1e-9
    V["F"], V["uso"] = F, F / V["Rd"] if V["Rd"] else math.inf
    rec = recalque(c, g, media["Rb"], media["Rs"], c["Fs"] + (neg["F"] if neg else 0.0), e["L"] + e["v"], divisor(c, V, n), e["v"] + c["psf"] - zt if neg else 0.0)
    rec["div"] = divisor(c, V, n)
    s = rec["servico"]
    rec["ok"] = None if c["w_adm"] is None else bool(s and s["w"] <= c["w_adm"] + 1e-9)
    avisos = [f"O ensaio {x['nome']}" + f" acaba em {x['fim']:.2f}".replace(".", ",") + " m, antes do fim da zona que influi na ponta: abaixo disso o cálculo repete a última leitura." for x in ens if x["curto"]]
    if s is None:
        avisos.append("A carga de serviço passa da resistência da estaca: não há recalque de equilíbrio.")
    return {"avisos": avisos, "geo": g, "zt": zt, "zb": zb, "ensaios": ens, "media": media, "neg": neg, "verif": V, "recalque": rec,
            "ok": V["ok"] and rec["ok"] is not False}
