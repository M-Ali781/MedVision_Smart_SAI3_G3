"""Campagne réduite, exécutable sans GPU, qui couvre chaque expérience de la fiche d'encadrement.

    python campagne_cpu.py --liste            # programme et état d'avancement
    python campagne_cpu.py                    # exécute ce qui manque (relançable ; plusieurs processus possibles)

Différences avec la campagne GPU complète (run.py) : réseaux de 8 filtres initiaux au lieu de 32, 40 époques au plus
(patience 10, pas d'arrêt avant l'époque 20), 512 px non testé. Partition, prétraitement, pertes, calibration et métriques sont identiques.
Chaque configuration n'est entraînée qu'une fois, même si elle apparaît dans plusieurs études (voir ETUDES).
Résultats : results_cpu/<configuration>/seed<graine>/
Les essais avec --epoques ont leur propre dossier afin de préserver les résultats du protocole.
"""
import argparse
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
RESULTATS = ICI / 'results_cpu'
COMMUN = dict(arch='unetpp', base=8, depth=5, size=128, loss='bce_dice', lr=1e-3, wd=1e-4, batch=16, epochs=40, patience=10, min_epochs=20, augment=True)
ARA = dict(loss='ara', tversky_ab=(0.3, 0.7))
TAU, K, LAMBDA, MU = 0.05, 0.05, 1.0, 0.5       # valeurs de départ proposées dans la fiche, fixées AVANT les essais
A, B, C = dict(adaptive=True, tau=TAU), dict(hn_lambda=LAMBDA, hn_k=K), dict(aux_cls=True, cls_mu=MU)
R34 = dict(encoder='resnet34', pretrained=True, lr=3e-4)
UNET_EGAL = 9                                    # largeur de U-Net la plus proche en paramètres de U-Net++ (8 filtres) ; vérifié au lancement

CONFIGS = {
    'unetpp_bce_dice': {},                                                    # référence de toutes les études
    'unetpp_bce_tversky': {**ARA}, 'ara_A': {**ARA, **A}, 'ara_B': {**ARA, **B}, 'ara_C': {**ARA, **C},
    'ara_D': {**ARA, **A, **B}, 'ara_complet': {**ARA, **A, **B, **C},
    'unet_capacite_egale': dict(arch='unet', base=UNET_EGAL), 'unet_meme_largeur': dict(arch='unet'), 'cnn_sans_saut': dict(arch='cnn', base=16),
    'otsu': dict(arch='otsu'), 'random_forest': dict(arch='rf'),
    'yolo_coco': dict(arch='yolo', pretrained=True), 'yolo_aleatoire': dict(arch='yolo', pretrained=False),
    'unet_r34': dict(arch='smp_unet', **R34), 'unetpp_r34': dict(arch='smp_unetpp', **R34),
    'unetpp_r34_ara': dict(arch='smp_unetpp', **R34, **ARA, **A, **B, **C),
    'perte_bce': dict(loss='bce'), 'perte_dice': dict(loss='dice'), 'perte_focal': dict(loss='focal'),
    'perte_tversky_50_50': dict(loss='tversky', tversky_ab=(0.5, 0.5)), 'perte_tversky_70_30': dict(loss='tversky', tversky_ab=(0.7, 0.3)),
    'perte_tversky_30_70': dict(loss='tversky', tversky_ab=(0.3, 0.7)), 'perte_focal_tversky': dict(loss='focal_tversky', tversky_ab=(0.3, 0.7)),
    'resolution_96': dict(size=96), 'resolution_256': dict(size=256),
    'tau_0.02': {**ARA, **A, 'tau': 0.02}, 'tau_0.1': {**ARA, **A, 'tau': 0.1},
    'k_0.01': {**ARA, **B, 'hn_k': 0.01}, 'k_0.1': {**ARA, **B, 'hn_k': 0.1}, 'k_1': {**ARA, **B, 'hn_k': 1.0},
    'lambda_0.5': {**ARA, **B, 'hn_lambda': 0.5}, 'lambda_2': {**ARA, **B, 'hn_lambda': 2.0},
    'mu_0.1': {**ARA, **C, 'cls_mu': 0.1}, 'mu_1': {**ARA, **C, 'cls_mu': 1.0},
    # Contrôle ajouté le 13 décembre après lecture des courbes : 40 époques suffisent-elles à ARA-U-Net++ ?
    'budget_long_reference': dict(epochs=120, patience=20), 'budget_long_ara': {**ARA, **A, **B, **C, 'epochs': 120, 'patience': 20},
}
ETUDES = {
    'ablation': ['unetpp_bce_dice', 'unetpp_bce_tversky', 'ara_A', 'ara_B', 'ara_C', 'ara_D', 'ara_complet'],
    'capacite': ['cnn_sans_saut', 'unet_meme_largeur', 'unet_capacite_egale', 'unetpp_bce_dice'],
    'pertes': ['perte_bce', 'perte_dice', 'unetpp_bce_dice', 'perte_focal', 'perte_tversky_50_50', 'perte_tversky_70_30',
               'perte_tversky_30_70', 'perte_focal_tversky'],
    'resolution': ['resolution_96', 'unetpp_bce_dice', 'resolution_256'],
    'preentrainement': ['unet_capacite_egale', 'unetpp_bce_dice', 'unet_r34', 'unetpp_r34', 'unetpp_r34_ara'],
    'references': ['otsu', 'random_forest', 'yolo_aleatoire', 'yolo_coco'],
    'sensibilite_ara': ['tau_0.02', 'ara_A', 'tau_0.1', 'k_0.01', 'ara_B', 'k_0.1', 'k_1', 'lambda_0.5', 'lambda_2', 'mu_0.1', 'ara_C', 'mu_1'],
    'budget': ['unetpp_bce_dice', 'budget_long_reference', 'ara_complet', 'budget_long_ara'],
}
# Ordre de priorité : ce qui répond aux demandes « au minimum » de la fiche passe d'abord.
PRIORITE = ([(n, 42) for n in ('unetpp_bce_dice', 'ara_complet', 'unet_capacite_egale', 'unetpp_bce_tversky', 'ara_A', 'ara_B', 'ara_C', 'ara_D')] +
            [(n, g) for g in (43, 44) for n in ('unetpp_bce_dice', 'ara_complet', 'unet_capacite_egale')] +
            [(n, 42) for n in ('otsu', 'random_forest', 'cnn_sans_saut', 'unet_meme_largeur', 'unet_r34', 'unetpp_r34', 'yolo_coco', 'yolo_aleatoire',
                               'perte_bce', 'perte_dice', 'perte_tversky_50_50', 'perte_tversky_70_30', 'perte_tversky_30_70', 'perte_focal',
                               'perte_focal_tversky', 'resolution_96', 'resolution_256', 'unetpp_r34_ara', 'budget_long_ara', 'budget_long_reference',
                               'tau_0.02', 'tau_0.1', 'k_0.01', 'k_0.1', 'k_1', 'lambda_0.5', 'lambda_2', 'mu_0.1', 'mu_1')])


