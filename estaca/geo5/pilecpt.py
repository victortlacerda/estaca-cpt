"""GEO5 Pile CPT: preenche o caso na tela, calcula e lê o relatório.

Settings (Brasil, metodologia, Analysis type), Profile, Soils, Assign, CPT (Import em GEF), GWT + NSF, Construction, Geometry,
Bearing capacity e Settlement. No fim, File > Print document em texto; o programa confere que o relatório tem os dados do caso."""
from __future__ import annotations

import time
from pathlib import Path

from . import driver as G
from . import gef, trava
from .tela import Tela

METODO = {"EN 1997-2": 0, "NEN 6743": 1, "LCPC": 2, "Schmertmann": 3}                # Analysis type
VERIF = {"FS": 0, "LS": 1, "EN": 3}                                                 # Verification methodology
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
    for _ in range(3):
        clicar()
        w = t.janela(8, titulo)
        if w is not None:
            time.sleep(0.5)
            return w
        t.erro()
    raise G.ErroGeo5(f"A janela {titulo} não abriu")


def ajustes(t, c):
    v = c["verificacao"]
    t.ir("Settings")
    w = _abre(t, lambda: t.botao("Select\rsettings").click(), "settings")
    t.ctrl("TEnvSelectionGrid", w)[0].click(coords=(120, 29))                      # primeira linha: Brasil
    time.sleep(0.4)
    t.botao("OK", w).click()
    time.sleep(1.2)
    t.erro()
    w = _abre(t, lambda: t.botao("Edit").click(), "Edit current settings")
    ds = t.ctrl("TEnvDropDown", w)
    t.lista(ds[0], VERIF[v["tipo"]])
    t.lista(t.ctrl("TEnvDropDown", w)[1], METODO[c["metodo"]])
    val = {"FS": ("FS",), "LS": ("gama_s", "gama_b"), "EN": ("gama_b", "gama_s")}[v["tipo"]]
    cs = t.campos(w)
    if len(cs) != len(val) + 1:
        raise G.ErroGeo5(f"A janela Edit current settings tem {len(cs)} campos e o app esperava {len(val) + 1}")
    for campo, x in zip(cs, [v[n] for n in val] + [c["k_rec"]]):
        t.digitar(campo, x)
    t.botao("OK", w).click()
    _fechou(t, "Edit current settings")
    t.marcar("Carry out soil classification", False)
    t.marcar("Consider negative skin friction", bool(c["nsf"]))
    if c["metodo"] == "Schmertmann":
        t.digitar(t.campos()[-1], c["K"])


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
        time.sleep(0.9)
        t.erro()
    t.botao("Cancel", w).click()
    _fechou(t, "Add new soils")


def atribuir(t, c):
    """Na lista de cada camada, o primeiro item é (not assigned) e os solos vêm na ordem em que entraram."""
    t.ir("Assign")
    g = t.ctrl("TEnvDataGrid")[0]
    g.set_focus()
    for i in range(len(c["camadas"])):
        g.click(coords=(60, 28 + 19 * i))
        time.sleep(0.3)
        g.click(coords=(200, 28 + 19 * i))
        time.sleep(0.3)
        for k in ["%{DOWN}", "{HOME}"] + ["{DOWN}"] * (i + 1) + ["{ENTER}"]:
            g.type_keys(k, set_foreground=True)
            time.sleep(0.3)
        t.erro()


def ensaios(t, c, destino):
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
    t.botao("OK", t.janela(10, "Import (CPT)")).click()
    t.esperar_progresso()
    t.erro()


def cargas(t, c):
    t.ir("Construction")
    t.lista(t.ctrl("TEnvDropDown")[0], 0)                                          # single pile
    cs = t.campos()
    t.digitar(cs[0], c["Fsd"])
    t.digitar(cs[1], c["Fs"])


def geometria(t, c):
    e = c["estaca"]
    t.ir("Geometry")
    t.lista(t.ctrl("TEnvDropDown")[0], SECAO[e["secao"]])
    time.sleep(0.5)
    d = t.ctrl("TEnvDropDown")
    t.lista(d[1], MATERIAL[e["material"]])
    t.lista(t.ctrl("TEnvDropDown")[2], TIPO[e["tipo"]])
    time.sleep(0.4)
