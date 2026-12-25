"""Cellules de la partie II (sections 20 à 26)."""
from partie2a import C, co, it, md

md(r'''
## 20. Q5 · ARA-U-Net++ : un apprentissage adapté au contenu de l'image

### 20.1 Méthode

L'architecture U-Net++ ne change pas. Ce qui change, c'est ce que le réseau apprend de chaque type d'image.

**A. Perte adaptative à la taille.** Pour une image avec une lésion de surface relative $r_i$ :
$$\beta_i=0{,}5+0{,}3\,e^{-r_i/\tau},\qquad \alpha_i=1-\beta_i$$
Une petite lésion reçoit $\beta_i$ proche de 0,8 : la manquer coûte plus cher. Une grande lésion retrouve un coefficient proche de 0,5. La surface réelle ne sert que pendant l'entraînement.

**B. Négatifs difficiles.** Sur chaque image normale, les $K$ pixels les plus suspects sont pénalisés :
$$\mathcal L_{HN}=-\frac1K\sum_{j\in\mathrm{TopK}(p)}\log(1-p_j)=\frac1K\sum_{j\in\mathrm{TopK}(z)}\mathrm{softplus}(z_j)$$
La seconde forme, calculée sur les logits $z$, est stable numériquement.

**C. Branche de classification.** Une moyenne globale sur le goulot de l'encodeur, suivie d'une couche linéaire, prédit si l'image contient une lésion.

$$\mathcal L_{ARA}=\mathcal L_{BCE}+\mathcal L_{Tversky\text{-}adapt}+\lambda\,\mathcal L_{HN}+\mu\,\mathcal L_{cls}$$

Ces trois idées existent séparément dans la littérature [5, 6, 8, 9]. L'étude porte sur leur **combinaison** pour cet objectif, pas sur leur invention.
''')
co(r'''
fig, axs = plt.subplots(1, 2, figsize=(10, 2.9)); r = np.linspace(0, .4, 300)
for tau, coul in ((.02, GRIS), (.05, ORANGE), (.1, BLEU)): axs[0].plot(100 * r, .5 + .3 * np.exp(-r / tau), color=coul, label=f'τ = {tau}'.replace('.', ','))
axs[0].set(xlabel="Surface de la lésion (% de l'image)", ylabel='β (poids des faux négatifs)', title='Coefficient adaptatif'); axs[0].legend(frameon=False)
axs[1].hist([100 * busi.masks[i].mean() for i in busi.idx('train') if busi.masks[i].any()], bins=40, color=BLEU)
for c_ in COUPES: axs[1].axvline(100 * c_, color=ORANGE, ls='--')
axs[1].set(xlabel="Surface de la lésion (% de l'image)", ylabel='Images', title='Entraînement : surfaces et terciles (tirets)'); plt.tight_layout(); plt.show()
for f in (LS.adaptive_betas, LS.adaptive_tversky_loss, LS.hard_negative_loss): print(inspect.getsource(f))
''')
md(r'''
### 20.2 Étude d'ablation

Les sept configurations partagent l'architecture, la résolution, la partition et le budget. La ligne « BCE + Tversky fixe » isole l'effet de l'adaptation : elle utilise les mêmes termes avec des coefficients constants (0,3 ; 0,7). La référence et la méthode complète sont répétées avec trois graines. Les valeurs $\tau=0{,}05$, $K=5\,\%$, $\lambda=1$ et $\mu=0{,}5$ ont été **fixées avant les essais**.
''')
co(r'''
abl = CAMPAGNE.ETUDES['ablation']
print('Sans calibration (seuil 0,5)'); display(tableau(abl, 'raw'))
print('Seuil et surface minimale calibrés sur la validation'); display(tableau(abl, 'post'))
display(montrer(comparer([('ara_complet', 'unetpp_bce_dice'), ('ara_complet', 'unetpp_bce_tversky'), ('ara_A', 'unetpp_bce_tversky'), ('ara_B', 'unetpp_bce_tversky'), ('ara_C', 'unetpp_bce_tversky')])))
''')
it('Q5a')
co(r'''
from scipy.stats import binomtest

def fausses_alarmes(a, b, point):
    """Fausses alarmes sur les images normales : taux avec intervalle de Wilson et test exact de McNemar (graine 42)."""
    f = lambda n, g: IMG[(IMG.nom == n) & (IMG.point == point) & ~IMG.has_lesion & (IMG.graine == g)].set_index('id').false_alarm.astype(bool)
    A, B = f(a, 42), f(b, 42).reindex(f(a, 42).index)
    seul_a, seul_b = int((A & ~B).sum()), int((~A & B).sum())
    def txt(n):
        g = sorted(RUNS[RUNS.nom == n].graine.unique()); x = f(n, 42); ic = binomtest(int(x.sum()), len(x)).proportion_ci(method='wilson')
        return ' ; '.join(str(int(f(n, k).sum())) for k in g) + f' sur {len(x)} (graine 42 : IC {100 * ic.low:.0f}–{100 * ic.high:.0f} %)'
    return {'Point de fonctionnement': {'raw': 'seuil 0,5', 'thr': 'seuil calibré', 'post': 'seuil + surface minimale'}[point], f'{NOMS[b]}, par graine': txt(b), f'{NOMS[a]}, par graine': txt(a),
            'p (McNemar exact, graine 42)': binomtest(seul_a, seul_a + seul_b).pvalue if seul_a + seul_b else 1.}
display(pd.DataFrame([fausses_alarmes('ara_complet', 'unetpp_bce_dice', p) for p in ('raw', 'thr', 'post')]).style.hide(axis='index').format({'p (McNemar exact, graine 42)': '{:.3f}'}, decimal=','))
petites = [{'Graine': str(g), **{NOMS[n]: IMG[(IMG.nom == n) & (IMG.point == 'post') & (IMG.graine == g) & (IMG.taille == 'petite')].Dice.mean() for n in ('unetpp_bce_dice', 'ara_complet')}} for g in sorted(IMG.graine.unique())]
print('Dice des petites lésions par graine'); display(pd.DataFrame(petites).style.hide(axis='index').format(precision=3, decimal=',', na_rep='–'))
''')
it('Q5b')
md(r'''
### 20.3 Le budget de 40 époques est-il suffisant ?

Ce contrôle a été **ajouté après lecture des courbes d'entraînement** : les configurations avec négatifs difficiles progressaient encore à l'époque 40. La méthode complète et la référence sont donc réentraînées avec la même graine, 120 époques au plus et une patience de 20. La comparaison qui compte est celle **à budget égal**. La comparaison avec la référence limitée à 40 époques avantage ARA-U-Net++ et n'est donnée que pour information. Le but est de séparer deux explications possibles : un défaut de la méthode, ou un apprentissage seulement plus lent.
''')
co(r'''
bud = [n for n in CAMPAGNE.ETUDES['budget'] if n in set(RUNS.nom)]
lignes = []
for n in bud:
    r = RUNS[(RUNS.nom == n) & (RUNS.graine == 42)].set_index('point'); h = pd.read_csv(RES / n / 'seed42' / 'history.csv'); g = IMG[(IMG.nom == n) & (IMG.graine == 42) & (IMG.point == 'post') & (IMG.taille == 'petite')]
    lignes.append({'Configuration': NOMS[n], 'Époques': len(h), 'Meilleure époque': int(h.epoch[h.val_dice.idxmax()]), 'Score val.': r.val['post'], 'Dice': r.Dice['post'], 'Dice petites': g.Dice.mean(), 'Sensibilité image (%)': 100 * r.Sensitivity_img['post'],
                   'Fausses alarmes, seuil 0,5 (sur 14)': int(round(14 * r.FA_rate['raw'])), 'Fausses alarmes, calibré (sur 14)': int(round(14 * r.FA_rate['post'])), 'Lésions manquées': int(r.missed_count['post'])})
display(pd.DataFrame(lignes).style.hide(axis='index').format(precision=3, decimal=',').format('{:.1f}', subset=['Sensibilité image (%)'], decimal=','))
fig, ax = plt.subplots(figsize=(7, 2.8))
for n, coul, st in (('unetpp_bce_dice', BLEU, '--'), ('budget_long_reference', BLEU, '-'), ('ara_complet', ORANGE, '--'), ('budget_long_ara', ORANGE, '-')):
    if n in bud: h = pd.read_csv(RES / n / 'seed42' / 'history.csv'); ax.plot(h.epoch, h.val_dice, st, color=coul, lw=1.4, label=NOMS[n])
ax.set(xlabel='Époque', ylabel='Dice de validation', ylim=(0, 1), title='Effet du budget (graine 42)'); ax.legend(frameon=False, fontsize=7.5, ncol=2, loc='lower right'); plt.tight_layout(); plt.show()
display(montrer(comparer([('budget_long_ara', 'budget_long_reference'), ('budget_long_ara', 'ara_complet'), ('budget_long_reference', 'unetpp_bce_dice'), ('budget_long_ara', 'unetpp_bce_dice')])))
''')
it('budget')

