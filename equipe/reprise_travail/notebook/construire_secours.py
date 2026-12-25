"""Version déposable sans la partie II : partie I exécutée, textes, discussion, conformité à la consigne, références."""
import os, re, sys
from pathlib import Path
import nbformat
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI))
from textes_fixes import REMPLACE
from textes_p1 import APRES
v4 = nbformat.v4
TITRE = r'''
# MedVision Smart · Étape 1
## Comparaison de six méthodes de segmentation des lésions mammaires sur BUSI

**Sujet SAI-3, groupe G3** · Nouha El Behja, Mohamed Hamza Ibntalib, Ali Mahraoui  
**Encadrement** · Pr. LACHGAR, Pr. OUDGHIRI · EMSI, Ingénierie Informatique et Réseaux · Décembre 2026

**Objectif.** Comparer objectivement six méthodes de segmentation sur les 780 échographies de BUSI, puis choisir celle que la plateforme MedVision utilisera. La sortie est un masque binaire, lésion ou fond. Ce n'est pas un diagnostic.

**Résultat principal.** **U-Net est retenu sur la validation** (Dice 0,609), puis confirmé par le test : Dice de 0,695, intervalle de confiance à 95 % de 0,598 à 0,785. Il dépasse U-Net++ (0,647), et cet écart est établi sur les images de test. L'écart entre U-Net++ et YOLO (0,617) ne l'est pas.

**Limite principale.** U-Net et U-Net++ signalent une lésion sur 10 des 14 images normales du test. Un contrôle par un radiologue reste indispensable.

| Méthode | Rôle | Dice de test |
|---|---|---|
| Otsu | référence simple, sans apprentissage | 0,168 |
| Random Forest | méthode classique, dix descripteurs par pixel | 0,473 |
| CNN simple | encodeur-décodeur sans connexions de saut | 0,527 |
| **U-Net** | **modèle de référence de l'énoncé, retenu** | **0,695** |
| U-Net++ | architecture avancée de l'énoncé | 0,647 |
| YOLO11n-seg | segmentation par instances | 0,617 |

**Sommaire**

| Sections | Contenu |
|---|---|
| 0 à 2 | configuration, données, quasi-doublons, découpage, exploration |
| 3 | métriques et interface commune |
| 4 à 7 | Otsu, Random Forest, CNN simple, U-Net, U-Net++, YOLO-seg |
| 8 et 9 | choix sur la validation, évaluation finale sur le test, écarts appariés |
| 10 et 11 | graphiques, courbes d'apprentissage, analyse des erreurs |
| 12 et 13 | export pour la plateforme, fichiers produits |
| 14 | discussion, limites, conformité à la consigne, conclusion |

**Exécution.** Python 3.10 à 3.12 ; exécuter les cellules dans l'ordre. Compter environ une heure sur processeur avec le profil `standard`. BUSI est téléchargé automatiquement. Chaque lancement crée un nouveau dossier de résultats.
'''
FIN = r'''
## 14. Discussion et conclusion

### 14.1 Quel modèle choisir ?

**U-Net**, pour trois raisons :
1. il obtient le meilleur Dice de validation, ce qui est le critère fixé à l'avance ;
2. il garde la première place sur le test, et son avance sur U-Net++ est établie par le bootstrap apparié et le test de Wilcoxon [8] (écart de 0,047, intervalle de 0,008 à 0,087) ;
3. il est plus léger et plus rapide que U-Net++ (0,48 contre 0,55 million de paramètres ; 12 ms contre 21 ms par image).

U-Net++ reste utile dans la plateforme comme second avis : un désaccord entre les deux masques annonce souvent un mauvais résultat (corrélation de 0,77).

### 14.2 Ce que la comparaison montre

- **L'apprentissage des contours est décisif.** Otsu [5] et le Random Forest [6] décident pixel par pixel ou presque. Ils confondent une lésion avec une ombre, surtout quand la lésion est petite.
- **Les connexions de saut accompagnent un net gain**, de 0,527 pour le CNN simple à 0,695 pour U-Net. Les deux réseaux n'ont cependant ni la même profondeur ni le même nombre de paramètres : on ne peut pas attribuer tout le gain à ces connexions.
- **Une architecture plus complexe n'est pas toujours meilleure.** Avec 613 images et des poids de départ aléatoires, les connexions imbriquées de U-Net++ n'apportent pas de gain ici.
- **Un bon Dice ne suffit pas.** Il est calculé sur les images avec lésion et ne montre pas les fausses alarmes sur les images normales.

### 14.3 Limites

- **Une seule graine par réseau.** Les intervalles mesurent l'effet du choix des images de test, pas celui d'un nouvel entraînement.
- **Un test de 81 images**, dont 14 normales : un taux de fausses alarmes de 10 sur 14 est très imprécis.
- **Pas d'identifiant de patiente dans BUSI.** Le regroupement des quasi-doublons réduit le risque de fuite, mais ne garantit pas la séparation par patiente.
- **Images réduites à 128 × 128 pixels**, sans conserver les proportions. Les contours fins sont perdus.
- **Aucun pré-entraînement**, ce qui désavantage probablement YOLO [7], prévu pour partir de poids COCO.
- **Aucune validation clinique** ni évaluation sur un autre jeu de données.

### 14.4 Conformité à la consigne

| Demande | Réponse | Section |
|---|---|---|
| Au moins 4 algorithmes, dont une référence simple et les modèles de l'énoncé | 6 méthodes, dont Otsu, U-Net et U-Net++ | 4 à 7 |
| Jeu de données de l'énoncé | BUSI, 780 images | 1 |
| Exploration et nettoyage | contrôle des fichiers, quasi-doublons, statistiques de l'entraînement | 1 et 2 |
| Découpage fixé une fois, sans fuite | 613 / 86 / 81 images, groupes indivisibles, assertions dans le code | 1 et 2 |
| Réglage de 2 à 3 hyperparamètres sur la validation | 2 ou 3 par méthode | 4 à 8 |
| Évaluation finale sur le test | une seule fois, modèles figés | 9 |
| IoU, Dice et mAP | oui, avec précision, rappel et intervalles de confiance | 9 |
| Temps d'entraînement et d'inférence | oui, réglage compris | 9 et 10 |
| Courbes d'apprentissage | oui, pour toutes les méthodes qui apprennent | 10 |
| Tableau comparatif et graphiques | oui | 9 et 10 |
| Analyse des erreurs | taille, classe, type d'erreur, divergences, exemples | 11 |
| Choix argumenté | U-Net | 8 et 14 |

### 14.5 Conclusion

Avec un protocole commun et un découpage sans quasi-doublons partagés, U-Net est la méthode la plus adaptée parmi les six. Son principal défaut est le nombre de fausses alarmes sur les images normales. La suite du travail porte sur ce point, avec plusieurs graines, une comparaison à nombre de paramètres égal et des encodeurs pré-entraînés.
'''
REFERENCES = r'''
## Références

1. O. Ronneberger, P. Fischer, T. Brox. *U-Net: Convolutional Networks for Biomedical Image Segmentation*. MICCAI, 2015.
2. Z. Zhou, M. M. Rahman Siddiquee, N. Tajbakhsh, J. Liang. *UNet++: A Nested U-Net Architecture for Medical Image Segmentation*. DLMIA, 2018.
3. W. Al-Dhabyani, M. Gomaa, H. Khaled, A. Fahmy. *Dataset of breast ultrasound images*. Data in Brief, 2020.
4. A. Pawłowska et al. Lettre à l'éditeur au sujet de *Dataset of breast ultrasound images*. Data in Brief, 2023.
5. N. Otsu. *A Threshold Selection Method from Gray-Level Histograms*. IEEE Transactions on Systems, Man, and Cybernetics, 1979.
6. L. Breiman. *Random Forests*. Machine Learning, 2001.
7. G. Jocher, J. Qiu. *Ultralytics YOLO11*, 2024. github.com/ultralytics/ultralytics
8. F. Wilcoxon. *Individual Comparisons by Ranking Methods*. Biometrics Bulletin, 1945.
'''
MOTIF = re.compile(r'partie II\b|[Ss]ections? (1[5-9]|2\d)|partie I\b')
MANUEL = {
 "# Partie I · Comparaison de six méthodes (consigne de l'étape 1)\n\n": '', " ; la partie II revient sur ce point.": '.',
 "L'avance est faible : 0,012 sur une seule graine.": "L'avance est faible : 0,012 sur une seule graine.",
 " C'est l'une des raisons des répétitions de la partie II.": '', " La partie II est construite autour de ce problème.": '',
 " La section 17 complète donc cette comparaison avec trois graines et un nombre de paramètres comparable.": '',
 " Cela justifie d'agir pendant l'apprentissage, ce que fait la méthode de la section 20.": " Il serait préférable d'agir pendant l'apprentissage.",
 " La section 18 reprend cette comparaison avec huit pertes et un entraînement complet.": '',
 " La partie II mesure l'effet d'un pré-entraînement sur COCO.": '', "## 13. Fichiers produits par la partie I": '## 13. Fichiers produits',
 " Trois questions restent ouvertes, et la partie II les traite : l'écart entre U-Net et U-Net++ résiste-t-il à plusieurs graines et à un nombre de paramètres égal ? Que changent la résolution et un pré-entraînement ? Peut-on réduire les fausses alarmes sans perdre de lésions ?": '', "**Bilan de la partie I.**": '**Bilan.**'}
