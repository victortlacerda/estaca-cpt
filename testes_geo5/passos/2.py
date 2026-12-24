def abre(rot):
    t.botao(rot).click(); time.sleep(1.5); w=t.janela(3); print('>>',rot,jan())
    if w is not None: ft('jan_'+rot.split()[0].lower()+'_'+t.aberto()[0].lower(),w); dump(w)
    return w
for k,n in ((4,'CPT'),(5,'GWT'),(6,'Profile'),(7,'Soils'),(8,'Assign'),(9,'Construction'),(10,'Geometry')):
    try:
        t.quadro('%i',k,n); print('=====',k,n); ft('q_'+n); dump()
    except Exception as e: print('ERRO',n,repr(e))
