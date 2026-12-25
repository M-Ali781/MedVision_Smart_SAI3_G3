"""Captures de l'interface après e2e : captures.py <dossier> <URL passerelle>."""
import pathlib, re, sys, requests
from playwright.sync_api import sync_playwright
W='http://localhost:5173'; OUT=pathlib.Path(sys.argv[1]); GW=sys.argv[2]; OUT.mkdir(parents=True,exist_ok=True)
def tok(u): return requests.post('http://localhost:8180/realms/medvision/protocol/openid-connect/token',data=dict(grant_type='password',client_id='medvision-cli',username=u,password='Demo!2026')).json()['access_token']
def login(b,u):
    c=b.new_context(viewport={'width':1360,'height':860},device_scale_factor=1.5)
    p=c.new_page()
    p.set_default_timeout(60000)
    p.goto(W)
    p.get_by_role('button',name='Se connecter',exact=True).click()
    p.fill('#username',u)
    p.fill('#password','Demo!2026')
    p.click('#kc-login')
    p.wait_for_selector('aside .who')
    return p
with sync_playwright() as w:
    b=w.chromium.launch(channel='msedge')
    p=login(b,'operateur1'); p.goto(W+'/exams'); p.wait_for_timeout(2000); p.screenshot(path=OUT/'01_examens.png')
    H={'Authorization':'Bearer '+tok('operateur1')}; ex=requests.get(GW+'/api/exams?size=50',headers=H).json()['content']
    e=next((x for x in ex if x['referenceCategory']=='MALIGNANT'),ex[0]); p.goto(f'{W}/exams/{e["id"]}'); p.wait_for_timeout(3500); p.screenshot(path=OUT/'02_segmentation_comparative.png',full_page=True)
    p.context.close()
    p=login(b,'radiologue1'); p.goto(W+'/reviews'); p.wait_for_timeout(2500); p.screenshot(path=OUT/'03_file_de_revue.png')
    n=p.get_by_role('button',name='Prendre en charge')
    if n.count():
        n.first.click()
        c=p.get_by_role('button',name=re.compile(r'^Corriger ')).first
        c.wait_for()
        p.screenshot(path=OUT/'04_revue.png',full_page=True)
        c.click()
        p.wait_for_timeout(1500)
        p.screenshot(path=OUT/'05_correction.png',full_page=True)
    p.context.close()
    p=login(b,'datascientist1'); p.goto(W+'/models'); p.wait_for_timeout(2500); p.screenshot(path=OUT/'06_modeles.png',full_page=True); b.close()
print(sorted(x.name for x in OUT.iterdir()))