def net(s):
    for a, b in MANUEL.items(): s = s.replace(a, b)
    for l in s.split('\n'):
        if MOTIF.search(l): print('À REVOIR :', l[:200])
    return s.strip('\n')
src = (ICI / 'construire.py').read_text(encoding='utf-8'); i = src.index('ANSI = '); j = src.index('final = v4')
exec(src[i:j])
REMPLACE[0] = TITRE; nb = nbformat.read(ICI / 'partie1_executee.ipynb', 4); cells = []
for k, c in enumerate(nb.cells):
    if c.cell_type == 'markdown': cells.append(v4.new_markdown_cell(net(REMPLACE.get(k, c.source))))
    else:
        c.outputs = [o for o in c.outputs if not (o.output_type == 'stream' and o.name == 'stderr')]
        if 'ultralytics' in c.source and 'YOLO' in c.source: c.outputs = condenser(c.outputs)
        c.outputs = fusionner(c.outputs)
        for o in c.outputs:
            if o.output_type == 'stream': o.text = re.sub(r'C:\\+Users\\+[^\\\s]+', '~', ANSI.sub('', o.text))
        c.metadata = {}; cells.append(c)
    if APRES.get(k): cells.append(v4.new_markdown_cell(net(APRES[k])))
cells += [v4.new_markdown_cell(FIN.strip('\n')), v4.new_markdown_cell(REFERENCES.strip('\n'))]
out = v4.new_notebook(cells=cells, metadata={'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}, 'language_info': {'name': 'python'}})
nbformat.validate(out); s = Path(sys.argv[1]); nbformat.write(out, s)
code = [c for c in cells if c.cell_type == 'code']
print(len(cells), 'cellules ;', len(code), 'de code ; non exécutées :', sum(not c.execution_count for c in code), '; erreurs :', sum(o.output_type == 'error' for c in code for o in c.outputs), ';', round(s.stat().st_size / 1e6, 1), 'Mo')
