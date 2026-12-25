"""Teste la partie II sur d'anciens essais courts renommés (aucun de ces chiffres n'est conservé)."""
import os, shutil, sys
from pathlib import Path
import nbformat
from nbclient import NotebookClient
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI))
DL = Path('C:/Users/asus/Desktop/projet jee-deeplearning/deep-learning'); S = DL / 'medvision_research' / 'results_smoke'
sys.path.insert(0, str(DL / 'medvision_research')); import campagne_cpu as K
faux = ICI / 'faux'; shutil.rmtree(faux, ignore_errors=True)
src = sorted(p.parent for p in S.glob('E*/*/seed42/meta.json') if 'summary' in p.read_text(encoding='utf-8'))
spec = {'otsu': 'otsu', 'random_forest': 'random_forest', 'yolo_coco': 'yolo11n_seg_coco', 'yolo_aleatoire': 'yolo11n_seg_scratch', 'ara_complet': 'ARA_full', 'ara_D': 'VD_adaptive_hn', 'unet_capacite_egale': 'unet_b35_matched', 'unetpp_r34': 'smp_unetpp_r34_imagenet', 'unet_r34': 'smp_unet_r34_imagenet'}
gen = [p for p in src if 'E3' in str(p) or 'E4' in str(p)]
for k, (n, g) in enumerate(K.PRIORITE):
    c = [p for p in src if p.parts[-2] == spec.get(n)] or [gen[k % len(gen)]]
    shutil.copytree(c[0], faux / n / f'seed{g}', ignore=shutil.ignore_patterns('yolo_data', 'train', '*.pt', 'ultralytics*'))
import partie2b
nb = nbformat.v4.new_notebook()
for t, s in partie2b.C:
    nb.cells.append(nbformat.v4.new_code_cell(s.replace("'resultats' / 'partitions.csv'","'medvision_resultats' / 'standard_20261212_232144_067587' / 'partitions.csv'")) if t == 'code' else nbformat.v4.new_markdown_cell(s if t == 'markdown' else f'[{s}]'))
os.environ['MVR_RESULTATS'] = str(faux)
try:
    NotebookClient(nb, timeout=900, kernel_name='python3', resources={'metadata': {'path': str(DL)}}).execute(); print('OK')
except Exception as e:
    print(str(e)[-2500:])
nbformat.write(nb, ICI / 'test2.ipynb')
