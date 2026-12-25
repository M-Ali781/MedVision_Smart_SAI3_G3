"""Convertisseur LaTeX -> HTML limité aux constructions du rapport et de l'article."""
import re,html,pathlib
class Tex:
    def __init__(s,root,lang='fr',chapters=True,roman=False):
        s.root=pathlib.Path(root); s.lang=lang; s.ch=chapters; s.roman=roman; s.mac={}; s.lab={}; s.cites=[]; s.math=[]; s.n=dict(ch=0,sec=0,sub=0,fig=0,tab=0,eq=0); s.toc=[]; s.app=False; s.keep=[]; s.miss=set()
    # --- utilitaires
    @staticmethod
    def arg(t,i):
        while i<len(t) and t[i] in ' \n\t': i+=1
        if i>=len(t) or t[i]!='{': return None,i
        d=0
        for j in range(i,len(t)):
            if t[j]=='{' and t[j-1:j]!='\\': d+=1
            elif t[j]=='}' and t[j-1:j]!='\\':
                d-=1
                if d==0: return t[i+1:j],j+1
        raise ValueError('accolade : '+t[i:i+80])
    def cmd(s,t,name,n,f,opt=False):
        """remplace \\name[..]{a}{b} par f(a,b)"""
        out=[];i=0; pat=re.compile(r'\\'+name+r'(?![a-zA-Z])')
        while True:
            m=pat.search(t,i)
            if not m: out.append(t[i:]); return ''.join(out)
            out.append(t[i:m.start()]); j=m.end(); 
            while j<len(t) and t[j]=='[': j=t.index(']',j)+1
            a=[]
            for _ in range(n):
                x,j=s.arg(t,j); a.append(x)
            if None in a: out.append(m[0]); i=m.end(); continue
            r=f(*a); t=r+t[j:]; i=0
    def load(s,txt):
        txt=re.sub(r'(?<!\\)%.*','',txt)
        for m in re.finditer(r'\\(provide|new|renew)command\{?\\([a-zA-Z]+)\}?(\[\d\])?',txt):
            v,_=s.arg(txt,m.end())
            if m[3]: continue
            if m[1]=='provide' and m[2] in s.mac: continue
            s.mac[m[2]]=v
    def expand(s,t):
        for _ in range(12):
            u=re.sub(r'\\([a-zA-Z]+)(?![a-zA-Z])(\{\})?',lambda m:s.mac[m[1]] if m[1] in s.mac else m[0],t)
            if u==t: break
            t=u
        return t
    def stash(s,h,block=False): s.keep.append(h); return f'\x01{len(s.keep)-1}\x02'
    def mth(s,x,disp=False):
        s.math.append((x.strip(),disp)); return s.stash(f'<span class="{"md" if disp else "mi"}" data-k="{len(s.math)-1}"></span>')
    # --- texte courant
    def inline(s,t):
        t=t.replace('\\\\','<br>') if False else t
        t=re.sub(r'\$([^$]+)\$',lambda m:s.mth(m[1]),t)
        t=s.cmd(t,'url',1,lambda a:s.stash(f'<a href="{html.escape(a)}">{html.escape(a)}</a>'))
        t=s.cmd(t,'detokenize',1,lambda a:a)
        for k,g in dict(textbf='b',emph='em',textit='em',texttt='code',textsuperscript='sup').items():
            t=s.cmd(t,k,1,lambda a,g=g:s.stash(f'<{g}>')+(a.replace('--','-\u2060-') if g=='code' else a)+s.stash(f'</{g}>'))
        t=s.cmd(t,'textcolor',2,lambda c,a:s.stash(f'<span style="color:{c}">')+a+s.stash('</span>'))
        t=s.cmd(t,'finalize',1,lambda a:a); t=s.cmd(t,'footnote',1,lambda a:f' ({a})')
        def cite(a):
            r=[]
            for k in a.split(','):
                k=k.strip(); 
                if k not in s.cites: s.cites.append(k)
                r.append(s.cites.index(k)+1)
            return s.stash('['+', '.join(f'<a href="#b{i}">{i}</a>' for i in r)+']')
        t=s.cmd(t,'cite',1,cite)
        t=s.cmd(t,'ref',1,lambda a:s.stash(f'<a class="ref" href="#{a}">\x03{a}\x04</a>'))
        t=s.cmd(t,'label',1,lambda a:'')
        t=re.sub(r'\\(centering|small|footnotesize|scriptsize|noindent|medskip|bigskip|smallskip|large|Large|Huge|bfseries|par|quad|qquad|hfill|cleardoublepage|clearpage|newpage|vfill|sffamily|ttfamily|star)(?![a-zA-Z])\s?',lambda m:' ' if 'quad' in m[1] else ('★' if m[1]=='star' else ''),t)
        t=s.cmd(t,'vspace',1,lambda a:''); t=t.replace('\\oe ','œ').replace('\\oe{}','œ').replace('\\OE ','Œ').replace('\\dots','…').replace('\\ldots','…').replace('\\textasciitilde','~')
        t=html.escape(t,quote=False)
        t=t.replace('\\&amp;','&amp;')
        for a,b in (('\\%','%'),('\\_','_'),('\\#','#'),('\\$','$'),('\\{','{'),('\\}','}'),('\\,','\u202f'),('\;',' '),('\\ ',' '),('\\-',''),('---','—'),('--','–'),('~','\u00a0'),('``','“'),("''",'”')): t=t.replace(a,b)
        t=re.sub(r'\{([^{}\\]*)\}',r'\1',t); t=re.sub(r'\{([^{}\\]*)\}',r'\1',t)
        t=re.sub(r'\\\\(\[[^\]]*\])?','<br>',t)
        for m in re.findall(r'\\[a-zA-Z]+',t): s.miss.add(m)
        return t
    # --- tableaux
    def table(s,body,spec,full):
        body=re.sub(r'\\(toprule|bottomrule|hline)','',body); head=None
        if '\\midrule' in body: head,body=body.split('\\midrule',1); body=body.replace('\\midrule','')
        al=re.sub(r'@\{[^}]*\}|p\{[^}]*\}|>\{[^}]*\}',lambda m:'l' if m[0][0]=='p' else '',spec); al=re.sub(r'[^lcrX]','',al)
        def rows(b,tag):
            b=re.sub(r'\\\\(\[[^\]]*\])?','\x05',b); o=''
            for r in b.split('\x05'):
                if not r.strip(): continue
                cs=re.split(r'(?<!\\)&',r); k=0; o+='<tr>'
                for c in cs:
                    c=c.strip(); m=re.match(r'\\multicolumn\{(\d+)\}\{([^}]*)\}',c); sp=''
                    if m: c,_=s.arg(c,m.end()); sp=f' colspan={m[1]}'
                    a=al[k] if k<len(al) else 'l'; k+=int(m[1]) if m else 1
                    o+=f'<{tag}{sp}'+(' class=c' if a in 'cr' else '')+f'>{s.inline(c)}</{tag}>'
                o+='</tr>'
            return o
        return '<table'+(' class=full' if full else '')+'>'+(f'<thead>{rows(head,"th")}</thead>' if head else '')+f'<tbody>{rows(body,"td")}</tbody></table>'
    def img(s,p,w='\\linewidth'):
        f=next((f for f in (s.root/p,(s.root/p).with_suffix('.png')) if f.exists()),None)
        if not f: s.miss.add('IMG '+p); return f'<div class=noimg>{p}</div>'
        m=re.match(r'([\d.]*)\\',w); k=float(m[1]) if m and m[1] else 1
        return f'<img src="{f.relative_to(s.root).as_posix()}" style="width:{k*100:.0f}%">'
    def num(s,k):
        s.n[k]+=1
        if s.ch and k in('fig','tab','eq'): return f'{s.cn()}.{s.n[k]}' if s.n['ch'] else str(s.n[k])
        if k=='tab' and s.roman: return ['','I','II','III','IV','V','VI','VII','VIII','IX','X','XI','XII','XIII','XIV'][s.n[k]]
        return str(s.n[k])
    def cn(s): return chr(64+s.n['ch']) if s.app else str(s.n['ch'])
    # --- blocs
    ENV=re.compile(r'\\begin\{([a-zA-Z]+\*?)\}')
    def blocks(s,t):
        out=[];i=0
        while True:
            m=s.ENV.search(t,i)
            if not m: out.append(s.paras(t[i:])); break
            out.append(s.paras(t[i:m.start()])); e=m[1]; d=1; j=m.end()
            for k in re.finditer(r'\\(begin|end)\{'+re.escape(e)+r'\}',t[j:]):
                d+=1 if k[1]=='begin' else -1
                if d==0: inner=t[j:j+k.start()]; i=j+k.end(); break
            else: raise ValueError('env '+e)
            out.append(s.env(e,inner))
        return ''.join(out)
    def env(s,e,x):
        b=e.rstrip('*')
        if b in('itemize','enumerate'):
            x=re.sub(r'^\s*\[[^\]]*\]','',x); parts=re.split(r'\\item(?![a-zA-Z])',x)[1:]; g='ul' if b=='itemize' else 'ol'
            def it(p):
                h=s.blocks(p.strip()); return re.sub(r'^<p>(.*?)</p>',r'\1',h,count=1,flags=re.S)
            return f'<{g}>'+''.join(f'<li>{it(p)}</li>' for p in parts)+f'</{g}>'
        if b in('equation','align'):
            lab=re.search(r'\\label\{([^}]*)\}',x); x=re.sub(r'\\label\{[^}]*\}','',x); n=s.num('eq') if e==b else ''
            if lab: s.lab[lab[1]]=n
            return f'<div class=eq>{s.mth(x,True)}<span class=en>({n})</span></div>'
        if b in('table','figure'):
            x=re.sub(r'^\s*\[[^\]]*\]','',x); k='tab' if b=='table' else 'fig'; n=s.num(k); cap=''
            m=re.search(r'\\caption(?:\[[^\]]*\])?(?=\{)',x)
            if m: cap,j=s.arg(x,m.end()); x=x[:m.start()]+x[j:]
            lab=re.search(r'\\label\{([^}]*)\}',x); lid=lab[1] if lab else ''
            if lab: s.lab[lid]=n; x=x.replace(lab[0],'')
            x=x.replace('\\centering','')
            x=s.cmd(x,'resizebox',3,lambda a,b,c:c)
            if 'tikzpicture' in x: x='\\includegraphics[width=\\linewidth]{figures/architecture/architecture_globale.png}'
            def ig(m): return s.stash(s.img(m[2],m[1] or '\\linewidth'))
            x=re.sub(r'\\includegraphics(?:\[width=([^\],]*)[^\]]*\])?\{([^}]*)\}',ig,x)
            x=s.cmd(x,'imageouCadre',3,lambda p,w,c:s.stash(s.img(p,w))); x=s.cmd(x,'fig',2,lambda p,w:s.stash(s.img('figures/'+p+'.png',w)))
            body=s.blocks(x); nm={'fr':{'tab':'Tableau','fig':'Figure'},'en':{'tab':'TABLE','fig':'Fig.'}}[s.lang][k]
            c=f'<figcaption><b>{nm} {n}</b>{" — " if s.lang=="fr" else ". "}{s.inline(cap)}</figcaption>'
            return f'<figure id="{lid}" class="{k}{" wide" if e.endswith("*") else ""}">'+(c+body if k=='tab' else body+c)+'</figure>'
        if b in('tabular','tabularx','longtable'):
            w=None
            if b=='tabularx': w,j=s.arg(x,0); x=x[j:]
            x=re.sub(r'^\s*\[[^\]]*\]','',x); sp,j=s.arg(x,0); return s.table(x[j:],sp,b=='tabularx')
        if b=='lstlisting': return '<pre>'+html.escape(re.sub(r'^\s*\[[^\]]*\]','',x).strip('\n'))+'</pre>'
        if b=='abstract': return f'<div class=abs><b><em>Abstract</em>—</b>{s.inline(x.strip())}</div>'
        if b=='IEEEkeywords': return f'<div class=abs><b><em>Index Terms</em>—{s.inline(x.strip())}</b></div>'
        if b=='center': return f'<div style="text-align:center">{s.blocks(x)}</div>'
        s.miss.add('env '+e); return s.blocks(x)
    def head(s,kind,star,a):
        t=s.inline(a); hid=f'h{len(s.toc)}'
        if kind=='chapter':
            for k in('sec','sub','fig','tab','eq'): s.n[k]=0
            if star: s.toc.append((1,hid,t)); return f'<h1 id={hid}>{t}</h1>'
            s.n['ch']+=1; no=s.cn(); s.cur=no; s.toc.append((1,hid,f'{no}. {t}')); lab='Annexe' if s.app else 'Chapitre'
            return f'<h1 id={hid}><small>{lab} {no}</small>{t}</h1>'
        if kind=='section':
            s.n['sub']=0
            if star: return f'<h2>{t}</h2>'
            s.n['sec']+=1; no=f'{s.cn()}.{s.n["sec"]}' if s.ch else (['','I','II','III','IV','V','VI','VII','VIII','IX','X'][s.n['sec']]); s.cur=no
            s.toc.append((2,hid,f'{no} {t}')); return f'<h2 id={hid}>{no}{"" if s.ch else "."} {t}</h2>'
        s.n['sub']+=1; no=f'{s.cn()}.{s.n["sec"]}.{s.n["sub"]}' if s.ch else chr(64+s.n['sub']); s.cur=no
        return f'<h3 id={hid}>{no}{"" if s.ch else "."} {t}</h3>'
    def paras(s,t):
        out=''
        for p in re.split(r'\n\s*\n|(?=\\(?:chapter|section|subsection|paragraph|appendix)(?![a-zA-Z]))',t):
            p=p.strip()
            while p:
                if p.startswith('\\appendix'): s.app=True; s.n['ch']=0; p=p[9:].strip(); continue
                m=re.match(r'\\(chapter|section|subsection|paragraph)(\*?)(?=\{)',p)
                if not m: break
                a,j=s.arg(p,m.end()); p=p[j:].strip()
                if m[1]=='paragraph': q=s.inline(p); out+=f'<p><b class=par>{s.inline(a)}</b> {q}</p>'; p=''; break
                out+=s.head(m[1],m[2],a)
                while True:
                    l=re.match(r'\\label\{([^}]*)\}\s*',p) or re.match(r'\\(?:addcontentsline\{[^}]*\}\{[^}]*\}\{[^}]*\}|markboth\{[^}]*\}\{[^}]*\})\s*',p)
                    if not l: break
                    if l[0].startswith('\\label'): s.lab[l[1]]=s.cur
                    p=p[l.end():]
            if p:
                h=s.inline(p)
                if h.strip(): out+=f'<p>{h}</p>'
        return out
    def finish(s,h):
        for _ in range(8):
            h2=re.sub('\x01(\\d+)\x02',lambda m:s.keep[int(m[1])],h)
            if h2==h: break
            h=h2
        def rf(m):
            if m[1] not in s.lab: s.miss.add('REF '+m[1])
            return s.lab.get(m[1],'?')
        return re.sub('\x03(.*?)\x04',rf,h)
    def ifs(s,t):  # \ifdefined\x ... \else ... \fi
        return re.sub(r'\\ifdefined\\([a-zA-Z]+)(.*?)(?:\\else(.*?))?\\fi',lambda m:m[2] if m[1] in s.mac else (m[3] or ''),t,flags=re.S)
    def convert(s,t):
        t=re.sub(r'(?<!\\)%.*','',t); t=s.expand(s.ifs(t)); return s.blocks(t)
    def bib(s,path):
        b=pathlib.Path(path).read_text(encoding='utf8'); E={}
        for m in re.finditer(r'@(\w+)\{([^,]+),',b):
            k=m[2].strip(); x,_=s.arg(b,m.start()+len(m[1])+1); f={}
            for q in re.finditer(r'(\w+)\s*=\s*(?=[{"\d])',x):
                if x[q.end()]=='{': v,_=s.arg(x,q.end())
                elif x[q.end()]=='"': v=x[q.end()+1:x.index('"',q.end()+1)]
                else: v=re.match(r'\d+',x[q.end():])[0]
                f.setdefault(q[1].lower(),re.sub(r'\s+',' ',v))
            E[k]=f
        acc={"\\'e":'é',"\\'a":'á',"\\'o":'ó',"\\'i":'í',"\\'c":'ć',"\\'n":'ń',"\\`e":'è','\\"u':'ü','\\"o":':'ö','\\"o':'ö','\\"a':'ä','\\l':'ł','\\L':'Ł','\\v c':'č','\\v s':'š','\\c c':'ç','\\~n':'ñ','\\o ':'ø'}
        def cl(v):
            v=re.sub(r'\\url\{([^}]*)\}',r'\1',v).replace('{\\.Z}','Ż').replace('\\.{Z}','Ż').replace('\\.Z','Ż')
            for a,c in acc.items(): v=v.replace('{'+a+'}',c).replace(a,c)
            return s.inline(v.replace('{','').replace('}',''))
        o=''
        for i,k in enumerate(s.cites,1):
            f=E.get(k)
            if not f: s.miss.add('BIB '+k); o+=f'<li id=b{i}>{k}</li>'; continue
            au=[]
            for a in f.get('author','').split(' and '):
                a=a.strip()
                if a=='others': au.append('et al.'); continue
                if ',' in a: l,g=a.split(',',1); a=' '.join(x[0]+'.' for x in re.sub(r'[{}]','',g).split())+' '+l
                au.append(a)
            if len(au)>6: au=au[:6]+['et al.']
            v=f.get('journal') or f.get('booktitle') or f.get('howpublished') or f.get('publisher') or ''
            x=[f'{cl(", ".join(au))}, ' if au and au!=[''] else '',f'« {cl(f.get("title",""))} »' if s.lang=='fr' else f'“{cl(f.get("title",""))},”',f', <em>{cl(v)}</em>' if v and s.lang=='fr' else (f' <em>{cl(v)}</em>' if v else '')]
            if f.get('volume'): x.append(f', vol. {f["volume"]}')
            if f.get('number'): x.append(f', {"n°" if s.lang=="fr" else "no."} {f["number"]}')
            if f.get('pages'): x.append(f', p. {cl(f["pages"])}' if s.lang=='fr' else f', pp. {cl(f["pages"])}')
            if f.get('year'): x.append(f', {f["year"]}')
            if f.get('doi'): x.append(f'. doi : {html.escape(f["doi"])}' if s.lang=='fr' else f', doi: {html.escape(f["doi"])}')
            elif f.get('url'): x.append(f'. {html.escape(f["url"])}')
            o+=f'<li id=b{i}>{"".join(x)}.</li>'
        return f'<ol class=bib>{o}</ol>'
    def kat(s,h):
        import render,json
        from playwright.sync_api import sync_playwright
        if not s.math: return h
        (render.D/'k.html').write_text("<script type=module>import{t as K}from'./katex.js';window.K=K;window.ready=1</script>",encoding='utf8'); port=render.serve()
        with sync_playwright() as p:
            b=p.chromium.launch(channel='msedge'); pg=b.new_page(); pg.goto(f'http://127.0.0.1:{port}/k.html'); pg.wait_for_function('window.ready')
            r=pg.evaluate("m=>m.map(([x,d])=>{try{return K.renderToString(x.replace(/(\\d)\\{,\\}(\\d)/g,'$1{,}$2'),{displayMode:d,output:'mathml',throwOnError:true})}catch(e){return 'ERR '+e.message}})",s.math); b.close()
        for (x,_),y in zip(s.math,r):
            if y.startswith('ERR'): s.miss.add('MATH '+x[:60]+y[:80])
        return re.sub(r'data-k="(\d+)"></span>',lambda m:f'>{r[int(m[1])]}</span>',h)
