"""Cellules de la partie II (sections 14 à 19). Les entrées 'interp' sont les textes écrits après lecture des résultats."""
C = []
md = lambda s: C.append(('markdown', s.strip('\n')))
co = lambda s: C.append(('code', s.strip('\n')))
it = lambda k: C.append(('interp', k))

md(r'''
# Partie II · Étude approfondie : fiabilité, fausses alarmes et petites lésions

La partie I répond à la consigne de l'étape 1. Cette partie traite les points de la fiche d'encadrement. Elle pose six questions de recherche.

| | Question | Section |
|---|---|---|
| **Q1** | La résolution d'entrée change-t-elle la qualité, surtout sur les petites lésions ? | 16 |
| **Q2** | U-Net++ est-il meilleur que U-Net **à nombre de paramètres comparable** ? | 17 |
| **Q3** | Quel compromis entre faux positifs et faux négatifs chaque fonction de perte produit-elle ? | 18 |
| **Q4** | Que gagne-t-on avec un encodeur pré-entraîné sur ImageNet ? | 19 |
| **Q5** | Une stratégie d'apprentissage sensible au risque (**ARA-U-Net++**) réduit-elle les fausses alarmes sans perdre les petites lésions ? | 20 et 21 |
| **Q6** | Où et pourquoi les méthodes se trompent-elles ? | 22 et 23 |

## 14. Protocole révisé

| Élément | Partie I | Partie II |
|---|---|---|
| Partition | 613 / 86 / 81, groupes de quasi-doublons | **la même**, figée et versionnée |
| Redimensionnement | direct en 128 × 128 | proportions conservées, puis bandes noires (*letterbox*) |
| Dimensions des métriques | celles du réseau | **celles de l'image d'origine** |
| Augmentations | symétrie, luminosité, contraste | + rotation ± 10°, échelle, translation, gamma, *speckle*, flou |
| Seuil de décision | 0,5 pour le CNN, U-Net et U-Net++ ; réglage propre aux autres méthodes | 0,5 (**brut**), calibré (**seuil**), calibré avec surface minimale (**post**) |
| Métriques ajoutées | | HD95, ASSD, sensibilité et spécificité par image, surface faussement segmentée |
| Répétitions | une graine | trois graines pour les comparaisons principales |

Les chiffres des deux parties ne sont donc pas directement comparables entre eux. Le test ne sert qu'aux résultats rapportés : seuils, surfaces minimales et configurations sont choisis sur la validation.

**Budget.** Les calculs sont faits sur processeur. Les réseaux ont donc 8 filtres initiaux au lieu de 32, avec 40 époques au plus et une patience de 10, sans arrêt possible avant l'époque 20. Les résolutions 256 × 256 et 512 × 512 ne sont pas testées. Les entraînements sont lancés par `medvision_research/campagne_cpu.py`, qui reprend là où il s'est arrêté ; ce notebook lit leurs résultats et fait toute l'analyse.

**Un changement de protocole à signaler.** Au premier essai, sans durée minimale, ARA-U-Net++ (graine 42) s'est arrêté à l'époque 14 avec les poids de l'époque 4, alors que sa perte d'entraînement baissait encore. Ce score mesurait la règle d'arrêt et non la méthode. La durée minimale de 20 époques a donc été ajoutée, **pour toutes les configurations**, et cet entraînement a été refait. Le premier essai est conservé dans `medvision_research/results_cpu_premier_essai/` (Dice de validation 0,237, Dice de test 0,254).
''')
co(r'''
import inspect, json, hashlib, os, platform, sys, warnings
from pathlib import Path
import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from IPython.display import display
from scipy.stats import spearmanr, wilcoxon

warnings.filterwarnings('ignore')
PAQUET = Path.cwd() / 'medvision_research'
sys.path.insert(0, str(PAQUET))
import campagne_cpu as CAMPAGNE
from mvr import data as D, losses as LS, metrics as MT, models as MO, train as TR

RES = Path(os.environ.get('MVR_RESULTATS', PAQUET / 'results_cpu'))
busi = D.load_busi()
plt.rcParams.update({'figure.dpi': 110, 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#E3EAED', 'grid.linewidth': .6, 'axes.axisbelow': True})
BLEU, ORANGE, VERT, VIOLET, GRIS, ROUGE = '#16374A', '#C86A10', '#2E7D4F', '#6B4E9B', '#8A9BA5', '#B23A55'

# Reprise éventuelle de la campagne : les configurations déjà entraînées sont sautées.
LANCER_CAMPAGNE = False          # True = entraîne ce qui manque (plusieurs heures sur processeur)
if LANCER_CAMPAGNE:
    import subprocess
    subprocess.run([sys.executable, 'campagne_cpu.py'], cwd=PAQUET, check=True)

NOMS = {'unetpp_bce_dice': 'U-Net++ (BCE + Dice)', 'unetpp_bce_tversky': 'U-Net++ (BCE + Tversky fixe)', 'ara_A': 'A : perte adaptative',
        'ara_B': 'B : négatifs difficiles', 'ara_C': 'C : classification', 'ara_D': 'D : A + B', 'ara_complet': 'ARA-U-Net++ (A + B + C)',
        'unet_capacite_egale': 'U-Net (9 filtres, capacité proche)', 'unet_meme_largeur': 'U-Net (8 filtres)', 'cnn_sans_saut': 'CNN sans saut (16 filtres)',
        'otsu': 'Otsu', 'random_forest': 'Random Forest', 'yolo_coco': 'YOLO11n-seg (COCO)', 'yolo_aleatoire': 'YOLO11n-seg (poids aléatoires)',
        'unet_r34': 'U-Net, ResNet34 ImageNet', 'unetpp_r34': 'U-Net++, ResNet34 ImageNet', 'unetpp_r34_ara': 'ARA-U-Net++, ResNet34 ImageNet',
        'perte_bce': 'BCE', 'perte_dice': 'Dice', 'perte_focal': 'Focal', 'perte_tversky_50_50': 'Tversky (0,5 ; 0,5)',
        'perte_tversky_70_30': 'Tversky (0,7 ; 0,3)', 'perte_tversky_30_70': 'Tversky (0,3 ; 0,7)', 'perte_focal_tversky': 'Focal Tversky (0,3 ; 0,7)',
        'resolution_96': '96 × 96', 'resolution_256': '256 × 256',
        'tau_0.02': 'A, τ = 0,02', 'tau_0.1': 'A, τ = 0,1', 'k_0.01': 'B, K = 1 %', 'k_0.1': 'B, K = 10 %', 'k_1': 'B, K = 100 %',
        'lambda_0.5': 'B, λ = 0,5', 'lambda_2': 'B, λ = 2', 'mu_0.1': 'C, μ = 0,1', 'mu_1': 'C, μ = 1',
        'budget_long_reference': 'U-Net++ (BCE + Dice), 120 époques', 'budget_long_ara': 'ARA-U-Net++, 120 époques'}

def charger(dossier):
    """Un enregistrement par (configuration, graine, point de fonctionnement), et le détail par image de test."""
    lignes, images = [], []
    for f in sorted(dossier.glob('*/seed*/meta.json')):
        m = json.loads(f.read_text(encoding='utf-8'))
        if 'summary' not in m:
            continue
        nom, graine = f.parts[-3], int(f.parts[-2][4:])
        for point, s in m['summary'].items():
            lignes.append({'nom': nom, 'graine': graine, 'point': point, **s, 'val': m['val_summary']['Dice_all_empty1'],
                           'params_M': (m.get('params') or 0) / 1e6, 'epoques': m.get('epochs_run'), 'minutes': m['train_time_s'] / 60})
            d = pd.read_csv(f.parent / f'test_per_image_{point}.csv')
            images.append(d.assign(nom=nom, graine=graine, point=point))
    return pd.DataFrame(lignes), pd.concat(images, ignore_index=True)

RUNS, IMG = charger(RES)
print(f"{RUNS.groupby(['nom', 'graine']).ngroups} entraînements terminés sur {len(CAMPAGNE.PRIORITE)} prévus ; {RUNS.nom.nunique()} configurations")
manquants = [f'{n} (graine {g})' for n, g in CAMPAGNE.PRIORITE if not ((RUNS.nom == n) & (RUNS.graine == g)).any()]
print('Non exécutés, faute de temps de calcul :', ', '.join(manquants) or 'aucun')
print('Configuration commune :', CAMPAGNE.COMMUN)
print('Partition :', D.DEFAULT_PARTITION.name, '| SHA-256', hashlib.sha256(D.DEFAULT_PARTITION.read_bytes()).hexdigest()[:16], '…')
display(busi.df.groupby(['split', 'classe']).size().unstack().loc[['train', 'val', 'test']])
''')
md(r'''
**Contrôle de la partition.** Les deux parties doivent utiliser le même découpage, et aucun groupe de quasi-doublons ne doit être partagé entre deux ensembles. La cellule suivante s'arrête si ce n'est pas le cas.
''')
co(r'''
groupes = busi.df.groupby('group').split.nunique()
assert groupes.max() == 1, 'un groupe est présent dans deux ensembles'
p1 = pd.read_csv(Path.cwd() / 'resultats' / 'partitions.csv', encoding='utf-8-sig').set_index('id').split
assert (p1.loc[busi.df.id].to_numpy() == busi.df.split.to_numpy()).all(), "les deux parties n'utilisent pas la même partition"
print(f'{len(groupes)} groupes, aucun partagé. Partition identique à celle de la partie I pour les {len(p1)} images.')
''')

