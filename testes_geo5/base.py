import json,importlib,win32gui,win32process
from estaca import caso as C, calculo as K
from estaca.geo5 import pilecpt as P
import estaca.geo5.tela as TL
def rec():
    importlib.reload(TL); importlib.reload(P); t.__class__=TL.Tela
def caso(n): 
    import glob
    return C.normalizar(json.loads(Path(sorted(glob.glob(str(R.parent/'exemplos/*.json')))[n-1]).read_text(encoding='utf8')))
c=caso(1)
def passo(f,*a):
    t0=time.time(); f(t,c,*a); print(f.__name__,round(time.time()-t0,1))
