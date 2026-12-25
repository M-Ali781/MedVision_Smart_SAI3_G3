"""Exporte les essais des notebooks MedVision (Kaggle / Colab) vers la page « Expériences » de l'interface.

Premier export, à partir du projet DL_Projet (essais déjà réalisés) :
    python scripts/experiences.py --projet C:/chemin/DL_Projet
Ajout de l'archive produite par le notebook GPU (l'export existant est conservé) :
    python scripts/experiences.py --projet C:/chemin/DL_Projet --ajouter MedVision_resultats_GPU_60ep.zip

Écrit public/experiences/ : index.json (métriques, courbes), contours_<série>.json, images de test réduites.
Reconstruire ensuite l'interface : npm run build, puis docker compose up -d --build medvision-web.
"""
import argparse
import csv
import json
import math
import re
import shutil
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'public' / 'experiences'
WIDTH = 360          # largeur maximale des images de la galerie
METRICS = ['dice', 'iou', 'precision', 'recall', 'hd95', 'assd', 'dice_small', 'dice_medium', 'dice_large', 'dice_benign',
           'dice_malignant', 'false_alarm_count', 'false_alarm_rate', 'n_normal', 'missed_lesion_count', 'n_positive',
           'ap50', 'dice_boot_ci_low', 'dice_boot_ci_high']
SERIES = [
    ('outputs', 'principale', 'Essai principal', '60 époques au plus, patience 12, graine 42'),
    ('outputs/rapid_local_30ep', 'cpu30', 'Résolutions sur CPU', '30 époques au plus, patience 3, graine 42'),
    ('outputs/rapid_local', 'rapide', 'Essai rapide', '12 époques au plus, références à 128 px, graine 42'),
]
NAMES = {'otsu': 'Otsu', 'random_forest': 'Random Forest', 'simple_cnn': 'CNN simple', 'yolo11n_seg_scratch': 'YOLO11n-seg (depuis zéro)',
         'yolo11n_seg_pretrained': 'YOLO11n-seg (préentraîné)', 'unet': 'U-Net', 'unetplusplus': 'U-Net++',
         'pretrained_unet': 'U-Net ResNet34', 'pretrained_unetplusplus': 'U-Net++ ResNet34'}


def number(v):
    if v is None or v == '':
        return None
    v = float(v)
    return round(v, 5) if math.isfinite(v) else None


def stage(run_id: str, arch: str) -> str:
    """Phase du notebook qui produit l'essai (scripts/run_experiments.py)."""
    if run_id.startswith('abl_'):
        return 'ablation'
    if run_id.startswith('tune_'):
        return 'ara_tune'
    if '_loss_' in run_id:
        return 'losses'
    if arch in ('otsu', 'random_forest', 'simple_cnn') or arch.startswith('yolo'):
        return 'baselines'
    # À 512 px, U-Net++ (16 filtres) sert à la fois à la comparaison équitable et à l'étude des résolutions.
    return 'fair' if run_id.startswith(('unet_', 'pretrained_', 'unetpp_c32')) else 'resolutions'


def polygons(mask: np.ndarray, scale: float) -> str:
    """Contours du masque, en coordonnées de l'image réduite, sous forme de tracé SVG."""
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    path = []
    for c in contours:
        if cv2.contourArea(c) * scale ** 2 < 4:
            continue
        pts = np.round(cv2.approxPolyDP(c, 0.7 / scale, True)[:, 0] * scale).astype(int)
        if len(pts) > 2:
            path.append('M' + 'L'.join(f'{x} {y}' for x, y in pts) + 'z')
    return ''.join(path)