md(r'''
### 20.4 Sensibilité aux paramètres d'ARA

Chaque variante change un paramètre du composant concerné. Les valeurs centrales sont celles des configurations A, B et C. Les résultats utilisent la graine 42 et le point de fonctionnement calibré. La couverture de chaque balayage est indiquée sous le tableau.
''')
co(r'''
sensibilite = CAMPAGNE.ETUDES['sensibilite_ara']
display(tableau(sensibilite))
restants = [NOMS[n] for n in sensibilite if n not in set(RUNS.nom)]
print('Variantes en attente :', ', '.join(restants) or 'aucune')
''')

md(r'''
## 21. Q5 (suite) · Compromis entre sensibilité et fausses alarmes

Réduire les fausses alarmes est facile si l'on accepte de manquer des lésions. Il faut donc comparer les méthodes **à sensibilité comparable**. On fait varier le seuil de probabilité, puis on retient pour chaque méthode le seuil le plus élevé qui atteint la sensibilité visée sur la validation.

Deux références simples sont incluses : le seuil seul et la suppression des petites composantes.
''')
co(r'''
pts = []
for n in ('unetpp_bce_dice', 'ara_complet'):
    for p, lib in (('raw', 'seuil 0,5'), ('thr', 'seuil calibré'), ('post', 'seuil + surface minimale'), ('gate', 'idem + porte de classification')):
        r = RUNS[(RUNS.nom == n) & (RUNS.point == p)]
        if len(r): pts.append({'Méthode': NOMS[n], 'Point de fonctionnement': lib, 'Dice': ms(r.Dice), 'Sensibilité image (%)': ms(100 * r.Sensitivity_img, 1), 'Spécificité image (%)': ms(100 * r.Specificity_img, 1), 'Surface FP normales (%)': ms(r.false_area_normal_pct, 2), 'Lésions manquées': ms(r.missed_count, 1)})
display(pd.DataFrame(pts).style.hide(axis='index'))

fig, ax = plt.subplots(figsize=(6.2, 3.6)); iso, courbes = [], {}
for n, coul in (('unetpp_bce_dice', BLEU), ('unetpp_bce_tversky', GRIS), ('ara_complet', ORANGE)):
    c = pd.concat([pd.read_csv(f) for f in (RES / n).glob('seed*/sens_fa_curve.csv')]).groupby(['split', 'threshold'])[['sensitivity', 'fa_rate', 'dice']].mean().reset_index()
    courbes[n] = c; t_ = c[c.split == 'test']; ax.plot(100 * t_.fa_rate, 100 * t_.sensitivity, 'o-', ms=3, lw=1.3, color=coul, label=NOMS[n])
ax.set(xlabel='Fausses alarmes sur images normales (%)', ylabel='Sensibilité par image (%)', title='Balayage du seuil (test, moyenne des graines)'); ax.legend(frameon=False, fontsize=7.5, loc='lower right'); plt.tight_layout(); plt.show()
cible = min(.95, min(c[c.split == 'val'].sensitivity.max() for c in courbes.values()))
for n, c in courbes.items():
    v_, t_ = c[c.split == 'val'], c[c.split == 'test']; s = v_[v_.sensitivity >= cible - 1e-9].threshold.max(); l = t_[np.isclose(t_.threshold, s)].iloc[0]
    iso.append({'Méthode': NOMS[n], 'Seuil choisi (val.)': s, 'Sensibilité test (%)': 100 * l.sensitivity, 'Fausses alarmes test (%)': 100 * l.fa_rate, 'Dice test': l.dice})
print(f'Sensibilité visée sur la validation : {100 * cible:.1f} %'); display(pd.DataFrame(iso).style.hide(axis='index').format(precision=1, decimal=',').format('{:.2f}', subset=['Seuil choisi (val.)'], decimal=',').format('{:.3f}', subset=['Dice test'], decimal=','))
''')
it('compromis')

