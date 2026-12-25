"""Figuras da memória (PNG, coloridas): perfil cotado com os ensaios, zona da ponta, atrito do fuste, curva carga-recalque e vista 3D."""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from .desenho import CORES, ESTACA, br, cor_solo, fundo, larguras  # noqa: E402

plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 10})
AGUA, ESCURO, MARCA = "#1565c0", "#7a1f1f", "#c62828"


def cota(ax, a, b, txt, vertical=False, fs=9):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color="black", lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=8), zorder=8)
    ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, txt, rotation=90 if vertical else 0, ha="center", va="center", fontsize=fs, zorder=9,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2, alpha=.9))


def _virgula(*eixos):
    for ax in eixos:
        for e in (ax.xaxis, ax.yaxis):
            e.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−")))


def _salvar(fig, arq):
    fig.savefig(arq, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(arq)


def _legenda(ax, **k):
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=9, **k)


def perfil(c, r, arq):
    """Corte com a estaca (largura exagerada) e, ao lado, o qc dos ensaios na mesma escala de profundidade."""
    e, zf = c["estaca"], fundo(c, r)
    zc = r["zt"] - e["v"]
    topo = min(0.0, zc) - .09 * zf
    fig, (ax, aq) = plt.subplots(1, 2, figsize=(6.3, 4.5), sharey=True, gridspec_kw={"width_ratios": [1.25, 1], "wspace": .16})
    for i, k in enumerate(c["camadas"]):
        a, b = k["z_topo"], min(k["z_base"], zf)
        ax.fill_between([0, 10], a, b, color=cor_solo(c, i), lw=0, alpha=.8)
        ax.plot([0, 10], [a, a], color="#8a6d3b", lw=.7)
        aq.axhline(a, color="#8a6d3b", lw=.5)
    if c["h"] > 0:
        ax.fill_between([0, 10], 0, c["h"], color="white", alpha=.75, zorder=2)
        ax.plot([0, 10], [0, 0], "--", color="#2e7d32", lw=1.2, zorder=4)
        ax.text(9.9, 0, "terreno do ensaio", color="#2e7d32", ha="right", va="bottom", fontsize=8.5)
    for k in c["camadas"]:
        zt = k["z_topo"] + .012 * zf
        if c["na"] is not None and zt - .005 * zf < c["na"] < zt + .05 * zf:       # o rótulo desce para não cruzar a linha d'água
            zt = c["na"] + .012 * zf
        ax.text(9.8, zt, k["nome"], ha="right", va="top", fontsize=8.5, zorder=6)
    ax.plot([0, 10], [c["h"]] * 2, color=ESCURO, lw=1.7, zorder=4)
    if c["na"] is not None and c["na"] < zf:
        ax.plot([0, 10], [c["na"]] * 2, color=AGUA, lw=1.3, ls="--", zorder=4)
        ax.text(.15, c["na"], f"NA {br(c['na'])} m", color=AGUA, va="bottom", fontsize=8.5, zorder=6)
    lf, lb = larguras(e)
    w, wb = (.8, .8 * min(3, lb / lf))
    x, zb, hb = 5.0, r["zb"], e["hb"] or 0
    pts = [(x - w / 2, zc), (x + w / 2, zc), (x + w / 2, zb - hb), (x + wb / 2, zb - hb), (x + wb / 2, zb), (x - wb / 2, zb), (x - wb / 2, zb - hb), (x - w / 2, zb - hb)]
    ax.add_patch(Polygon(pts, facecolor=ESTACA[e["material"]], edgecolor="black", lw=1.2, zorder=5))
    ax.annotate("", (x, zc), (x, min(zc, 0) - .07 * zf), arrowprops=dict(arrowstyle="-|>", color=MARCA, lw=1.8), zorder=6)
    ax.text(x + .3, min(zc, 0) - .06 * zf, f"$F_{{s,d}}$ = {br(c['Fsd'], 0)} kN", color=MARCA, fontsize=9, va="center")
    cota(ax, (x - wb / 2 - .9, r["zt"]), (x - wb / 2 - .9, zb), f"l = {br(e['L'])} m", True)
    if hb:
        cota(ax, (x + wb / 2 + .5, zb - hb), (x + wb / 2 + .5, zb), br(hb) + " m", fs=8)
    tam = f"d = {br(e['d'])} m" if e["d"] else f"{br(e['a'])} × {br(e['b'])} m"
    if hb:
        tam += "\nbase " + (br(e["db"]) if e["db"] else f"{br(e['ab'])} × {br(e['bb'])}") + " m"
    ax.text(x, zb + .012 * zf, tam, ha="center", va="top", fontsize=9, zorder=6)
    for z, t in ((c["nsf"], "NSF"), (c["psf"], "PSF")):
        if z:
            ax.plot([x - 1.6, x + 1.6], [z, z], color=MARCA, lw=1.2, zorder=6)
            ax.text(x + 1.7, z, t, color=MARCA, va="center", fontsize=8.5, zorder=6)
    ax.set(xlim=(0, 10), ylim=(zf, topo), ylabel="Profundidade abaixo do terreno do ensaio (m)")
    ax.set_xticks([])
    for q in ("top", "right", "bottom"):
        ax.spines[q].set_visible(False)
    qm = 0
    for i, k in enumerate(c["cpts"]):
        zs = [p[0] + k["dh"] for p in k["pontos"]]
        qs = [p[1] for p in k["pontos"]]
        aq.plot(qs, zs, color=CORES[i % 8], lw=1.2, label=k["nome"])
        qm = max([qm] + [q for z, q in zip(zs, qs) if z <= zf])
    aq.axhline(zb, color="black", lw=.8, ls=":")
    aq.set(xlim=(0, 1.05 * qm or 1), xlabel="$q_c$ (MPa)")
    aq.grid(alpha=.3)
    aq.legend(loc="lower center", bbox_to_anchor=(.5, 1.0), frameon=False, fontsize=9, ncol=2)
    _virgula(ax, aq)
    return _salvar(fig, arq)


