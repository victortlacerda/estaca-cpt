"""Memória de cálculo da estaca por CPT (ABNT): dados, critérios, passo a passo e conferência no GEO5."""
from __future__ import annotations

import math
import time
from pathlib import Path

from . import tabelas as T
from .calculo import GAMA_W
from .caso import MATERIAIS, SECOES
from .croquis import br
from .documento import Documento, para_docx, para_html, para_latex, para_pdf

REFS = ["ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **NBR 6122**: projeto e execução de fundações. Rio de Janeiro: ABNT, 2022.",
        "FINE SPOL. S R. O. **GEO5 2024**: online help. Praha: Fine, 2024. Disponível em: https://www.finesoftware.eu/help/geo5/en/."]
NEN = "NEDERLANDS NORMALISATIE-INSTITUUT. **NEN 6743**: berekeningsmethode voor funderingen op palen: drukpalen. Delft: NEN, 1991."
EN2 = "EUROPEAN COMMITTEE FOR STANDARDIZATION. **EN 1997-2**: Eurocode 7: geotechnical design: part 2: ground investigation and testing. Brussels: CEN, 2007."
EN1 = "EUROPEAN COMMITTEE FOR STANDARDIZATION. **EN 1997-1**: Eurocode 7: geotechnical design: part 1: general rules. Brussels: CEN, 2004."
LCPC = "BUSTAMANTE, M.; GIANESELLI, L. Pile bearing capacity prediction by means of static penetrometer CPT. In: EUROPEAN SYMPOSIUM ON PENETRATION TESTING, 2., 1982, Amsterdam. **Proceedings** [...]. Rotterdam: Balkema, 1982. p. 493-500."
SCH = "SCHMERTMANN, J. H. **Guidelines for cone penetration test**: performance and design. Washington, DC: Federal Highway Administration, 1978. (Report FHWA-TS-78-209)."
METODO = {"EN 1997-2": "EN 1997-2 (anexo D.7)", "NEN 6743": "NEN 6743", "LCPC": "LCPC (Bustamante e Gianeselli)", "Schmertmann": "Schmertmann"}


def tx(v, casas=2):
    """Número para dentro de equação (vírgula sem espaço)."""
    return f"{v:.{casas}f}".replace(".", "{,}")


def ok(b):
    return "–" if b is None else "atende" if b else "não atende"