md(r'''
## 22. Q6 · Analyse des erreurs

Chaque lésion du test est classée : *correcte* (Dice ≥ 0,7), *manquée* (rappel < 0,1), *sous-segmentée* ou *sur-segmentée* (surface prédite inférieure à 70 % ou supérieure à 130 % de la surface réelle), sinon *mal placée ou irrégulière*.
''')
co(r'''
CAT = {'correct': 'correcte', 'under-segmentation': 'sous-segmentée', 'over-segmentation': 'sur-segmentée', 'misplaced/irregular': 'mal placée / irrégulière', 'missed': 'manquée'}
montres = [n for n in ('unet_capacite_egale', 'unetpp_bce_dice', 'ara_complet', 'unetpp_r34') if n in set(RUNS.nom)]
L_ = IMG[(IMG.point == 'post') & IMG.has_lesion & IMG.nom.isin(montres)]
cat = L_.groupby(['nom', 'graine']).category.value_counts().unstack(fill_value=0).reindex(columns=list(CAT), fill_value=0).groupby('nom').mean().loc[montres].rename(columns=CAT, index=NOMS)
fig, ax = plt.subplots(figsize=(9.5, 2.5)); gauche = np.zeros(len(cat))
for c_, coul in zip(cat.columns, (VERT, '#7FA6B8', ORANGE, GRIS, ROUGE)):
    ax.barh(cat.index, cat[c_], left=gauche, color=coul, label=c_, edgecolor='white')
    for y_, (g_, v_) in enumerate(zip(gauche, cat[c_])):
        if v_ >= 2.5: ax.text(g_ + v_ / 2, y_, f'{v_:.0f}', ha='center', va='center', color='white', fontsize=8)
    gauche += cat[c_].to_numpy()
ax.invert_yaxis(); ax.grid(False); ax.set(xlabel='Lésions du test (moyenne des graines)'); ax.legend(frameon=False, ncol=5, fontsize=7.5, loc='upper center', bbox_to_anchor=(.4, 1.2)); plt.show()

lig = []
for n in montres:
    g = L_[L_.nom == n]
    lig.append({'Méthode': NOMS[n], **{f'{t} (n = {effectifs[t]})': ms(g[g.taille == t].groupby('graine').Dice.mean()) for t in ('petite', 'moyenne', 'grande')},
                **{f"{lib} (n = {g[g.classe == k].id.nunique()})": ms(g[g.classe == k].groupby('graine').Dice.mean()) for k, lib in (('benign', 'bénigne'), ('malignant', 'maligne'))}})
display(pd.DataFrame(lig).style.hide(axis='index'))
d_ = IMG[(IMG.nom == 'unetpp_bce_dice') & (IMG.graine == 42) & (IMG.point == 'post') & IMG.has_lesion]
print(f"Surface médiane : bénigne {100 * d_[d_.classe == 'benign'].id.map(surface_rel).median():.1f} % de l'image, maligne {100 * d_[d_.classe == 'malignant'].id.map(surface_rel).median():.1f} %.")
rho, p = spearmanr(d_.id.map(surface_rel), d_.Dice); print(f'Corrélation de Spearman entre surface et Dice (U-Net++, graine 42) : ρ = {rho:.2f} (p = {p:.3f})')
''')
it('Q6')
co(r'''
def prediction(nom, k, graine=42):
    """Masque post-traité, à la taille d'origine, de la k-ième image de test."""
    d = RES / nom / f'seed{graine}'; meta = json.loads((d / 'meta.json').read_text(encoding='utf-8')); z = np.load(d / 'predictions.npz')
    i = int(z['test_idx'][k]); cal = meta['calibration']
    p = D.to_original(z['test_prob'][k].astype(np.float32) / 255, D.letterbox_params(*busi.images[i].shape, meta['config']['size']))
    return i, MT.remove_small(p >= cal['post_thr'], int(cal['post_min_area_frac'] * p.size))

vues = {n: IMG[(IMG.nom == n) & (IMG.graine == 42) & (IMG.point == 'post')].reset_index(drop=True) for n in ('unetpp_bce_dice', 'ara_complet')}
q = vues['ara_complet']; choix = []
for c_ in CAT:                                             # cas médian de chaque catégorie : pas de sélection des plus beaux exemples
    s = q[q.category == c_].sort_values('Dice')
    if len(s): choix.append((CAT[c_], s.index[len(s) // 2]))
for lib, m_ in (('fausse alarme', ~q.has_lesion & q.false_alarm.eq(True)), ('normale, rien de prédit', ~q.has_lesion & q.false_alarm.eq(False))):
    if m_.any(): choix.append((lib, q[m_].index[0]))
fig, axs = plt.subplots(2, len(choix), figsize=(2.15 * len(choix), 5.2))
for c_, (lib, k) in enumerate(choix):
    for r_, n in enumerate(vues):
        i, pred = prediction(n, k); ax = axs[r_, c_]; ax.imshow(busi.images[i], cmap='gray'); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        if busi.masks[i].any(): ax.contour(busi.masks[i], [.5], colors=['#39D07F'], linewidths=1.1)
        if pred.any(): ax.contour(pred, [.5], colors=['#FF9A2E'], linewidths=1.1)
        s = vues[n].loc[k]; detail = f'Dice {s.Dice:.2f}' if s.has_lesion else f"{s.false_area_pct:.1f} % de l'image"
        ax.set_title((lib + '\n' if r_ == 0 else '') + detail.replace('.', ','), fontsize=8)
        if c_ == 0: ax.set_ylabel(NOMS[n], fontsize=7.5)
fig.suptitle("Vert : référence ; orange : prédiction. Catégories définies d'après ARA-U-Net++ (cas médian de chacune).", fontsize=8.5, y=1.01); plt.tight_layout(); plt.show()
''')
it('galerie')

