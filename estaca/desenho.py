"""Perfil da interface (SVG com as cotas editáveis) e modelo da vista 3D."""
from __future__ import annotations

import math
from html import escape

SOLOS = ("#f6dd8a", "#dcb98a", "#c9d3a0", "#d9c3d6", "#b9cfd9", "#e6c4b0")
CORES = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
ESTACA = {"concreto": "#bfc3c9", "aco": "#8f9baa", "madeira": "#b98a5a"}
VERDE = "#1b8a2e"


def br(v, casas=2):
    t = f"{v:.{casas}f}"
    if t.startswith("-") and not t.strip("-0."):
        t = t[1:]
    return t.replace(".", ",").replace("-", "−")


def cor_solo(c, i):
    return SOLOS[i % len(SOLOS)]


def fundo(c, r):
    """Profundidade até onde o desenho vai: abaixo da zona de influência da ponta e do topo da última camada."""
    return max(r["zb"] + 5 * r["geo"]["Deq"], 1.08 * r["zb"], c["camadas"][-1]["z_topo"] + 1.0)


def larguras(e):
    """Largura do fuste e da base na vista de frente."""
    f = e["d"] or e["a"]
    return f, (e["db"] or e["ab"] or f)


def passo(total, n=5):
    b = 10 ** math.floor(math.log10(total / n))
    k = total / n / b
    return (10 if k > 5 else 5 if k > 2 else 2 if k > 1 else 1) * b


