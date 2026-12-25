"""Guide de soutenance en PDF :  python generer.py

Le texte est dans partie_*.md. Macros :
  {{loc:Fichier.java|extrait}}     -> pastille « Fichier.java:ligne » (la ligne est cherchée dans le code)
  {{code:Fichier.java|extrait|n}}  -> n lignes de code réelles à partir de l'extrait
  {{svg:nom}} {{img:chemin|légende|largeur%}} (« guide:nom.png » = dossier captures/)   ::: type  ... :::  -> encadré
Un extrait introuvable arrête la génération : les emplacements cités existent donc toujours.
"""
import html, re, sys
from pathlib import Path
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_for_filename

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
sys.path.insert(0, str(ICI))
import schemas
FIG = RACINE / 'docs/02_livrables/rapport/figures'
SORTIE = RACINE / 'equipe/suivi/Guide_Soutenance_MedVision.pdf'
EXCLUS = {'node_modules', 'target', 'dist', '__pycache__', '.venv'}
FICHIERS = [p for base in ('jee', 'deep-learning/medvision_research', '.github') for p in (RACINE / base).rglob('*')
            if p.is_file() and not EXCLUS & set(p.parts) and p.suffix in {'.java', '.py', '.yml', '.sql', '.ts', '.tsx', '.conf', '.json', '.js', '.Dockerfile', '.xml'}
            and 'results' not in str(p) and 'infra' not in p.parts]


def trouver(nom):
    if ':' in nom:
        mod, nom = nom.split(':')
        c = [p for p in FICHIERS if p.name == nom and mod in p.as_posix()]
    else:
        c = [p for p in FICHIERS if p.name == nom]
    if len(c) != 1:
        raise SystemExit(f'{nom} : {len(c)} fichiers {[x.as_posix() for x in c]}')
    return c[0]


def ligne(nom, extrait):
    p = trouver(nom); L = p.read_text(encoding='utf-8').splitlines()
    for i, l in enumerate(L):
        if extrait in l: return p, i, L
    raise SystemExit(f'« {extrait} » introuvable dans {nom}')


def loc(m):
    p, i, _ = ligne(m[1], html.unescape(m[2])); nom = p.name
    if nom in AMBIGUS:   # préciser le module quand plusieurs fichiers portent ce nom
        nom = ('config-repo' if 'config-repo' in p.parts else next(x for x in p.parts if x.endswith('-service') or x in ('medvision-platform',) and nom in ('pom.xml',))) + '/' + nom
    return f'<span class="loc">{nom}:{i + 1}</span>'


def code(m):
    p, i, L = ligne(m[1], html.unescape(m[2])); n = int(m[3]); bloc = L[i:i + n]
    r = min((len(l) - len(l.lstrip()) for l in bloc if l.strip()), default=0)
    h = highlight('\n'.join(l[r:] for l in bloc), get_lexer_for_filename('x' + (p.suffix if p.suffix != '.Dockerfile' else '.txt')),
                  HtmlFormatter(linenos='inline', linenostart=i + 1, style='friendly', cssclass='hl'))
    return f'<div class="code"><div class="codet">{p.relative_to(RACINE).as_posix()}</div>{h}</div>'


def img(m):
    f = ICI / 'captures' / m[1][6:] if m[1].startswith('guide:') else FIG / m[1]
    assert f.is_file(), f
    return f'<figure><img src="{f.as_uri()}" style="width:{m[3]}%"><figcaption>{m[2]}</figcaption></figure>'


AMBIGUS = {'application.yml', 'V1__init.sql', 'Enums.java', 'pom.xml'}
TITRES = {'dire': 'À dire au jury', 'piege': 'Piège', 'pourquoi': 'Pourquoi ce choix', 'clair': 'En clair', 'ou': 'Où dans le code'}
sommaire = []


def rendu(texte, couleur):
    coffre = []
    def garde(h):
        coffre.append(h); return f'\n\nXCOFFREX{len(coffre) - 1}X\n\n'
    t = re.sub(r'\{\{code:(.*?)\|(.*?)\|(\d+)\}\}', lambda m: garde(code(m)), texte)
    t = re.sub(r'\{\{img:(.*?)\|(.*?)\|(\d+)\}\}', lambda m: garde(img(m)), t)
    t = re.sub(r'\{\{svg:(.*?)\}\}', lambda m: garde(getattr(schemas, m[1])()), t)
    t = re.sub(r'\{\{loc:(.*?)\|(.*?)\}\}', loc, t)
    t = re.sub(r'« ', '«\u00a0', t); t = re.sub(r' (»|\?(?!\?)|;|:(?!:))', '\u00a0\\1', t)
    t = re.sub(r'^::: (\w+)\s*$', lambda m: f'\n<div class="box {m[1]}"><div class="bt">{TITRES[m[1]]}</div>\n', t, flags=re.M)
    t = re.sub(r'^:::\s*$', '\n</div>\n', t, flags=re.M)
    h = MarkdownIt('commonmark', {'html': True}).enable('table').render(t)
    h = re.sub(r'(?:<p>)?XCOFFREX(\d+)X(?:</p>)?', lambda m: coffre[int(m[1])], h)
    h = re.sub(r'<code>([^<]{26,})</code>', r'<code class="lg">\1</code>', h)
    def titre(m):
        s = f's{len(sommaire)}'; sommaire.append((m[1], s, re.sub('<.*?>', '', m[2]), couleur)); return f'<h{m[1]} id="{s}">{m[2]}</h{m[1]}>'
    return re.sub(r'<h([12])>(.*?)</h\1>', titre, h)


