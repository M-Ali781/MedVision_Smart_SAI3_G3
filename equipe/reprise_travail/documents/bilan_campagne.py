"""Chiffres de la campagne CPU à reprendre dans les textes (notebook, article, rapport, présentation).

    python bilan_campagne.py <dossier_temporaire>
Réutilise les calculs de deep-learning/figures_article_controle.py, dont les sorties vont dans le dossier temporaire.
"""
import json
import runpy
import sys
from pathlib import Path

DL = Path(__file__).resolve().parents[3] / 'deep-learning'
RES = DL / 'medvision_research' / 'results_cpu'
if len(sys.argv) != 2:
    sys.exit(__doc__)
sys.argv = ['figures_article_controle.py', str(RES), sys.argv[1]]
m = runpy.run_path(str(DL / 'figures_article_controle.py'))
RUNS, IMG, ecart = m['RUNS'], m['IMG'], m['ecart']
sys.path.insert(0, str(DL / 'medvision_research'))
import campagne_cpu as C  # noqa: E402

presents = set(RUNS.nom)
for etude, noms in C.ETUDES.items():
    print(f'\n## {etude}  (graine 42, point calibré)')
    print(f"{'configuration':24s} {'val':>6s} {'Dice':>6s} {'petites':>7s} {'HD95':>6s} {'sens%':>6s} {'FA/14':>5s} {'manq.':>5s} {'époques':>8s}")
    for n in noms:
        r = RUNS[(RUNS.nom == n) & (RUNS.graine == 42) & (RUNS.point == 'post')]
        if r.empty:
            print(f'{n:24s} en attente')
            continue
        r = r.iloc[0]
        g = IMG[(IMG.nom == n) & (IMG.graine == 42) & (IMG.point == 'post') & IMG.small]
        meta = json.loads((RES / n / 'seed42' / 'meta.json').read_text(encoding='utf-8'))
        ep = f"{meta.get('best_epoch', '-')}/{meta.get('epochs_run', '-')}"
        print(f'{n:24s} {r.val:6.3f} {r.Dice:6.3f} {g.Dice.mean():7.3f} {r.HD95:6.1f} {100 * r.Sensitivity_img:6.1f} '
              f'{14 * r.FA_rate:5.0f} {r.missed_count:5.0f} {ep:>8s}')

print('\n## Écarts de Dice appariés')
for a, b in [('resolution_256', 'unetpp_bce_dice'), ('budget_long_ara', 'budget_long_reference'), ('budget_long_reference', 'unetpp_bce_dice'),
             ('budget_long_ara', 'ara_complet'), ('unetpp_r34_ara', 'unetpp_r34')]:
    if {a, b} <= presents:
        n, d, bas, haut, _, etabli = ecart(a, b)
        print(f"{a} - {b} : {d:+.3f} [{bas:+.3f} ; {haut:+.3f}] {n} graine(s), {'établi' if etabli else 'NON établi'}")
    else:
        print(f'{a} - {b} : en attente')