def config(nom):
    return {**COMMUN, **CONFIGS[nom]}


def termine(nom, graine, resultats=None):
    f = (resultats or RESULTATS) / nom / f'seed{graine}' / 'meta.json'
    try:
        return 'summary' in json.loads(f.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return False


def reserver(dossier):
    """Le système libère le verrou si l'entraînement est interrompu."""
    from filelock import FileLock, Timeout

    dossier.mkdir(parents=True, exist_ok=True)
    verrou = FileLock(dossier / 'en_cours.lock')
    try:
        verrou.acquire(timeout=0)
    except Timeout:
        return None
    return verrou


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--liste', action='store_true')
    ap.add_argument('--epoques', type=int, help="limite le nombre d'époques (test rapide)")
    ap.add_argument('--minutes', type=float, help="budget de la séance pour les entraînements de réseaux")
    ap.add_argument('--seulement', default='')
    a = ap.parse_args()
    if a.epoques is not None and a.epoques < 1:
        ap.error('--epoques doit être positif')
    if a.minutes is not None and (not math.isfinite(a.minutes) or a.minutes <= 0):
        ap.error('--minutes doit être un nombre positif et fini')
    debut = time.monotonic()
    deadline = debut + 60 * a.minutes if a.minutes is not None else None
    resultats = RESULTATS if a.epoques is None else RESULTATS.with_name(f'{RESULTATS.name}_essai_{a.epoques}ep')
    if a.liste:
        for n, g in PRIORITE:
            checkpoint = resultats / n / f'seed{g}' / 'training_checkpoint.pt'
            etat = 'fait' if termine(n, g, resultats) else ('en cours ou à reprendre' if checkpoint.is_file() else 'à faire')
            print(f'{etat:<23} {n} (graine {g})')
        print(sum(termine(n, g, resultats) for n, g in PRIORITE), '/', len(PRIORITE))
        return
    if os.name == 'nt':                     # pas de mise en veille pendant le calcul
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    from mvr.models import matched_unet_base
    from mvr.train import TrainingPaused
    from run import run_one
    assert matched_unet_base(COMMUN['base']) == UNET_EGAL, matched_unet_base(COMMUN['base'])
    selection = set(filter(None, a.seulement.split(',')))
    for nom, graine in PRIORITE:
        if deadline is not None and time.monotonic() >= deadline:
            break
        if (selection and nom not in selection) or termine(nom, graine, resultats):
            continue
        dossier = resultats / nom / f'seed{graine}'
        verrou = reserver(dossier)
        if verrou is None:
            continue
        try:
            if termine(nom, graine, resultats):
                continue
            c = config(nom)
            if a.epoques is not None:
                c['epochs'] = a.epoques
            t = time.time()
            print(f'=== {time.strftime("%H:%M")} {nom} graine {graine}', flush=True)
            run_one(c, graine, dossier, 'cpu', resume=True, deadline=deadline)
            print(f'--- {nom} graine {graine} : {(time.time() - t) / 60:.1f} min', flush=True)
        except TrainingPaused:
            print(f'PAUSE {nom} graine {graine}. Le prochain lancement reprend à la dernière époque complète.', flush=True)
            break
        except Exception:
            traceback.print_exc()
            print(f'ECHEC {nom} graine {graine}', flush=True)
        finally:
            verrou.release()
    print('FIN', flush=True)


if __name__ == '__main__':
    main()
