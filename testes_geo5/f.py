import sys; from PIL import Image
S,out,*ns=sys.argv[1:]
W=Image.new('RGB',(1390,560*len(ns)),'white')
for i,n in enumerate(ns):
    try: W.paste(Image.open(f'{S}/{n}.png').crop((0,100,1390,660) if not n.startswith('w') else (0,0,1390,560)),(0,560*i))
    except Exception as e: print(n,e)
W.save(out)
