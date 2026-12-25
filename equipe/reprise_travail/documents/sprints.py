import pdf,pathlib
R=pathlib.Path('C:/Users/asus/Desktop/projet jee-deeplearning/docs/01_conception')
for d,f,o,k,t,s in [('sprint1_architecture','SPRINT1_Architecture_Microservices','Sprint1_Architecture_Microservices','Sprint 1 — Taches T1.1 à T1.14'.replace('Taches','Tâches'),'Architecture microservices','Besoins, découpage en services, communications, sécurité, résilience et justification des choix'),
 ('sprint2_conception_detaillee','SPRINT2_Conception_Detaillee','Sprint2_Conception_Detaillee','Sprint 2 — Tâches T2.1 à T2.15','Conception détaillée des microservices','BPMN, cas d’utilisation, classes, séquences, modèle de données, catalogue des API et des événements')]:
    x=(R/d/(f+'.md')).read_text(encoding='utf8'); x=x[x.index('\n')+1:]
    h,hd=pdf.md(x,imgdir=R/d)
    pdf.build(pdf.cover(k,t,s)+pdf.toc(hd)+h,R/d/(o+'.pdf'),R/d,f'MedVision Smart — {k.split(" — ")[0]}')
    pdf.shots(R/d/(o+'.pdf'),f'out/_{d}.png')