md(r'''
### 14.1 Audit de la fuite de données

BUSI contient des images presque identiques. La première version du projet les regroupait avec une empreinte moyenne 16 × 16, trop stricte pour reconnaître une image légèrement recadrée ou décalée. La cellule suivante refait ce découpage et compte les images de test qui avaient une quasi-copie dans l'entraînement, selon le critère actuel. Elle montre ensuite trois de ces paires.
''')
co(r'''
from PIL import Image
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

def empreinte_moyenne(identifiant):
    g = np.asarray(Image.open(D.busi_dir() / identifiant).convert('RGB').convert('L').resize((16, 16), Image.Resampling.BILINEAR))
    return hashlib.sha256(np.packbits(g > g.mean()).tobytes()).hexdigest()      # même identifiant que la première version

def plis(groupes=None):
    if groupes is None: f = StratifiedKFold(10, shuffle=True, random_state=42).split(np.zeros(len(busi.df)), busi.df.classe)
    else: f = StratifiedGroupKFold(10, shuffle=True, random_state=42).split(np.zeros(len(busi.df)), busi.df.classe, groups=groupes)
    f = [te for _, te in f]; return np.concatenate(f[2:]), f[0]

G = busi.df.group.to_numpy(); ancien = busi.df.id.map(empreinte_moyenne).to_numpy(); bilan = []
for nom, g in (('Tirage aléatoire', None), ('Première version (empreinte 16 × 16)', ancien), ('Version actuelle (groupes stricts)', G)):
    tr, te = plis(g); touche = te[np.isin(G[te], G[tr])]
    bilan.append({'Découpage': nom, 'Images de test': len(te), 'Avec une quasi-copie dans l\'entraînement': len(touche), 'Part (%)': 100 * len(touche) / len(te)})
    if nom.startswith('Première'): tr_v0, te_v0 = tr, touche
display(pd.DataFrame(bilan).style.hide(axis='index').format({'Part (%)': '{:.1f}'}, decimal=','))

mini = lambda k: cv2.resize(busi.images[k], (64, 64)).astype(float)
paires = []
for k in te_v0:                                          # pour chaque image touchée : sa plus proche voisine de l'entraînement
    v = [j for j in tr_v0 if G[j] == G[k]]; j = max(v, key=lambda j: np.corrcoef(mini(k).ravel(), mini(j).ravel())[0, 1]); paires.append((np.corrcoef(mini(k).ravel(), mini(j).ravel())[0, 1], k, j))
paires = sorted(paires, reverse=True)[::max(1, len(paires) // 3)][:3]
fig, axs = plt.subplots(2, 3, figsize=(8.5, 5))
for c_, (r_, k, j) in enumerate(paires):
    for l_, (n_, q_) in enumerate((('Test', k), ('Entraînement', j))):
        ax = axs[l_, c_]; ax.imshow(busi.images[q_], cmap='gray'); ax.axis('off'); ax.set_title(f'{n_} : {busi.df.id[q_]}', fontsize=7.5)
        if busi.masks[q_].any(): ax.contour(busi.masks[q_], [.5], colors=[ORANGE], linewidths=1.1)
plt.tight_layout(); plt.show()
''')
it('fuite')

