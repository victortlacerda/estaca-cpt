"""Confere no GEO5 as opções do otimizador. Uso: python ex_otim.py [--ver] [so=equilibrada]  (--ver só prepara e mostra, sem abrir o GEO5)"""
import copy, json, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from estaca import caso as C, calculo as K, fluxo, otimizador as O
CASOS = [("1_helice_en1997", {"d_min": .4, "d_max": .8, "d_passo": .1, "L_min": 10, "L_max": 18, "L_passo": .5}, ("econômica", "equilibrada", "conservadora")),
         ("2_premoldada_nen6743", {"a_min": .25, "a_max": .4, "a_passo": .05, "L_min": 9, "L_max": 16, "L_passo": 1, "iguais": True}, ("equilibrada",))]
for ex, faixas, quais in CASOS:
    e = json.loads((R / "exemplos" / f"{ex}.json").read_text(encoding="utf-8"))
    for q in O.buscar(C.normalizar(e), faixas)["opcoes"]:
        nome = " e ".join(q["nomes"])
        if not set(q["nomes"]) & set(quais):
            continue
        x = copy.deepcopy(e); x["estaca"].update(q["estaca"]["estaca"]); x["nome"] = f"Otimizador {nome} {ex[2:]}"
        r = K.calcular(C.normalizar(x)); assert r["ok"] and not r["avisos"], r["avisos"]
        print("CASO", nome, q["estaca"]["estaca"], "Rd", round(r["verif"]["Rd"], 1), "w", round(r["recalque"]["servico"]["w"], 2), flush=True)
        if "--ver" in sys.argv or any(a.startswith("so=") and a[3:] not in nome for a in sys.argv):
            continue
        t0 = time.time()
        try:
            y = fluxo.executar(x, log=lambda s: None); k = y["comparacao"]
            print("RESULTADO", nome, ex, k["confere"], k["fora"], y["pasta"], round(time.time() - t0), flush=True)
            print("  ", [(l["nome"], round(l["app"], 2), l["geo5"]) for l in k["linhas"] if l["nome"][:3] != "CPT"], flush=True)
        except Exception as err:  # noqa: BLE001
            import traceback; traceback.print_exc()
            print("ERRO", nome, ex, repr(err), flush=True)
