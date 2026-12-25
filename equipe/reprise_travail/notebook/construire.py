"""Assemble le notebook final : partie I exécutée + textes + partie II, puis exécute la partie II.
   python construire.py [--sans-execution]"""
import os, re, sys
from pathlib import Path
import nbformat
from nbclient import NotebookClient
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI))
DL = ICI.resolve().parents[2] / 'deep-learning'
SORTIE = Path(os.environ.get('NB_SORTIE', ICI))
P1 = ICI / 'partie1_executee.ipynb'            # copie du notebook produit par executer_notebook.py
import partie2b
from textes import AVANT, APRES, REMPLACE, INTERP
v4 = nbformat.v4

def cellule(t, s):
    c = v4.new_code_cell(s) if t == 'code' else v4.new_markdown_cell(s.strip('\n')); return c

nb1 = nbformat.read(P1, 4); partie1 = []
for k, c in enumerate(nb1.cells):
    if k in AVANT: partie1.append(cellule('markdown', AVANT[k]))
    if c.cell_type == 'markdown' and k in REMPLACE: c = cellule('markdown', REMPLACE[k])
    partie1.append(c)
    if APRES.get(k): partie1.append(cellule('markdown', APRES[k]))
partie2, vides = [], []
for t, s in partie2b.C:
    if t == 'interp':
        if INTERP.get(s): partie2.append(cellule('markdown', INTERP[s]))
        else: vides.append(s)
    else: partie2.append(cellule(t, s))
print('textes manquants :', vides)
meta = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}, 'language_info': {'name': 'python'}}
nb2 = v4.new_notebook(cells=partie2, metadata=meta)
if '--sans-execution' not in sys.argv:
    NotebookClient(nb2, timeout=1800, kernel_name='python3', resources={'metadata': {'path': str(DL)}}).execute()
    debut = max((c.execution_count or 0) for c in partie1 if c.cell_type == 'code')     # numérotation continue
    for c in nb2.cells:
        if c.cell_type == 'code':
            c.execution_count += debut
            for o in c.outputs:
                if 'execution_count' in o: o.execution_count = c.execution_count
ANSI = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')
def condenser(sorties):
    """Retire les barres de progression d'Ultralytics ; garde les lignes de bilan."""
    texte = ANSI.sub('', ''.join(o.text for o in sorties if o.output_type == 'stream'))
    garder = [l.split('\r')[-1].rstrip() for l in texte.split('\n')]
    garder = [l for l in garder if re.match(r'(Ultralytics \d|YOLO11n-seg summary|Starting training|\d+ epochs completed|\s+all\s|Speed:|YOLO-seg|Validating)', l)]
    return [v4.new_output('stream', name='stdout', text='\n'.join(garder) + '\n')] + [o for o in sorties if o.output_type != 'stream']
def fusionner(sorties):
    """Réunit les sorties texte consécutives en un seul bloc."""
    r = []
    for o in sorties:
        if o.output_type == 'stream' and r and r[-1].output_type == 'stream' and r[-1].name == o.name: r[-1].text += o.text
        else: r.append(o)
    return r
final = v4.new_notebook(cells=partie1 + nb2.cells, metadata=meta)
# Chemins personnels et avertissements techniques sans intérêt pour le lecteur
for c in final.cells:
    if c.cell_type != 'code': continue
    c.outputs = [o for o in c.outputs if not (o.output_type == 'stream' and o.name == 'stderr')]
    if 'ultralytics' in c.source and 'YOLO' in c.source: c.outputs = condenser(c.outputs)
    c.outputs = fusionner(c.outputs)
    for o in c.outputs:
        if o.output_type == 'stream': o.text = re.sub(r'C:\\+Users\\+[^\\\s]+', '~', ANSI.sub('', o.text))
    c.metadata = {}
erreurs = [k for k, c in enumerate(final.cells) if c.cell_type == 'code' and any(o.output_type == 'error' for o in c.outputs)]
non_exec = [k for k, c in enumerate(final.cells) if c.cell_type == 'code' and not c.execution_count]
print(len(final.cells), 'cellules ; erreurs :', erreurs, '; non exécutées :', non_exec)
nbformat.validate(final)
nbformat.write(final, SORTIE / 'final.ipynb')
source = v4.new_notebook(cells=[cellule(c.cell_type, c.source) for c in final.cells], metadata=meta)
nbformat.write(source, SORTIE / 'final_source.ipynb')
