import pathlib,puml2mmd as P,render,draw,re
B=pathlib.Path(r'C:/Users/asus/Desktop/projet jee-deeplearning/docs/01_conception/sprint2_conception_detaillee')
J=[]
G=['UC2','UC3','UC4','UC6','UC14','UC5','UC1','UC7','UC13','UC12','UC8','UC9','UC10','UC11','UC15','UC16']
for f in sorted((B/'uml').glob('uc_*.puml')):
    t,s=draw.usecase(f.read_text(encoding='utf8'),G if 'global' in f.name else (['G','C','D','E','A','A1','B','F'] if 'exam' in f.name else (['A','B','C','C2','D','E','E1','E2','E3','F','G'] if 'mask' in f.name else ['A1','A','A3','A2','C','B','D','E','F']))); J.append((t,None,s,f'out/{f.stem}.png'))
for f in sorted((B/'bpmn').glob('*.bpmn')): J.append(('',None,draw.bpmn(f),f'out/{f.stem}.png'))
render.run(J)
