import sys,glob; sys.path.insert(0,'..')
from estaca.geo5 import pilecpt as P
for f in sorted(glob.glob('sessoes/s7/cu_*_1.7_*.txt')+glob.glob('sessoes/s8/cu_*.txt')):
    r=P.ler_relatorio(open(f,encoding='utf-8-sig').read()); n=len(r['ensaios']); Rs=sum(x['Rs'] for x in r['ensaios'])/n; Rb=sum(x['Rb'] for x in r['ensaios'])/n
    print(f.split('cu_')[1][:-4],'Fs/Rs',round(100*r['Fs']/Rs,2),'w',r['w_ponta'],'| Fb/Rb',round(100*r['Fb']/Rb,2),'%D',round(r['w_ponta']/17,3),'wel',r['w_el'],round(r['Fb']),round(r['Fs']),'R',round(Rs),round(Rb))