def _ponta(d, c, r, x, figs):
    p, g, e, m = x["ponta"], r["geo"], c["estaca"], c["metodo"]
    solo = T.SOLOS[p["tipo"]][1].lower()
    d.h(2, "Resistência de ponta")
    d.p(f"Passo a passo do ensaio {x['nome']}, o de menor resistência de ponta. A ponta fica a {br(r['zb'])} m, na camada {p['solo']} ({solo}). Entre leituras, o qc varia em linha reta.")
    D = g["Deq"]
    if m in ("EN 1997-2", "NEN 6743"):
        d.eq(r"p_{b}=\alpha_p\,\beta\,s\,\frac{1}{2}\left(\frac{q_{c,I}+q_{c,II}}{2}+q_{c,III}\right)\leq 15\ MPa")
        d.lista([f"qc,I = {br(p['qI'])} MPa: média de qc da ponta até dcrit = {br(p['dcrit'])} m abaixo dela. A profundidade dcrit fica entre 0,7·Deq e 4·Deq ({br(.7 * D)} a {br(4 * D)} m) e é a que dá a menor resistência.",
                 f"qc,II = {br(p['qII'])} MPa: média no caminho de volta, de dcrit até a ponta, em que só vale o menor valor já encontrado.",
                 f"qc,III = {br(p['qIII'])} MPa: o mesmo caminho da ponta até {br(r['zb'] - p['z_acima'])} m acima dela"
                 + (", com teto de 2 MPa porque a hélice contínua alivia o solo e o ensaio foi feito antes da estaca." if e["tipo"] == "helice" and c["cpt_antes"] else ".")])
        d.img(figs.get("ponta"), "Médias de qc na zona da ponta")
        d.p(f"αp = {br(p['alfa_p'])} " + ("informado." if e["alfa_p"] is not None else f"para estaca {T.ESTACAS[e['tipo']][1].lower()}.")
            + (f" β = {br(p['beta'], 3)}, da base alargada." if g["alargada"] else " β = 1,00, sem base alargada.")
            + (" s = 1,00, seção circular." if g["circular"] else f" s = {br(p['s'], 3)}, da relação {br(g['razao'])} entre os lados."))
        extra = rf"\cdot {tx(p['red_ocr'])}" if p["red_ocr"] < 1 else ""
        d.eq(rf"p_b={tx(p['alfa_p'])}\cdot{tx(p['beta'], 3)}\cdot{tx(p['s'], 3)}\cdot\frac{{1}}{{2}}\left(\frac{{{tx(p['qI'])}+{tx(p['qII'])}}}{{2}}+{tx(p['qIII'])}\right){extra}={tx(p['p_sem_teto'], 3)}\ MPa")
        if extra:
            d.p(f"O fator {br(p['red_ocr'])} é a redução do solo granular pré-adensado.")
        if p["p"] < p["p_sem_teto"]:
            d.p("Vale o teto de 15 MPa.")
    elif m == "LCPC":
        d.eq(r"p_b=\alpha_p\,q_{c,eq}")
        d.lista([f"Média de qc entre {br(p['de'])} e {br(p['ate'])} m (1,5·Deq acima e abaixo da ponta): qcm = {br(p['qm'])} MPa.",
                 f"Valores fora de 0,7 a 1,3 de qcm ({br(.7 * p['qm'])} a {br(1.3 * p['qm'])} MPa) são descartados.", f"Média do que sobra: qc,eq = {br(p['qeq'])} MPa.",
                 f"αp = {br(p['alfa_p'])}" + (", informado." if e["alfa_p"] is not None else ", pelo tipo de solo, por qc,eq e pelo modo de execução.")])
        d.img(figs.get("ponta"), "Média equivalente de qc na zona da ponta")
        d.eq(rf"p_b={tx(p['alfa_p'])}\cdot{tx(p['qeq'])}={tx(p['p'], 3)}\ MPa")
    else:
        d.eq(r"p_b=\alpha_p\,\frac{q_{c1}+q_{c2}}{2}")
        d.lista([f"qc1 = {br(p['q1'])} MPa: média entre qc,I = {br(p['qI'])} e qc,II = {br(p['qII'])} MPa, da ponta até {br(p['dcrit'])} m abaixo, na profundidade entre 0,7·Deq e 4·Deq de menor resistência.",
                 f"qc2 = {br(p['q2'])} MPa: caminho de menor valor até {br(r['zb'] - p['z_acima'])} m acima da ponta.", f"αp = {br(p['alfa_p'])}" + (", informado." if e["alfa_p"] is not None else ", pelo tipo de solo, por qc e pelo modo de execução.")])
        d.img(figs.get("ponta"), "Médias de qc na zona da ponta")
        extra = rf"\cdot{tx(p['red_ocr'], 3)}" if p["red_ocr"] < 1 else ""
        d.eq(rf"p_b={tx(p['alfa_p'])}\cdot\frac{{{tx(p['q1'])}+{tx(p['q2'])}}}{{2}}{extra}={tx(p['p_sem_teto'], 3)}\ MPa")
        if p["p"] < p["p_sem_teto"]:
            d.p("Vale o teto de 15 MPa.")
    d.eq(rf"R_b=p_b\,A_b={tx(p['p'] * 1000, 1)}\cdot{tx(g['A_base'], 4)}={tx(x['Rb'], 1)}\ kN")