PARTIES = [('partie_1.md', '#1f5fa8', '1'), ('partie_2.md', '#0b7a5b', '2'), ('partie_3.md', '#6a3fb0', '3'),
           ('partie_4.md', '#b8540a', '4'), ('partie_5.md', '#b3264a', '5')]
corps = ''
for f, c, n in PARTIES:
    corps += f'<section class="partie" style="--c:{c};--l:{c}14">{rendu((ICI / f).read_text(encoding="utf-8"), c)}</section>'
toc = '<section class="toc"><h2>Sommaire</h2>' + ''.join(
    f'<a class="t{l}" href="#{s}" style="--c:{c}"><span>{t}</span><b class="pg" data-t="{html.escape(t, quote=True)}"></b></a>' for l, s, t, c in sommaire) + '</section>'
couv = '''<section class="couv"><div class="k">Guide interne de préparation</div><h1>Tout comprendre pour la soutenance</h1>
<p class="s">MedVision Smart, sujet SAI-3 : outils, logique, architecture et emplacement de chaque chose dans le code</p>
<div class="cles"><div style="background:#1f5fa8"><b>1</b>Vue d’ensemble</div><div style="background:#0b7a5b"><b>2</b>Plateforme JEE</div><div style="background:#6a3fb0"><b>3</b>Deep learning</div><div style="background:#b8540a"><b>4</b>Démonstration</div><div style="background:#b3264a"><b>5</b>Questions du jury</div></div>
<p class="m">Groupe G3 · Nouha El Behja, Mohamed Hamza Ibntalib, Ali Mahraoui<br>Encadrement : Pr. LACHGAR, Pr. OUDGHIRI · EMSI, IIR 5ᵉ année<br>Version du 25 décembre 2026</p></section>'''
CSS = '''
@page{size:A4;margin:16mm 15mm 17mm}@page couv{margin:0}
*{box-sizing:border-box;-webkit-print-color-adjust:exact}body{font:10.3pt/1.5 "Segoe UI",Arial,sans-serif;color:#1c2733;margin:0}
.couv{page:couv;height:297mm;padding:42mm 20mm 20mm;background:#12304a;color:#fff;display:flex;flex-direction:column;break-after:page}
.couv .k{font-size:12pt;color:#9fd0f2}.couv h1{font-size:35pt;line-height:1.12;margin:5mm 0;color:#fff;background:none;padding:0;break-before:auto}.couv .s{font-size:14pt;color:#dcebf6;max-width:150mm}
.cles{display:flex;gap:3mm;margin-top:28mm}.cles div{flex:1;border-radius:3mm;padding:4mm 3mm;font-size:9.6pt;min-height:30mm}.cles b{display:block;font-size:20pt}.couv .m{margin-top:auto;color:#dcebf6}
.toc{break-after:page;columns:2;column-gap:9mm}.toc h2{column-span:all;font-size:18pt;margin:0 0 4mm}.toc a{display:block;text-decoration:none;color:#1c2733;break-inside:avoid}
.toc .t1 b{float:right}.toc .t2 b{color:var(--c)}.toc .t1{font-weight:700;color:#fff;background:var(--c);padding:1.4mm 3mm;border-radius:1.5mm;margin:3mm 0 1mm;break-after:avoid}.toc .t2{display:flex;justify-content:space-between;font-size:9.2pt;padding:.7mm 3mm;border-left:.8mm solid var(--c)}
h1{break-before:page;background:var(--c);color:#fff;font-size:21pt;line-height:1.2;margin:0 0 6mm;padding:6mm 7mm;border-radius:3mm}
.partie>h1:first-child{break-before:auto}.partie{break-before:page}.toc+.partie{break-before:auto}
h2{color:var(--c);font-size:15pt;line-height:1.25;margin:7mm 0 2.5mm;padding-bottom:1mm;border-bottom:.6mm solid var(--c);break-after:avoid}
h3{font-size:11.6pt;margin:4.5mm 0 1.5mm;color:#1c2733;break-after:avoid}p{margin:0 0 2.4mm}ul,ol{margin:0 0 3mm;padding-left:6mm}li{margin:.8mm 0}li::marker{color:var(--c);font-weight:700}
table{border-collapse:collapse;width:100%;margin:2mm 0 4mm;font-size:9.1pt;line-height:1.4}th{background:var(--c);color:#fff;text-align:left}th,td{padding:1.5mm 2.2mm;border:.25mm solid #cfd8e0;vertical-align:top}tr:nth-child(even) td{background:var(--l)}tr{break-inside:avoid}thead{display:table-header-group}
code{font:8.9pt Consolas,monospace;background:#eef2f5;padding:0 .8mm;border-radius:.8mm;overflow-wrap:break-word}td code{white-space:nowrap}td code.lg{white-space:normal;overflow-wrap:anywhere}pre:not(.hl pre){background:#22384a;border-radius:1.5mm;padding:2.5mm 4mm;break-inside:avoid}pre:not(.hl pre) code{background:none;color:#fff;padding:0}
.loc{font:600 8.3pt Consolas,monospace;background:#fff4d6;color:#6b4700;border:.25mm solid #e8c877;border-radius:1mm;padding:0 1mm;white-space:nowrap}
.box{border-left:1.4mm solid;border-radius:1.5mm;padding:2.6mm 4mm 1mm;margin:3mm 0 4mm;break-inside:avoid}.bt{font-weight:700;margin-bottom:.8mm}
.dire{background:#e6f6ec;border-color:#17864a}.dire .bt{color:#0f6536}.piege{background:#fdeaea;border-color:#c62f2f}.piege .bt{color:#a01f1f}.pourquoi{background:#e8f1fc;border-color:#2a6fc4}.pourquoi .bt{color:#1c559b}.clair{background:#fff7dc;border-color:#dba514}.clair .bt{color:#7d5b00}.ou{background:#f1ecfa;border-color:#7a52bd}.ou .bt{color:#593798}
.code{border:.25mm solid #cbd5dd;border-radius:1.5mm;overflow:hidden;margin:2.5mm 0 4mm;break-inside:avoid}.codet{background:#22384a;color:#fff;font:7.8pt Consolas,monospace;padding:1.1mm 3mm;overflow-wrap:anywhere}
.hl{background:#fafbfc!important}.hl pre{margin:0;padding:2mm 3mm;font:7.7pt/1.45 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.linenos{color:#8a98a5!important;background:none!important;padding-right:2.5mm!important}
figure{margin:3mm 0 4mm;text-align:center;break-inside:avoid}figure img{max-width:100%;border:.25mm solid #d5dde3}figcaption{font-size:8.8pt;color:#4b5b68;margin-top:1mm}svg{width:100%;height:auto;display:block}
.f{text-align:center;font:12pt "Cambria Math",Cambria,serif;background:var(--l);border-radius:2mm;padding:2.5mm;margin:2.5mm 0;break-inside:avoid}
.q{break-inside:avoid;margin:0 0 3.2mm;border:.25mm solid #e3cdd4;border-radius:2mm;overflow:hidden}.q b.t{display:block;background:var(--l);color:var(--c);padding:1.6mm 3.5mm}.q div{padding:1.6mm 3.5mm}
'''
schema = f'<!doctype html><html lang="fr"><meta charset="utf-8"><title>Guide de soutenance MedVision Smart</title><style>{HtmlFormatter(style="friendly", cssclass="hl").get_style_defs(".hl")}{CSS}</style><body>{couv}{toc}{corps}'
tmp = ICI / '_guide.html'
import pymupdf