md(r'''
## 15. Préparation des images, métriques et statistiques

### 15.1 Conserver les proportions

Un redimensionnement direct en carré déforme les lésions. Ici, le côté le plus long est ramené à la taille d'entrée (interpolation bilinéaire pour l'image, plus proche voisin pour le masque), puis l'image est complétée par des bandes noires. Ces bandes sont exclues de la perte et retirées avant toute mesure.
''')
co(r'''
candidats = [k for k in busi.idx('train') if busi.masks[k].any()]
i = int(max(candidats, key=lambda k: busi.images[k].shape[1] / busi.images[k].shape[0]))
img, masque = busi.images[i], busi.masks[i]
lb = D.letterbox_params(*img.shape, 128)
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
for ax, (titre, im, mk) in zip(axs, [(f'Origine {img.shape[1]} × {img.shape[0]}', img, masque),
                                     ('Redimensionnement direct 128 × 128', cv2.resize(img, (128, 128)), cv2.resize(masque.astype(np.uint8), (128, 128), interpolation=cv2.INTER_NEAREST) > 0),
                                     ('Proportions conservées 128 × 128', D.letterbox_image(img, lb), D.letterbox_mask(masque, lb))]):
    ax.imshow(im, cmap='gray'); ax.set_title(titre); ax.axis('off'); ax.contour(mk, [.5], colors=[ORANGE], linewidths=1.2)
plt.tight_layout(); plt.show()

perte = D.vanishing_report(busi, sizes=(96, 128, 256, 512)).rename(columns={
    'size': 'Taille', 'lesion_images_vanished': 'Images dont la lésion disparaît', 'components_lost': 'Composantes perdues',
    'components_total': 'Composantes', 'median_area_error_pct': 'Erreur de surface médiane (%)', 'p95_area_error_pct': 'Erreur de surface, 95ᵉ centile (%)'})
display(perte.style.hide(axis='index').format(precision=2, decimal=','))
''')
it('resize')
md(r'''
### 15.2 Définition des métriques

Pour un masque de référence $Y$ et un masque prédit $P$, de contours $\partial Y$ et $\partial P$ :

$$\mathrm{Dice}=\frac{2|P\cap Y|}{|P|+|Y|},\qquad \mathrm{IoU}=\frac{|P\cap Y|}{|P\cup Y|}$$

$$D=\{d(p,\partial Y)\}_{p\in\partial P}\cup\{d(y,\partial P)\}_{y\in\partial Y},\qquad \mathrm{HD95}=P_{95}(D),\qquad \mathrm{ASSD}=\overline{D}$$

HD95 est le 95ᵉ centile des distances entre contours et ASSD leur moyenne, en pixels de l'image d'origine.

**Conventions**
- Dice, IoU, précision, rappel, HD95 et ASSD sont moyennés sur les images **avec** lésion.
- Si rien n'est prédit sur une image avec lésion, le Dice vaut 0 et les distances valent la diagonale de l'image.
- Une image est *détectée* si au moins un pixel est prédit. Une lésion est *localisée* si le Dice atteint 0,5 et *manquée* si le rappel est inférieur à 0,1.
- Sur une image normale, on compte la fausse alarme et on mesure la **surface** faussement segmentée : un pixel isolé et une grande région n'ont pas la même gravité.
- Pour la mAP, une instance est une composante connexe du masque et son score est la probabilité moyenne de ses pixels.

Les fonctions sont contrôlées sur des formes dont le résultat est connu.
''')
co(r'''
a = np.zeros((100, 100), bool); a[20:60, 20:60] = True
b = np.roll(a, 5, axis=1)                                   # même carré, décalé de 5 pixels
m = MT.image_metrics(b, a)
assert np.isclose(m['Dice'], 2 * 35 * 40 / (2 * 1600)) and np.isclose(m['HD95'], 5)
assert MT.image_metrics(a, a)['HD95'] == 0 and MT.image_metrics(a, a)['Dice'] == 1
vide = MT.image_metrics(np.zeros_like(a), a)
assert vide['Dice'] == 0 and np.isclose(vide['HD95'], np.hypot(100, 100))
z = torch.randn(2, 1, 32, 32); y = torch.zeros(2, 1, 32, 32); y[0, 0, 8:24, 8:24] = 1; v = torch.ones_like(y)
assert torch.isclose(LS.tversky_loss(z, y, v, .5, .5), LS.dice_loss(z, y, v), atol=2e-2)      # Tversky(0,5 ; 0,5) = Dice, au lissage près
print('Contrôles réussis : Dice, HD95, prédiction vide, équivalence Tversky / Dice.')
''')

