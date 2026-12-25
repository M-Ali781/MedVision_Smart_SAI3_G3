# 3. Le deep learning

## Le plan du notebook

Fichier : `deep-learning/MedVision_Etape1_SAI3_Complet.ipynb`. Les numéros « § » de ce chapitre renvoient à ses sections.

| | Partie I : comparer | Partie II : vérifier |
|---|---|---|
| But | Répondre à la consigne : six méthodes | Savoir si les écarts sont réels |
| Sections | § 0 à 13 | § 14 à 26 |
| Image | Étirée en 128 × 128 | Proportions gardées, bandes noires (*letterbox*) |
| Mesures | À la taille du réseau | À la taille d’origine |
| Graines | Une (42) | Trois pour U-Net, U-Net++ et ARA ; une pour les autres |
| Réseaux | 16 filtres, 4 niveaux | 8 filtres, 5 niveaux |

::: piege
**Ne jamais comparer un Dice de la partie I à un Dice de la partie II.** Les images, les tailles et les réseaux diffèrent. Les modèles de la plateforme viennent de la **partie I**.
:::

## Les données et la fuite

**BUSI** : 780 images, toutes conservées. Le fond occupe presque toute l’image : la lésion médiane couvre 3,6 % de l’image pour les bénignes et 12,0 % pour les malignes.

| Ensemble | Images | Dont normales | Usage |
|---|---:|---:|---|
| Entraînement | 613 | 104 | Apprendre les poids |
| Validation | 86 | 15 | Choisir les réglages et le modèle |
| Test | 81 | 14 | Mesurer une seule fois, à la fin |

**Le problème trouvé.** BUSI contient des images presque identiques. Dans notre première version, **29 des 78 images de test avaient une quasi-copie dans l’entraînement**. Le score était donc trop optimiste : le modèle pouvait reconnaître au lieu de généraliser.

**La correction** (§ 1.1, et {{loc:groupes_stricts.py|def strict_groups}}). Deux images sont reliées si l’un de ces critères est vrai :

- leurs empreintes de 63 bits diffèrent de 10 bits au plus ;
- leur corrélation atteint 0,95, même avec un léger décalage ;
- elles ont la même empreinte moyenne de 16 × 16.

Les images reliées forment un groupe. Il y en a 589, et un groupe reste toujours entier dans un seul ensemble (`StratifiedGroupKFold`, § 2).

::: dire
« Le premier apport de ce travail est une évaluation plus honnête. Nous avons trouvé une fuite dans notre propre première version, nous l’avons mesurée et corrigée. »
:::

::: piege
Ne pas dire « il n’y a aucune fuite ». Dire : « aucun quasi-doublon n’est partagé, selon nos critères ». BUSI ne donne pas d’identifiant de patiente : deux vues d’une même personne peuvent encore être séparées.
:::

## Les métriques

Un exemple à refaire au tableau. L’expert a tracé 120 pixels, le modèle en prédit 100, et 88 sont communs :

| Mesure | Formule | Calcul | Question |
|---|---|---|---|
| **Dice** | 2 × commun / (prédit + réel) | 176 / 220 = **0,80** | Les masques se recouvrent-ils ? |
| **IoU** | commun / union | 88 / 132 = **0,67** | Même idée, plus sévère |
| **Précision** | commun / prédit | 88 / 100 = **0,88** | Ce que je dessine est-il juste ? |
| **Rappel** | commun / réel | 88 / 120 = **0,73** | Ai-je tout trouvé ? |

- **Dice et IoU** disent la même chose autrement : Dice = 2 × IoU / (1 + IoU).
- **mAP50** : la détection compte comme juste si l’IoU de la région atteint 0,5. **mAP50-95** fait la moyenne pour des seuils de 0,5 à 0,95.
- **HD95** : distance entre les deux contours, en pixels, en ignorant les 5 % les plus éloignés. Plus bas est meilleur.
- **Sensibilité par image** : part des images avec lésion où le modèle dessine quelque chose.
- **Taux de fausses alarmes** : part des images normales où il dessine quelque chose.

Code : {{loc:metrics.py|def image_metrics}} pour la recherche, {{loc:MaskUtils.java|public static double dice}} pour la plateforme.

::: piege
**L’exactitude par pixel est trompeuse.** Un modèle qui ne prédit rien aurait plus de 90 % d’exactitude, car le fond domine. Le Random Forest dépasse 0,91 d’exactitude avec un Dice de 0,473.
:::

