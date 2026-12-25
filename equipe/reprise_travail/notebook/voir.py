import nbformat,base64,io,sys,re
from PIL import Image
nb=nbformat.read(sys.argv[1],4); I=[]
for k,c in enumerate(nb.cells):
    for o in c.get('outputs',[]):
        d=o.get('data',{})
        if 'image/png' in d: I.append((k,Image.open(io.BytesIO(base64.b64decode(d['image/png']))).convert('RGB')))
W=1100; cols=[[],[]]; h=[0,0]
for k,i in I:
    i=i.resize((W,int(i.height*W/i.width))) if i.width>W else i; j=h.index(min(h)); cols[j].append((h[j],i)); h[j]+=i.height+12
S=Image.new('RGB',(2*W+20,max(h)),'white')
for j in (0,1):
    for y,i in cols[j]: S.paste(i,(j*(W+20),y))
S.save(sys.argv[2]); print(S.size,len(I))
