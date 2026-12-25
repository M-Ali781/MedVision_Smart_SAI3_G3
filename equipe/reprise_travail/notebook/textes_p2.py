"""Interprétations de la partie II, écrites après lecture des résultats de results_cpu."""
INTERP = {
'Q1': r'''
**Lecture.** À la graine 42, le Dice est de 0,694 à 96 pixels et de 0,682 à 128 pixels. Le HD95 est de 90,0 et 124,7 pixels d'origine, respectivement. Ces valeurs dépendent d'une seule graine. Les essais à 256 et 512 pixels restent nécessaires pour étudier les entrées plus grandes.
''',
'Q3': r'''
**Lecture.** Au seuil calibré, les variantes Tversky asymétriques atteignent un Dice de 0,736 à trois décimales, avec une précision de 0,734 (0,3 ; 0,7) et de 0,755 (0,7 ; 0,3). Le focal Tversky atteint le rappel par pixel le plus élevé (0,822), avec une fausse alarme sur chaque image normale. La perte focal descend à 3 alarmes sur 14, avec un rappel par pixel de 0,671. Ces résultats décrivent des compromis observés sur une seule graine.
''',
'Q4': r'''
**Lecture.** À la graine 42, U-Net ResNet34 atteint un Dice de 0,698, contre 0,713 avec le U-Net de référence. U-Net++ ResNet34 atteint 0,683, contre 0,682 avec le U-Net++ de référence. Ces contrastes mesurent le remplacement de l'encodeur et l'initialisation ImageNet ensemble. Pour attribuer l'effet aux poids seuls, il faudrait également entraîner ResNet34 à partir de poids aléatoires.
''',
'latence': r'''
**Lecture.** Ces mesures comparent les architectures sur le même poste et couvrent le redimensionnement, la prédiction et le retour à la taille d'origine. Elles dépendent du processeur et du nombre de fils. Les mesures de bout en bout de la plateforme incluent aussi le transport et les services métier.
''',
'Q2': r'''
**Lecture.**
- **À capacité comparable, U-Net et U-Net++ font jeu égal** : 0,704 ± 0,009 contre 0,702 ± 0,025. L'écart est de −0,002, avec un intervalle de −0,023 à +0,024 : il n'est **pas établi**.
- Le signe de l'écart change avec la graine : −0,031, puis +0,025, puis 0,000. Avec la seule graine 42, on aurait conclu que U-Net était meilleur. C'est ce qui s'est passé dans la partie I : son écart « établi » tenait compte des images de test, pas du hasard de l'entraînement.
- U-Net++ demande deux fois plus de calculs (0,47 contre 0,24 GMAC), sans gain de Dice mesurable.
- **Les connexions de saut, elles, comptent beaucoup.** U-Net (8 filtres) dépasse le CNN sans saut de 0,196, avec un intervalle de 0,132 à 0,264. Ce CNN a toutefois dix fois moins de paramètres, pour un nombre de calculs voisin : une partie du gain peut venir de là.

**Réponse à Q2.** Non : dans ce cadre, rien ne montre que U-Net++ soit meilleur que U-Net. On ne peut pas non plus affirmer l'inverse.
''',
'Q5a': r'''
**Lecture.** Le tableau calibré permet de savoir quel composant agit.

| Composant | Effet sur les fausses alarmes | Effet sur le Dice |
|---|---|---|
| **A** perte adaptative | aucun gain (100 %, contre 57 % pour Tversky fixe) | +0,013, non établi |
| **B** négatifs difficiles | forte baisse (29 %) | **−0,195, établi** |
| **C** classification | baisse possible (43 %) | +0,008, non établi |
| **A + B** | 0 % | très faible Dice (0,514) |
| **A + B + C** | 17 % ± 11, trois graines | **−0,118 face à la référence, établi** |

- **Le composant B fait presque tout le travail, dans les deux sens.** Pénaliser les pixels les plus suspects des images normales supprime les fausses alarmes, mais pousse aussi le réseau à moins prédire sur les images avec lésion.
- **La perte adaptative ne montre pas l'effet attendu.** Sur les petites lésions, A obtient 0,641, contre 0,754 pour Tversky à coefficients fixes (une graine, 17 lésions).
- **La branche C compense une partie de la perte due à B** : le Dice passe de 0,514 (A + B) à 0,585 (A + B + C).
- La baisse de Dice de la méthode complète se retrouve avec les trois graines : −0,115, −0,141 et −0,097.

Les configurations A, B, C et A + B n'ont qu'une graine, et un écart de quelques points de fausses alarmes ne porte que sur une ou deux images. Seuls les grands écarts sont donc interprétables.
''',
'Q5b': r'''
**Lecture.**
- **Les fausses alarmes baissent avec les trois graines.** Au seuil calibré, la référence se trompe sur 10, 14 et 14 des 14 images normales ; ARA-U-Net++ sur 2, 1 et 5. Pour la graine 42, l'écart est significatif (p = 0,008).
- **Une surface minimale réduit une partie de cet avantage.** Elle ramène la référence à 5, 9 et 9 fausses alarmes, contre 2, 1 et 4 pour ARA-U-Net++. Pour la graine 42, la différence n'est plus significative (p = 0,250).
- **Les petites lésions ne sont pas protégées.** Leur Dice est plus bas avec ARA-U-Net++ pour les trois graines : 0,591 en moyenne, contre 0,695.

Avec 14 images normales, les intervalles restent très larges. Le test de McNemar porte sur une seule graine, car les trois modèles voient les mêmes images et ne sont pas des observations indépendantes.
''',
'compromis': r'''
**Lecture.**
- **À sensibilité proche, ARA-U-Net++ garde un avantage sur les fausses alarmes** : 23,8 % contre 54,8 %, pour une sensibilité de 92,5 % contre 95,5 %. Augmenter le seuil de la référence ne suffit donc pas à obtenir le même résultat.
- **Le prix est élevé.** À ce réglage, le Dice est de 0,543 contre 0,697. Au réglage principal, ARA-U-Net++ manque 13,3 lésions sur 67 en moyenne, contre 6,7.
- **La porte de classification n'apporte rien de plus** : la spécificité reste à 83,3 %, et la sensibilité baisse légèrement.

ARA-U-Net++ déplace donc le compromis vers moins d'alertes et plus d'oublis. Pour un outil d'aide à la lecture, **manquer une lésion est l'erreur la plus grave** : ce réglage n'est pas acceptable comme modèle principal.
''',
'convergence': r'''
**Lecture.**
- **U-Net et U-Net++ se ressemblent.** Le Dice de validation monte vite, puis se stabilise vers 0,6 à 0,7 après 20 époques. L'écart avec l'entraînement se creuse à partir de là : un surapprentissage modéré apparaît, et les poids gardés sont ceux de la meilleure époque.
- **ARA-U-Net++ apprend beaucoup plus lentement.** Sa courbe est irrégulière et monte encore à l'époque 40. Le budget commun le désavantage donc : la section 20.3 mesure cet effet.
- **Les trois graines donnent des courbes proches** pour les deux réseaux de référence, et plus dispersées pour ARA-U-Net++.
''',
'budget': r'''
**Lecture.**
- **Une partie de l'échec venait du budget.** Avec plus d'époques (97 effectuées, meilleure à la 77ᵉ), le Dice d'ARA-U-Net++ passe de 0,568 à 0,635. Ce gain de 0,068 est établi.
- **Les fausses alarmes restent basses** : 2 sur 14, contre 5 pour la référence.
- **L'écart avec la référence n'est plus établi** : −0,047, avec un intervalle de −0,116 à +0,015. Ce n'est pas une preuve d'égalité, car l'intervalle est large.
- **La courbe plafonne** vers 0,62 en validation à partir de l'époque 60, sous la référence (0,69). Un entraînement encore plus long n'aiderait sans doute pas.
- ARA-U-Net++ manque encore 11 lésions, contre 8 pour la référence.

La méthode est donc à la fois **plus lente à entraîner** et, probablement, un peu moins précise. Ce contrôle ne porte que sur une graine, et la référence n'a pas été réentraînée avec 120 époques.
''',
'galerie': r'''
**Lecture.** Les exemples sont les cas médians de chaque catégorie, sans sélection des plus beaux.
- **Lésion manquée.** U-Net++ la retrouve en partie (Dice de 0,74), ARA-U-Net++ ne prédit rien. C'est l'effet indésirable de la pénalité sur les négatifs difficiles.
- **Fausse alarme.** U-Net++ dessine une région de 11,1 % de l'image sur un sein normal ; ARA-U-Net++ la réduit à 0,6 %, sans la supprimer.
- **Sur-segmentation.** ARA-U-Net++ déborde sur l'ombre située sous la lésion, alors que U-Net++ suit bien le contour (0,94).
- **Indices incrustés.** Plusieurs images portent des marques de mesure, un cadre ou du texte. Une région parasite de la première image entoure justement un élément incrusté.
''',
'refs': r'''
**Le Random Forest dépasse-t-il encore le CNN simple ?** Non : 0,387 contre 0,534, écart établi. L'observation de la première version ne se reproduit donc pas, ni ici ni dans la partie I. L'ancien découpage contenait des quasi-doublons, ce qui peut avoir avantagé une méthode par pixel ; nous n'avons pas vérifié cette cause.

Le Random Forest décide pixel par pixel. Pour limiter les erreurs, son seuil calibré est très haut (0,90) : il ne retient que le cœur sombre des lésions. Ses masques ne couvrent que 29 % de la surface réelle en médiane, et 25 lésions sur 67 sont manquées.

**Pourquoi YOLO avait-il un rappel élevé et une précision faible ?** Deux causes apparaissent :
- **Le seuil de confiance.** Dans la partie I, il valait 0,05 et les masques étaient 1,34 fois trop grands. Avec une calibration complète, il monte à 0,20 sans pré-entraînement et à 0,45 avec COCO. Les surfaces deviennent justes (rapport de 1,07 puis 0,99).
- **Les poids de départ.** Le pré-entraînement sur COCO fait passer le Dice de 0,623 à 0,700 (+0,076, écart établi) et la précision de 0,593 à 0,699.

**YOLO pré-entraîné est la surprise de cette étude** : aucune fausse alarme sur les 14 images normales, avec un Dice comparable à celui de U-Net et de U-Net++ (écarts non établis). Il décide région par région et peut répondre « aucun objet ». Son défaut est inverse : il ne signale rien sur 15 % des images avec lésion, et manque 12 lésions sur 67.

**Otsu** reste très loin (0,170) : il prédit sept fois trop de surface et se déclenche sur toutes les images normales.
''',
'synthese': r'''
**Lecture.**
- **YOLO11n-seg pré-entraîné a le meilleur score de validation** (0,705), devant YOLO sans pré-entraînement (0,676) et U-Net avec ResNet34 (0,675). C'est lui que le critère fixé à l'avance désigne.
- **Ce critère favorise les modèles prudents** : une image normale sans prédiction compte pour 1. YOLO en profite, avec 0 fausse alarme sur 15 en validation. Sur les seules lésions, son Dice de test (0,700) est le même que celui de U-Net et de U-Net++ à trois graines (0,704 et 0,702).
- **Aucune configuration ne gagne sur tous les plans.** YOLO ne donne pas de fausse alarme, mais ne réagit que sur 85 % des images avec lésion ; U-Net++ réagit sur 97,5 %, mais alerte aussi sur plus de la moitié des images normales.
- Les meilleurs Dice de test du tableau viennent en partie du hasard d'une seule graine. Le score de U-Net à 8 filtres (0,729) ne doit donc pas être lu comme une victoire : son score de validation est moyen (0,605).
''',
}

from textes_p2_fin import TITRE, Q6, DISCUSSION
LIGNES = {
    '@Q1@': '| **Q1** · Effet de la résolution ? | Dice de 0,694 à 96 px et de 0,682 à 128 px. Les entrées plus grandes restent à tester. | une graine |',
    '@Q3@': '| **Q3** · Effet des pertes ? | Tversky atteint un Dice de 0,736 au seuil calibré. Focal produit moins de fausses alarmes, avec un rappel inférieur. | une graine |',
    '@Q4@': '| **Q4** · Apport de ResNet34 ImageNet ? | Les scores observés sont proches des références de la même graine. Le changement de capacité et de poids est conjoint. | une graine |',
}
for k, v in LIGNES.items(): DISCUSSION = DISCUSSION.replace(k + '\n', v + '\n' if v else '')
INTERP.update(Q6=Q6, discussion=DISCUSSION)