## Les six méthodes

| Méthode | Idée | Limite observée | § |
|---|---|---|:-:|
| **Otsu** | Un seuil de gris pour toute l’image, sans apprentissage | Confond ombre et lésion | 4 |
| **Random Forest** | Classe chaque pixel avec 10 descripteurs faits à la main | Ne voit pas la forme ; ajouter des images n’aide plus | 5 |
| **CNN simple** | Encodeur et décodeur, sans connexion de saut | Contours perdus | 6 |
| **U-Net** | Ajoute les connexions de saut | Fausses alarmes | 6 |
| **U-Net++** | Connexions imbriquées et denses | Plus lent, sans gain établi | 6 |
| **YOLO11n-seg** | Détecte une boîte, puis un masque dedans | Masques trop grands | 7 |

### U-Net

{{svg:unet}}

- **L’encodeur** réduit l’image : il comprend *quoi*, mais perd *où* exactement.
- **Le décodeur** l’agrandit pour redonner un masque complet.
- **Les connexions de saut** transmettent les détails fins de l’encodeur au décodeur, ce qui aide à retrouver des contours nets.

Le code ci-dessous est celui de la recherche. Le notebook utilise la même classe avec d’autres valeurs par défaut : 16 filtres (`base`) et 4 niveaux (`depth`).

{{code:models.py|class UNet(nn.Module)|18}}

::: clair
**Vocabulaire du code.** `Conv2d` : filtre qui cherche un motif. `BatchNorm` : remet les valeurs à une échelle stable. `ReLU` : garde le positif. `max_pool2d` : divise la taille par deux. `ConvTranspose2d` : la multiplie par deux. `torch.cat` : la connexion de saut. `sigmoid` : transforme le résultat en probabilité entre 0 et 1.
:::

### U-Net++

{{svg:unetpp}}

Dans U-Net, une carte très détaillée rencontre d’un coup une carte très abstraite. U-Net++ ajoute des étapes entre les deux. Code : {{loc:models.py|class UNetPP(nn.Module)}} ; le cœur est {{loc:models.py|X[(i, j)] = self.nodes}}.

Les deux réseaux de la plateforme ont une taille proche : 0,48 et 0,55 million de paramètres.

## L’entraînement

| Élément | Réglage (partie I) | Pourquoi |
|---|---|---|
| Perte | BCE + Dice | BCE guide chaque pixel ; Dice corrige le déséquilibre avec le fond |
| Optimiseur | AdamW, taux 0,001 | Adapte le pas à chaque poids, avec régularisation |
| Lots | 16 images | Compromis mémoire et stabilité |
| Augmentation | Symétrie, luminosité, contraste | Plus de variété avec peu d’images |
| Époques | 35 au plus | Budget CPU |
| Arrêt précoce | 8 époques sans progrès | Limiter le surapprentissage |
| Poids gardés | Meilleur Dice de validation | Pas forcément la dernière époque |

Code : § 6 du notebook ; {{loc:train.py|def train_one}} pour la recherche ; {{loc:augment.py|def augment}} pour les augmentations de la partie II.

**BCE + Dice contre Dice seul** (demandé par l’énoncé, § 11.3) : BCE + Dice est meilleure pour les trois réseaux en validation. Pour U-Net, 0,490 contre 0,447. Ces essais durent 5 époques.

## Les résultats de la partie I

{{svg:barres}}

| Méthode | Précision | Rappel | mAP50 | Fausses alarmes | Inférence |
|---|---:|---:|---:|---:|---:|
| **U-Net** | 0,744 | 0,736 | 0,758 | 71,4 % | 12,1 ms |
| U-Net++ | 0,659 | 0,747 | 0,706 | 71,4 % | 21,1 ms |
| YOLO11n-seg | 0,555 | 0,810 | 0,777 | 28,6 % | 23,0 ms |
| CNN simple | 0,550 | 0,678 | 0,402 | 92,9 % | 4,9 ms |
| Random Forest | 0,468 | 0,709 | 0,243 | 100 % | 47,8 ms |
| Otsu | 0,108 | 0,634 | 0,021 | 100 % | 0,1 ms |

**Ce qu’il faut savoir commenter :**

