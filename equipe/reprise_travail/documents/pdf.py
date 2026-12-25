"""html(body, titre...) -> PDF via Edge. Markdown via markdown-it."""
import re,pathlib,html as H
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
TEAM='Nouha El Behja · Mohamed Hamza Ibntalib · Ali Mahraoui'
CSS="""
@page{size:A4;margin:20mm 17mm 18mm}@page land{size:A4 landscape;margin:12mm 12mm 14mm}@page:first{margin:0}
*{box-sizing:border-box}body{font:10pt/1.5 'Segoe UI',Arial,sans-serif;color:#1d2b33;margin:0}
h1,h2,h3,h4{color:#16374A;line-height:1.25;break-after:avoid}h1{font-size:19pt}h2{font-size:15pt;margin:22pt 0 8pt;padding-bottom:4pt;border-bottom:1.5pt solid #2B6C85}h3{font-size:12pt;margin:15pt 0 6pt}
p{margin:0 0 7pt}ul,ol{margin:0 0 8pt;padding-left:17pt}li{margin:2pt 0}
table{border-collapse:collapse;width:100%;margin:6pt 0 12pt;font-size:8.6pt;line-height:1.38}th{background:#E6F1F5;color:#16374A;text-align:left}th,td{border:.6pt solid #B9CBD3;padding:3.5pt 5pt;vertical-align:top;overflow-wrap:break-word}tr{break-inside:avoid}thead{display:table-header-group}
code{font:8.4pt Consolas,monospace;background:#F0F4F6;padding:0 2pt;border-radius:2pt}pre{background:#F5F8F9;border:.6pt solid #D3DFE4;border-radius:4pt;padding:7pt 9pt;font-size:8pt;line-height:1.4;white-space:pre-wrap;break-inside:avoid}pre code{background:none;padding:0;font-size:7.9pt}
blockquote{margin:0 0 10pt;padding:5pt 10pt;border-left:3pt solid #2B6C85;background:#F3F8FA}blockquote p{margin:0}
hr{display:none}li.ok{list-style:'✔  '}a{color:#1F5F7A;text-decoration:none}
figure{margin:8pt 0 12pt;text-align:center;break-inside:avoid}figure img{max-width:100%;max-height:205mm}figcaption{font-size:8.8pt;color:#445A64;margin-top:4pt}
section.land{page:land;break-before:page;break-after:page}section.land h2,section.land h3{margin-top:0}section.land table{font-size:7.8pt}section.land td,section.land th{padding:2pt 5pt}figure.land{margin:4pt 0 0}figure[data-b] img{max-height:84mm!important}figure.land img{max-width:271mm;max-height:145mm}
.cover{height:297mm;padding:34mm 22mm 24mm;display:flex;flex-direction:column;break-after:page;background:linear-gradient(#16374A 0 9mm,#fff 9mm)}
.cover .org{font-size:11pt;color:#445A64}.cover .k{margin-top:46mm;font-size:12pt;color:#2B6C85;font-weight:600}.cover h1{font-size:30pt;margin:4mm 0 3mm;break-after:auto}.cover .s{font-size:14pt;color:#445A64;max-width:150mm}
.cover .m{margin-top:auto;font-size:10.5pt;line-height:1.7}.cover .m b{display:inline-block;width:34mm;color:#16374A}
.toc{break-after:page}.toc a{display:flex;gap:6pt;padding:2.6pt 0;border-bottom:.4pt dotted #C5D3D9;color:#1d2b33}.toc a.h3{padding-left:14pt;font-size:9pt;color:#445A64}
"""
def slug(t): return re.sub(r'[^a-z0-9]+','-',re.sub('<.*?>','',t).lower())
def md(text,land=1.9,imgdir=None):
    from PIL import Image
    h=MarkdownIt('commonmark',{'html':True}).enable(['table','strikethrough']).render(text)
    heads=[]; seen={}
    def hd(m):
        s=slug(m[2]); seen[s]=seen.get(s,0)+1; s+=f'-{seen[s]}'; heads.append((m[1],s,re.sub('<.*?>','',m[2]))); return f'<h{m[1]} id="{s}">{m[2]}</h{m[1]}>'
    h=re.sub(r'<h([23])>(.*?)</h\1>',hd,h)
    n=[0]
    def im(m):
        src,alt=m[1],m[2]; w,hh=Image.open(pathlib.Path(imgdir)/src).size; n[0]+=1
        return f'<figure class="{"land" if w/hh>land else ""}"{" data-b" if "BPMN" in alt else ""}><img src="{src}"><figcaption>Figure {n[0]} — {alt}</figcaption></figure>'
    h=re.sub(r'<p><img src="(.*?)" alt="(.*?)"\s*/?></p>',im,h)
    B=r'(?:<h[23][^>]*>(?:(?!</h[23]>).)*</h[23]>\s*|<p>(?:(?!</p>).){0,330}</p>\s*)'
    h=re.sub(rf'((?:{B}){{0,3}})(<figure class="land"[^>]*>.*?</figure>)',r'<section class="land">\1\2</section>',h,flags=re.S)
    h=re.sub(r'(<figure class="land"[^>]*>(?:(?!</figure>).)*BPMN(?:(?!</figure>).)*</figure>)</section>\s*(<table>.*?</table>)',r'\1\2</section>',h,flags=re.S)
    def wb(m): return '<code>'+re.sub(r'(?<=[a-z0-9}])([/._?=,-])(?=[A-Za-z{])|(?<=[a-z])(?=[A-Z])',lambda k:(k[1] or '')+'<wbr>',m[1])+'</code>'
    parts=re.split(r'(<table>.*?</table>)',h,flags=re.S); h=''.join(re.sub(r'<code>(.*?)</code>',wb,p) if p.startswith('<table') else p for p in parts)
    h=h.replace('<li>[x] ','<li class="ok">')
    h=re.sub(r'<a href="(?!http)[^"]*">(.*?)</a>',r'\1',h)
    return h,heads
