"""GEO5 Pile CPT: preenche o caso na tela, calcula e lê o relatório.

Settings (Brasil, metodologia, Analysis type), Profile, Soils, Assign, CPT (Import em GEF), GWT + NSF, Construction, Geometry,
Bearing capacity e Settlement. No fim, File > Print document em texto; o programa confere que o relatório tem os dados do caso."""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

import win32api
import win32con
import win32gui
import win32process
from pywinauto.keyboard import send_keys

from .. import tabelas as T
from . import driver as G
from . import gef, trava
from .tela import Tela, mostrado

METODO = {"EN 1997-2": 0, "NEN 6743": 1, "LCPC": 2, "Schmertmann": 3}                # Analysis type
VERIF = {"FS": 0, "LS": 1, "EN": 3}                                                 # Verification methodology
REDUZ = "Reduce q_c III to 2 MPa"
SECAO = {"circular": 0, "retangular": 1, "circular_alargada": 2, "retangular_alargada": 3}
MATERIAL = {"madeira": 0, "concreto": 1, "aco": 2}
TIPO = {k: i for i, k in enumerate(("aco_cravada", "pre_cravada", "franki", "madeira", "vibrada", "parafuso_moldada", "parafuso_pre", "parafuso_moldada_inj",
                                    "parafuso_pre_inj", "tubo_aco", "helice", "escavada", "escavada_revestida"))}
SOLO = {"areia": (0, 0), "areia_grossa": (0, 1), "cascalho_fino": (0, 2), "cascalho": (0, 3), "argila": (1, None), "turfa": (2, None), "silte": (3, None)}


def _fechou(t, titulo, limite=10):
    t0 = time.time()
    while time.time() - t0 < limite:
        if t.janela(0.1, titulo) is None:
            return
        time.sleep(0.2)
    raise G.ErroGeo5(f"A janela {titulo} não fechou")


def _abre(t, clicar, titulo):
    for _ in range(2):
        clicar()
        w = t.janela(25, titulo)                               # com o PC ocupado a janela demora; clicar de novo antes derruba o GEO5
        if w is not None:
            t.assentar(w)
            return w
        t.erro()
    raise G.ErroGeo5(f"A janela {titulo} não abriu")


def ajustes(t, c):
    t.ir("Settings")
    w = _abre(t, lambda: t.botao("Select\rsettings").click(), "Settings list")
    t.ctrl("TEnvDataGrid", w)[0].click(coords=(120, 29))                      # primeira linha: Brasil
    time.sleep(0.4)
    t.botao("OK", w).click()
    _fechou(t, "Settings list")
    t.assentar()
    t.erro()
    metodologia(t, c)
    t.marcar("Carry out soil classification", False)
    t.marcar("Consider negative skin friction", bool(c["nsf"]))
    dirr = t.raiz.rectangle().left + 690                                           # coluna da direita do quadro

    def direita(classe):
        return [x for x in t.ctrl(classe) if x.rectangle().left > dirr and x.is_enabled()]
    if c["metodo"] == "Schmertmann":
        t.digitar(direita("TEnvTextInputControl")[0], c["K"])
    v = c["verificacao"]
    if v["tipo"] == "EN":
        i = 1 if c["metodo"] == "Schmertmann" else 0
        t.digitar(direita("TEnvTextInputControl")[i], v["gama_cal"])
        t.lista(direita("TEnvDropDown")[-1], 0 if v["xi3"] is None else 1)
        time.sleep(0.5)
        if v["xi3"] is not None:
            for campo, n in zip(direita("TEnvTextInputControl")[i + 1:], ("xi3", "xi4")):
                t.digitar(campo, v[n])
        t.marcar(next(x.window_text().strip() for x in t.ctrl("TEnvCheckBox") if "rigid" in x.window_text()), v["rigida"])


def metodologia(t, c):
    v = c["verificacao"]
    w = _abre(t, lambda: t.botao("Edit").click(), "Edit current settings")
    ds = t.ctrl("TEnvDropDown", w)
    t.lista(ds[0], VERIF[v["tipo"]])
    t.assentar(w)
    t.lista(t.ctrl("TEnvDropDown", w)[1], METODO[c["metodo"]])
    t.assentar(w)
    val = {"FS": ("FS",), "LS": ("gama_s", "gama_b"), "EN": ("gama_b", "gama_s")}[v["tipo"]]
    cs = t.campos(w)
    if len(cs) != len(val) + 1:
        raise G.ErroGeo5(f"A janela Edit current settings tem {len(cs)} campos e o app esperava {len(val) + 1}")
    for campo, x in zip(cs, [v[n] for n in val] + [c["k_rec"]]):
        t.digitar(campo, x)
    t.botao("OK", w).click()
    _fechou(t, "Edit current settings")
    t.assentar()


