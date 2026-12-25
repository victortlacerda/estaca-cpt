import copy
base=json.loads(sorted((R.parent/'exemplos').glob('1_*.json'))[0].read_text(encoding='utf8'))
ult=copy.deepcopy(base)
def var(nome,**mud):
    """mud: chaves de topo; dicionários são fundidos. Preenche só o que mudou e exporta o relatório."""
    global c,ult
    e=copy.deepcopy(base)
    for k,v in mud.items():
        if isinstance(v,dict) and isinstance(e.get(k),dict): e[k].update(v)
        else: e[k]=v
    c=C.normalizar(e); a=ult; t0=time.time()
    try:
        if any(e.get(k)!=a.get(k) for k in('metodo','verificacao','K','k_rec','negativo')): P.ajustes(t,c)
        if e['estaca']!=a['estaca'] or e.get('h')!=a.get('h') or e['metodo']!=a['metodo'] or e.get('cpt_antes')!=a.get('cpt_antes'): P.geometria(t,c); ft('g_'+nome)
        if e['na']!=a['na'] or e.get('negativo')!=a.get('negativo'): P.agua(t,c)
        if e['carga']!=a['carga']: P.cargas(t,c)
        ult=e
        t.ir('Bearing capacity'); time.sleep(1); ft('bc_'+nome); t.ir('Settlement'); time.sleep(1); ft('se_'+nome)
        g.exportar_relatorio(S/f'v_{nome}.txt'); (S/f'v_{nome}.json').write_text(json.dumps(e,ensure_ascii=False),encoding='utf8'); print('ok',nome,round(time.time()-t0,1))
    except Exception as x: print('ERRO',nome,repr(x)); ft('erro_'+nome); raise
