import pathlib,puml2mmd as P,render
B=pathlib.Path(r'C:/Users/asus/Desktop/projet jee-deeplearning/docs/01_conception/sprint2_conception_detaillee/uml')
J=[]
for f in sorted(B.glob('seq_*.puml')): t,s=P.seq_fix(f.read_text(encoding='utf8')); J.append((t,s,None,f'out/{f.stem}.png'))
for f in sorted(B.glob('classes_*.puml')): t,s=P.cls(f.read_text(encoding='utf8')); J.append((t,s,None,f'out/{f.stem}.png'))
render.run(J)
