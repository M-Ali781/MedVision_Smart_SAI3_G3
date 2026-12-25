import tex2html as T,pdf,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parents[3]/'docs'/'02_livrables'/'rapport'
t=T.Tex(R); ra=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'resultats_auto.tex'; t.load(ra.read_text(encoding='utf8'))
def rd(p): 
    f=R/(p+'.tex'); return f.read_text(encoding='utf8') if f.exists() else f'[[{p}]]'
def inc(x): return re.sub(r'\\input\{([^}]*)\}',lambda m:inc(rd(m[1])),x)
m=inc(rd('main')); t.mac['encadrants']=r'Pr.~LACHGAR et Pr.~OUDGHIRI'
b=m[m.index(r'\chapter*{Remerciements}'):m.index(r'\end{document}')]
ab=b[b.index(r'\chapter*{Liste des abr'):b.index(r'\cleardoublepage')]
pre=b[:b.index(r'\tableofcontents')]; body=b[b.index(r'\chapter*{Introduction'):b.index(r'\printbibliography')]; ann=b[b.index(r'\appendix'):]
h0=t.convert(pre); h1=t.convert(ab); n0=len(t.toc); h2=t.convert(body); bib=t.bib(R/'references.bib'); t.toc.append((1,'bib','Bibliographie')); h3=t.convert(ann)
toc='<h1>Table des matières</h1><div class=tc>'+''.join(f'<a class=l{l} href="#{i}">{x}</a>' for l,i,x in t.toc)+'</div>'
h=t.finish(h0+toc+h1+h2+f'<h1 id=bib>Bibliographie</h1>{bib}'+h3); h=t.kat(h)
CSS="""@page{margin:22mm 21mm 20mm}@page:first{margin:0}.cover h1{break-before:auto!important;border:0!important;padding:0!important}td,th{text-align:left}body{font-size:10.6pt;line-height:1.56}p{text-align:justify;hyphens:auto}h1{font-size:21pt;break-before:page;margin:0 0 16pt;padding-bottom:7pt;border-bottom:2pt solid #2B6C85}h1 small{display:block;font-size:11pt;color:#2B6C85;font-weight:600;margin-bottom:3pt}h2{border:0;font-size:14.5pt;margin:18pt 0 7pt;padding:0}b.par{color:#16374A}
figure{margin:11pt 0 14pt;break-inside:avoid}figure.tab figcaption{margin-bottom:4pt}figure.tab table{width:auto;margin:0 auto}figure.tab table.full{width:100%}td,th{border-left:0;border-right:0}td.c,th.c{text-align:center}.eq{display:flex;justify-content:center;position:relative;margin:9pt 0}.en{position:absolute;right:0}.md math{font-size:1.1em}
.bib{font-size:9.2pt}.bib li{margin:4pt 0}.tc a{display:block;color:#1d2b33}.tc .l1{font-weight:600;margin-top:7pt}.tc .l2{padding-left:15pt;font-size:9.8pt}figure img{max-height:198mm}.noimg{background:#fdd;padding:20pt}"""
cov=pdf.cover('Projet de fin de module — Deep Learning et JEE','MedVision Smart','Segmentation de lésions sur échographies mammaires : comparaison de U-Net et U-Net++ et plateforme microservices avec contrôle humain','Année universitaire 2026–2027')
pdf.build(cov+h,R/'Rapport_MedVision_Smart.pdf',R,'MedVision Smart — Rapport de projet',CSS)
print('NON TRAITÉ',sorted(t.miss))
