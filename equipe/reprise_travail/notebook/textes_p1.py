"""Lecture des résultats de la partie I (clé = indice de la cellule du notebook exécuté, texte placé après elle)."""
APRES = {
12: r'''
**Lecture.** Les classes sont déséquilibrées : 344 images bénignes, 165 malignes et 104 normales. La surface médiane d'une lésion est de 3,6 % de l'image pour les bénignes et de 12,0 % pour les malignes. Le fond domine donc très largement, ce qui a deux conséquences : l'exactitude par pixel n'est pas un bon critère, et une perte de type Dice est utile. Les images originales ont des tailles et des proportions variables ; la partie II revient sur ce point.
''',
16: r'''
**Lecture.** Le meilleur réglage n'atteint que 0,158 de Dice sur la validation. Les lésions sont sombres, d'où le seuil inversé, mais le flou et l'ouverture ne changent presque rien. Le problème n'est pas le réglage : un seuil global ne distingue pas une lésion d'une ombre.
''',
18: r'''
**Lecture.** Avec 153, 306 puis 613 images, le Dice de validation reste à 0,417, 0,418 et 0,420. Ajouter des images n'aide plus : ce sont les dix descripteurs qui limitent la méthode, pas la quantité de données.
''',
23: r'''
**Lecture des entraînements.** Le taux d'apprentissage 0,001, la largeur 16 et la perte BCE + Dice sont retenus pour les trois réseaux.

| Réseau | Époques effectuées | Meilleure époque | Meilleur Dice de validation |
|---|---|---|---|
| CNN simple | 24 | 16 | 0,481 |
| U-Net | 35 (limite atteinte) | 28 | 0,609 |
| U-Net++ | 20 (arrêt précoce) | 12 | 0,598 |

Le Dice de validation varie de plusieurs centièmes d'une époque à l'autre : avec 71 lésions de validation, quelques images suffisent à le déplacer. U-Net++ s'est arrêté plus tôt que U-Net. Une partie de leur écart peut donc venir du déroulement de l'entraînement et non de l'architecture. C'est l'une des raisons des répétitions de la partie II.
''',
25: r'''
**Lecture.** YOLO va au bout des 35 époques et sa mAP de validation progresse encore à la fin : il n'a probablement pas fini de converger. Le seuil de confiance retenu est bas (0,05). Il favorise le rappel au détriment de la précision.

*Les barres de progression de la bibliothèque Ultralytics ont été retirées de la sortie pour la lisibilité. Les résultats ne sont pas modifiés.*
''',
27: r'''
**Choix.** U-Net obtient le meilleur Dice de validation (0,609), devant U-Net++ (0,598). **U-Net est donc le modèle retenu**, avant toute lecture du test. L'avance est faible : 0,012 sur une seule graine.
''',
29: r'''
**Lecture.**
- **U-Net** obtient le meilleur Dice de test (0,695), avec un intervalle de confiance large : de 0,598 à 0,785. Le classement du test confirme le choix fait sur la validation.
- **U-Net++** suit (0,647). Son rappel est légèrement plus élevé (0,747 contre 0,736), mais sa précision est plus basse (0,659 contre 0,744) : il déborde davantage.
- **YOLO-seg** a le meilleur rappel (0,810) et la plus faible précision des trois réseaux de tête (0,555). Ses masques sont trop grands.
- **Le CNN simple** (0,527) dépasse le **Random Forest** (0,473), et les deux dépassent largement **Otsu** (0,168).
- **L'exactitude par pixel** dépasse 0,91 pour cinq méthodes sur six, y compris le Random Forest. Elle ne permet pas de les départager.

**Point faible commun : les images normales.** U-Net et U-Net++ signalent une lésion sur 10 des 14 images normales. La surface concernée est petite (0,9 % de l'image en moyenne pour U-Net, 1,8 % pour U-Net++), mais un radiologue devrait quand même contrôler ces images. YOLO n'en signale que 4, mais avec des régions plus grandes quand il se trompe (jusqu'à 15 % de l'image). La partie II est construite autour de ce problème.
''',
31: r'''
**Lecture.**
- U-Net++ est meilleur qu'Otsu, que le Random Forest et que le CNN simple : les trois intervalles excluent 0.
- **U-Net++ est moins bon que U-Net** dans cette expérience : l'écart est de −0,047, avec un intervalle de −0,087 à −0,008. U-Net++ ne gagne que sur 25 % des images.
- **L'écart entre U-Net++ et YOLO n'est pas établi** : l'intervalle va de −0,046 à +0,101.

Ces intervalles mesurent l'incertitude due aux images de test. Ils ne disent rien de la variation d'un entraînement à l'autre, car chaque réseau n'a ici qu'une graine. La section 17 complète donc cette comparaison avec trois graines et un nombre de paramètres comparable.
''',
33: r'''
**Lecture.** La surface minimale ne résout pas le problème.
- Pour **U-Net**, rien ne change : 71 % de fausses alarmes avant et après. Ses fausses régions sont trop grandes pour être supprimées sans risque.
- Pour **U-Net++**, les fausses alarmes passent de 71 % à 50 %, mais la sensibilité par image baisse de 97 % à 91 % et le Dice de 0,647 à 0,623. Des lésions réelles sont supprimées en même temps.

Filtrer après coup échange donc des fausses alarmes contre des lésions manquées. Cela justifie d'agir pendant l'apprentissage, ce que fait la méthode de la section 20.
''',
35: r'''
**Lecture.**
- **Distribution du Dice.** La médiane de U-Net (0,843) est bien plus haute que sa moyenne (0,695). La plupart des lésions sont bien segmentées, et quelques échecs complets tirent la moyenne vers le bas.
- **Classes.** U-Net et U-Net++ sont un peu meilleurs sur les lésions bénignes (0,712 contre 0,663 pour U-Net). Les quatre autres méthodes font l'inverse, surtout le Random Forest (0,394 contre 0,616) : elles profitent des lésions malignes, plus grandes.
- **Courbes.** La perte d'entraînement de U-Net continue de baisser alors que celle de validation stagne à partir de l'époque 20 environ : le surapprentissage commence. L'arrêt précoce et la restauration des meilleurs poids limitent son effet.
- **Temps.** U-Net demande 12 ms par image, U-Net++ 21 ms et YOLO 23 ms. Le Random Forest est le plus lent (48 ms), car ses descripteurs sont recalculés pour chaque pixel.
''',
37: r'''
**Lecture.**
- **Petites lésions.** C'est là que les méthodes se séparent : 0,752 pour U-Net, 0,648 pour U-Net++, 0,570 pour YOLO, 0,307 pour le Random Forest.
- **Sur-segmentation.** YOLO prédit une surface 1,34 fois plus grande que la référence (médiane), et dépasse 130 % de la surface réelle sur 51 % des images. Cela explique son rappel élevé et sa précision faible.
- **Échecs.** U-Net manque 7 lésions sur 67. Parmi les pires cas figurent des lésions claires de la région axillaire (mention « RT AXILLA » sur l'image). Les réseaux ont surtout appris à chercher des zones sombres. Pawłowska et al. [4] signalent justement la présence d'images de l'aisselle dans BUSI.
- **Référence discutable.** Sur la lésion maligne de la galerie, toutes les méthodes entourent la grande zone sombre, alors que la référence désigne une petite région voisine. Nous n'avons pas modifié cette annotation : seul un radiologue peut trancher.
''',
39: r'''
**Lecture.** L'accord entre les deux masques est lié à la qualité : la corrélation de Spearman entre l'accord et le Dice moyen vaut 0,77. Sur 15 des 67 lésions, l'accord est inférieur à 0,5, et U-Net++ n'y est meilleur que dans 4 cas. Sur les images normales, l'accord est faible pour 12 images sur 14 : les deux réseaux ne se trompent pas au même endroit.

**Conséquence pratique.** Un faible accord est un signal d'alerte calculable sans connaître la réponse. La plateforme calcule donc le Dice entre les deux masques et donne une priorité plus haute aux relectures où il est faible.
''',
41: r'''
**Lecture.** BCE + Dice donne un meilleur score de validation que Dice seul pour les trois réseaux (écarts de −0,045, −0,043 et −0,067). La BCE fournit un gradient à chaque pixel, y compris sur les images normales, ce qui stabilise le début de l'apprentissage. Ce résultat porte sur cinq époques et une graine.
''',
43: r'''
**Bilan de la partie I.** U-Net est retenu : il a le meilleur score de validation, puis le meilleur Dice de test, avec un coût plus faible que U-Net++ et YOLO. Trois questions restent ouvertes, et la partie II les traite : l'écart entre U-Net et U-Net++ résiste-t-il à plusieurs graines et à un nombre de paramètres égal ? Que changent la résolution et un pré-entraînement ? Peut-on réduire les fausses alarmes sans perdre de lésions ?
''',
}