md(r'''
## 23. Méthodes de référence : Random Forest, CNN sans saut et YOLO

La fiche demande d'expliquer deux observations de la première version : le Random Forest dépassait le CNN simple, et YOLO avait un rappel élevé mais une faible précision. On vérifie si elles persistent, puis on cherche leur cause dans les masques.
''')
co(r'''
refs = [n for n in ('otsu', 'random_forest', 'cnn_sans_saut', 'yolo_aleatoire', 'yolo_coco', 'unet_capacite_egale') if n in set(RUNS.nom)]
display(tableau(refs))
diag = []
for n in refs:
    g = IMG[(IMG.nom == n) & (IMG.point == 'post') & (IMG.graine == 42)].reset_index(drop=True); les = g[g.has_lesion]
    regions = [cv2.connectedComponents(prediction(n, k)[1].astype(np.uint8))[0] - 1 for k in les.index]
    seuil = json.loads((RES / n / 'seed42' / 'meta.json').read_text(encoding='utf-8'))['calibration']['post_thr']
    diag.append({'Méthode': NOMS[n], 'Seuil (val.)': seuil, 'Surface prédite / réelle (médiane)': les.area_ratio.median(), 'Régions par image (moyenne)': np.mean(regions), 'Lésions localisées (Dice ≥ 0,5)': f'{int(les.localized.sum())} / {len(les)}', 'Précision − rappel': les.Precision.mean() - les.Recall.mean()})
display(pd.DataFrame(diag).style.hide(axis='index').format(precision=2, decimal=','))
display(montrer(comparer([('random_forest', 'cnn_sans_saut'), ('yolo_coco', 'yolo_aleatoire'), ('yolo_coco', 'unetpp_bce_dice'), ('yolo_coco', 'unet_capacite_egale')])))
''')
it('refs')

