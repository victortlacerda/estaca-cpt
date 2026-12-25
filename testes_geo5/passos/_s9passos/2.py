n={"usar":True,"nsf":5,"psf":6,"q":30,"c_desl":None}
var('neg4',negativo=n); P.cargas(t,c); t.ir('GWT + NSF'); time.sleep(.5)
for i in range(6):
    try: t.lista(t.ctrl("TEnvDropDown")[0],i); time.sleep(.6); ft(f'desl{i}'); print(i,[mostrado(x) for x in t.campos()])
    except Exception as x: print(i,repr(x)); break
    t.ir('Bearing capacity'); time.sleep(1); g.exportar_relatorio(S/f'desl{i}.txt'); t.ir('GWT + NSF'); time.sleep(.5)
