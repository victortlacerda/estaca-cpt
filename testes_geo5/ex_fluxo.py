"""Roda exemplos pelo caminho do botão da interface, com o GEO5. Uso: python ex_fluxo.py 1 2 3 4"""
import sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from estaca import fluxo
for n in sys.argv[1:]:
    t0 = time.time(); a = next((R / 'exemplos').glob(n + '_*.json'))
    try:
        x = fluxo.executar(a); print('RESULTADO', n, x['comparacao']['confere'], x['comparacao']['fora'], x['arquivos'], round(time.time() - t0), flush=True)
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc(); print('ERRO', n, repr(e), flush=True)