def imprimer(doc):
    tmp.write_text(doc, encoding='utf-8')
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel='msedge'); g = b.new_page(); g.goto(tmp.as_uri()); g.wait_for_load_state('load')
            g.pdf(path=str(SORTIE), prefer_css_page_size=True, print_background=True, display_header_footer=True, outline=True, tagged=True, header_template='<span></span>',
                  footer_template='<div style="font:7.5pt Segoe UI;color:#6b7f88;width:100%;padding:0 15mm;display:flex;justify-content:space-between"><span>Guide de soutenance · MedVision Smart</span><span class="pageNumber"></span></div>'); b.close()
    finally:
        tmp.unlink(missing_ok=True)


# Deux passes : la première donne la page de chaque titre (signets du PDF), la seconde remplit le sommaire.
imprimer(schema)
def norme(x):
    """Clé sans espaces ; Chromium double parfois le texte d'un signet et colle les mots en fin de ligne."""
    x = re.sub(r'\s+', '', html.unescape(x)); m = len(x) // 2
    return x[:m] if m and x[:m] == x[m:] else x


propres = {norme(t): re.sub(r'\s+', ' ', html.unescape(t)).strip() for t in (re.sub('<.*?>', '', x) for x in re.findall(r'<h[1-3][^>]*>(.*?)</h[1-3]>', schema, re.S))}
with pymupdf.open(SORTIE) as d:
    pages = {}
    for _, titre, page in d.get_toc(): pages.setdefault(norme(titre), page)
def num(m):
    return f'{m[1]}{pages[norme(m[2])]}</b>'
imprimer(re.sub(r'(<b class="pg" data-t="(.*?)">)</b>', num, schema))
with pymupdf.open(SORTIE) as d:
    toc = d.get_toc()
    for x in toc: assert x[2] == pages[norme(x[1])] or norme(x[1]) in ('', ) or [norme(y[1]) for y in toc].count(norme(x[1])) > 1, x   # numéros du sommaire exacts
    d.set_toc([[n, propres.get(norme(t), t), p] for n, t, p in toc]); d.saveIncr(); print(SORTIE, d.page_count, 'pages')
