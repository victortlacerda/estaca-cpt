"""Sessão de exploração do Pile CPT: executa os arquivos saida_repl/N.py em ordem e grava N.out. Solta o GEO5 após 150 s sem comando."""
import sys,time,io,traceback,contextlib,json
from pathlib import Path
R=Path(__file__).resolve().parent; sys.path.insert(0,str(R.parent))
from estaca.geo5 import driver as G, trava
from estaca.geo5.foto import foto
from estaca.geo5.tela import Tela, mostrado, marcada
S=R/'sessoes'/sys.argv[1]; S.mkdir(parents=True)
for p in (R/'passos').glob('*.py'): (S/p.name).write_bytes(p.read_bytes())
with trava.usar(espera=14400):
    g=G.Geo5('pile_cpt')
    try:
        g.abrir(); t=Tela(g)
        def ft(nome,w=None): foto((w or g.main).handle,S/f'{nome}.png')
        def dump(w=None):
            for c in (w or t.raiz).descendants():
                try:
                    if c.is_visible() and c.class_name() not in('TEnvPanel','TPanel'):
                        r=c.rectangle(); print(c.class_name(),repr(c.window_text()),(r.left,r.top,r.right,r.bottom),'' if c.is_enabled() else 'OFF')
                except Exception: pass
        def jan(): return [(w.class_name(),w.window_text()) for w in g.janelas() if w.is_visible()]
        env=globals(); _n=1; _ult=time.time(); (S/'pronto').write_text('1')
        while time.time()-_ult<240:
            _p=S/f'{_n}.py'
            if not _p.exists(): time.sleep(.3); continue
            time.sleep(.2); _cod=_p.read_text(encoding='utf8')
            if _cod.strip()=='fim': break
            _b=io.StringIO()
            with contextlib.redirect_stdout(_b):
                try: exec(_cod,env)
                except Exception: traceback.print_exc(file=_b)
            (S/f'{_n}.tmp').write_text(_b.getvalue(),encoding='utf8'); (S/f'{_n}.tmp').rename(S/f'{_n}.out'); _n+=1; _ult=time.time()
    finally: g.fechar()