def perfil(t, c):
    if len(c["camadas"]) == 1:
        return
    t.ir("Profile")
    w = _abre(t, lambda: t.botao("Add").click(), "New interface")
    for k in c["camadas"][:-1]:
        t.digitar(t.campos(w)[0], k["z_base"])
        t.botao("Add", w).click()
        time.sleep(0.7)
        t.erro()
    t.botao("Cancel", w).click()
    _fechou(t, "New interface")


def solos(t, c):
    t.ir("Soils")
    w = _abre(t, lambda: t.ctrl("TEnvToolScroller")[0].click(coords=(93, 11)), "Add new soils")
    meio = w.rectangle().left + 440

    def esq(classe):
        return [x for x in t.ctrl(classe, w) if x.rectangle().left < meio]
    for k in c["camadas"]:
        cs = esq("TEnvTextInputControl")
        t.texto(cs[0], k["nome"])
        for campo, x in zip(cs[1:4], (k["gamma"], k["phi"] or 0.0, k["gamma_sat"])):
            t.digitar(campo, x)
        ds = esq("TEnvDropDown")[1:]                                               # a primeira é Calc. mode of uplift
        t.lista(ds[0], 0)
        time.sleep(0.3)
        tipo, graos = SOLO[k["tipo"]]
        t.lista(esq("TEnvDropDown")[2], tipo)
        if graos is not None:
            ds = esq("TEnvDropDown")
            t.lista(ds[3], 0 if k["ocr"] <= 2 else 1 if k["ocr"] < 4 else 2)
            t.lista(ds[4], graos)
        if k["alfa_s"] is not None:
            t.lista(esq("TEnvDropDown")[1], 1)
            time.sleep(0.3)
            t.digitar(esq("TEnvTextInputControl")[-1], k["alfa_s"], 3)
        t.botao("Add", w).click()
        time.sleep(0.5)
        t.assentar(w)
        t.erro()
    t.botao("Cancel", w).click()
    _fechou(t, "Add new soils")


def _na_frente(t, ctrl, x, y):
    """O clique real vai para a janela que estiver no ponto: só segue quando ela é a do GEO5."""
    import win32gui
    r = ctrl.rectangle()
    for _ in range(20):
        if win32process.GetWindowThreadProcessId(win32gui.WindowFromPoint((r.left + x, r.top + y)))[1] == t.g.proc.pid:
            return
        time.sleep(0.5)
        t.g.main.set_focus()
    raise G.ErroGeo5("Outra janela está na frente do GEO5; o app parou antes de clicar nela")


def atribuir(t, c):
    """Na lista de cada camada, o primeiro item é (not assigned) e os solos vêm na ordem em que entraram."""
    from pywinauto.base_wrapper import ElementNotEnabled, ElementNotVisible
    from pywinauto.controls.hwndwrapper import InvalidWindowHandle
    t.ir("Assign")
    for i in range(len(c["camadas"])):
        for tentativa in range(4):                                                 # com o PC lento a tabela some por instantes ao ser redesenhada
            try:
                g = t.ctrl("TEnvDataGrid")[0]
                g.set_focus()
                _na_frente(t, g, 100, 28 + 19 * i)
                g.click_input(coords=(100, 28 + 19 * i))                           # clique real: o clique por mensagem não muda de linha
                time.sleep(0.4)
                for k in ["%{DOWN}", "{HOME}"] + ["{DOWN}"] * (i + 1) + ["{ENTER}"]:
                    g.type_keys(k, set_foreground=True)
                    time.sleep(0.3)
                break
            except (ElementNotVisible, ElementNotEnabled, InvalidWindowHandle, IndexError):
                if tentativa == 3:
                    raise
                t.assentar()
        t.assentar()
        t.erro()