- **U-Net est choisi sur la validation** (0,609 contre 0,598 pour U-Net++), avant l’ouverture du test. Choisir sur le test serait une fuite.
- **La médiane de U-Net est de 0,843**, bien plus que sa moyenne : la plupart des cas sont bons, et quelques échecs complets tirent la moyenne vers le bas. U-Net manque 7 lésions sur 67.
- **71,4 % de fausses alarmes** : 10 images normales sur 14. C’est le grand défaut, et la raison de la revue humaine.
- **YOLO** a une médiane de surface 1,34 fois trop grande, d’où un bon rappel et une faible précision.

{{img:08_galerie_erreurs.png|Vert : tracé de l’expert. Rouge : prédiction. Deux cas tirés au hasard, puis les deux pires de U-Net (§ 11.1).|88}}

## Un écart est-il réel ?

**Deux hasards différents**, souvent confondus :

| Source de hasard | Comment on la mesure |
|---|---|
| Les **images** du test : un autre test donnerait un autre score | **Bootstrap** : retirer au sort les groupes d’images 2 000 fois |
| L’**entraînement** : un autre départ donnerait d’autres poids | Plusieurs **graines**, puis moyenne ± écart-type |

**Règle unique :** si l’intervalle de confiance à 95 % de l’écart contient 0, l’écart n’est **pas établi**. Le test de Wilcoxon compare les Dice image par image et complète cette lecture.

### L’exemple à raconter

| | Partie I, une graine | Partie II, trois graines, même capacité |
|---|---|---|
| U-Net | 0,695 | 0,704 ± 0,009 |
| U-Net++ | 0,647 | 0,702 ± 0,025 |
| Écart (U-Net++ − U-Net) | −0,047 | −0,002 |
| Intervalle à 95 % | [−0,087 ; −0,008] | [−0,023 ; +0,024] |
| Conclusion | U-Net semblait meilleur | **Aucune différence établie** |

::: dire
« Avec une seule graine, nous aurions conclu que U-Net était meilleur. Avec trois graines et un nombre de paramètres comparable, l’écart disparaît. Nous gardons U-Net comme modèle principal, parce qu’il a été choisi sur la validation et qu’il demande environ deux fois moins de calculs. »
:::

En revanche, **les connexions de saut comptent** : U-Net (8 filtres) dépasse le CNN sans saut de 0,196, avec un intervalle de [0,132 ; 0,264]. Ce CNN a aussi dix fois moins de paramètres, ce qui explique peut-être une partie du gain.

## Notre proposition : ARA-U-Net++

**But :** réduire les fausses alarmes sans perdre les petites lésions. Le réseau reste U-Net++ ; on lui ajoute une petite branche et on change surtout **ce qu’on lui apprend**.

<div class="f">L = BCE + Tversky adaptative + λ · négatifs difficiles + μ · classification</div>

| Composant | Idée simple | Code |
|---|---|---|
| **A. Tversky adaptative** | Manquer une petite lésion coûte plus cher | {{loc:losses.py|def adaptive_betas}} |
| **B. Négatifs difficiles** | Sur une image normale, punir les 5 % de pixels les plus suspects | {{loc:losses.py|def hard_negative_loss}} |
| **C. Classification** | Une branche apprend « y a-t-il une lésion ? » | {{loc:models.py|class ClsHead}} |

La somme est assemblée dans {{loc:losses.py|elif self.name == 'ara'}}. Réglages fixés avant les essais : τ = 0,05, K = 5 %, λ = 1, μ = 0,5.

### Comprendre la perte de Tversky

<div class="f">Tversky = 1 − TP / (TP + α · FP + β · FN)</div>

α pèse les faux positifs, β les faux négatifs. Avec α = β = 0,5, on retrouve Dice. Dans la version adaptative, β dépend de la surface *r* de la lésion :

<div class="f">β = 0,5 + 0,3 · e<sup>−r/τ</sup> &nbsp;&nbsp; et &nbsp;&nbsp; α = 1 − β</div>

- Petite lésion, r = 1 % de l’image : β ≈ 0,75. L’oubli est très pénalisé.
- Grande lésion, r = 12 % : β ≈ 0,53. On revient presque à Dice.

### Ce que donne l’ablation

L’ablation active un composant à la fois, pour savoir lequel agit (§ 20.2).