def _fuste(d, c, r, x, figs):
    m, g = c["metodo"], r["geo"]
    d.h(2, "Resistência do fuste")
    if m == "Schmertmann":
        d.p("Em solo granular, o atrito é K vezes o atrito da luva fs, com metade do valor nos primeiros 8 diâmetros. Em solo coesivo, é α·fs, com α de Tomlinson.")
        d.eq(r"R_s=K\left(\frac{1}{2}\sum_{0}^{8d} f_s\,O\,\Delta z+\sum_{8d}^{l} f_s\,O\,\Delta z\right)+\sum\alpha\,f_s\,O\,\Delta z")
        d.p(f"K = {br(c['K'])}.")
    else:
        d.eq(r"R_s=O\int_0^{l}\alpha_s\,q_{c}\,dz")
        d.p({"LCPC": "αs e o teto do atrito vêm da tabela do método, pelo solo, por qc e pelo modo de execução.",
             "EN 1997-2": "αs vem do tipo de estaca na areia e do valor de qc na argila e no silte. O qc da areia tem teto de 15 MPa.",
             "NEN 6743": "αs vem do tipo de estaca na areia e, na argila, de qc e da profundidade em diâmetros. O qc da areia tem teto de 15 MPa."}[m])
    d.p(f"Perímetro do fuste O = {br(g['O_fuste'], 3)} m. A soma é feita por trapézios entre as leituras do ensaio, as mudanças de camada e os pontos em que qc cruza 2 MPa; o quadro reúne os trechos por camada, no ensaio {x['nome']}." + (" Na base alargada também vale o perímetro do fuste." if g["alargada"] else "") + f"")
    col = "fs médio (kPa)" if m == "Schmertmann" else "qc médio (MPa)"
    lin = []
    for k in x["camadas"]:
        q = br(k["fs"], 1) if m == "Schmertmann" else br(k["qc"])
        lin.append([k["solo"], f"{br(k['a'])} a {br(k['b'])}", q, br(k["alfa"], 3 if m == "Schmertmann" else 4), br(k["p"], 1), br(k["R"], 1)])
    d.tab(["Camada", "z (m)", col, "coeficiente médio", "atrito médio (kPa)", "Rs (kN)"], lin + [["Soma", "", "", "", "", br(x["Rs"], 1)]], titulo="Resistência do fuste por camada")
    d.img(figs.get("atrito"), "Atrito unitário e acumulado ao longo do fuste")


def _verificacao(d, c, r):
    V, n, md = r["verif"], len(r["ensaios"]), r["media"]
    d.h(2, "Verificação")
    d.tab(["Ensaio", "Rb (kN)", "Rs (kN)", "Total (kN)"], [[x["nome"], br(x["Rb"], 1), br(x["Rs"], 1), br(x["R"], 1)] for x in r["ensaios"]] + ([["Média", br(md["Rb"], 1), br(md["Rs"], 1), br(md["R"], 1)]] if n > 1 else []), titulo="Resistência por ensaio")
    nk = r["neg"]["F"] if r["neg"] else 0.0
    F = "F_{s,d}+F_{s,nk}" if nk else "F_{s,d}"
    if nk:
        d.p(f"A carga inclui o atrito negativo: {br(c['Fsd'], 1)} + {br(nk, 1)} = {br(V['F'], 1)} kN.")
    if V["tipo"] == "FS":
        d.eq(rf"FS=\frac{{R_b+R_s}}{{{F}}}=\frac{{{tx(md['R'], 1)}}}{{{tx(V['F'], 1)}}}={tx(V['FS'])}")
        d.p(f"Exigido SFb = {br(V['FS_min'])}: **{ok(V['ok'])}**. A carga admissível é {br(V['Rd'], 1)} kN.")
    elif V["tipo"] == "LS":
        v = c["verificacao"]
        d.eq(rf"R_{{c,d}}=\frac{{R_b}}{{\gamma_b}}+\frac{{R_s}}{{\gamma_s}}=\frac{{{tx(md['Rb'], 1)}}}{{{tx(v['gama_b'])}}}+\frac{{{tx(md['Rs'], 1)}}}{{{tx(v['gama_s'])}}}={tx(V['Rd'], 1)}\ kN")
        d.p(f"Carga de projeto {br(V['F'], 1)} kN ≤ {br(V['Rd'], 1)} kN: **{ok(V['ok'])}**.")
    else:
        v = c["verificacao"]
        d.eq(r"R_{c,d}=\frac{1}{\gamma_{cal}}\,\min\left(\frac{R_{cd,med}}{\xi_3};\ \frac{R_{cd,min}}{\xi_4}\right)\qquad R_{cd,i}=\frac{R_{b,i}}{\gamma_b}+\frac{R_{s,i}}{\gamma_s}")
        d.p(f"Para {n} ensaio(s): ξ3 = {br(V['xi3'], 3)} e ξ4 = {br(V['xi4'], 3)}" + (", já divididos por 1,1 pela estrutura rígida" if v["rigida"] else "") + f". γb = {br(v['gama_b'])}, γs = {br(v['gama_s'])} e γcal = {br(v['gama_cal'])}.")
        d.eq(rf"R_{{c,d}}=\frac{{1}}{{{tx(v['gama_cal'])}}}\,\min\left({tx(V['por_med'], 1)};\ {tx(V['por_min'], 1)}\right)={tx(V['Rd'], 1)}\ kN")
        d.p(f"Carga de projeto {br(V['F'], 1)} kN ≤ {br(V['Rd'], 1)} kN: **{ok(V['ok'])}**.")


