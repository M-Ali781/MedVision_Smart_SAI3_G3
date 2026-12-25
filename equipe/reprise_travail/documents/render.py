import http.server,threading,functools,sys,pathlib
from playwright.sync_api import sync_playwright
D=pathlib.Path(__file__).parent
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.js':'text/javascript'}
    def log_message(self,*a): pass
def serve():
    s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(D))); threading.Thread(target=s.serve_forever,daemon=True).start(); return s.server_port
PAGE="""<!doctype html><meta charset=utf8><style>body{margin:0;background:#fff;font-family:'Segoe UI',Arial}h1{font:600 20px 'Segoe UI';color:#16374A;margin:0 0 12px;text-align:center}#w{display:inline-block;padding:16px;background:#fff}</style><div id=w><h1 id=t></h1><div id=o></div></div>
<script type=module>import{a as m}from'./lib/mermaid/chunk-ZPRTLRWH.js';
m.initialize({startOnLoad:false,securityLevel:'loose',theme:'base',htmlLabels:true,fontFamily:'Segoe UI, Arial',themeVariables:{primaryColor:'#E6F1F5',primaryBorderColor:'#2B6C85',primaryTextColor:'#16374A',lineColor:'#3A5663',secondaryColor:'#F3F7EC',tertiaryColor:'#FFF8EC',noteBkgColor:'#FFF6DA',noteBorderColor:'#D9B44A',actorBkg:'#E6F1F5',actorBorder:'#2B6C85',fontSize:'15px'},sequence:{useMaxWidth:false,actorMargin:34,messageMargin:30,wrap:false,width:150},class:{useMaxWidth:false},flowchart:{useMaxWidth:false,htmlLabels:true,curve:'basis',nodeSpacing:40,rankSpacing:60}});
window.go=async(t,s)=>{document.getElementById('t').textContent=t;const r=await m.render('g'+Math.random().toString(36).slice(2),s);document.getElementById('o').innerHTML=r.svg;return 1};window.ready=1</script>"""
def run(jobs):
    """jobs: (titre, source mermaid ou None, svg ou None, chemin png)"""
    (D/'page.html').write_text(PAGE,encoding='utf8'); port=serve()
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge'); pg=b.new_page(viewport={'width':2600,'height':1800},device_scale_factor=2)
        pg.on('console',lambda m:print('console',m.text[:300]) if m.type=='error' else None)
        pg.goto(f'http://127.0.0.1:{port}/page.html'); pg.wait_for_function('window.ready',timeout=60000)
        for t,src,svg,out in jobs:
            try:
                if src: pg.evaluate('([t,s])=>go(t,s)',[t,src])
                else: pg.evaluate('([t,s])=>{document.getElementById("t").textContent=t;document.getElementById("o").innerHTML=s}',[t,svg])
                pathlib.Path(out).parent.mkdir(parents=True,exist_ok=True); pg.locator('#w').screenshot(path=str(out)); print('ok',out)
            except Exception as e: print('ECHEC',t,str(e)[:500])
        b.close()