def zona_ponta(c, r, arq):
    """qc perto da ponta com os trechos e o envoltório usados na média, para o ensaio de menor ponta."""
    x = min(r["ensaios"], key=lambda q: q["Rb"])
    p, zb, D = x["ponta"], r["zb"], r["geo"]["Deq"]
    fig, ax = plt.subplots(figsize=(4.6, 4.8))
    a, b = (p["de"] - D, p["ate"] + D) if "qeq" in p else (min(p["z_acima"], zb - 8 * D) - D, zb + 4.6 * D)
    a = max(0.0, a)
    zs = np.linspace(a, b, 500)
    ax.plot([x["curva"](z) for z in zs], zs, color=CORES[0], lw=1.4, label=f"$q_c$ de {x['nome']}")
    if "qeq" in p:
        ax.axhspan(p["de"], p["ate"], color="#f2a600", alpha=.16, lw=0, label="zona de ±1,5D")
        for f in (.7, 1.3):
            ax.plot([f * p["qm"]] * 2, [p["de"], p["ate"]], "--", color=MARCA, lw=1, label="cortes 0,7 e 1,3" if f < 1 else None)
        ax.plot([p["qeq"]] * 2, [p["de"], p["ate"]], color="#008a17", lw=2, label="$q_{c,eq}$" + f" = {br(p['qeq'])} MPa")
    else:
        zd = zb + p["dcrit"]
        ax.fill_betweenx([zb, zd], 0, p["qI"], color="#f2a600", alpha=.25, lw=0, label="$q_{c,I}$" + f" = {br(p['qI'])} MPa")
        for env, cor, n, q in ((p["env_baixo"], "#f47230", "II", p["qII"]), (p["env_cima"], "#008a17", "III", p["qIII"])):
            ax.plot([v for _, v in env], [z for z, _ in env], color=cor, lw=2, label=f"envoltório {n}: $q_{{c,{n}}}$ = {br(q)} MPa")
        ax.annotate("$d_{crit}$" + f" = {br(p['dcrit'])} m", (0, zd), xytext=(4, -3), textcoords="offset points", va="top", fontsize=9)
        ax.axhline(zd, color="#666666", lw=.8, ls=":")
    ax.axhline(zb, color="black", lw=1.1)
    ax.annotate(f"ponta, {br(zb)} m", (1, zb), xycoords=("axes fraction", "data"), xytext=(-4, 3), textcoords="offset points", ha="right", va="bottom", fontsize=9)
    ax.set(ylim=(b, a), xlim=(0, None), xlabel="$q_c$ (MPa)", ylabel="Profundidade (m)")
    ax.grid(alpha=.3)
    _virgula(ax)
    _legenda(ax)
    return _salvar(fig, arq)