md(r'''
### 15.3 Outils statistiques

Deux sources de variation sont séparées :
- la **graine** mesure la variabilité de l'entraînement (moyenne ± écart-type sur trois graines) ;
- le **bootstrap apparié** mesure la variabilité due aux images de test. Il rééchantillonne les groupes de quasi-doublons (2 000 tirages) sur la différence de Dice image par image.

Une différence est dite *établie* seulement si son intervalle de confiance à 95 % ne contient pas 0. Les valeurs $p$ du test de Wilcoxon sont corrigées par la méthode de Holm dans chaque famille de comparaisons.
''')
co(r'''
def ms(s, d=3):
    """Moyenne, et écart-type s'il y a plusieurs graines."""
    s = pd.Series(s).dropna()
    if s.empty: return '–'
    t = f'{s.mean():.{d}f}' + (f' ± {s.std(ddof=1):.{d}f}' if len(s) > 1 else '')
    return t.replace('.', ',')

surface_rel = {busi.df.id[i]: busi.masks[i].mean() for i in range(len(busi.df))}
COUPES = np.quantile([surface_rel[busi.df.id[i]] for i in busi.idx('train') if busi.masks[i].any()], [1/3, 2/3])
IMG['taille'] = np.select([~IMG.has_lesion, IMG.id.map(surface_rel) <= COUPES[0], IMG.id.map(surface_rel) <= COUPES[1]], ['normale', 'petite', 'moyenne'], 'grande')

def tableau(noms, point='post', extra=()):
    """Résultats de test ; moyenne ± écart-type lorsque plusieurs graines existent."""
    out = []
    for n in noms:
        r = RUNS[(RUNS.nom == n) & (RUNS.point == point)]
        if r.empty: continue
        g = IMG[(IMG.nom == n) & (IMG.point == point)]
        ligne = {'Configuration': NOMS.get(n, n), 'Graines': r.graine.nunique(), 'Score val.': ms(r.val), 'Dice': ms(r.Dice),
                 'Dice petites': ms(g[g.taille == 'petite'].groupby('graine').Dice.mean()), 'IoU': ms(r.IoU), 'Précision': ms(r.Precision), 'Rappel': ms(r.Recall),
                 'HD95 (px)': ms(r.HD95, 1), 'ASSD (px)': ms(r.ASSD, 1), 'Sensibilité image (%)': ms(100 * r.Sensitivity_img, 1), 'Fausses alarmes (%)': ms(100 * r.FA_rate, 1),
                 'Surface FP normales (%)': ms(r.false_area_normal_pct, 2), 'Lésions manquées': ms(r.missed_count, 1)}
        ligne.update({k: f(r) for k, f in extra})
        out.append(ligne)
    return pd.DataFrame(out).style.hide(axis='index').set_properties(subset=['Configuration'], **{'text-align': 'left', 'white-space': 'nowrap'})

def ecart(a, b, point='post', n=2000):
    """Différence appariée de Dice a - b sur les images avec lésion, moyennée sur les graines communes."""
    f = lambda x: IMG[(IMG.nom == x) & (IMG.point == point) & IMG.has_lesion].pivot_table(index='id', columns='graine', values='Dice')
    A, B = f(a), f(b); graines = sorted(set(A) & set(B))
    if not graines: return None
    d = (A[graines] - B[graines]).mean(axis=1); par_graine = (A[graines] - B[graines]).mean()
    grp = busi.df.set_index('id').loc[d.index, 'group'].to_numpy(); membres = [np.flatnonzero(grp == g) for g in np.unique(grp)]
    rng = np.random.default_rng(42); x = d.to_numpy()
    boot = [x[np.concatenate([membres[k] for k in rng.integers(len(membres), size=len(membres))])].mean() for _ in range(n)]
    bas, haut = np.percentile(boot, [2.5, 97.5])
    return {'Comparaison (A − B)': f'{NOMS.get(a, a)} − {NOMS.get(b, b)}', 'Graines': len(graines), 'Écart de Dice': x.mean(), 'IC bas': bas, 'IC haut': haut,
            'p': wilcoxon(x)[1] if np.any(x) else 1., 'Écart par graine': ' ; '.join(f'{v:+.3f}' for v in par_graine).replace('.', ','), 'Conclusion': 'écart établi' if bas * haut > 0 else 'écart non établi'}

def comparer(paires, **k):
    """Famille de comparaisons appariées, avec correction de Holm."""
    t = pd.DataFrame([e for e in (ecart(a, b, **k) for a, b in paires) if e])
    if t.empty: return t
    ordre = t.p.argsort().to_numpy()
    holm = np.maximum.accumulate(t.p.to_numpy()[ordre] * np.arange(len(t), 0, -1)).clip(max=1)
    t.insert(t.columns.get_loc('p') + 1, 'p (Holm)', pd.Series(holm, index=ordre).sort_index().to_numpy())
    return t

def montrer(t):
    if t.empty: return 'comparaison indisponible'
    return t.style.hide(axis='index').format({'Écart de Dice': '{:+.3f}', 'IC bas': '{:+.3f}', 'IC haut': '{:+.3f}', 'p': '{:.3f}', 'p (Holm)': '{:.3f}'}, decimal=',')

effectifs = IMG[(IMG.nom == 'unetpp_bce_dice') & (IMG.graine == 42) & (IMG.point == 'post')].taille.value_counts()
print(f"Seuils de taille fixés sur l'entraînement : petite ≤ {100 * COUPES[0]:.1f} % de l'image, grande > {100 * COUPES[1]:.1f} %")
print('Effectifs du test :', effectifs.to_dict())
''')

