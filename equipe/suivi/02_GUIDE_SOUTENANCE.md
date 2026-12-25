# Guide de soutenance — MedVision Smart (SAI-3)

> Chiffres de l'étape 1 dans `deep-learning/resultats/`, résultats CPU dans le notebook complet et l'article, contrôles techniques dans `jee/e2e/reports/`. Les [diapositives de soutenance](../../docs/02_livrables/Presentation_MedVision_Smart.pptx) suivent le plan ci-dessous.

## 1. Fil rouge (à dire en une phrase)

« Nous comparons six méthodes de segmentation sur BUSI et mesurons aussi les fausses alarmes et les lésions manquées. L'étude complémentaire évalue ARA-U-Net++ avec des métriques à la taille d'origine. La plateforme intègre U-Net et U-Net++ pour une revue des masques par un radiologue. »

## 2. Plan (18 min + questions) et répartition

| # | Diapositive | Qui | Message |
|---|---|---|---|
| 1 | Titre | 1 | — |
| 2 | Deux erreurs à mesurer | 1 | Fausses alarmes sur images normales et lésions manquées |
| 3 | Données BUSI et **audit des fuites** | 1 | 29/78 images de test avaient un quasi-doublon en entraînement ; même image avec deux masques différents |
| 4 | Deux protocoles | 1 | Même partition, dimensions d'évaluation propres à chaque étude |
| 5 | Six méthodes de l'étape 1 | 1 | U-Net choisi sur la validation, Dice de test 0,695 |
| 6 | U-Net et U-Net++ à capacité comparable | 2 | Écart de Dice −0,002, IC incluant zéro |
| 7 | Résolution, pertes et pré-entraînement | 2 | Résultats à une graine et essais de résolution encore ouverts |
| 8 | **ARA-U-Net++** : 3 composantes + équations | 2 | Tversky adaptative, hard negative mining, branche de classification |
| 9 | Ablation (7 configurations, 3 graines pour la référence et ARA complet) | 2 | Effets sur les fausses alarmes et le Dice |
| 10 | Sensibilité, alarmes et petites lésions | 2 | Avec ARA, les alarmes baissent de 54,8 % à 16,7 % et la sensibilité de 97,5 % à 88,6 % |
| 11 | Analyse d'erreurs (catégories, tailles, classes, exemples) | 1 | |
| 12 | Architecture microservices | 3 | 3 services métier + IA + Spring Cloud + Keycloak + RabbitMQ |
| 13 | Conception : BPMN P2, séquence SD2, événements, outbox | 3 | |
| 14 | Implémentation et tests : 24 tests JUnit, test d'équivalence API, **41/41 contrôles de bout en bout** | 3 | |
| 15 | Démonstration | 3 | import → 2 masques → correction → VALIDATED → Grafana |
| 16 | Limites et perspectives | 1 | une seule base, 14 images normales en test, pas de séparation par patiente garantie |

## 3. À savoir expliquer sans notes

1. **Pourquoi la fuite gonfle les scores** : un quasi-doublon de l'image de test a été vu à l'entraînement.
2. **Graphe de quasi-doublons** : empreinte DCT 63 bits (Hamming ≤ 10) ou corrélation normalisée tolérante aux décalages ≥ 0,95 ; groupes = composantes connexes ; seuils fixés par inspection visuelle.
3. **Letterbox** : on garde les proportions (côté long = S) et on complète par du padding ; masque au plus proche voisin ; la prédiction est ramenée à la taille d'origine avant les métriques.
4. **HD95 / ASSD** : 95e centile et moyenne des distances entre contours, en pixels d'origine ; prédiction vide sur lésion = diagonale de l'image.
5. **Tversky** : 1 − TP / (TP + α FP + β FN) ; β > α pénalise davantage les faux négatifs.
6. **ARA** : β_i = 0,5 + 0,3 exp(−r_i/τ) (petite lésion ⇒ β → 0,8) ; HN : −log(1−p) sur les K % de pixels les plus probables des images normales ; branche GAP + linéaire sur le goulot (présence de lésion).
7. **Points de fonctionnement** : raw (0,5), thr (seuil réglé sur validation), post (seuil + surface minimale réglés sur validation).
8. **Bootstrap apparié par groupes** : différence de Dice par image, moyennée sur les graines ; on rééchantillonne les groupes de quasi-doublons ; si l'IC contient 0, la différence n'est pas établie.
9. **Les graines** mesurent la variabilité d'entraînement ; le bootstrap mesure la variabilité des images de test : ce sont deux choses différentes (remarque du professeur).
10. **Outbox + idempotence + DLQ** : l'événement est écrit dans la même transaction ; les consommateurs ignorent un événement déjà traité ; après 3 échecs le message part en dead-letter queue (constaté pendant les tests).

