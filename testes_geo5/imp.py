"""Mede quantas vezes o Pile CPT congela ao importar um ensaio e testa saídas. Uso: python imp.py SESSAO"""
import sys, json, time, traceback, ctypes
from pathlib import Path
R = Path(__file__).resolve().parent; sys.path.insert(0, str(R.parent))
import win32gui, win32con, win32api, win32process
from estaca import caso as C
from estaca.geo5 import pilecpt as P, driver as G, trava
from estaca.geo5.tela import Tela
S = R / 'sessoes' / sys.argv[1]; S.mkdir(parents=True)
e = json.loads(sorted((R.parent / 'exemplos').glob('1_*.json'))[0].read_text(encoding='utf8'))
def afin(pid, m):
    h = win32api.OpenProcess(0x0600, False, pid); win32process.SetProcessAffinityMask(h, m); h.Close()
def achar(): return win32gui.FindWindow('TEnvProgressDlg', None)
def sair(h):
    def v(n):
        time.sleep(2); a = win32gui.IsWindow(h) and win32gui.IsWindowVisible(h); print('   saida', n, 'aberta' if a else 'FECHOU', flush=True); return not a
    win32gui.PostMessage(h, 0x112, 0xF060, 0)
    if v('SC_CLOSE'): return True
    win32gui.PostMessage(h, 0x10, 0, 0)
    if v('WM_CLOSE'): return True
    r = win32gui.GetWindowRect(h); win32api.SetCursorPos(((r[0]+r[2])//2+3, r[3]-25)); win32api.mouse_event(2,0,0,0,0); win32api.mouse_event(4,0,0,0,0)
    if v('mouse no Abort'): return True
    win32gui.SetWindowPos(h,0,r[0]+5,r[1]+5,0,0,5)
    return v('mover')
def lote(modo, n):
    ok = 0
    g = G.Geo5('pile_cpt')
    try:
        g.abrir(); t = Tela(g); P.ajustes(t, C.normalizar(e)); pid = win32process.GetWindowThreadProcessId(g.main.handle)[1]
        if modo == 'um': afin(pid, 4)
        for k in range(n):
            x = C.normalizar({**e, 'cpts': [{**e['cpts'][0], 'nome': f'T{k}'}]}); t0 = time.time()
            try: P.ensaios(t, x, S); ok += 1; print(modo, k, 'ok', round(time.time()-t0, 1), flush=True)
            except Exception as z:
                print(modo, k, 'CONGELOU', z, flush=True); h = achar()
                if h and sair(h):
                    time.sleep(2); print('   janelas', [(w.class_name(), w.window_text()) for w in g.janelas() if w.is_visible()], flush=True)
                    try: g.exportar_relatorio(S / f'{modo}_{k}.txt'); print('   testes no projeto', (S / f'{modo}_{k}.txt').read_text(encoding='utf-8-sig').count('Test : '), flush=True); continue
                    except Exception: traceback.print_exc()
                break
    finally: g.fechar()
    print('==', modo, ok, 'de', n, flush=True)
with trava.usar(espera=14400):
    for m in ('um', 'normal'):
        try: lote(m, 8)
        except Exception: traceback.print_exc()