md(r'''
## 24. Synthèse et modèle retenu

Le modèle est choisi sur la **validation**. Son score de test est lu ensuite. Choisir le meilleur score de test dans le tableau serait une fuite. L'entraînement long de la section 20.3 est exclu, car son budget est différent.
''')
co(r'''
syn = RUNS[(RUNS.point == 'post') & ~RUNS.nom.str.startswith('budget_long')].groupby('nom').agg(graines=('graine', 'nunique'), val=('val', 'mean'), Dice=('Dice', 'mean'), IoU=('IoU', 'mean'), HD95=('HD95', 'mean'), sens=('Sensitivity_img', 'mean'), FA=('FA_rate', 'mean'), AP50=('AP50', 'mean'), params=('params_M', 'mean')).sort_values('val', ascending=False)
syn['petites'] = [IMG[(IMG.nom == n) & (IMG.point == 'post') & (IMG.taille == 'petite')].groupby('graine').Dice.mean().mean() for n in syn.index]
syn.to_csv(RES / 'synthese.csv', encoding='utf-8-sig')
pre = {'perte_': 'U-Net++, perte ', 'resolution_': 'U-Net++, entrée '}
libelle = lambda n: next((v for k, v in pre.items() if n.startswith(k)), '') + NOMS.get(n, n)
vue = syn.assign(FA=100 * syn.FA, sens=100 * syn.sens).rename(index=libelle).rename_axis('Configuration').reset_index()[['Configuration', 'graines', 'val', 'Dice', 'petites', 'IoU', 'AP50', 'HD95', 'sens', 'FA', 'params']]
vue.columns = ['Configuration', 'Graines', 'Score val.', 'Dice', 'Dice petites', 'IoU', 'mAP50', 'HD95 (px)', 'Sensibilité (%)', 'Fausses alarmes (%)', 'Paramètres (M)']
display(vue.style.hide(axis='index').format(precision=3, decimal=',').format('{:.1f}', subset=['HD95 (px)', 'Sensibilité (%)', 'Fausses alarmes (%)'], decimal=',').format('{:.2f}', subset=['Paramètres (M)'], decimal=','))
RETENU = syn.index[0]; print(f'Retenu sur la validation : {libelle(RETENU)} | Dice de test {syn.Dice[RETENU]:.3f} | fausses alarmes {100 * syn.FA[RETENU]:.1f} %')
rho, p = spearmanr(syn.val, syn.Dice); print(f'Accord entre les classements de validation et de test (Spearman) : ρ = {rho:.2f}')
''')
it('synthese')
co(r'''
torch.set_num_threads(4); lat = []
for n in [x for x in ('cnn_sans_saut', 'unet_capacite_egale', 'unetpp_bce_dice', 'ara_complet', 'resolution_96', 'resolution_256', 'unet_r34', 'unetpp_r34') if x in set(RUNS.nom)]:
    c_ = dict(CAMPAGNE.config(n), pretrained=False)                        # le temps ne dépend pas des poids
    m_ = TR.measure_latency(MO.build_model(c_), busi, busi.idx('val'), c_['size'], torch.device('cpu'), False, 30)
    lat.append({'Réseau': libelle(n), 'Médiane (ms)': m_['median_ms'], '95ᵉ centile (ms)': m_['p95_ms']})
print(f'Préparation, réseau et retour à la taille d\'origine ; {torch.get_num_threads()} fils, une image à la fois, 30 images'); display(pd.DataFrame(lat).style.hide(axis='index').format(precision=1, decimal=','))
''')
it('latence')
it('discussion')
md(r'''
## 26. Reproductibilité

| Élément | Emplacement |
|---|---|
| Partition figée (identifiant, groupe, ensemble) | `medvision_research/splits/partition_strict_v1.csv` |
| Programme expérimental | `medvision_research/campagne_cpu.py` (`--liste` affiche l'avancement) |
| Réseaux, pertes, métriques, augmentations | `medvision_research/mvr/` |
| Configuration, poids, courbes, résultats par image et probabilités de chaque entraînement | `medvision_research/results_cpu/<configuration>/seed<graine>/` |
| Tests du code de recherche | `medvision_research/tests/` |
| Campagne complète pour GPU (32 filtres, 100 époques, 512 px, trois graines partout) | `medvision_research/notebooks/MedVision_GPU_Campaign.ipynb` |

```bash
cd medvision_research
python tests/test_core.py        # contrôle des pertes, des métriques et du prétraitement
python campagne_cpu.py           # entraîne seulement ce qui manque
```
''')
co(r'''
import importlib.metadata as im
print('Python', platform.python_version(), '|', platform.system(), platform.release(), '|', platform.processor())
print(' | '.join(f'{p} {im.version(p)}' for p in ('torch', 'ultralytics', 'segmentation-models-pytorch', 'scikit-learn', 'opencv-python', 'numpy', 'pandas', 'scipy')))
print(f"Durée cumulée des entraînements de la partie II : {RUNS[RUNS.point == 'post'].minutes.sum() / 60:.1f} h (plusieurs processus en parallèle : durées indicatives)")
''')
it('references')
