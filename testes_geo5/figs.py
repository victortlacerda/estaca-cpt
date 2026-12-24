import sys,json; sys.path.insert(0,'.')
from pathlib import Path
from PIL import Image
from estaca import caso,calculo,croquis
c=caso.normalizar(json.load(open(sys.argv[1] if len(sys.argv)>1 else 'exemplos/exemplo_helice.json',encoding='utf8')))
r=calculo.calcular(c); d=Path('testes_geo5/ui'); f=croquis.tudo(c,r,d)
ims=[Image.open(x).convert('RGB') for x in f.values()]
W=Image.new('RGB',(2700,1900),'white'); x=y=0
for i,m in enumerate(ims):
    m.thumbnail((890,940)); W.paste(m,((i%3)*900,(i//3)*950))
W.save(d/'folha.png')
