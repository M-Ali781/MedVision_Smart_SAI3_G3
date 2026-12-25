"""Une description -> PPTX (python-pptx, objets natifs) + PDF (Edge)."""
import html,pathlib,re
from pptx import Presentation
from pptx.util import Inches,Pt,Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE,XL_LABEL_POSITION
from PIL import Image
NAVY,INK,MUT,ORA,GRN,PAL,WHT,LINE='16374A','1D2B33','56707D','C86A10','2E7D4F','E9F1F4','FFFFFF','C5D3D9'
F='Segoe UI'
class Deck:
    def __init__(s): s.S=[]
    def slide(s,title,dark=False,notes='',kind='c'): s.S.append(dict(t=title,d=dark,n=notes,e=[],k=kind)); return s
    def add(s,**k): s.S[-1]['e'].append(k); return s
    def text(s,x,y,w,h,t,size=16,color=None,bold=False,align='l',fill=None,va='t',bullets=False,gap=6,pad=0): return s.add(k='text',x=x,y=y,w=w,h=h,t=t,size=size,color=color,bold=bold,align=align,fill=fill,va=va,bullets=bullets,gap=gap,pad=pad)
    def img(s,x,y,w,h,p,alt=''):
        W,H=Image.open(p).size; r=min(w/W,h/H); a,b=W*r,H*r; return s.add(k='img',x=x+(w-a)/2,y=y+(h-b)/2,w=a,h=b,p=str(p),alt=alt)
    def table(s,x,y,w,rows,cw,size=13,rh=.42,hl=()): return s.add(k='table',x=x,y=y,w=w,h=rh*len(rows),rows=rows,cw=cw,size=size,rh=rh,hl=hl)
    def bars(s,x,y,w,h,cats,vals,colors,fmt='0.000',title=''): return s.add(k='bars',x=x,y=y,w=w,h=h,cats=cats,vals=vals,colors=colors,fmt=fmt,title=title)
    def arrow(s,x,y,w,h=.3,color=MUT): return s.add(k='arrow',x=x,y=y,w=w,h=h,color=color)
    @staticmethod
    def runs(t): return [(p[2:-2],True) if p.startswith('**') else (p,False) for p in re.split(r'(\*\*.+?\*\*)',t) if p]
    # ---------- PPTX
    def pptx(s,out,title):
        P=Presentation(); P.slide_width,P.slide_height=Inches(13.333),Inches(7.5); P.core_properties.title=title; P.core_properties.author='Nouha El Behja, Mohamed Hamza Ibntalib, Ali Mahraoui'
        from lxml import etree
        th=next(r.target_part for r in P.slide_masters[0].part.rels.values() if r.reltype.endswith('/theme')); x=etree.fromstring(th.blob); A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
        for f in x.iter(A+'majorFont',A+'minorFont'): f.find(A+'latin').set('typeface',F)
        for n,c in dict(dk2=NAVY,accent1=NAVY,accent2=ORA,accent3=GRN,accent4='6B4E9B',accent5='5E6E76',accent6='B23A55').items():
            e=x.find('.//'+A+'clrScheme/'+A+n); e.clear(); etree.SubElement(e,A+'srgbClr').set('val',c)
        th._blob=etree.tostring(x,xml_declaration=True,encoding='UTF-8',standalone=True)
        lay=P.slide_layouts[5]
        for ph in list(lay.placeholders):
            if ph.placeholder_format.type==1 or ph.placeholder_format.idx==0: ph.left,ph.top,ph.width,ph.height=Inches(.6),Inches(.42),Inches(12.1),Inches(.95)
            else: ph._element.getparent().remove(ph._element)
        for i,q in enumerate(s.S):
            sl=P.slides.add_slide(lay); bg=sl.background.fill; bg.solid(); bg.fore_color.rgb=RGBColor.from_string(NAVY if q['d'] else WHT)
            t=sl.shapes.title
            if q['k']=='title': t.left,t.top,t.width,t.height=Inches(.9),Inches(2.1),Inches(11.5),Inches(1.2)
            tf=t.text_frame; tf.word_wrap=True; tf.margin_left=tf.margin_right=0; tf.vertical_anchor=MSO_ANCHOR.MIDDLE; tf.text=q['t']; p=tf.paragraphs[0]; p.alignment=PP_ALIGN.LEFT; r=p.runs[0].font; r.size=Pt(54 if q['k']=='title' else 28); r.bold=True; r.color.rgb=RGBColor.from_string(WHT if q['d'] else NAVY)
            for e in q['e']: s._px(sl,e,q['d'])
            if q['k']!='title':
                b=sl.shapes.add_textbox(Inches(12.1),Inches(7.02),Inches(.7),Inches(.3)); p=b.text_frame.paragraphs[0]; p.alignment=PP_ALIGN.RIGHT; r=p.add_run(); r.text=str(i+1); r.font.size=Pt(10); r.font.color.rgb=RGBColor.from_string('B9CBD3' if q['d'] else MUT)
            if q['n']: sl.notes_slide.notes_text_frame.text=q['n']
        P.save(out)
    def _px(s,sl,e,dark):
        I=Inches; x,y,w,h=(I(e[k]) for k in 'xywh'); rgb=RGBColor.from_string
        if e['k']=='text':
            if e['fill']:
                b=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,x,y,w,h); b.adjustments[0]=min(.08/min(e['w'],e['h']),.5); b.fill.solid(); b.fill.fore_color.rgb=rgb(e['fill']); b.line.fill.background(); b.shadow.inherit=False
            else: b=sl.shapes.add_textbox(x,y,w,h)
            tf=b.text_frame; tf.word_wrap=True; tf.margin_left=tf.margin_right=I(e['pad']); tf.margin_top=tf.margin_bottom=I(e['pad']*.6); tf.vertical_anchor={'t':MSO_ANCHOR.TOP,'m':MSO_ANCHOR.MIDDLE,'b':MSO_ANCHOR.BOTTOM}[e['va']]
            for i,l in enumerate(e['t'].split('\n')):
                p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.alignment={'l':PP_ALIGN.LEFT,'c':PP_ALIGN.CENTER,'r':PP_ALIGN.RIGHT}[e['align']]; p.space_after=Pt(e['gap'])
                if e['bullets']:
                    pp=p._p.get_or_add_pPr(); pp.set('marL','228600'); pp.set('indent','-228600'); from lxml import etree; bu=etree.SubElement(pp,'{http://schemas.openxmlformats.org/drawingml/2006/main}buChar'); bu.set('char','•')
                for tx,bo in s.runs(l):
                    r=p.add_run(); r.text=tx; r.font.size=Pt(e['size']); r.font.bold=bo or e['bold']; r.font.color.rgb=rgb(e['color'] or (WHT if dark else INK))
        elif e['k']=='img':
            q=sl.shapes.add_picture(e['p'],x,y,w,h); q._element.nvPicPr.cNvPr.set('descr',e['alt'])
        elif e['k']=='arrow':
            b=sl.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,x,y,w,h); b.fill.solid(); b.fill.fore_color.rgb=rgb(e['color']); b.line.fill.background(); b.shadow.inherit=False
        elif e['k']=='table':
            R=e['rows']; t=sl.shapes.add_table(len(R),len(R[0]),x,y,w,h).table; tot=sum(e['cw'])
            tp=t._tbl.tblPr; tp.set('bandRow','0')
            for j,c in enumerate(e['cw']): t.columns[j].width=int(w*c/tot)
            for i,row in enumerate(R):
                t.rows[i].height=I(e['rh'])
                for j,v in enumerate(row):
                    c=t.cell(i,j); c.fill.solid(); c.fill.fore_color.rgb=rgb(NAVY if i==0 else ('FBE9D7' if i in e['hl'] else WHT if i%2 else 'F5F8F9')); c.margin_top=c.margin_bottom=I(.03); c.margin_left=c.margin_right=I(.09); c.vertical_anchor=MSO_ANCHOR.MIDDLE
                    p=c.text_frame.paragraphs[0]; p.alignment=PP_ALIGN.LEFT if j==0 else PP_ALIGN.CENTER
                    for tx,bo in s.runs(str(v)): r=p.add_run(); r.text=tx; r.font.size=Pt(e['size']); r.font.bold=bo or i==0 ; r.font.color.rgb=rgb(WHT if i==0 else INK)
        elif e['k']=='bars':
            d=CategoryChartData(); d.categories=e['cats']; d.add_series(e['title'],e['vals']); c=sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,x,y,w,h,d).chart; c.has_legend=False; c.has_title=False
            c.font.size=Pt(14); c.font.color.rgb=rgb(INK); pl=c.plots[0]; pl.gap_width=45; pl.has_data_labels=True; dl=pl.data_labels; dl.number_format=e['fmt']; dl.number_format_is_linked=False; dl.position=XL_LABEL_POSITION.OUTSIDE_END; dl.font.size=Pt(14); dl.font.bold=True
            c.category_axis.reverse_order=True; c.category_axis.format.line.color.rgb=rgb(LINE); c.category_axis.has_major_gridlines=False; c.value_axis.visible=False; c.value_axis.has_major_gridlines=False; c.value_axis.minimum_scale=0; c.value_axis.maximum_scale=max(e['vals'])*1.18
            for i,k in enumerate(e['colors']): f=pl.series[0].points[i].format.fill; f.solid(); f.fore_color.rgb=rgb(k)
    # ---------- HTML/PDF
    def pdf(s,out,title):
        esc=html.escape; H=[]
        rt=lambda t:''.join(f'<b>{esc(a)}</b>' if b else esc(a) for a,b in s.runs(t))
        for i,q in enumerate(s.S):
            fg=WHT if q['d'] else INK; o=f'<section style="background:#{NAVY if q["d"] else WHT};color:#{fg}">'
            b=(.9,2.1,11.5,1.2,54) if q['k']=='title' else (.6,.42,12.1,.95,28)
            o+=f'<div class=b style="left:{b[0]}in;top:{b[1]}in;width:{b[2]}in;height:{b[3]}in;font-size:{b[4]}pt;font-weight:700;justify-content:center;line-height:1.15;color:#{WHT if q["d"] else NAVY}"><div>{esc(q["t"])}</div></div>'
            for e in q['e']:
                P=f'left:{e["x"]}in;top:{e["y"]}in;width:{e["w"]}in;height:{e["h"]}in;'
                if e['k']=='text':
                    ls=e['t'].split('\n'); al={'l':'left','c':'center','r':'right'}[e['align']]; ju={'t':'flex-start','m':'center','b':'flex-end'}[e['va']]
                    o+=f'<div class="b t" style="{P}justify-content:{ju};padding:{e["pad"]*.6}in {e["pad"]}in;font-size:{e["size"]}pt;text-align:{al};color:#{e["color"] or fg};{"font-weight:700;" if e["bold"] else ""}{"background:#"+e["fill"]+";border-radius:.08in;" if e["fill"] else ""}">'+''.join(f'<div class="{"bu" if e["bullets"] else ""}" style="margin-bottom:{e["gap"]}pt">{rt(l) or "&nbsp;"}</div>' for l in ls)+'</div>'
                elif e['k']=='img': o+=f'<img class=b style="{P}" src="{pathlib.Path(e["p"]).resolve().as_uri()}">'
                elif e['k']=='arrow': o+=f'<svg class=b style="{P}" viewBox="0 0 100 40" preserveAspectRatio="none"><path d="M0 10H70V0L100 20L70 40V30H0z" fill="#{e["color"]}"/></svg>'
                elif e['k']=='table':
                    t=sum(e['cw']); o+=f'<table class=b style="left:{e["x"]}in;top:{e["y"]}in;width:{e["w"]}in;font-size:{e["size"]}pt">'
                    for r,row in enumerate(e['rows']): o+=f'<tr style="height:{e["rh"]}in;background:#{NAVY if r==0 else "FBE9D7" if r in e["hl"] else WHT if r%2 else "F5F8F9"};color:#{WHT if r==0 else INK};{"font-weight:700" if r==0 else ""}">'+''.join(f'<td style="width:{100*c/t}%;text-align:{"left" if j==0 else "center"}">{rt(str(v))}</td>' for j,(v,c) in enumerate(zip(row,e['cw'])))+'</tr>'
                    o+='</table>'
                elif e['k']=='bars':
                    n=len(e['cats']); rh=e['h']/n; lw=1.75; mx=max(e['vals'])*1.18; nd=len(e['fmt'].split('.')[1]) if '.' in e['fmt'] else 0
                    for k,(c,v,col) in enumerate(zip(e['cats'],e['vals'],e['colors'])):
                        yy=e['y']+k*rh; W=(e['w']-lw)*v/mx
                        o+=f'<div class="b" style="left:{e["x"]}in;top:{yy}in;width:{lw-.12}in;height:{rh}in;justify-content:center;font-size:14pt;text-align:right">{esc(c)}</div><div class=b style="left:{e["x"]+lw}in;top:{yy+rh*.16}in;width:{W}in;height:{rh*.68}in;background:#{col}"></div><div class=b style="left:{e["x"]+lw+W+.08}in;top:{yy}in;width:1in;height:{rh}in;justify-content:center;font-size:14pt;font-weight:700">{v:.{nd}f}</div>'.replace(f'{v:.{nd}f}</div>',f'{v:.{nd}f}'.replace('.',',')+'</div>')
            if q['k']!='title': o+=f'<div class=b style="left:12.1in;top:7.02in;width:.7in;height:.3in;font-size:10pt;text-align:right;color:#{"B9CBD3" if q["d"] else MUT}">{i+1}</div>'
            H.append(o+'</section>')
        css="@page{size:13.333in 7.5in;margin:0}*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI'}section{position:relative;width:13.333in;height:7.5in;overflow:hidden;break-after:page}.b{position:absolute;display:flex;flex-direction:column}img.b{display:block}table.b{display:table;border-collapse:collapse;table-layout:fixed}td{padding:.03in .09in;line-height:1.2}.t{line-height:1.22}.bu{padding-left:.25in;position:relative}.bu:before{content:'•';position:absolute;left:0}"
        p=pathlib.Path(out).with_name('_d.html'); p.write_text(f'<!doctype html><meta charset=utf8><title>{esc(title)}</title><style>{css}</style>'+''.join(H),encoding='utf8')
        from playwright.sync_api import sync_playwright
        with sync_playwright() as w:
            b=w.chromium.launch(channel='msedge'); g=b.new_page(viewport={'width':1280,'height':720}); g.goto(p.as_uri()); g.wait_for_load_state('networkidle')
            ov=g.evaluate("()=>[...document.querySelectorAll('.t,section>div.b:first-child')].filter(e=>e.scrollHeight>e.clientHeight+3||e.scrollWidth>e.clientWidth+3).map(e=>e.innerText.slice(0,60)+' '+e.scrollHeight+'>'+e.clientHeight)")
            g.pdf(path=str(out),prefer_css_page_size=True,print_background=True); b.close()
        p.unlink(); print(out,len(s.S),'diapos ; débordements :',ov)