def export_run(run: Path):
    s = json.loads((run / 'summary.json').read_text(encoding='utf-8'))
    test, val = s['test_summary'], s['val_summary']
    threshold = float(s.get('best_conf_threshold_val') or (s.get('tuning') or {}).get('best_threshold', 0.5))
    out = {'id': s['run_id'], 'arch': s['arch'], 'name': NAMES.get(s['arch'], s['arch']), 'loss': s['loss'], 'resolution': s['resolution'],
           'filters': s.get('base_channels') if s['arch'] in ('unet', 'unetplusplus') else None,
           'seed': s['seed'], 'params': s.get('n_params') or None, 'stage': stage(s['run_id'], s['arch']),
           'epochs': s.get('epochs_ran'), 'bestEpoch': s.get('best_epoch'), 'trainSeconds': number(s.get('train_time_sec')),
           'threshold': threshold, 'cpuMs': number((s.get('cpu_latency') or {}).get('mean_ms')), 'gpuMs': number((s.get('gpu_latency') or {}).get('mean_ms')),
           'valDice': number(val['dice']), 'test': {m: number(test.get(m)) for m in METRICS}}
    history = run / 'history.csv'
    if history.is_file():
        with history.open(encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        out['history'] = [[int(float(r['epoch'])), number(r['val_dice']), number(r['train_loss']), number(r['val_loss'])] for r in rows]
        out['epochs'] = out['epochs'] or len(rows)
    with (run / 'test_per_image.csv').open(encoding='utf-8') as f:
        per_image = {r['image_id']: r for r in csv.DictReader(f)}
    shapes, truth, gaps = {}, {}, []
    data = np.load(run / 'test_predictions.npz')
    for i in range(len(per_image)):
        key = f'img_{i:03d}'
        name = str(data[f'{key}__id'][0])
        mask, gt = data[f'{key}__prob'].astype(np.float32) >= threshold, data[f'{key}__gt'] > 0
        scale = min(1, WIDTH / mask.shape[1])
        row = per_image[name]
        positive = row['label_binary'] == '1'
        dice = number(row['dice']) if positive else None
        if positive:
            gaps.append(abs(2 * (mask & gt).sum() / max(1, mask.sum() + gt.sum()) - float(row['dice'])))
        shapes[name] = [polygons(mask, scale), dice]
        truth[name] = [polygons(gt, scale), row['category'], row['size_group']]
    # Contrôle : le masque reconstruit doit redonner le Dice par image enregistré par le notebook.
    out['maxGap'] = round(float(max(gaps)), 4)
    return out, shapes, truth


def export_series(root: Path, sid: str, label: str, note: str, busi: Path | None, index: dict) -> None:
    runs = sorted(p.parent for p in root.glob('runs/*/summary.json') if (p.parent / 'test_predictions.npz').is_file())
    if not runs:
        raise SystemExit(f'Aucun essai terminé dans {root}')
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(export_run, runs))
    contours = {}
    for meta, shapes, truth in results:
        contours[meta['id']] = shapes
        for name, (path, category, size) in truth.items():
            if name in index['images'] or busi is None:
                continue
            img = cv2.imdecode(np.fromfile(str(busi / f'{name}.png'), np.uint8), cv2.IMREAD_GRAYSCALE)
            h, w = img.shape
            scale = min(1, WIDTH / w)
            small = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
            file = re.sub(r'\W+', '_', name.split('/')[-1]).strip('_') + '.jpg'
            cv2.imencode('.jpg', small, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(str(OUT / 'images' / file))
            index['images'][name] = {'file': file, 'w': small.shape[1], 'h': small.shape[0], 'category': category, 'size': size, 'ref': path}
    metas = [m for m, _, _ in results]
    if wrong := [m['id'] for m in metas if m['maxGap'] > 0.01]:
        raise SystemExit(f'Masques reconstruits différents des Dice enregistrés : {wrong}')
    for m in metas:
        print(f"{sid:11s} {m['id']:42s} Dice {m['test']['dice']:.3f}  écart max de reconstruction {m['maxGap']}")
    index['series'] = [s for s in index['series'] if s['id'] != sid] + [{'id': sid, 'label': label, 'note': note, 'runs': metas}]
    (OUT / f'contours_{sid}.json').write_text(json.dumps(contours, separators=(',', ':')), encoding='utf-8')


def table(path: Path) -> list[dict]:
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--projet', type=Path, required=True, help='dossier DL_Projet (contient outputs/, data/BUSI, notebooks/)')
    ap.add_argument('--ajouter', type=Path, help='archive .zip ou dossier de résultats du notebook GPU')
    a = ap.parse_args()
    (OUT / 'images').mkdir(parents=True, exist_ok=True)
    (OUT / 'notebooks').mkdir(exist_ok=True)
    busi = a.projet / 'data' / 'BUSI'
    target = OUT / 'index.json'

    if a.ajouter:
        index = json.loads(target.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            source = a.ajouter
            if source.is_file():
                with zipfile.ZipFile(source) as z:
                    z.extractall(tmp)
                source = Path(tmp)
            runs = next((p for p in sorted(source.rglob('runs')) if p.is_dir() and any(p.glob('*/summary.json'))), None)
            if runs is None:
                raise SystemExit(f'Aucun dossier runs/ avec des essais terminés dans {a.ajouter}')
            export_series(runs.parent, 'gpu60', 'Campagne GPU', '60 époques au plus, patience 12, 512 px', busi, index)
    else:
        split = json.loads((a.projet / 'outputs/splits/split_summary.json').read_text(encoding='utf-8'))
        index = {'series': [], 'images': {}, 'split': split['split_counts'],
                 'dedup': {'groups': split['deduplication']['n_perceptual_groups'], 'pairs': split['deduplication']['n_merged_duplicate_pairs']},
                 'resize': [{'resolution': int(r['resolution']), 'lost': int(r['disappeared_letterbox_nearest_count']),
                             'mean': number(r['mean_roundtrip_mask_dice']), 'min': number(r['min_roundtrip_mask_dice'])}
                            for r in table(a.projet / 'outputs/tables/resize_lesion_audit.csv')]}
        for folder, sid, label, note in SERIES:
            export_series(a.projet / folder, sid, label, note, busi, index)
        for nb in ('MedVision_Kaggle_GPU_60ep.ipynb', 'MedVision_Smart_Colab_Kaggle.ipynb'):
            shutil.copy(a.projet / 'notebooks' / nb, OUT / 'notebooks' / nb)
    target.write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'Export écrit dans {OUT}')


if __name__ == '__main__':
    main()