md(r'''
## 16. Q1 · Effet de la résolution

Même réseau (U-Net++, 8 filtres), même budget et même graine : seule la taille d'entrée change. Comme les métriques sont calculées à la taille d'origine, les résolutions sont comparables.
''')
co(r'''
etiquette = {'resolution_96': 96, 'unetpp_bce_dice': 128, 'resolution_256': 256}
ordre = [n for n in etiquette if n in set(RUNS.nom)]
r42 = RUNS[(RUNS.graine == 42) & (RUNS.point == 'post')].set_index('nom')
g42 = IMG[(IMG.graine == 42) & (IMG.point == 'post')]
res = pd.DataFrame([{'Entrée (px)': etiquette[n], 'Score val.': r42.val[n], 'Dice': r42.Dice[n], **{f'Dice {t}s': g42[(g42.nom == n) & (g42.taille == t)].Dice.mean() for t in ('petite', 'moyenne', 'grande')},
                     'HD95 (px)': r42.HD95[n], 'ASSD (px)': r42.ASSD[n], 'Fausses alarmes (%)': 100 * r42.FA_rate[n], 'Époques': r42.epoques[n]} for n in ordre])
display(res.style.hide(axis='index').format(precision=3, decimal=',').format('{:.1f}', subset=['HD95 (px)', 'ASSD (px)', 'Fausses alarmes (%)'], decimal=',').format('{:.0f}', subset=['Entrée (px)', 'Époques']))
fig, axs = plt.subplots(1, 2, figsize=(9, 2.9)); x = res['Entrée (px)'].astype(str)
axs[0].plot(x, res['Dice'], 'o-', color=BLEU, label='toutes les lésions'); axs[0].plot(x, res['Dice petites'], 's--', color=ORANGE, label='petites lésions')
axs[0].set(ylim=(0, 1), title='Dice de test', xlabel='Entrée (pixels)'); axs[0].legend(frameon=False)
axs[1].plot(x, res['HD95 (px)'], 'o-', color=BLEU); axs[1].set(ylim=(0, 1.12 * res['HD95 (px)'].max()), title="HD95 (pixels d'origine ; plus bas = mieux)", xlabel='Entrée (pixels)')
plt.tight_layout(); plt.show()
display(montrer(comparer([('unetpp_bce_dice', 'resolution_96'), ('resolution_256', 'unetpp_bce_dice')])))
''')
it('Q1')