def atrito(c, r, arq):
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.3, 4.6), sharey=True, gridspec_kw={"wspace": .1})
    for i, x in enumerate(r["ensaios"]):
        ft, cor = x["fuste"]["fatias"], CORES[i % 8]
        if not ft:
            continue
        z = [f["a"] for f in ft for _ in (0, 1)]
        z[1::2] = [f["b"] for f in ft]
        a.plot([f["p"] for f in ft for _ in (0, 1)], z, color=cor, lw=1.1)
        m = max(ft, key=lambda f: f["p"])
        zm = (m["a"] + m["b"]) / 2
        a.plot(m["p"], zm, "o", color=cor, ms=4)
        b.plot([0] + [f["acum"] for f in ft], [ft[0]["a"]] + [f["b"] for f in ft], color=cor, lw=1.5, label=f"{x['nome']}: {br(x['Rs'], 0)} kN\nmáx. {br(m['p'], 1)} kPa\nem {br(zm)} m")
    for k in c["camadas"][1:]:
        for ax in (a, b):
            ax.axhline(k["z_topo"], color="#8a6d3b", lw=.6, ls="--")
    a.set(xlabel="Atrito unitário no fuste (kPa)", ylabel="Profundidade (m)", xlim=(0, None), ylim=(r["zb"] * 1.02, r["zt"]))
    b.set(xlabel="Atrito acumulado (kN)", xlim=(0, None))
    for ax in (a, b):
        ax.grid(alpha=.3)
    _virgula(a, b)
    _legenda(b)
    return _salvar(fig, arq)


def recalque(c, r, arq):
    q = r["recalque"]
    P, s = q["curva"], q["servico"]
    fig, ax = plt.subplots(figsize=(5.0, 3.8))
    ax.plot([p["F"] for p in P], [p["w"] for p in P], color=CORES[0], lw=1.8, label="total")
    ax.plot([p["Fb"] for p in P], [p["w"] for p in P], color=CORES[1], lw=1.3, label="parcela da ponta")
    ax.plot([p["Fs"] for p in P], [p["w"] for p in P], color=CORES[2], lw=1.3, label="parcela do fuste")
    if s:
        ax.plot([s["F"], s["F"], 0], [0, s["w"], s["w"]], ":", color="black", lw=.9)
        ax.plot(s["F"], s["w"], "o", color="black", ms=5, label=f"serviço: {br(s['F'], 0)} kN, {br(s['w'], 1)} mm", zorder=5)
    ax.set(xlim=(0, None), ylim=(P[-1]["w"] * 1.04, 0), xlabel="Carga na cabeça da estaca (kN)", ylabel="Recalque da cabeça (mm)")
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    ax.grid(alpha=.3)
    _virgula(ax)
    _legenda(ax)
    return _salvar(fig, arq)


