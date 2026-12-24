for k,n in ((1,'Bearing capacity'),(2,'Settlement')):
    try:
        t.quadro('%a',k,n); print('=====',k,n); ft('q_'+n); dump()
    except Exception as e: print('ERRO',n,repr(e))
t.quadro('%i',7,'Soils'); w=abre('Add'); t.botao('Cancel',w).click(); time.sleep(.6)
t.quadro('%i',4,'CPT'); w=abre('Add')
print([c.window_text() for c in t.ctrl('TEnvButton',w)])