md(r'''
## 17. Q2 · U-Net et U-Net++ à capacité comparable

À largeur égale, U-Net++ a plus de paramètres que U-Net. Une différence de score pourrait donc venir de la taille du réseau et non des connexions imbriquées. On compare U-Net++ (8 filtres) au U-Net dont le nombre de paramètres est le plus proche (9 filtres), avec trois graines. Un CNN sans connexions de saut et un U-Net de même largeur complètent l'étude.
''')
co(r'''
def macs(modele, taille=128):
    """Multiplications-additions des convolutions pour une image (en milliards)."""
    total, crochets = [0], []
    def compter(mod, e, s):
        conv = isinstance(mod, torch.nn.Conv2d)
        total[0] += mod.weight.numel() // (mod.out_channels if conv else mod.in_channels) * (s if conv else e[0])[0].numel()
    for m_ in modele.modules():
        if isinstance(m_, (torch.nn.Conv2d, torch.nn.ConvTranspose2d)): crochets.append(m_.register_forward_hook(compter))
    modele.eval()
    with torch.no_grad(): modele(torch.zeros(1, 3, taille, taille))
    for h in crochets: h.remove()
    return total[0] / 1e9

cap = []
for n in CAMPAGNE.ETUDES['capacite'] + ['unet_r34', 'unetpp_r34']:
    mod = MO.build_model(dict(CAMPAGNE.config(n), pretrained=False))
    cap.append({'Réseau': NOMS[n], 'Paramètres (M)': MO.n_params(mod) / 1e6, 'GMAC par image (128 px)': macs(mod)})
display(pd.DataFrame(cap).style.hide(axis='index').format(precision=2, decimal=','))
display(tableau(CAMPAGNE.ETUDES['capacite']))
display(montrer(comparer([('unetpp_bce_dice', 'unet_capacite_egale'), ('unet_meme_largeur', 'cnn_sans_saut')])))
''')
it('Q2')
co(r'''
fig, axs = plt.subplots(1, 3, figsize=(12.5, 3))
for n, coul in (('unet_capacite_egale', VERT), ('unetpp_bce_dice', BLEU), ('ara_complet', ORANGE)):
    for k, f in enumerate(sorted((RES / n).glob('seed*/history.csv'))):
        h = pd.read_csv(f)
        axs[2].plot(h.epoch, h.val_dice, color=coul, lw=1.4, alpha=1 if k == 0 else .45, label=NOMS[n] if k == 0 else None)
        if k == 0:                                           # graine 42 : entraînement (tirets) et validation (trait plein)
            for ax, grandeur in ((axs[0], 'loss'), (axs[1], 'dice')):
                ax.plot(h.epoch, h[f'train_{grandeur}'], color=coul, lw=1.3, ls='--'); ax.plot(h.epoch, h[f'val_{grandeur}'], color=coul, lw=1.5)
axs[0].set(title='Perte, graine 42', xlabel='Époque'); axs[1].set(title='Dice, graine 42', xlabel='Époque', ylim=(0, 1)); axs[2].set(title='Dice de validation, toutes les graines', xlabel='Époque', ylim=(0, 1))
fig.legend(*axs[2].get_legend_handles_labels(), frameon=False, ncol=3, fontsize=8, loc='upper center', bbox_to_anchor=(.5, 1.07))
fig.text(.5, -.03, "Tirets : entraînement ; trait plein : validation. Chaque perte a sa propre échelle : seules leurs formes se comparent.", ha='center', fontsize=8)
plt.tight_layout(); plt.show()
ep = RUNS[(RUNS.point == 'post') & (RUNS.epoques > 0)]
print(f"Époques effectuées : médiane {ep.epoques.median():.0f}, de {ep.epoques.min():.0f} à {ep.epoques.max():.0f} ; {int((ep.epoques >= CAMPAGNE.COMMUN['epochs']).sum())} entraînements sur {len(ep)} atteignent la limite de {CAMPAGNE.COMMUN['epochs']} époques.")
''')
it('convergence')

