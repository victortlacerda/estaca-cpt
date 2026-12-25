"""Tabelas e gráficos da ajuda do GEO5 (Pile CPT). Fontes: EN 1997-2 (D.7), NEN 6743, Bustamante e Gianeselli (LCPC),
Schmertmann (FHWA-TS-78-209) e Tomlinson (1994)."""
from __future__ import annotations

# id: (nome no GEO5, nome em português, αs areia NEN 6743, αs areia EN 1997-2, αp, LCPC tipo do fuste, LCPC ponta, curva de recalque)
ESTACAS = {
    "pre_cravada": ("driven precast", "Pré-moldada cravada", 0.010, 0.010, 1.0, "A", "cravada", 1),
    "aco_cravada": ("steel driven", "Metálica cravada", 0.010, 0.010, 1.0, "B", "cravada", 1),
    "franki": ("driven cast in place pile", "Moldada no local cravada (Franki)", 0.014, 0.012, 1.0, "B", "cravada", 1),
    "madeira": ("timber pile", "Madeira cravada", 0.012, 0.012, 1.0, "B", "cravada", 1),
    "vibrada": ("vibrated pile", "Vibrada", 0.012, 0.012, 1.0, "B", "cravada", 1),
    "parafuso_moldada": ("cast in place concrete screw pile", "Parafuso moldada no local (ômega)", 0.009, 0.009, 0.9, "A", "escavada", 1),
    "parafuso_pre": ("prefabricated screw pile", "Parafuso pré-fabricada", 0.009, 0.009, 0.8, "A", "escavada", 1),
    "parafuso_moldada_inj": ("cast in place concrete screw pile with injection", "Parafuso moldada com injeção", 0.006, 0.006, 0.9, "A", "escavada", 1),
    "parafuso_pre_inj": ("prefabricated screw pile with injection", "Parafuso pré-fabricada com injeção", 0.006, 0.006, 0.8, "A", "escavada", 1),
    "tubo_aco": ("steel pipe pile", "Tubular de aço", 0.0075, 0.0075, 1.0, "B", "cravada", 1),
    "helice": ("continuous flight auger pile", "Hélice contínua", 0.006, 0.006, 0.8, "A", "escavada", 2),
    "escavada": ("bored pile (drilling mud, uncased borehole)", "Escavada, sem revestimento ou com lama", 0.006, 0.006, 0.5, "A", "escavada", 3),
    "escavada_revestida": ("bored pile with steel casing", "Escavada com camisa de aço", 0.005, 0.005, 0.5, "B", "escavada", 3),
}
SOLOS = {"areia": ("sand finer than 600 µm", "Areia"), "areia_grossa": ("sand coarser than 600 µm", "Areia grossa"),
         "cascalho_fino": ("gravel finer than 2 mm", "Cascalho fino"), "cascalho": ("gravel coarser than 2 mm", "Cascalho"),
         "silte": ("silt", "Silte"), "argila": ("clay", "Argila"), "turfa": ("peat", "Turfa")}
GRANULARES = ("areia", "areia_grossa", "cascalho_fino", "cascalho")
REDUCAO = {"areia": 1.0, "areia_grossa": 0.75, "cascalho_fino": 0.5, "cascalho": 0.5}

XI = {1: (1.40, 1.40), 2: (1.35, 1.27), 3: (1.33, 1.23), 4: (1.31, 1.20), 5: (1.29, 1.15), 7: (1.27, 1.12), 10: (1.25, 1.08)}


def interp(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (a, u), (b, v) in zip(tab, tab[1:]):
        if x <= b:
            return u + (v - u) * (x - a) / (b - a)
    return tab[-1][1]


def xi(n):
    """ξ3 e ξ4 pelo número de ensaios (EN 1997-1, tabela A.10); entre os valores da tabela vale o do número menor."""
    return XI[max(k for k in XI if k <= n)]


XI_NEN = {1: 0.75, 2: 0.78, 3: 0.80, 4: 0.82, 5: 0.83, 10: 0.85}   # A CONFERIR no GEO5


def xi_nen(n):
    """ξ da NEN 6743 para uma estaca, pelo número de ensaios."""
    return XI_NEN[max(k for k in XI_NEN if k <= n)]


FORMA_S = [(1, 1.0), (1.5, 0.87), (2, 0.80), (2.5, 0.755), (3, 0.72), (4, 0.68), (5, 0.665), (6, 0.655), (7, 0.645), (8, 0.63)]

# recalque da ponta em % de Deq (base) e em mm (fuste) para F/Fmáx de 0 a 100 %: gráficos da NEN 6743, com os nós ajustados
# aos relatórios do GEO5 (cargas de 4 a 97 % da resistência). Classe 1 cravada, 2 hélice contínua, 3 escavada.
_P8 = (0, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100)
_PB = (0, 10, 20, 30, 40, 50, 60, 70, 80, 85, 90, 95, 100)
BASE = {1: list(zip(_PB, (0, 0, .04, .24, .66, 1.15, 1.9, 2.88, 4.29, 5.2, 6.4, 8.0, 10))),
        2: list(zip(_P8, (0, .45, .9, 1.95, 3.0, 5.0, 7.4, 12, 20))), 3: list(zip(_P8, (0, 1.0, 2.0, 3.3, 4.6, 7.0, 9.8, 14, 20)))}
FUSTE = {1: list(zip(_PB, (0, 0, .06, .31, .64, 1.15, 1.92, 2.92, 4.34, 5.2, 6.4, 7.9, 10))),
         2: list(zip(_P8, (0, 1.0, 2.0, 3.3, 4.7, 6.6, 9.0, 13, 25)))}
FUSTE[3] = FUSTE[2]


def alfa_s(metodo, estaca, solo, qc, prof_rel):
    """αs de uma leitura (qc em MPa). prof_rel: profundidade em diâmetros. Devolve (αs, teto em kPa ou None)."""
    if solo == "turfa":
        return 0.0, None
    e = ESTACAS[estaca]
    if metodo in ("EN 1997-2", "NEN 6743"):
        if solo in GRANULARES:
            return (e[3] if metodo == "EN 1997-2" else e[2]) * REDUCAO[solo], None
        if metodo == "EN 1997-2":
            return (0.025 if solo == "silte" else 0.030 if qc > 3 else 0.020), None
        return (0.035 if qc > 1 else 0.0 if prof_rel < 5 else 0.025 if prof_rel < 20 else 0.035), None
    a = e[5] == "A"
    if solo in GRANULARES:
        return (0.010 if a else 0.008, 35.0) if qc < 5 else (0.010 if a else 0.005, 80.0) if qc < 12 else (0.007 if a else 0.005, 120.0)
    return (0.033, 15.0) if qc < 1 else (0.025 if a else 0.011, 35.0) if qc < 5 else (0.017 if a else 0.008, 35.0)


def alfa_p_lcpc(estaca, solo, qc):
    crav = ESTACAS[estaca][6] == "cravada"
    if solo in GRANULARES:
        return (0.50 if crav else 0.40) if qc < 12 else (0.40 if crav else 0.30)
    return (0.50 if crav else 0.04) if qc < 1 else (0.45 if crav else 0.35) if qc < 5 else (0.55 if crav else 0.45)


# Tomlinson: razão entre o atrito da estaca e o da luva (fs em kPa)
TOMLINSON = {"aco": [(0, 1.27), (25, 1.0), (50, .70), (75, .48), (100, .36), (125, .31), (150, .27), (200, .19)],
             "outros": [(0, 1.27), (25, 1.0), (50, .75), (75, .58), (100, .48), (125, .455), (150, .43), (200, .39)]}