| Configuration | Graines | Dice | Sensibilité | Fausses alarmes |
|---|:-:|---:|---:|---:|
| U-Net++ de référence | 3 | 0,702 | 97,5 % | 54,8 % |
| BCE + Tversky fixe | 1 | 0,679 | 94,0 % | 57,1 % |
| A seul | 1 | 0,693 | 98,5 % | 100 % |
| B seul | 1 | 0,485 | 86,6 % | 28,6 % |
| C seul | 1 | 0,687 | 94,0 % | 42,9 % |
| A + B | 1 | 0,514 | 83,6 % | 0 % |
| **ARA complet** | 3 | 0,585 | 88,6 % | **16,7 %** |

- Les fausses alarmes passent de 54,8 % à 16,7 %, mais le Dice baisse de 0,118, avec un intervalle de [−0,178 ; −0,065].
- **B fait presque tout le travail, dans les deux sens.** Le réseau partage ses poids : en apprenant à se taire sur les images normales, il se tait aussi sur des lésions.
- Avec 120 époques au plus, au lieu de 40, le Dice d’ARA monte de 0,568 à 0,635 (graine 42). La méthode apprend plus lentement.

::: dire
« C’est un résultat négatif utile. ARA réduit bien les fausses alarmes, mais il manque environ deux fois plus de lésions. En médecine, oublier une lésion est plus grave qu’alerter à tort. Nous ne l’avons donc pas mis dans la plateforme. »
:::

::: piege
Ne pas dire « nous avons inventé ces trois idées ». Tversky, les négatifs difficiles et l’apprentissage multitâche existent déjà. Nous avons étudié leur **combinaison**, avec une ablation.
:::

## Les autres réponses de la partie II

| Question | Réponse | Solidité | § |
|---|---|---|:-:|
| Résolution ? | 0,694 à 96 px, 0,682 à 128 px ; 256 et 512 px pas encore mesurés | une graine | 16 |
| Fonction de perte ? | Tversky asymétrique atteint 0,736 | une graine | 18 |
| Encodeur ResNet34 pré-entraîné ? | Pas de gain établi | une graine | 19 |
| YOLO pré-entraîné sur COCO ? | 0,700, **aucune fausse alarme** sur 14, mais sensibilité de 85,1 % | une graine | 23 |
| Erreur principale ? | Des lésions entièrement oubliées, plus que des contours imprécis | trois graines | 22 |

**YOLO pré-entraîné est la piste la plus prometteuse**, à confirmer avec plusieurs graines.

## Le lien entre recherche et plateforme

L’accord entre les masques de U-Net et de U-Net++ est lié à leur qualité : la corrélation de Spearman vaut **0,77** (§ 11.2). Or cet accord se calcule sans connaître la bonne réponse.

La plateforme utilise cette découverte : un Dice entre modèles inférieur à 0,70 rend la revue prioritaire. C’est la raison de garder deux modèles alors qu’aucun n’est nettement meilleur.

## La page Expériences

Elle montre un **second jeu d’essais**, celui des notebooks `MedVision_Smart_Colab_Kaggle` et `MedVision_Kaggle_GPU_60ep`. Sa partition est différente : 624 images d’entraînement, 78 de validation, 78 de test.

{{img:guide:experiences.png|La page Expériences : méthodes comparées sur les 78 images de test.|70}}

| Méthode | Dice (test) | Fausses alarmes sur 14 images normales |
|---|---|---|
| YOLO pré-entraîné, 256 px | 0,686 | 2 |
| U-Net++, 96 px | 0,674 | 4 |
| U-Net++, 128 px | 0,661 | 1 |
| YOLO depuis zéro | 0,657 | 11 |
| CNN | 0,532 | 13 |
| Forêt aléatoire | 0,452 | 13 |
| Otsu | 0,164 | 14 |

::: piege
Ne pas comparer ces scores à ceux des parties I et II : les images de test ne sont pas les mêmes. Les modèles qui segmentent dans la plateforme viennent de la partie I, pas de ces notebooks.
:::

La campagne GPU à 512 px (U-Net contre U-Net++, pertes, ARA) est écrite mais **n’a pas été lancée**. La page l’affiche comme « À lancer sur GPU ».

## Ce qui n’est pas terminé

Programme des essais : {{loc:campagne_cpu.py|CONFIGS = {}}. L’avancement s’affiche avec `python campagne_cpu.py --liste`.

| Sujet | État au 25 décembre |
|---|---|
| Campagne CPU | 30 entraînements sur 43 ; interrompue par un redémarrage, reprise possible |
| Campagne GPU (32 filtres, 512 px) | Préparée, non lancée |
| Validation croisée | Code prêt, non lancée ; autre jeu de données et avis d’un radiologue : non faits |