def vista3d(c, r, arq):
    """Bloco de solo aberto na frente, com a estaca inteira. A largura fica exagerada para a estaca aparecer."""
    from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
    e, zf, zt = c["estaca"], fundo(c, r), r["zt"]
    lado, zc = max(.24 * zf, 2 * max(larguras(e))), zt - e["v"]
    fig = plt.figure(figsize=(6.4, 6.0))
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    n = [0]

    def pol(p, cor, lw=.6, borda="#8a6d3b", alpha=1.0):
        n[0] += 1
        ax.add_collection3d(Poly3DCollection([[(x, y, -z) for x, y, z in p]], facecolor=cor, edgecolor=borda, lw=lw, alpha=alpha, zorder=n[0]))
    L = lado
    pol([(-L, -L, zf), (L, -L, zf), (L, L, zf), (-L, L, zf)], "#cdbd92")
    for i, k in enumerate(c["camadas"]):
        a, b = max(k["z_topo"], zt), min(k["z_base"], zf)
        if b > a:
            pol([(-L, L, a), (L, L, a), (L, L, b), (-L, L, b)], cor_solo(c, i))
            pol([(-L, -L, a), (-L, L, a), (-L, L, b), (-L, -L, b)], cor_solo(c, i))
            n[0] += 1
            ax.text(L, L, -(a + b) / 2, "  " + k["nome"], fontsize=9, zorder=99, ha="left", va="center")
    if c["na"] is not None and zt <= c["na"] < zf:
        pol([(-L, -L, c["na"]), (L, -L, c["na"]), (L, L, c["na"]), (-L, L, c["na"])], "#90caf9", .8, AGUA, .3)
    base = matplotlib.colors.to_rgb(ESTACA[e["material"]])

    def corpo(q, z0, z1):
        if e["secao"].startswith("circular"):
            for a, b in zip(np.linspace(-150, 40, 40), np.linspace(-150, 40, 40)[1:]):
                p = [(q[0] / 2 * math.cos(math.radians(t)), q[0] / 2 * math.sin(math.radians(t))) for t in (a, b)]
                cor = tuple(min(1, v * (.72 + .33 * abs(math.cos(math.radians(a + 80))))) for v in base)
                pol([(*p[0], z0), (*p[1], z0), (*p[1], z1), (*p[0], z1)], cor, .3, cor)
            pol([(q[0] / 2 * math.cos(t), q[0] / 2 * math.sin(t), z0) for t in np.linspace(0, 2 * math.pi, 40)], tuple(min(1, 1.1 * v) for v in base), .8, "#333333")
        else:
            x, y = q[0] / 2, q[1] / 2
            pol([(x, -y, z0), (x, y, z0), (x, y, z1), (x, -y, z1)], tuple(.8 * v for v in base), .8, "#333333")
            pol([(-x, -y, z0), (x, -y, z0), (x, -y, z1), (-x, -y, z1)], base, .8, "#333333")
            pol([(-x, -y, z0), (x, -y, z0), (x, y, z0), (-x, y, z0)], tuple(min(1, 1.1 * v) for v in base), .8, "#333333")
    hb = e["hb"] or 0
    if hb:
        corpo((e["db"] or e["ab"], e["db"] or e["bb"]), r["zb"] - hb, r["zb"])
    corpo((e["d"] or e["a"], e["d"] or e["b"]), zc, r["zb"] - hb)
    ax.add_collection3d(Line3DCollection([[(-L, -L, -zt), (L, -L, -zt)], [(L, -L, -zt), (L, L, -zt)]], colors="#6b4e1e", lw=1, ls="--", zorder=n[0] + 1))
    ax.set(xlim=(-L, L), ylim=(-L, L), zlim=(-zf, -min(zc, zt)))
    ax.set_box_aspect((2 * L, 2 * L, zf - min(zc, zt)), zoom=.98)
    ax.view_init(20, -55)
    ax.set_axis_off()
    return _salvar(fig, arq)


def tudo(c, r, pasta):
    p = Path(pasta) / "figuras"
    p.mkdir(exist_ok=True)
    return {n: fn(c, r, p / f"{n}.png") for n, fn in (("perfil", perfil), ("ponta", zona_ponta), ("atrito", atrito), ("recalque", recalque), ("3d", vista3d))}
