"""Mapeia o Pile CPT: menu Input/Analysis, controles e foto de cada quadro."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from estaca.geo5 import driver as G, trava
from estaca.geo5.foto import foto
S=Path(__file__).parent/'saida1'; S.mkdir(exist_ok=True)
def dump(w,f):
    for c in w.descendants():
        try:
            if c.is_visible() and c.class_name() not in('TEnvPanel','TPanel'):
                r=c.rectangle(); print('  ',c.class_name(),repr(c.window_text()),(r.left,r.top,r.right,r.bottom),c.is_enabled(),file=f)
        except Exception: pass
with trava.usar():
    g=G.Geo5('pile_cpt')
    try:
        g.abrir(); f=open(S/'dump.txt','w',encoding='utf8')
        foto(g.main.handle,S/'inicio.png')
        for menu in('%i','%a','%e','%f'):
            g._menu([menu],g._popup_aberto)
            import win32gui,win32process
            hs=[]; win32gui.EnumWindows(lambda h,_:hs.append(h) if win32gui.GetClassName(h)=='#32768' and win32gui.IsWindowVisible(h) else None,None)
            for h in hs[:1]: foto(h,S/f'menu_{menu[1]}.png')
            g.main.type_keys('{ESC}{ESC}',set_foreground=True); time.sleep(.4)
        for k in range(1,15):
            g._menu(['%i'],g._popup_aberto); g.main.type_keys('{DOWN}'*k+'{ENTER}',set_foreground=True); time.sleep(1.2)
            m=g._modais()
            subs=[c for c in g.main.descendants() if c.class_name().lower().startswith('tsubform') and c.is_visible()]
            print('INPUT',k,[(c.class_name(),c.window_text()) for c in subs],m,file=f,flush=True)
            foto(g.main.handle,S/f'in{k}.png')
            for c in subs: dump(c,f)
            if m: break
    finally: g.fechar()