def _um_nucleo(janela, sim):
    """Prende o GEO5 a um núcleo do processador, ou solta."""
    pid = win32process.GetWindowThreadProcessId(janela)[1]
    h = win32api.OpenProcess(0x0600, False, pid)                                    # consultar e alterar informações
    try:
        win32process.SetProcessAffinityMask(h, 1 << 2 if sim and (os.cpu_count() or 1) > 2 else win32process.GetProcessAffinityMask(h)[1])
    finally:
        h.Close()


def ensaios(t, c, destino):
    """Importa os ensaios. A janela "Adding or updating tests" às vezes não fecha: o cálculo em paralelo acaba antes de ela estar
    pronta. Com o GEO5 em um só núcleo isso não ocorreu; se ocorrer, a janela é fechada e a importação, repetida."""
    for tentativa in range(3):
        _um_nucleo(t.g.main.handle, True)
        try:
            return _importar(t, c, destino)
        except G.ErroGeo5 as x:
            w = t.g._visivel("TEnvProgressDlg")
            if "progresso" not in str(x) or w is None or tentativa == 2:
                raise
            win32gui.PostMessage(w.handle, win32con.WM_SYSCOMMAND, win32con.SC_CLOSE, 0)   # descarta só esta importação
            time.sleep(3)
        finally:
            _um_nucleo(t.g.main.handle, False)


def _importar(t, c, destino):
    t.ir("CPT")
    w = _abre(t, lambda: t.botao("Import").click(), "Import (CPT)")
    for i, k in enumerate(c["cpts"], 1):
        arq = gef.gerar(k, destino / f"cpt_{i:02d}.gef")
        t.botao("Format GEF", t.janela(10, "Import (CPT)")).click()
        t.g._dialogo_arquivo(arq)
        inf = t.janela(15, "Information")
        if inf is None:
            raise G.ErroGeo5(f"O GEO5 não importou o ensaio {k['nome']}")
        t.botao("OK", inf).click()
        _fechou(t, "Information")
        time.sleep(0.5)
    ok = t.botao("OK", t.janela(10, "Import (CPT)"))
    ok.set_focus()
    time.sleep(0.4)
    time.sleep(0.4)
    send_keys("{ENTER}")                                      # tecla solta: ligado à fila de mensagens do GEO5 (clique ou type_keys), ele trava em "Adding or updating tests"
    time.sleep(1.5)
    t.esperar_progresso()
    t.erro()


def cargas(t, c):
    t.ir("Construction")
    t.lista(t.ctrl("TEnvDropDown")[0], 0)                                          # single pile
    cs = t.campos()
    t.digitar(cs[0], c["Fsd"])
    t.digitar(cs[1], c["Fs"])
    if c["nsf"]:
        t.digitar(cs[2], c["q"])


def geometria(t, c):
    e = c["estaca"]
    t.ir("Geometry")
    t.lista(t.ctrl("TEnvDropDown")[0], SECAO[e["secao"]])
    time.sleep(0.5)
    t.lista(t.ctrl("TEnvDropDown")[2], TIPO[e["tipo"]])                                  # antes do material: trocar o tipo repõe o material
    time.sleep(0.4)
    t.lista(t.ctrl("TEnvDropDown")[1], MATERIAL[e["material"]])
    t.lista(t.ctrl("TEnvDropDown")[3], 0 if e["alfa_p"] is None else 1)
    time.sleep(0.5)
    cs = t.campos()
    if e["alfa_p"] is not None:                                                    # o campo de αp é o mais alto da tela
        t.digitar(cs[0], e["alfa_p"])
        cs = cs[1:]
    meio = min(x.rectangle().left for x in cs) + 100
    esq, dirr = [x for x in cs if x.rectangle().left < meio], [x for x in cs if x.rectangle().left >= meio]
    for campo, x in zip(esq, (e["L"], e["v"], c["h"])):
        t.digitar(campo, x)
    nomes = {"circular": ("d",), "retangular": ("a", "b"), "circular_alargada": ("d", "db", "hb"), "retangular_alargada": ("a", "b", "ab", "bb", "hb")}[e["secao"]]
    if len(dirr) != len(nomes):
        raise G.ErroGeo5(f"O quadro Geometry tem {len(dirr)} medidas de seção e o app esperava {len(nomes)}")
    for campo, n in zip(dirr, nomes):
        t.digitar(campo, e[n])
    if any(x.window_text().strip() == REDUZ for x in t.ctrl("TEnvCheckBox")):      # só na hélice contínua
        t.marcar(REDUZ, c["cpt_antes"])


