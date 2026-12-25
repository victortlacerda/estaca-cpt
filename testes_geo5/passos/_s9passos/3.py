e=copy.deepcopy(base); e['metodo']='NEN 6743'; tot=1; k=C.normalizar(e); P.ajustes(t,k)
for add in (0,3,1,5):
    if add:
        tot+=add; k['cpts']=C.normalizar({**e,'cpts':[{**copy.deepcopy(base['cpts'][0]),'nome':f'E{tot}_{i}'} for i in range(add)]})['cpts']; P.ensaios(t,k,S)
    t.ir('Bearing capacity'); time.sleep(1); t.ir('Settlement'); time.sleep(1); g.exportar_relatorio(S/f'xi_{tot}.txt'); print(tot)