md(r'''
## 18. Q3 · Fonctions de perte

Avec $TP$, $FP$ et $FN$ calculés sur les probabilités :

$$\mathcal L_{\text{Tversky}}=1-\frac{TP+\varepsilon}{TP+\alpha FP+\beta FN+\varepsilon},\qquad \mathcal L_{\text{Focal}}=-\alpha_t(1-p_t)^{\gamma}\log p_t,\qquad \mathcal L_{\text{Focal Tversky}}=(\mathcal L_{\text{Tversky}})^{0{,}75}$$

Un $\beta$ élevé pénalise les faux négatifs, un $\alpha$ élevé les faux positifs. Sept pertes sont comparées sur le même U-Net++. Tversky (0,5 ; 0,5), planifiée dans la campagne, reste sans entraînement complet. La section 15.2 vérifie son équivalence numérique avec Dice à la précision du terme de lissage. Le seuil de chaque modèle est calibré sur la validation.
''')
co(r'''
pertes = [n for n in CAMPAGNE.ETUDES['pertes'] if n in set(RUNS.nom)]
t = RUNS[(RUNS.graine == 42) & RUNS.nom.isin(pertes) & (RUNS.point == 'thr')].set_index('nom').loc[pertes]
th = IMG[(IMG.graine == 42) & (IMG.point == 'thr')]
vue = pd.DataFrame({'Perte': ['BCE + Dice (référence)' if n == 'unetpp_bce_dice' else NOMS[n] for n in pertes], 'Seuil (val.)': t.threshold.to_numpy(), 'Dice': t.Dice.to_numpy(),
                    'Dice petites': [th[(th.nom == n) & (th.taille == 'petite')].Dice.mean() for n in pertes], 'Précision': t.Precision.to_numpy(), 'Rappel': t.Recall.to_numpy(),
                    'HD95 (px)': t.HD95.to_numpy(), 'Fausses alarmes (%)': 100 * t.FA_rate.to_numpy(), 'Surface FP normales (%)': t.false_area_normal_pct.to_numpy()})
display(vue.style.hide(axis='index').format(precision=3, decimal=',').format('{:.2f}', subset=['Seuil (val.)', 'Surface FP normales (%)'], decimal=',').format('{:.1f}', subset=['HD95 (px)', 'Fausses alarmes (%)'], decimal=','))
fig, ax = plt.subplots(figsize=(8.4, 3.6))
for k, (_, r) in enumerate(vue.iterrows()):
    ax.scatter(r['Rappel'], r['Précision'], s=190, color=ORANGE if 'référence' in r['Perte'] else BLEU, zorder=3, label=f"{k + 1}. {r['Perte']}", alpha=.9)
    ax.text(r['Rappel'], r['Précision'], k + 1, color='white', ha='center', va='center', fontsize=8, zorder=4)
ax.legend(frameon=False, fontsize=7.5, loc='center left', bbox_to_anchor=(1, .5), markerscale=.45); ax.margins(.12); ax.set(xlabel='Rappel (pixels, images avec lésion)', ylabel='Précision', title='Compromis entre faux négatifs et faux positifs'); plt.tight_layout(); plt.show()
display(montrer(comparer([(n, 'unetpp_bce_dice') for n in pertes if n != 'unetpp_bce_dice'], point='thr')))
''')
it('Q3')

md(r'''
## 19. Q4 · Encodeur pré-entraîné

U-Net et U-Net++ reçoivent **le même encodeur** ResNet34 pré-entraîné sur ImageNet. La comparaison entre les deux architectures reste ainsi équitable. Les images d'ImageNet ne sont pas des échographies : le gain attendu vient des filtres génériques (contours, textures), difficiles à apprendre avec 613 images.
''')
co(r'''
display(tableau(CAMPAGNE.ETUDES['preentrainement'], extra=[('Paramètres (M)', lambda r: ms(r.params_M, 2))]))
display(montrer(comparer([('unetpp_r34', 'unetpp_bce_dice'), ('unet_r34', 'unet_capacite_egale'), ('unetpp_r34', 'unet_r34'), ('unetpp_r34_ara', 'unetpp_r34')])))
''')
it('Q4')
