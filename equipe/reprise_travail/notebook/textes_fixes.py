"""Textes de la partie I qui ne dépendent pas des résultats (clé = indice de cellule du notebook exécuté)."""
REMPLACE = {
1: r'''
# Partie I · Comparaison de six méthodes (consigne de l'étape 1)

## 0. Dépendances, configuration et reproductibilité

La première cellule installe seulement les paquets absents. La seconde fixe la graine (42), le profil de calcul et le dossier de résultats. Le profil `standard` est celui de ce notebook. Le profil `rapide` vérifie la chaîne en quelques minutes, le profil `approfondi` demande un GPU ; il se choisit avec la variable d'environnement `MEDVISION_PROFIL`.
''',
4: r'''
## 1. Données : téléchargement, inventaire et contrôle

BUSI [3] contient 780 échographies mammaires réparties en trois classes : bénigne, maligne et normale. Chaque image avec lésion est accompagnée d'un ou de plusieurs masques dessinés par des experts.

**Règles de préparation**
- Les masques multiples d'une même image sont réunis.
- Une image normale a un masque vide. Elle est conservée : c'est elle qui permet de mesurer les fausses alarmes.
- Une image n'est écartée que si son fichier est illisible ou si son masque contredit sa classe. Les exclusions éventuelles sont enregistrées dans `nettoyage_exclusions.csv`.
''',
7: r'''
### 1.1 Regroupement des quasi-doublons

BUSI contient des images presque identiques, parfois dans deux classes différentes et avec deux masques différents [4]. Si deux copies d'une même image se trouvent dans l'entraînement et dans le test, le score de test est surestimé.

Deux images sont reliées si l'une de ces conditions est remplie :
- leurs empreintes perceptuelles DCT (63 bits) diffèrent d'au plus 10 bits ;
- leur corrélation normalisée atteint 0,95, en tolérant un décalage de ± 8 pixels sur des vignettes 64 × 64 ;
- elles ont la même empreinte moyenne 16 × 16.

Les groupes sont les composantes connexes de ce graphe. Un groupe n'est jamais partagé entre deux ensembles. Les seuils ont été fixés en regardant les paires les plus proches : au-delà, la ressemblance n'est plus qu'une texture échographique commune.
''',
9: r'''
## 2. Découpage et exploration

Le découpage est stratifié par classe et respecte les groupes : huit plis pour l'entraînement, un pour la validation et un pour le test. Les trois assertions du code arrêtent le notebook si un indice ou un groupe est partagé.
''',
11: r'''
### 2.1 Exploration de l'ensemble d'entraînement

Seul l'entraînement est exploré. Regarder le test avant la fin orienterait les choix.
''',
13: r'''
## 3. Métriques et interface commune

Pour un masque prédit $P$ et un masque de référence $Y$ :

$$\mathrm{Dice}=\frac{2|P\cap Y|}{|P|+|Y|},\quad \mathrm{IoU}=\frac{|P\cap Y|}{|P\cup Y|},\quad \text{précision}=\frac{|P\cap Y|}{|P|},\quad \text{rappel}=\frac{|P\cap Y|}{|Y|}$$

- Dice, IoU, précision et rappel sont calculés par image, puis moyennés sur les images **avec** lésion.
- Une **fausse alarme** est une image normale sur laquelle au moins un pixel est prédit.
- La **mAP** porte sur la classe lésion, avec une interpolation sur 101 points et des seuils d'IoU de 0,50 à 0,95. Les instances sont les composantes connexes des masques, ou les instances natives pour YOLO. Les scores d'Otsu sont constants : sa mAP dépend de l'ordre des ex æquo et doit être lue avec prudence.
- L'exactitude par pixel est donnée à titre indicatif. Elle est élevée même pour un mauvais modèle, car la plupart des pixels appartiennent au fond.

Chaque méthode est enveloppée dans la même classe `Wrapper`. L'évaluation ne connaît donc pas la méthode qu'elle mesure.
''',
15: r'''
## 4. Otsu : la référence sans apprentissage

Otsu cherche le seuil $t$ qui sépare au mieux l'histogramme en deux classes, en maximisant la variance entre classes : $\sigma_B^2(t)=\omega_0(t)\,\omega_1(t)\,[\mu_0(t)-\mu_1(t)]^2$.

La méthode suppose que la lésion se distingue par son intensité. Or les ombres acoustiques et la graisse sont aussi sombres qu'une lésion. Trois réglages sont cherchés sur la validation : le flou, le sens du seuil et l'ouverture morphologique.
''',
17: r'''
## 5. Random Forest : des descripteurs choisis à la main

Chaque pixel est classé séparément à partir de dix descripteurs : l'intensité, la moyenne et l'écart-type locaux à trois échelles, le gradient et la position. Les pixels de fond et de lésion sont échantillonnés en nombre égal, car le fond domine.

Trois hyperparamètres sont réglés sur la validation : la profondeur, la taille minimale des feuilles et le seuil de décision. La forêt ne voit pas la forme de la lésion : elle décide pixel par pixel.
''',
19: r'''
## 6. CNN simple, U-Net et U-Net++

| Réseau | Principe | Ce que la comparaison isole |
|---|---|---|
| CNN simple | encodeur-décodeur, sans connexion de saut | l'apport de l'apprentissage seul |
| U-Net [1] | chaque niveau du décodeur reçoit la carte du même niveau de l'encodeur | l'apport des connexions de saut |
| U-Net++ [2] | les connexions de saut passent par des blocs denses imbriqués | l'apport des connexions imbriquées |

Dans U-Net++, le nœud $X^{i,j}$ combine les nœuds précédents du même niveau et le nœud inférieur suréchantillonné :

$$X^{i,j}=\mathcal H\big(\big[X^{i,0},\dots,X^{i,j-1},\,\mathcal U(X^{i+1,j-1})\big]\big)$$

**Protocole commun.** Les poids de départ sont aléatoires. Les données, les augmentations (symétrie horizontale, luminosité, contraste), l'optimiseur (AdamW) et la grille de réglage sont identiques. Trois hyperparamètres sont choisis sur la validation : le taux d'apprentissage, la largeur initiale et la fonction de perte. L'énoncé demande de comparer deux pertes :

$$\mathcal L_{\text{BCE+Dice}}=\mathcal L_{\text{BCE}}+\Big(1-\frac{2\sum p\,y+1}{\sum p+\sum y+1}\Big)\qquad\text{et}\qquad\mathcal L_{\text{Dice}}\ \text{seul}$$

Le réseau est ensuite réentraîné avec le meilleur réglage, 35 époques au plus et un arrêt après 8 époques sans progrès. Les poids gardés sont ceux du meilleur Dice de validation.
''',
24: r'''
## 7. YOLO11n-seg : une segmentation par instances

YOLO prédit des boîtes, puis un masque pour chaque boîte. Le masque final est la réunion des instances dont la confiance dépasse un seuil réglé sur la validation. Les masques sont produits à basse résolution puis agrandis, ce qui rend les contours moins précis.

Ici, les poids de départ sont aléatoires, comme pour les autres réseaux. La partie II mesure l'effet d'un pré-entraînement sur COCO.
''',
26: r'''
## 8. Choix du modèle sur la validation

Le modèle est choisi avant d'ouvrir le test. Ce choix n'est plus modifié ensuite, même si le classement de test est différent.
''',
28: r'''
## 9. Évaluation finale sur le test

Les six méthodes sont figées. Le test sert uniquement à mesurer leurs performances. L'intervalle de confiance à 95 % du Dice est obtenu par bootstrap sur les groupes de quasi-doublons (2 000 tirages).

Le temps d'inférence est mesuré sur processeur, après une première prédiction à vide, une image à la fois. Le réglage, l'entraînement et l'inférence sont chronométrés séparément.
''',
30: r'''
### 9.1 Les écarts sont-ils établis ?

Les six méthodes sont évaluées sur les mêmes images : on compare donc les Dice image par image. Le test de Wilcoxon apparié compare U-Net++ à chaque autre méthode. L'intervalle de confiance de l'écart vient d'un bootstrap apparié par groupes. Si cet intervalle contient 0, l'écart n'est **pas** établi, même si une moyenne est plus haute que l'autre.
''',
32: r'''
### 9.2 Effet d'un post-traitement simple

Les réseaux laissent parfois de petites taches sur les images normales. On supprime les composantes connexes plus petites qu'une surface minimale, réglée **sur la validation**. Le critère est un Dice sur toutes les images : sur une image normale, il vaut 1 si rien n'est prédit et 0 sinon. Le tableau principal de la section 9 reste celui **sans** post-traitement.
''',
34: r'''
## 10. Graphiques de comparaison et courbes d'apprentissage
''',
36: r'''
## 11. Analyse des erreurs

### 11.1 Taille des lésions, types d'erreur et exemples

Les lésions du test sont réparties en trois groupes de même effectif selon leur surface. La galerie montre deux cas tirés au hasard et les deux pires cas du modèle retenu : les exemples ne sont pas choisis pour flatter la méthode.
''',
38: r'''
### 11.2 Images où U-Net et U-Net++ divergent

L'énoncé demande d'analyser les images sur lesquelles les deux modèles ne donnent pas le même masque. L'**accord** est l'IoU entre les deux masques prédits (1 si les deux sont vides). Il ne dépend pas de la vérité terrain : il est donc disponible en production, et la plateforme peut s'en servir pour signaler une image au radiologue. On vérifie si un accord faible annonce un Dice faible.
''',
40: r'''
### 11.3 BCE + Dice ou Dice seul

Seule la perte change : l'architecture, la largeur, le taux d'apprentissage et le budget sont identiques. Les scores sont ceux de la **validation**, puisqu'ils servent à choisir la configuration. Le budget de réglage est court (5 époques) : l'écart mesure surtout la vitesse de convergence. La section 18 reprend cette comparaison avec sept pertes et un entraînement complet.
''',
42: r'''
## 12. Export pour la plateforme

Le service d'IA (FastAPI) charge U-Net et U-Net++ et doit appliquer **exactement le même prétraitement** que ce notebook. Chaque réseau est exporté en TorchScript, avec un fichier `preprocessing.json` qui fixe la taille d'entrée, la normalisation, le seuil et les réglages. Le test `jee/ai-inference/tests/test_api.py` compare les masques du service à ceux de ce notebook sur toutes les images de test.
''',
44: r'''
## 13. Fichiers produits par la partie I

| Fichier (dossier `resultats/`) | Contenu |
|---|---|
| `comparaison_modeles.csv`, `comparaison_par_classe.csv` | scores et temps des six méthodes, détail par classe |
| `selection_validation.csv`, `tuning_validation.csv`, `comparaison_pertes.csv` | réglages, choix du modèle, comparaison des deux pertes |
| `tests_wilcoxon.csv`, `ablation_post_traitement.csv` | écarts appariés, effet de la surface minimale |
| `erreurs_par_taille.csv`, `erreurs_typologie.csv`, `divergence_unet_unetpp.csv` | analyse des erreurs et des divergences |
| `test_par_image.csv`, `test_predictions.npz` | résultats et masques de chaque image de test |
| `historiques_entrainement.csv`, `figures/` | courbes d'apprentissage et graphiques |
| `partitions.csv`, `train.csv`, `val.csv`, `test.csv` | découpage |
| `*.pt`, `export_ai_inference/` | poids des réseaux et versions TorchScript |
''',
}
REFERENCES = r'''
## Références

1. O. Ronneberger, P. Fischer, T. Brox. *U-Net: Convolutional Networks for Biomedical Image Segmentation*. MICCAI, 2015.
2. Z. Zhou, M. M. Rahman Siddiquee, N. Tajbakhsh, J. Liang. *UNet++: A Nested U-Net Architecture for Medical Image Segmentation*. DLMIA, 2018.
3. W. Al-Dhabyani, M. Gomaa, H. Khaled, A. Fahmy. *Dataset of breast ultrasound images*. Data in Brief, 2020.
4. A. Pawłowska et al. Lettre à l'éditeur au sujet de *Dataset of breast ultrasound images*. Data in Brief, 2023.
5. S. S. M. Salehi, D. Erdogmus, A. Gholipour. *Tversky loss function for image segmentation using 3D fully convolutional deep networks*. MLMI, 2017.
6. N. Abraham, N. M. Khan. *A Novel Focal Tversky Loss Function with Improved Attention U-Net for Lesion Segmentation*. ISBI, 2019.
7. T.-Y. Lin et al. *Focal Loss for Dense Object Detection*. ICCV, 2017.
8. A. Shrivastava, A. Gupta, R. Girshick. *Training Region-Based Object Detectors with Online Hard Example Mining*. CVPR, 2016.
9. Y. Zhou et al. *Multi-task learning for segmentation and classification of tumors in 3D automated breast ultrasound images*. Medical Image Analysis, 2021.
10. K. He, X. Zhang, S. Ren, J. Sun. *Deep Residual Learning for Image Recognition*. CVPR, 2016.
11. A. A. Taha, A. Hanbury. *Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool*. BMC Medical Imaging, 2015.
12. L. Breiman. *Random Forests*. Machine Learning, 2001.
13. N. Otsu. *A Threshold Selection Method from Gray-Level Histograms*. IEEE Transactions on Systems, Man, and Cybernetics, 1979.
14. F. Wilcoxon. *Individual Comparisons by Ranking Methods*. Biometrics Bulletin, 1945.
15. S. Holm. *A Simple Sequentially Rejective Multiple Test Procedure*. Scandinavian Journal of Statistics, 1979.
'''