def documento(c, r, figs, geo=None, comp=None):
    e, g, V, q = c["estaca"], r["geo"], r["verif"], r["recalque"]
    s = q["servico"]
    d = Documento("Memória de cálculo de estaca a partir de ensaio CPT", c["nome"], {"autor": c["autor"], "obra": c["obra"], "data": time.strftime("%d/%m/%Y"), "natureza": c["nome"]})
    d.h(1, "Objetivo e resultado")
    d.p("Esta memória calcula a capacidade de carga e o recalque de uma estaca isolada com a resistência do solo medida em ensaio de penetração de cone (CPT).")
    lin = [["Fator de segurança", br(V["FS"]), "≥ " + br(V["FS_min"]), ok(V["ok"])]] if V["tipo"] == "FS" else [["Carga de projeto (kN)", br(V["F"], 1), "≤ " + br(V["Rd"], 1), ok(V["ok"])]]
    lin.append(["Recalque (mm)", br(s["w"], 1) if s else "sem equilíbrio", "≤ " + br(c["w_adm"], 1) if c["w_adm"] else "não informado", ok(q["ok"])])
    d.tab(["Verificação", "Calculado", "Exigido", "Resultado"], lin, titulo="Resumo das verificações")
    d.p("**A estaca atende às verificações.**" if r["ok"] else "**A estaca não atende a todas as verificações; ver a tabela.**")
    for a in r["avisos"]:
        d.p("**Aviso:** " + a)
    # ---------------------------------------------------------------- dados
    d.h(1, "Dados")
    d.h(2, "Estaca")
    d.p(f"{T.ESTACAS[e['tipo']][1]} (no GEO5, {T.ESTACAS[e['tipo']][0]}), seção {SECOES[e['secao']][1].lower()}, {MATERIAIS[e['material']][1].lower()} com E = {br(e['E'], 1)} GPa.")
    dims = [["Diâmetro", "d", e["d"]], ["Largura da seção", "a", e["a"]], ["Altura da seção", "b", e["b"]], ["Diâmetro da base alargada", "–", e["db"]], ["Largura da base alargada", "–", e["ab"]], ["Altura da seção da base alargada", "–", e["bb"]],
            ["Comprimento do trecho alargado", "–", e["hb"]], ["Comprimento no solo", "l", e["L"]], ["Cabeça acima do terreno acabado", "v", e["v"]], ["Terreno acabado abaixo do terreno do ensaio", "h", c["h"]]]
    d.tab(["Significado", "Campo", "Valor (m)"], [[a, b, br(v)] for a, b, v in dims if v is not None], titulo="Dimensões e posição")
    d.eq(rf"A_b={tx(g['A_base'], 4)}\ m^2\qquad O={tx(g['O_fuste'], 3)}\ m\qquad D_{{eq}}={tx(g['Deq'], 3)}\ m")
    d.img(figs.get("perfil"), "Perfil com a estaca e os ensaios (largura da estaca fora de escala)")
    d.img(figs.get("3d"), "Vista 3D da estaca no terreno")
    d.h(2, "Solo e nível d'água")
    d.tab(["Camada", "Tipo", "z (m)", "γ (kN/m³)", "γsat (kN/m³)", "OCR"], [[k["nome"], T.SOLOS[k["tipo"]][1], br(k["z_topo"]) + (" a " + br(k["z_base"]) if math.isfinite(k["z_base"]) else " em diante"), br(k["gamma"]), br(k["gamma_sat"]), br(k["ocr"], 1)] for k in c["camadas"]],
          "Profundidades abaixo do terreno do ensaio.", "Camadas de solo")
    d.p("Sem nível d'água." if c["na"] is None else f"Nível d'água a {br(c['na'])} m do terreno do ensaio.")
    d.h(2, "Ensaios CPT")
    d.tab(["Ensaio", "Leituras", "Profundidade (m)", "qc mínimo (MPa)", "qc máximo (MPa)"], [[x["nome"], len(x["pontos"]), br(x["pontos"][-1][0] + x["dh"]), br(min(p[1] for p in x["pontos"])), br(max(p[1] for p in x["pontos"]))] for x in c["cpts"]], titulo="Ensaios de cone")
    d.h(2, "Cargas")
    d.lista([f"Carga de projeto Fs,d = {br(c['Fsd'], 1)} kN, usada na capacidade de carga.", f"Carga de serviço Fs = {br(c['Fs'], 1)} kN, usada no recalque."])
    # ---------------------------------------------------------------- capacidade
    d.h(1, "Capacidade de carga")
    d.p(f"Método {METODO[c['metodo']]}. Cada ensaio dá uma resistência; a verificação reúne os ensaios no fim.")
    x = min(r["ensaios"], key=lambda k: k["Rb"])
    if x["chi"] is not None:
        d.p("Os ensaios foram feitos no terreno original e a obra escava até o terreno acabado. O alívio de tensão reduz o qc em cada leitura:")
        d.eq(r"q_{c,red}=\chi\,q_c\qquad\chi=\frac{\sigma_z-\sigma_d+\sigma_{CPT}}{\sigma_z}\qquad 0\leq\chi\leq 1")
        d.p(f"σz é a tensão geostática original na profundidade da leitura, σd, a do nível do terreno acabado e σCPT, a da primeira leitura. Na ponta, χ = {br(x['chi'], 3)}. Os valores de qc daqui em diante já estão reduzidos.")
    _ponta(d, c, r, x, figs)
    _fuste(d, c, r, x, figs)
    if r["neg"]:
        d.h(2, "Atrito negativo")
        neg = r["neg"]
        if c["c_desl"] is not None:
            d.eq(r"F_{s,nk}=O\sum h_i\,c")
            d.p(f"Camada deslizante com coesão {br(c['c_desl'], 1)} kPa, do terreno acabado até NSF = {br(c['nsf'])} m.")
            d.tab(["Camada", "z (m)", "atrito (kPa)", "Fs,nk (kN)"], [[k["solo"], f"{br(k['a'])} a {br(k['b'])}", br(k["f"], 1), br(k["F"], 1)] for k in neg["linhas"]], titulo="Atrito negativo")
        else:
            d.eq(r"F_{s,nk}=O\sum h_i\,K_{0,i}\,\tan\delta_i\,\sigma'_{v,i}")
            d.eq(r"K_0=1-\sin\varphi\qquad\delta=0{,}75\,\varphi\qquad K_0\tan\delta\geq 0{,}25")
            fi = {k["nome"]: k["phi"] for k in c["camadas"]}
            d.tab(["Camada", "z (m)", "φ (°)", "K0·tan δ", "σ'v média (kPa)", "Fs,nk (kN)"], [[k["solo"], f"{br(k['a'])} a {br(k['b'])}", br(fi[k["solo"]], 1), br(k["kt"], 3), br(k["sv"], 1), br(k["F"], 1)] for k in neg["linhas"]],
                  f"σ'v com a sobrecarga de {br(c['q'], 1)} kPa e γw = {br(GAMA_W, 0)} kN/m³.", "Atrito negativo")
        d.p(f"Fs,nk = {br(neg['F'], 1)} kN. O atrito positivo só conta abaixo de PSF = {br(c['psf'])} m.")
    _verificacao(d, c, r)
    # ---------------------------------------------------------------- recalque
    d.h(1, "Recalque")
    d.p("O recalque da cabeça soma o deslocamento da ponta, lido nas curvas de mobilização da NEN 6743 para o tipo de estaca, e o encurtamento elástico da estaca.")
    d.eq(r"w=w_b+\frac{L\,F_{med}}{A\,E}\qquad F_{med}=F_b+\frac{F_s}{2}")
    if abs(q["div"] - 1) > 1e-9:
        partes = ([f"ξ3 = {br(V['xi3'], 3)}, da EN 1997-2"] if V["tipo"] == "EN" else []) + ([f"1/ξ = 1/{br(T.xi_nen(len(r['ensaios'])))}, da NEN 6743"] if c["metodo"] == "NEN 6743" else []) + ([f"k = {br(c['k_rec'])}, informado"] if c["k_rec"] > 1 else [])
        d.p(f"Antes de entrar nas curvas, as resistências médias são divididas por {br(q['div'], 3)} (" + "; ".join(partes) + ").")
    if r["neg"]:
        d.p(f"A carga de serviço inclui o atrito negativo. Acima de PSF = {br(c['psf'])} m a estaca não recebe atrito positivo, e a força nesse trecho é a da cabeça.")
    if s:
        d.p(f"Na carga de {br(s['F'], 1)} kN, o equilíbrio entre ponta e fuste ocorre com wb = {br(s['w_ponta'])} mm: a ponta leva {br(s['Fb'], 1)} kN e o fuste, {br(s['Fs'], 1)} kN.")
        d.eq(rf"w={tx(s['w_ponta'])}+{tx(s['w_el'])}={tx(s['w'])}\ mm")
        d.p(f"Admissível {br(c['w_adm'], 1)} mm: **{ok(q['ok'])}**." if c["w_adm"] else "O recalque admissível não foi informado; o valor fica para avaliação do projetista.")
    d.img(figs.get("recalque"), "Curva carga-recalque")
    if geo:
        d.h(1, "Conferência no GEO5")
        d.p("O mesmo caso foi calculado no GEO5 2024, módulo Pile CPT, configuração Brasil. O programa preenche os quadros do GEO5, importa os ensaios, roda as análises e lê o relatório.")
        for n, leg in (("cpt", "Quadro CPT"), ("geometria", "Quadro Geometry"), ("capacidade", "Quadro Bearing capacity"), ("recalque", "Quadro Settlement")):
            d.img(geo["fotos"].get(n), f"GEO5 Pile CPT: {leg}", "GEO5 2024, Fine")
        d.tab(["Grandeza", "Este cálculo", "GEO5", "Diferença"], [[x["nome"], br(x["app"], x["casas"]), br(x["geo5"], x["casas"]), br(x["dif"], 1) + " %"] for x in comp["linhas"]], comp["nota"], "Este cálculo × GEO5")
        d.p("**Os dois cálculos conferem dentro da tolerância.**" if comp["confere"] else "**Há diferença acima da tolerância: " + "; ".join(comp["fora"]) + ".**")
    refs = REFS + [NEN] + {"EN 1997-2": [EN2], "NEN 6743": [], "LCPC": [LCPC], "Schmertmann": [SCH]}[c["metodo"]] + ([EN1] if V["tipo"] == "EN" else [])
    d.referencias(sorted(refs))
    return d


def gerar(c, r, figs, pasta, geo=None, comp=None, formatos=("pdf", "docx"), log=print):
    pasta = Path(pasta)
    d = documento(c, r, figs, geo, comp)
    out = {"html": str(para_html(d, pasta / "memoria.html"))}
    if "pdf" in formatos:
        pdf, _ = para_pdf(para_latex(d, pasta / "latex", "memoria"), pasta / "memoria.html", log)
        if pdf:
            alvo = pasta / "memoria.pdf"
            alvo.write_bytes(Path(pdf).read_bytes())
            out["pdf"] = str(alvo)
    if "docx" in formatos:
        w = para_docx(d, pasta / "memoria.docx", log)
        if w:
            out["docx"] = str(w)
    return out
