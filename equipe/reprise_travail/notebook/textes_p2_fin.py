"""Titre, analyse des erreurs et discussion finale du notebook complet."""
TITRE = r'''
# MedVision Smart · Étape 1
## Segmentation des lésions mammaires sur échographies BUSI

**Sujet SAI-3, groupe G3** · Nouha El Behja, Mohamed Hamza Ibntalib, Ali Mahraoui  
**Encadrement** · Pr. LACHGAR, Pr. OUDGHIRI · EMSI, Ingénierie Informatique et Réseaux · Décembre 2026

**Objectif.** Dessiner automatiquement le contour d'une lésion, sans alerter à tort sur les images normales. La sortie est un masque binaire, lésion ou fond. Ce n'est pas un diagnostic.

**Ce que montre ce travail**
1. **Comparaison de six méthodes** (partie I). U-Net est retenu sur la validation, puis obtient le meilleur Dice de test : 0,695.
2. **Une fuite de données corrigée.** Dans la première version du projet, 29 des 78 images de test avaient une quasi-copie dans l'entraînement. Il n'en reste aucune selon notre critère.
3. **U-Net et U-Net++ font jeu égal** lorsqu'ils ont une taille proche et trois graines chacun (0,704 et 0,702).
4. **ARA-U-Net++ réduit les fausses alarmes, mais à un prix trop élevé.** Elles passent de 55 % à 17 % des images normales, mais le Dice baisse de 0,118 et le nombre de lésions manquées double.
5. **YOLO pré-entraîné est une piste sérieuse** : aucune fausse alarme sur 14 images normales, avec un Dice de 0,700. Il manque toutefois 12 lésions sur 67.

**Limite principale.** Le test ne contient que 81 images, dont 14 normales, et une partie des essais n'a qu'une graine. Aucun modèle n'est prêt pour un usage clinique.

**Sommaire**

| Sections | Contenu |
|---|---|
| **Partie I** | **Comparaison de six méthodes (consigne de l'étape 1)** |
| 0 à 3 | configuration, données, quasi-doublons, découpage, exploration, métriques |
| 4 à 7 | Otsu, Random Forest, CNN simple, U-Net, U-Net++, YOLO-seg |
| 8 à 11 | choix du modèle, évaluation sur le test, graphiques, analyse des erreurs |
| 12 et 13 | export pour la plateforme, fichiers produits |
| **Partie II** | **Étude approfondie (fiche d'encadrement)** |
| 14 et 15 | protocole, audit de la fuite, préparation, métriques, statistiques |
| 16 à 19 | résolution, U-Net contre U-Net++, fonctions de perte, pré-entraînement |
| 20 et 21 | ARA-U-Net++ : méthode, ablation, budget, compromis |
| 22 et 23 | analyse des erreurs, retour sur les méthodes de référence |
| 24 à 26 | synthèse, discussion et conclusion, reproductibilité, références |

**Exécution.** Python 3.10 à 3.12 ; exécuter les cellules dans l'ordre. La partie I prend environ une heure sur processeur. La partie II lit les résultats déjà calculés dans `medvision_research/results_cpu/`.
'''
Q6 = r'''
**Où les méthodes se trompent-elles ?**
- **La plupart des lésions sont bien segmentées** : en moyenne 48 sur 67 pour U-Net et 49 pour U-Net++, contre 38 pour ARA-U-Net++.
- **L'erreur principale est l'oubli**, et non le contour imprécis : 8 lésions manquées pour U-Net, 7 pour U-Net++, 13 pour ARA-U-Net++.
- **U-Net sous-segmente** plus souvent (8 cas, contre 3), **U-Net++ sur-segmente** plus souvent (5 cas, contre 2).

**La taille explique-t-elle les erreurs ?** Pas ici. Le Dice de U-Net et de U-Net++ est proche pour les trois groupes de taille (de 0,675 à 0,720), et la corrélation entre surface et Dice est presque nulle (ρ = −0,05 ; p = 0,670). Les lésions difficiles ne sont donc pas seulement les petites : ce sont aussi celles dont le contraste ou la forme sont inhabituels. Avec 17 petites lésions, un effet modéré pourrait toutefois passer inaperçu.

**Bénignes ou malignes.** Les deux réseaux de référence ont des résultats voisins sur les deux classes. ARA-U-Net++ est meilleur sur les malignes (0,639 contre 0,554), plus grandes en général : 11,9 % de l'image en médiane, contre 4,7 %.
'''
DISCUSSION = r'''
## 25. Discussion et conclusion

### 25.1 Réponses aux six questions

| | Réponse | Solidité |
|---|---|---|
@Q1@
| **Q2** · U-Net++ meilleur que U-Net ? | Aucune différence établie à capacité comparable (écart de −0,002). | trois graines |
@Q3@
@Q4@
| **Q5** · ARA-U-Net++ ? | Fausses alarmes réduites de 55 % à 17 %, mais Dice plus bas de 0,118 et deux fois plus de lésions manquées. Un budget triplé réduit l'écart de Dice. | trois graines ; une seule pour le budget long et les composants |
| **Q6** · Où sont les erreurs ? | Surtout des lésions entièrement manquées, sans lien visible avec leur taille. | trois graines |

### 25.2 Pourquoi ARA-U-Net++ ne tient-il pas sa promesse ?

L'ablation désigne les **négatifs difficiles**. Ce terme ne porte que sur les images normales, mais le réseau partage ses poids : il apprend à moins prédire partout. Il ralentit aussi l'apprentissage, ce que confirme le gain obtenu avec plus d'époques. La perte adaptative n'a pas l'effet attendu sur les petites lésions, peut-être parce que celles-ci ne sont pas plus difficiles que les autres dans ce jeu de données.

La section 20.4 suit les variantes de poids λ. Une introduction progressive de la pénalité reste à étudier.

### 25.3 Quel modèle utiliser ?

- **Pour la plateforme, U-Net reste le modèle principal**, avec U-Net++ comme second avis. Ils détectent plus de lésions, sont déjà exportés et testés, et leur désaccord signale les images à relire (section 11.2).
- **YOLO pré-entraîné est le premier candidat à un remplacement.** Il obtient le meilleur score de validation et ne donne aucune fausse alarme. Mais il ne réagit que sur 85 % des images avec lésion et n'a été entraîné qu'une fois. Il faut le confirmer avec plusieurs graines avant tout changement.
- **ARA-U-Net++ n'est pas retenu** : manquer une lésion est plus grave qu'alerter à tort.

### 25.4 Limites

- **Petit jeu de test.** Avec 14 images normales, une fausse alarme de plus ou de moins change le taux de 7 points.
- **Une seule graine** pour les pertes, la résolution, l'encodeur pré-entraîné, YOLO et les composants de l'ablation. Leurs écarts sont des indications.
- **Réseaux réduits** : 8 filtres et 128 × 128 pixels au plus, faute de GPU. Les conclusions peuvent changer avec de plus grands réseaux.
- **Essais à compléter** : résolutions 256 et 512, ARA-U-Net++ avec ResNet34, référence avec 120 époques et balayages de τ, K, λ et μ.
- **Pas d'identifiant de patiente** dans BUSI, et des marques incrustées qui peuvent servir d'indice.
- **Pas de validation croisée, ni d'évaluation sur un autre jeu de données, ni d'avis clinique.**

### 25.5 Conformité aux demandes

| Demande | Réponse | Section |
|---|---|---|
| Au moins quatre algorithmes, dont une référence simple et les modèles de l'énoncé | 6 méthodes | 4 à 7 |
| Exploration, nettoyage et découpage sans fuite | 780 images, 589 groupes, audit de la première version | 1, 2 et 14 |
| Réglage sur la validation, test ouvert à la fin | oui, dans les deux parties | 8, 9 et 14 |
| IoU, Dice et mAP | oui, avec HD95 et ASSD | 9, 15 et 24 |
| Courbes d'apprentissage, temps de calcul | oui | 10, 17 et 24 |
| BCE + Dice contre Dice, puis autres pertes | oui | 11.3 et 18 |
| U-Net et U-Net++ à capacité comparable | oui, trois graines | 17 |
| Redimensionnement sans déformation, effet de la résolution | oui, 96 et 128 pixels seulement | 15 et 16 |
| Encodeur pré-entraîné | oui, une graine | 19 |
| Perte adaptative, négatifs difficiles, branche de classification, ablation | oui | 20 |
| Fausses alarmes sur les images normales, compromis avec la sensibilité | oui | 20 et 21 |
| Analyse des erreurs et des divergences | oui | 11 et 22 |
| Sensibilité aux hyperparamètres d'ARA | couverture indiquée dans le tableau | 20.4 |

### 25.6 Conclusion

Le premier apport de ce travail est une évaluation plus honnête : découpage sans quasi-doublons partagés, métriques à la taille d'origine, plusieurs graines et intervalles de confiance. Cette rigueur change les conclusions. L'avantage de U-Net sur U-Net++, qui semblait établi avec une graine, disparaît avec trois.

Le second apport est un résultat négatif utile. Pénaliser les négatifs difficiles réduit bien les fausses alarmes, mais fait manquer des lésions. Le pré-entraînement de YOLO supprime les fausses alarmes sans perdre de Dice, sur une seule graine. C'est la piste la plus prometteuse pour la suite, avec plus d'images normales et une validation par un radiologue.
'''
