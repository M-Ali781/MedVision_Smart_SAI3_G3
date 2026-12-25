"""Article IEEE (LaTeX) -> PDF deux colonnes via Edge. python article.py <dossier_article> <sortie.pdf>"""
import tex2html as T, pdf, pathlib, re, sys
R=pathlib.Path(sys.argv[1]).resolve(); OUT=pathlib.Path(sys.argv[2]).resolve()
t=T.Tex(R,lang='en',chapters=False,roman=True)
for f in [x for x in ('results_steps_en.tex','results_controlled_en.tex') if (R/x).exists()]: t.load((R/f).read_text(encoding='utf8').replace('$-$','−'))
def inc(x): return re.sub(r'\\input\{([^}]*)\}',lambda m:inc((R/(m[1]+'.tex')).read_text(encoding='utf8')) if not m[1].endswith('.tex') else '',x)
m=re.sub(r'(?<!\\)%.*','',(R/'article.tex').read_text(encoding='utf8')); m=inc(m); m=re.sub(r'(?<!\\)%.*','',m)
title,_=t.arg(m,m.index(r'\title')+6)
b=m[m.index(r'\maketitle')+10:m.index(r'\bibliographystyle')]
a0,a1=b.index(r'\begin{abstract}'),b.index(r'\end{IEEEkeywords}')+len(r'\end{IEEEkeywords}')
ab=t.convert(b[a0:a1]); body=t.convert(b[a1:]); bib=t.bib(R/'references.bib')
h=t.finish(f'<header><h1>{title}</h1><div class=au>Nouha El Behja, Mohamed Hamza Ibntalib, Ali Mahraoui</div><div class=af>Computer Science and Networks Engineering (IIR)<br>École Marocaine des Sciences de l’Ingénieur (EMSI), Morocco</div></header><main>{ab}{body}<h2 class=ref>References</h2>{bib}</main>')
h=re.sub(r'(<b>TABLE [IVX]+</b>)\. ',r'\1',h)
h=t.kat(h)
CSS="""@page{size:A4;margin:18mm 15mm 19mm}@page:first{margin:18mm 15mm 19mm}
body{font:9.6pt/1.27 'Times New Roman',Times,serif;color:#000}header{text-align:center;margin-bottom:14pt}header h1{font-size:21pt;font-weight:400;color:#000;line-height:1.16;margin:0 0 10pt}.au{font-size:11pt}.af{font-size:9.6pt;font-style:italic;margin-top:2pt}
main{column-count:2;column-gap:6.5mm;text-align:justify;hyphens:auto}p{margin:0;text-indent:1em;orphans:2;widows:2}h2,h3{color:#000;border:0;padding:0}
h2{font-size:9.8pt;font-weight:400;text-align:center;font-variant:small-caps;letter-spacing:.2pt;margin:10pt 0 5pt}h3{font-size:9.8pt;font-weight:400;font-style:italic;margin:7pt 0 3pt;text-align:left}h2+p,h3+p{text-indent:1em}
.abs{font-size:8.8pt;margin-bottom:6pt;font-weight:700}.abs b{font-weight:700}
ul,ol{margin:3pt 0 4pt;padding-left:13pt}li{margin:1pt 0}
figure{margin:7pt 0 9pt;break-inside:avoid;text-align:center}figcaption{break-before:avoid}figure.wide{column-span:all;margin:10pt 0}figcaption{font-size:7.9pt;line-height:1.22;color:#000;text-align:justify;margin:4pt 0 0}figcaption b{font-weight:400}
figure.tab figcaption{text-align:center;margin:0 0 3pt}figure.tab figcaption b{display:block;font-size:8pt}figure p{text-indent:0}
table{width:auto;margin:0 auto;font-size:7.9pt;line-height:1.28;border-top:.9pt solid #000;border-bottom:.9pt solid #000}figure.tab:not(.wide) table{width:100%;font-size:7.5pt}th,td{border:0;padding:1.3pt 4pt;text-align:left;background:none;color:#000;white-space:nowrap}th{font-weight:400;border-bottom:.6pt solid #000;white-space:normal;vertical-align:bottom}td.c,th.c{text-align:center}
figure.tab:not(.wide) td,figure.tab:not(.wide) th{padding:1.2pt 2.2pt}
.eq{display:flex;justify-content:center;position:relative;margin:5pt 0}.en{position:absolute;right:0}a{color:#000}.bib{font-size:7.8pt;line-height:1.2;padding-left:17pt;list-style:none;counter-reset:b;text-align:left}.bib li{counter-increment:b;position:relative;margin:1.6pt 0;break-inside:avoid;overflow-wrap:anywhere}.bib li:before{content:'['counter(b)']';position:absolute;left:-18pt}
figure img{max-height:none}"""
t2=re.sub('<.*?>','',title)
pdf.build(h,OUT,R,t2,CSS,footer=False)
print('NON TRAITÉ',sorted(t.miss))