def agua(t, c):
    t.ir("GWT + NSF")
    t.marcar("Ground water", c["na"] is not None)
    if c["na"] is not None:
        t.digitar(t.campos()[0], c["na"])
    if c["nsf"]:
        nsf, psf = t.campos()[-2:]                                                 # PSF primeiro: o GEO5 não aceita NSF abaixo dele
        t.digitar(psf, max(c["psf"], mostrado(nsf) or 0))
        t.digitar(nsf, c["nsf"])
        t.digitar(psf, c["psf"])
        t.lista(t.ctrl("TEnvDropDown")[0], 3 if c["c_desl"] is None else 4)                # synthetic, bentonit, asphalt, none, user
        if c["c_desl"] is not None:
            time.sleep(0.5)
            t.digitar(t.campos()[-1], c["c_desl"])


# ------------------------------------------------------------------ relatório
def _f(x):
    return float(x.replace(".", "").replace(",", ".")) if "," in x else float(x)


def _v(sim, txt):
    """Valor de uma linha 'descrição <tab> símbolo <tab> = <tab> valor'; vale a primeira que aparece."""
    m = re.search(rf"(?:^|[\t ]){re.escape(sim)}\s*=\s*(-?[\d.,]*\d)", txt, re.M)
    return _f(m.group(1)) if m else None


def ler_relatorio(txt):
    m = re.search(r"\nError : ([^\n]+)", txt)
    if m:
        raise G.ErroGeo5("O Pile CPT recusou o caso: " + m.group(1))
    a, s = txt.find("\nBearing capacity calculation"), txt.find("\nSettlement calculation")
    if a < 0 or s < 0:
        raise G.ErroGeo5("O relatório do Pile CPT veio sem Bearing capacity ou Settlement")
    cap, rec = txt[a:s], txt[s:]
    fim = cap.find("Calculation of vertical bearing capacity - intermediate results skin")
    ens = []
    for b in re.split(r"\nIntermediate results CPT - ", cap[:fim if fim > 0 else None])[1:]:
        ens.append({"nome": b.split("\n", 1)[0].strip(), "R": _v("Fr,max,i", b) or _v("Rc,i", b), "Rs": _v("Fr,max,shaft,i", b) or _v("Rs,i", b),
                    "Rb": _v("Fr,max,base,i", b) or _v("Rb,i", b), "qI": _v("qcI,mean", b), "qII": _v("qcII,mean", b), "qIII": _v("qcIII,mean", b),
                    "q1": _v("qc1", b), "q2": _v("qc2", b), "p": _v("pmax,base,red", b)})
    res = cap[cap.rfind("Calculation of vertical pile bearing capacity - intermediate results"):]
    m = re.search(r"Safety factor = ([\d.,]+\d)", res)
    if "Limit state 2" in rec:                                 # método NEN 6743: vale o estado limite 2, com a carga de serviço
        rec = rec[rec.find("Limit state 2"):]
    ele = re.search(r"wel,d\s*=\s*([\d.,]+\d)", rec)
    return {"ensaios": ens, "alfa_p": _v("αp", res), "s": _v("s", res), "beta": _v("β", res), "Rd": _v("Rcd", res) or _v("Fr,d", res), "FS": _f(m.group(1)) if m else None,
            "xi3": _v("ξ3", res), "xi4": _v("ξ4", res), "Fnk": _v("Fs,nk,rep", res), "ok": "is SATISFACTORY" in res, "Fs": _v("Fr,shaft,d", rec) or _v("Rs", rec), "Fb": _v("Fr,base,d", rec) or _v("Rb", rec),
            "w_ponta": _v("wbase", rec), "w_el": _f(ele.group(1)) if ele else None, "w": _v("w1,d", rec)}


