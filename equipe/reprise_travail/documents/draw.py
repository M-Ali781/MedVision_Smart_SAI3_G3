import re,html,math,xml.etree.ElementTree as ET
F="font-family='Segoe UI, Arial'"
def esc(s): return html.escape(s)
def text(x,y,s,size=14,anchor='middle',color='#16374A',weight=400,lh=1.22,italic=False):
    L=s.split('\n'); y0=y-(len(L)-1)*size*lh/2+size*.35
    return ''.join(f"<text x='{x}' y='{y0+i*size*lh:.1f}' {F} font-size='{size}' text-anchor='{anchor}' fill='{color}' font-weight='{weight}' {'font-style=italic' if italic else ''}>{esc(l)}</text>" for i,l in enumerate(L))
def svg(w,h,b): return f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'><defs><marker id='mk_a' viewBox='0 0 10 10' refX='9.5' refY='5' markerWidth='9' markerHeight='9' orient='auto-start-reverse'><path d='M0 0L10 5L0 10z' fill='#3A5663'/></marker><marker id='mk_o' viewBox='0 0 10 10' refX='9.5' refY='5' markerWidth='10' markerHeight='10' orient='auto-start-reverse'><path d='M0 0L10 5L0 10' fill='none' stroke='#3A5663' stroke-width='1.4'/></marker><marker id='mk_g' viewBox='0 0 12 12' refX='11' refY='6' markerWidth='13' markerHeight='13' orient='auto-start-reverse'><path d='M1 1L11 6L1 11z' fill='#fff' stroke='#3A5663'/></marker></defs>{b}</svg>"
def wrap(s,n):
    out=[]; cur=''
    for w in s.split():
        if len(cur)+len(w)+1>n and cur: out.append(cur); cur=w
        else: cur=(cur+' '+w).strip()
    return '\n'.join(out+[cur])
def usecase(t,order=None,right=()):
    title=re.search(r'^title (.*)$',t,re.M)[1]; box=re.search(r'^rectangle "([^"]+)"',t,re.M)[1]
    actors=[(i,n.replace('\\n','\n'),bool(s)) for n,i,s in re.findall(r'^actor "([^"]+)" as (\w+)( <<système>>)?',t,re.M)]
    ucs=[(i,n.replace('\\n','\n')) for n,i in re.findall(r'usecase "([^"]+)" as (\w+)',t)]
    if order: ucs=[(i,dict(ucs)[i]) for i in order]
    links=re.findall(r'^(\w+) --> (\w+)$',t,re.M); rel=re.findall(r'^(\w+) (\.\.>|<\.\.|--\|>) (\w+)(?: : (.*))?$',t,re.M)
    ids=[a for a,_,_ in actors]
    rx,ry,step=142,27,84; X=520; top=70; H=top+step*len(ucs)+30
    pos={i:(X,top+step*k+step/2) for k,(i,_) in enumerate(ucs)}
    R=[a for a in actors if a[2]]; L=[a for a in actors if not a[2]]
    def bary(a): v=[pos[x if y==a else y][1] for x,y in links if a in(x,y)]; return sum(v)/len(v) if v else H/2
    ap={}
    for side,x in((L,70),(R,X+rx+330)):
        side=sorted(side,key=lambda a:bary(a[0])); ys=[bary(a[0]) for a in side]; gap=130
        for k in range(1,len(ys)): ys[k]=max(ys[k],ys[k-1]+gap)
        over=max(0,(ys[-1]+75-H) if ys else 0); ys=[max(70+k*gap,y-over) for k,y in enumerate(ys)]
        for a,y in zip(side,ys): ap[a[0]]=(x,y)
    b=f"<rect x='{X-rx-60}' y='12' width='{2*rx+240}' height='{H-20}' rx='6' fill='#F7FBFC' stroke='#2B6C85' stroke-width='1.6'/>"+text(X+60,38,box,16,weight=600)
    for x,y in links:
        a,u=(x,y) if x in ap else (y,x); (ax,ay),(ux,uy)=ap[a],pos[u]; s=1 if ax<ux else -1
        b+=f"<line x1='{ax+s*26}' y1='{ay}' x2='{ux-s*rx}' y2='{uy}' stroke='#6A8794' stroke-width='1.2'/>"
    lanes={}; n=0
    for a,k,c,lab in rel:
        if k=='<..': a,c=c,a
        (x1,y1),(x2,y2)=pos[a],pos[c]; kind='g' if k=='--|>' else 'o'; d='' if kind=='g' else "stroke-dasharray='6 4'"
        lab=lab.replace('<<','«').replace('>>','»').replace('\\n',' ')
        near=abs(y1-y2)<=step*1.01
        if near:
            s=1 if y2>y1 else -1; b+=f"<line x1='{x1}' y1='{y1+s*ry}' x2='{x2}' y2='{y2-s*ry}' stroke='#3A5663' {d} marker-end='url(#mk_{kind})'/>"
            if lab: b+=text(x1+8,(y1+y2)/2,lab,11.5,'start',italic=True)
        else:
            bend=22+abs(y1-y2)*.16; xe=x1+rx; off=6*(1 if y2>y1 else -1)
            b+=f"<path d='M{xe} {y1+off*.6} C{xe+bend*1.3} {y1},{xe+bend*1.3} {y2},{xe} {y2-off*.6}' fill='none' stroke='#3A5663' {d} marker-end='url(#mk_{kind})'/>"
            if lab: b+=f"<g paint-order='stroke' stroke='#F7FBFC' stroke-width='0'>"+text(xe+bend*.98+4,(y1+y2)/2+(n%3-1)*13,lab.split(' ')[0],11,'start',italic=True)+"</g>"; n+=1
    for i,nm in ucs:
        x,y=pos[i]; b+=f"<ellipse cx='{x}' cy='{y}' rx='{rx}' ry='{ry}' fill='#E6F1F5' stroke='#2B6C85' stroke-width='1.4'/>"+text(x,y,nm,13 if nm.count('\n')<2 else 11.5)
    for i,nm,s in actors:
        x,y=ap[i]; b+=f"<g stroke='#16374A' stroke-width='2' fill='none'><circle cx='{x}' cy='{y-30}' r='9' fill='#fff'/><path d='M{x} {y-21}V{y+6}M{x-16} {y-12}H{x+16}M{x} {y+6}L{x-13} {y+26}M{x} {y+6}L{x+13} {y+26}'/></g>"+text(x,y+44+8*nm.count(chr(10)),nm+('\n«système»' if s else ''),13,weight=600)
    return title,svg(X+rx+330+90,H+10,b)