def toc(heads,lv=('2',)): return '<div class="toc"><h2 style="margin-top:0">Sommaire</h2>'+''.join(f'<a class="h{l}" href="#{s}">{t}</a>' for l,s,t in heads if l in lv)+'</div>'
def cover(k,t,s,date='Décembre 2026',extra=''):
    return f'<section class="cover"><div class="org">École Marocaine des Sciences de l’Ingénieur (EMSI)<br>Ingénierie Informatique et Réseaux</div><div class="k">{k}</div><h1>{t}</h1><div class="s">{s}</div><div class="m"><div><b>Projet</b>MedVision Smart, sujet SAI-3, groupe G3</div><div><b>Équipe</b>{TEAM}</div><div><b>Encadrement</b>Pr. LACHGAR, Pr. OUDGHIRI</div>{extra}<div><b>Date</b>{date}</div></div></section>'
def build(body,out,base,title,css='',footer=True):
    base=pathlib.Path(base).resolve(); tmp=base/'_tmp_pdf.html'
    tmp.write_text(f'<!doctype html><html lang="fr"><meta charset="utf8"><title>{H.escape(title)}</title><style>{CSS}{css}</style><body>{body}',encoding='utf8')
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(channel='msedge'); pg=b.new_page(); pg.goto(tmp.as_uri()); pg.wait_for_load_state('networkidle')
            pg.pdf(path=str(out),prefer_css_page_size=True,print_background=True,display_header_footer=footer,header_template='<span></span>',footer_template=f'<div style="font:7.5pt Segoe UI;color:#6b7f88;width:100%;padding:0 17mm;display:flex;justify-content:space-between"><span>{H.escape(title)}</span><span class="pageNumber"></span></div>'); b.close()
    finally: tmp.unlink(missing_ok=True)
    import pymupdf as fitz; print(out,fitz.open(out).page_count,'pages')
def shots(pdf,prefix,pages=None,dpi=60,cols=5):
    import pymupdf as fitz; from PIL import Image
    d=fitz.open(pdf); ims=[]
    for i in (pages or range(d.page_count)):
        q=d[i].get_pixmap(dpi=dpi); ims.append(Image.frombytes('RGB',(q.width,q.height),q.samples))
    W=max(i.width for i in ims)+8; Hh=max(i.height for i in ims)+8; r=-(-len(ims)//cols); S=Image.new('RGB',(W*cols,Hh*r),'#888')
    for k,i in enumerate(ims): S.paste(i,(k%cols*W+4,k//cols*Hh+4))
    S.save(prefix)