def croqui(c, r):
    e = c["estaca"]
    W, H, xs, xe, xq0, xq1 = 640, 560, 70, 370, 400, 625          # solo de xs a xe; ensaios de xq0 a xq1
    zf, topo = fundo(c, r), min(0.0, r["zt"] - e["v"])
    y0 = 72
    k = (H - y0 - 12) / (zf - topo)

    def Y(z):
        return y0 + (z - topo) * k
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial" font-size="11" fill="#191919" role="img" aria-label="Perfil com a estaca e os ensaios">']
    cotas = []

    def linha(x1, y1, x2, y2, cor="#222", lw=1.0, extra=""):
        s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{cor}" stroke-width="{lw}" {extra}/>')

    def cota_v(x, a, b, campo, rot, xc=None, chamada=None):
        linha(x, Y(a), x, Y(b), VERDE, .9)
        for z in (a, b):
            linha(x - 4, Y(z) + 4, x + 4, Y(z) - 4, VERDE)
            if chamada:
                linha(x, Y(z), chamada, Y(z), VERDE, .6, 'stroke-dasharray="3 2"')
        cotas.append({"campo": campo, "x": xc or x, "y": (Y(a) + Y(b)) / 2, "rot": rot, "un": "m"})
    n = len(c["camadas"])
    for i, cm in enumerate(c["camadas"]):
        a, b = cm["z_topo"], min(cm["z_base"], zf)
        s.append(f'<rect x="{xs}" y="{Y(a):.1f}" width="{xe - xs}" height="{max(0, (b - a) * k):.1f}" fill="{cor_solo(c, i)}" fill-opacity=".8"/>')
        linha(xs, Y(a), xe, Y(a), "#8a6d3b", .8)
        if i < n - 1:
            cota_v(24, a, cm["z_base"], f"esp{i}", "", 30, xs)
    if c["h"] > 0:                                                  # escavação até o terreno acabado
        s.append(f'<rect x="{xs}" y="{Y(0):.1f}" width="{xe - xs}" height="{c["h"] * k:.1f}" fill="#fff" fill-opacity=".72"/>')
        linha(xs, Y(0), xe, Y(0), VERDE, 1.3, 'stroke-dasharray="6 3"')
    linha(xs, Y(c["h"]), xe, Y(c["h"]), "#7a1f1f", 2)
    for cm in c["camadas"]:
        yt = Y(cm["z_topo"]) + 14
        if c["na"] is not None and yt - 14 < Y(c["na"]) < yt + 4:                  # o rótulo desce para não cruzar a linha d'água
            yt = Y(c["na"]) + 13
        s.append(f'<text x="{xe - 6}" y="{yt:.1f}" text-anchor="end">{escape(cm["nome"])}</text>')
    if c["na"] is not None and c["na"] < zf:
        y = Y(c["na"])
        linha(xs, y, xe, y, "#257de0", 1.5, 'stroke-dasharray="9 4"')
        s.append(f'<path d="M{xs + 4} {y - 9:.1f}h12l-6 8z" fill="#257de0"/>')
        cotas.append({"campo": "na", "x": xs + 42, "y": y - 9 if c["na"] > .02 * zf else y + 10, "rot": "NA", "un": "m"})
    cx = (xs + xe) / 2 + 8
    lf, lb = larguras(e)
    f = max(k, 16 / lf)                                             # estaca fina demais na escala: engrossa só na largura
    f = min(f, 130 / lb)
    cor, zc = ESTACA[e["material"]], r["zt"] - e["v"]
    if e["secao"].endswith("alargada"):
        s.append(f'<path d="M{cx - lf * f / 2:.1f} {Y(zc):.1f}H{cx + lf * f / 2:.1f}V{Y(r["zb"] - e["hb"]):.1f}H{cx + lb * f / 2:.1f}V{Y(r["zb"]):.1f}H{cx - lb * f / 2:.1f}V{Y(r["zb"] - e["hb"]):.1f}H{cx - lf * f / 2:.1f}Z" fill="{cor}" stroke="#222"/>')
        cota_v(cx + lb * f / 2 + 14, r["zb"] - e["hb"], r["zb"], "estaca.hb", "", cx + lb * f / 2 + 44)
        cotas.append({"campo": "estaca.db" if e["db"] else "estaca.ab", "x": cx, "y": Y(r["zb"]) + 15, "rot": "base", "un": "m"})
    else:
        s.append(f'<rect x="{cx - lf * f / 2:.1f}" y="{Y(zc):.1f}" width="{lf * f:.1f}" height="{(r["zb"] - zc) * k:.1f}" fill="{cor}" stroke="#222"/>')
    s.append(f'<path d="M{cx} 4V{Y(zc) - 2:.1f}m-5-9l5 9l5-9" fill="none" stroke="#b3261e" stroke-width="2"/>')
    cotas.append({"campo": "carga.Fsd", "x": cx + 62, "y": 13, "rot": "Fs,d", "un": "kN"})
    cotas.append({"campo": "estaca.d" if e["d"] else "estaca.a", "x": cx - 62, "y": 13, "rot": "d" if e["d"] else "a", "un": "m"})
    xl = cx - max(lb, lf) * f / 2 - 26
    cota_v(xl, r["zt"], r["zb"], "estaca.L", "l", chamada=cx - lb * f / 2)
    cotas.append({"campo": "estaca.v", "x": cx - 62, "y": 42, "rot": "v", "un": "m"})
    cotas.append({"campo": "h", "x": cx + 62, "y": 42, "rot": "h", "un": "m"})
    if c["nsf"]:
        for z, t in ((c["nsf"], "NSF"), (c["psf"], "PSF")):
            linha(cx - 40, Y(z), cx + 60, Y(z), "#ec4647", 1.4)
            s.append(f'<text x="{cx + 63}" y="{Y(z) + 4:.1f}">{t}</text>')
    # ensaios
    qm = max(p[1] for x in c["cpts"] for p in x["pontos"] if p[0] + x["dh"] <= zf) or 1.0
    ps = passo(qm, 4)
    qm = math.ceil(qm / ps) * ps

    def X(q):
        return xq0 + min(q, qm) / qm * (xq1 - xq0)
    s.append(f'<text x="{(xq0 + xq1) / 2}" y="{y0 - 22}" text-anchor="middle" fill="#666">qc (MPa)</text>')
    for i in range(round(qm / ps) + 1):
        linha(X(i * ps), y0, X(i * ps), H - 12, "#e2e2e2")
        s.append(f'<text x="{X(i * ps):.1f}" y="{y0 - 6}" text-anchor="middle" fill="#666">{br(i * ps, 0 if ps >= 1 else 1)}</text>')
    pz = passo(zf, 6)
    for i in range(int(zf / pz) + 1):
        linha(xq0, Y(i * pz), xq1, Y(i * pz), "#e2e2e2")
        s.append(f'<text x="{xq0 - 5}" y="{Y(i * pz) + 4:.1f}" text-anchor="end" fill="#666">{br(i * pz, 0 if pz >= 1 else 1)}</text>')
    linha(xq0, Y(r["zb"]), xq1, Y(r["zb"]), "#666", 1, 'stroke-dasharray="4 3"')
    for i, x in enumerate(c["cpts"]):
        pts = " ".join(f"{X(p[1]):.1f},{Y(p[0] + x['dh']):.1f}" for p in x["pontos"] if topo <= p[0] + x["dh"] <= zf)
        s.append(f'<polyline points="{pts}" fill="none" stroke="{CORES[i % 8]}" stroke-width="1.6"/>')
        if len(c["cpts"]) > 1 and i < 4:
            s.append(f'<rect x="{xq0 + i * 58}" y="8" width="12" height="4" fill="{CORES[i % 8]}"/><text x="{xq0 + 15 + i * 58}" y="14">{escape(x["nome"][:7])}</text>')
    return "".join(s) + "</svg>", cotas


def modelo3d(c, r):
    e = c["estaca"]
    circ, zc = e["secao"].startswith("circular"), r["zt"] - e["v"]
    fu = {"circ": circ, "a": e["d"] or e["a"], "b": e["d"] or e["b"], "z0": zc, "z1": r["zb"] - (e["hb"] or 0)}
    corpos = [fu]
    if e["hb"]:
        corpos.append({"circ": circ, "a": e["db"] or e["ab"], "b": e["db"] or e["bb"], "z0": r["zb"] - e["hb"], "z1": r["zb"]})
    zf = fundo(c, r)
    return {"zf": zf, "lado": max(q["a"] for q in corpos), "topo": max(0.0, -zc), "h": c["h"], "na": c["na"], "cor": ESTACA[e["material"]], "Fsd": c["Fsd"],
            "camadas": [{"a": k["z_topo"], "b": min(k["z_base"], zf), "cor": cor_solo(c, i)} for i, k in enumerate(c["camadas"])], "corpos": corpos}