## 4. Questions probables

| Question | Réponse |
|---|---|
| ARA est-il vraiment nouveau ? | Non individuellement (Tversky, OHEM, multitâche existent) ; la contribution est leur combinaison pour réduire les FP sans perdre les petites lésions, et l'ablation contrôlée qui le démontre (ou non). |
| U-Net++ est-il meilleur que U-Net ? | Citer la comparaison **à capacité égale** et l'IC apparié ; si l'IC contient 0 : « pas de différence établie ». |
| Pourquoi pas seulement un post-traitement ? | Il est notre référence (ligne « post » de la baseline) ; ARA est comparé à la baseline post-traitée et à sensibilité égale. |
| Combien d'images normales en test ? | 14 : les taux de fausses alarmes ont donc une forte incertitude (limite reconnue). |
| Séparation par patiente ? | BUSI n'a pas d'identifiant patient ; les quasi-doublons sont regroupés, mais des vues différentes d'une même patiente peuvent subsister. |
| Que donne le Random Forest ? | Le CNN simple obtient un Dice de 0,527 contre 0,473 pour le Random Forest dans le run standard. |
| Pourquoi YOLO a-t-il un fort rappel et une faible précision ? | Masques d'instances grossiers (prototypes basse résolution) et union d'instances qui se chevauchent : sur-segmentation. |
| Que se passe-t-il si l'IA tombe ? | Disjoncteur : 503, job FAILED, statut de l'examen restauré, relance possible ; démontré par le test de bout en bout. |
| Comment savez-vous que l'API donne le même résultat que la recherche ? | Test d'équivalence : écart de Dice ≤ 1,2·10⁻³ image par image (probabilités archivées sur 8 bits). |
| Pourquoi l'inférence n'est-elle pas en Java ? | Le catalogue l'interdit ; Python garantit le prétraitement identique. |

## 5. Démonstration (répéter 3 fois, vidéo de secours)

1. `docker compose up -d` dans `jee/medvision-platform` ; vérifier Eureka (8761) et Grafana.
2. http://localhost:5173 → `operateur1` / `Demo!2026` → importer une image du **test** → Segmenter.
3. Montrer les deux masques, la référence, le Dice entre modèles.
4. `radiologue1` → file de revue (tâche prioritaire si désaccord) → prendre en charge → corriger au pinceau → enregistrer.
5. Historique de l'examen (VALIDATED) et journal d'audit.
6. Grafana : latence, prédictions par modèle, décisions ; bonus : `docker compose stop ai-inference` → 503 et disjoncteur ouvert.

## 6. Formulations

| Éviter | Préférer |
|---|---|
| « ARA est meilleur » | « ARA réduit les fausses alarmes de X à Y (IC …) ; sur les petites lésions, l'écart est de … » |
| « Le modèle détecte le cancer » | « Le modèle délimite une lésion ; un radiologue valide chaque masque » |
| « Aucune fuite » | « Aucun quasi-doublon entre partitions selon nos critères ; la séparation par patiente n'est pas garantie » |
| Un seul chiffre de Dice | moyenne ± écart-type sur 3 graines + IC apparié |