def conferir_entrada(c, txt):
    """O relatório tem de ser do caso: se uma tecla se perdeu, o app para em vez de comparar outra estaca."""
    e, ruim = c["estaca"], []
    ent = txt[:max(0, txt.find("\nBearing capacity calculation"))]

    def bate(nome, rot, v):
        m = re.search(rf"{rot}[^\n]*?=\s*(-?[\d.,]*\d)", ent)
        if not m or abs(_f(m.group(1)) - round(v, 2)) > 0.0051:
            ruim.append(f"{nome} = {m.group(1) if m else 'ausente'}")
    bate("l", "Pile length in soil", e["L"])
    bate("v", "Pile head offset", e["v"])
    bate("h", "Depth of finished grade", c["h"])
    bate("Fs,d", "Design load", c["Fsd"])
    bate("Fs", "Service load", c["Fs"])
    if c["na"] is not None:
        bate("GWT", "Ground water table", c["na"])
    if e["secao"].startswith("circular"):
        bate("d", "Pile diameter", e["d"])
    m = re.search(r"Analysis type :\s*([^\n]+)", ent)
    if not m or not m.group(1).strip().startswith(c["metodo"]):
        ruim.append("Analysis type")
    m = re.search(r"Type of pile :\s*([^\n]+)", ent)
    if not m or re.sub(r"\W", "", m.group(1)) != re.sub(r"\W", "", T.ESTACAS[e["tipo"]][0]):
        ruim.append("Type of pile")
    m = re.search(r"Pile material :\s*([^\n]+)", ent)
    if not m or m.group(1).strip() != {"concreto": "concrete", "aco": "steel", "madeira": "timber"}[e["material"]]:
        ruim.append("Pile material")
    perfil = ent[ent.find("Geological profile and assigned soils"):]
    for k in c["camadas"]:
        if not re.search(rf"\.\. [^\t]+\t{re.escape(k['nome'])}", perfil):
            ruim.append("camada " + k["nome"])
    for k in c["cpts"]:
        if f"Test : {k['nome']}" not in ent:
            ruim.append("ensaio " + k["nome"])
    if ruim:
        raise G.ErroGeo5("O Pile CPT não recebeu os dados do caso (" + "; ".join(ruim) + "). Rode de novo sem usar o teclado e o mouse.")


def rodar(c, r, destino, pasta_exe=None, log=print):
    """Roda no GEO5. Às vezes o Pile CPT congela ao importar os ensaios: nesse caso, fecha e tenta mais uma vez."""
    try:
        return _rodar(c, r, destino, pasta_exe, log)
    except G.ErroGeo5 as x:
        if "progresso" not in str(x):
            raise
        log("O GEO5 congelou ao importar os ensaios; abrindo de novo.")
        return _rodar(c, r, destino, pasta_exe, log)


def _rodar(c, r, destino, pasta_exe, log):
    """Preenche, calcula e devolve os resultados lidos do relatório, com os prints das telas."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    fotos = {}
    with trava.usar(log):
        g = G.Geo5("pile_cpt", log=log, **({"pasta": pasta_exe} if pasta_exe else {}))

        def foto(nome):
            try:
                from .foto import foto as tirar
                im = tirar(g.main.handle)
                im.crop((8, 8, im.width - 8, im.height - 8)).save(destino / f"geo5_{nome}.png")
                fotos[nome] = str(destino / f"geo5_{nome}.png")
            except Exception as x:  # noqa: BLE001
                log(f"  (print {nome} não saiu: {x})")
        try:
            g.abrir()
            t = Tela(g)
            # no Schmertmann, o quadro Soils esconde OCR, grãos e αs: os solos entram com outro método e a troca vem depois
            antes = {**c, "metodo": "EN 1997-2"} if c["metodo"] == "Schmertmann" else c
            for nome, passo in (("Settings", ajustes), ("Profile", perfil), ("Soils", solos), ("Assign", atribuir)):
                log("Preenchendo " + nome)
                passo(t, antes)
            if antes is not c:
                ajustes(t, c)
            log("Preenchendo CPT, GWT, Construction e Geometry")
            ensaios(t, c, destino)
            foto("cpt")
            agua(t, c)
            cargas(t, c)
            geometria(t, c)
            foto("geometria")
            log("Bearing capacity e Settlement")
            for quadro, nome in (("Bearing capacity", "capacidade"), ("Settlement", "recalque")):
                t.ir(quadro)
                time.sleep(1.2)
                t.erro()
                foto(nome)
            arq = g.exportar_relatorio(destino / "pile_cpt_relatorio.txt")
            try:
                g.salvar_como(destino / "pile_cpt.gpn")
            except Exception as x:  # noqa: BLE001
                log(f"  (projeto do GEO5 não salvo: {x})")
        except Exception:
            foto("erro")
            raise
        finally:
            g.fechar()
    txt = G.ler_relatorio(arq)
    conferir_entrada(c, txt)
    return {**ler_relatorio(txt), "fotos": fotos, "relatorio": str(arq)}
