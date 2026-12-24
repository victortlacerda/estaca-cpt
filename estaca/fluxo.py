"""Fluxo completo: cálculo manual, GEO5, figuras e memória."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import calculo, caso as C

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"


def _pasta(nome):
    limpo = re.sub(r"[^\w\-]+", "_", nome, flags=re.UNICODE).strip("_")[:60] or "estaca"
    d = RESULTADOS / f"{time.strftime('%Y%m%d_%H%M%S')}_{limpo}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def executar(entrada, geo5=True, formatos=("pdf", "docx"), pasta_exe=None, log=print):
    """entrada: caminho de JSON ou dicionário do caso."""
    from . import croquis, memoria
    if isinstance(entrada, (str, Path)):
        entrada = json.loads(Path(entrada).read_text(encoding="utf-8"))
    c = C.normalizar(entrada)
    dest = _pasta(c["nome"])
    (dest / "caso.json").write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
    log("Cálculo manual")
    r = calculo.calcular(c)
    geo = comp = None
    if geo5:
        from . import conferir
        from .geo5 import pilecpt
        geo = pilecpt.rodar(c, r, dest / "geo5", pasta_exe=pasta_exe, log=log)
        comp = conferir.comparar(c, r, geo)
        log("GEO5: confere" if comp["confere"] else "GEO5: diferença em " + "; ".join(comp["fora"]))
    log("Figuras e memória")
    arqs = memoria.gerar(c, r, croquis.tudo(c, r, dest), dest, geo, comp, formatos, log)
    res = {"ok": r["ok"], "comparacao": comp, "arquivos": arqs, "pasta": str(dest)}
    s = r["recalque"]["servico"]
    (dest / "resultado.json").write_text(json.dumps({**res, "Rb": r["media"]["Rb"], "Rs": r["media"]["Rs"], "Rd": r["verif"]["Rd"], "recalque_mm": s and s["w"]},
                                                    ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log(f"Pronto: {arqs.get('pdf') or arqs['html']}")
    return res