def bpmn(path):
    ns={'b':'http://www.omg.org/spec/BPMN/20100524/MODEL','d':'http://www.omg.org/spec/BPMN/20100524/DI','c':'http://www.omg.org/spec/DD/20100524/DC','i':'http://www.omg.org/spec/DD/20100524/DI'}
    r=ET.parse(path).getroot(); el={e.get('id'):e for e in r.iter() if e.get('id')}; b=''; W=H=0; lab=''
    for s in r.iter('{%s}BPMNShape'%ns['d']):
        e=el[s.get('bpmnElement')]; q=s.find('c:Bounds',ns); x,y,w,h=[float(q.get(k)) for k in('x','y','width','height')]; W=max(W,x+w); H=max(H,y+h); k=e.tag.split('}')[1]; n=e.get('name') or ''
        if k in('participant','lane'):
            b+=f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{'#fff' if k=='lane' else '#F7FBFC'}' stroke='#2B6C85'/><rect x='{x}' y='{y}' width='30' height='{h}' fill='{'#E6F1F5' if k=='lane' else '#CFE3EA'}' stroke='#2B6C85'/><g transform='rotate(-90 {x+15} {y+h/2})'>{text(x+15,y+h/2,n if k=='participant' else wrap(n,max(12,int(h/7.5))),12.5 if k=='participant' else 11,weight=600)}</g>"
        elif 'Task' in k or k=='task' or k=='callActivity':
            ic={'userTask':'👤','serviceTask':'⚙','sendTask':'✉'}.get(k,'')
            lab+=f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='9' fill='{'#FFF6DA' if k=='userTask' else '#E6F1F5'}' stroke='#16374A' stroke-width='{3 if k=='callActivity' else 1.4}'/><text x='{x+5}' y='{y+15}' font-size='12'>{ic}</text>"+text(x+w/2,y+h/2+4,wrap(n,int(w/6.6)),11)
        elif 'Gateway' in k:
            cx,cy=x+w/2,y+h/2; lab+=f"<path d='M{cx} {y}L{x+w} {cy}L{cx} {y+h}L{x} {cy}z' fill='#FFF' stroke='#B0761A' stroke-width='1.8'/>"+text(cx,cy,'✚' if k.startswith('parallel') else '✕',18 if k.startswith('parallel') else 16,color='#B0761A',weight=700)
            q2=s.find('d:BPMNLabel/c:Bounds',ns)
            if n: lab+=text(float(q2.get('x'))+float(q2.get('width'))/2,float(q2.get('y'))+7,n,11.5,weight=600)
        elif 'Event' in k:
            cx,cy,rr=x+w/2,y+h/2,w/2; err=e.find('b:errorEventDefinition',ns) is not None; msg=e.find('b:messageEventDefinition',ns) is not None
            col='#2E7D4F' if k=='startEvent' else('#B23A3A' if k=='endEvent' else '#2B6C85'); lab+=f"<circle cx='{cx}' cy='{cy}' r='{rr}' fill='#fff' stroke='{col}' stroke-width='{3.4 if k=='endEvent' else 1.6}'/>"
            if 'intermediate' in k: lab+=f"<circle cx='{cx}' cy='{cy}' r='{rr-3.5}' fill='none' stroke='{col}' stroke-width='1.4'/>"
            if msg: lab+=text(cx,cy,'✉',15)
            if err: lab+=text(cx,cy,'ϟ',17,color='#B23A3A',weight=700)
            t=wrap(n,22); lab+=text(cx,y+h+11+6.5*t.count('\n'),t,11)
    tx=''
    for s in r.iter('{%s}BPMNEdge'%ns['d']):
        e=el[s.get('bpmnElement')]; pts=[(float(p.get('x')),float(p.get('y'))) for p in s.findall('i:waypoint',ns)]
        b+="<polyline points='"+' '.join(f'{x},{y}' for x,y in pts)+"' fill='none' stroke='#3A5663' stroke-width='1.4' marker-end='url(#mk_a)'/>"
        if e.get('name'): q3=s.find('d:BPMNLabel/c:Bounds',ns); tx+=text(float(q3.get('x')),float(q3.get('y'))+7,e.get('name'),11.5,'start',color='#B0761A',weight=700)
    return svg(W+20,H+30,b+lab+tx).replace("viewBox='0 0 %s %s'"%(W+20,H+30),"viewBox='110 30 %s %s'"%(W-95,H-5)).replace("width='%s' height='%s'"%(W+20,H+30),"width='%s' height='%s'"%(W-95,H-5),1)
