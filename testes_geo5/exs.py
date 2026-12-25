"""Roda os exemplos pelo caminho do botão (fluxo) com o GEO5. Uso: exs.py nome1 nome2"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estaca import fluxo
import inspect
print(inspect.signature(fluxo.executar) if hasattr(fluxo, "executar") else dir(fluxo))
