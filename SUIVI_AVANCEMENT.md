# Suivi d'avancement — MedVision Smart (SAI-3, G3)

> **Dernière mise à jour : 25 décembre 2026**
> Le journal conserve les étapes précédentes. Les détails de conception et les états historiques sont dans [equipe/suivi/](equipe/suivi/).

Légende : ✅ réalisé et vérifié · 🟡 prêt, reste à exécuter ou à compléter · ❌ manque

## En un coup d'œil

| Domaine | Réalisé | Manque |
|---|---|---|
| Deep Learning — étape 1 | run **standard** terminé, comparatif des six méthodes, notebook exécuté et rapport de quatre pages | ✅ prêt pour la remise |
| Deep Learning — protocole révisé et ARA-U-Net++ | 30/43 entraînements CPU, comparaison à capacité proche, ablation et étude des erreurs | 🟡 essais CPU restants et campagne GPU complète |
| Article IEEE (anglais) | source LaTeX et PDF, chiffres de l'étape 1 et de l'étude CPU | 🟡 compilation LaTeX sur Overleaf et mise à jour après campagne GPU |
| JEE — conception (sprints 1 et 2) | complet | — |
| JEE — plateforme | 7 modules, FastAPI, React, CI, 41/41 contrôles E2E le 24 décembre, captures de revue et du disjoncteur | 🟡 p95 de la segmentation comparative à 4,607 s sur la nouvelle exécution ; mesure à caractériser |
| Rapport et présentation | rapport complet en PDF et LaTeX, présentation de 16 diapositives en PPTX et PDF | 🟡 revue et répétition de la démonstration |
| Remise | index des livrables dans le README et archive locale | 🟡 publication GitHub et dépôt externe |

## ✅ Réalisé

### Deep Learning
- Audit des fuites : 29 des 78 images de test de l'ancien découpage avaient un quasi-doublon en entraînement.
- Partition stricte figée `partition_strict_v1.csv` (589 groupes, 613/86/81) et `PROTOCOLE.md`.
- Paquet `medvision_research` : letterbox, évaluation à la taille d'origine, 7 pertes, ARA-U-Net++, HD95/ASSD, niveau image, 3 graines, bootstrap apparié.
- 13 tests OK (cœur, reprise CPU, fusion, validation croisée), revérifiés le 24 décembre au soir en exécutant chaque fichier (`python tests/test_core.py`, etc.). La commande `pytest` échoue sur ce poste à cause d'une incompatibilité entre ses extensions installées.
- Test de fumée de toutes les configurations E0–E6 (`results_smoke/`).
- Notebook de la campagne GPU réparé (JSON invalide) et paquet Kaggle régénéré.
- Fusion des 3 archives et vérification du plan de 72 runs (`fusionner_resultats.py`), testées sur archives simulées.
- Validation croisée par groupes prête : 5 plis, `run.py --fold`, `analyze_cv.py`, cellule bonus du notebook.
- Équivalence API ⇄ protocole : écart de Dice ≤ 1,2·10⁻³.

### JEE
- Sprint 1 (architecture) et Sprint 2 (BPMN, UML, SQL, API, événements).
- 7 modules Spring Boot, 24 tests unitaires (`mvn verify` OK), service FastAPI, front React.
- Docker Compose : 15 conteneurs.
- Validation de bout en bout : **41/41**, latence p50 437 ms / p95 659 ms (utilisateur seul).
- Grafana (8 panneaux, requêtes vérifiées sur Prometheus), Zipkin, bulkhead + disjoncteur + délai 10 s.
- Test de charge k6 : consultation p95 247 ms ✅ ; segmentation p95 2,6 s, 0 % d'erreur.
- CI GitHub Actions (5 jobs).

### Rédaction et organisation
- Références de l'article vérifiées sur Crossref.
- Section de validation croisée affichée automatiquement quand les résultats existent.
- Rapport : chapitre qualité, observabilité et tenue en charge.
- Dépôt rangé : [docs/](docs/README.md) (conception, livrables LaTeX) et [equipe/](equipe/README.md) (consignes, remarques, suivi).

## Reprise par priorité

1. Compléter le plan CPU avec `python campagne_cpu.py --liste` puis `python campagne_cpu.py --seulement <configuration>` depuis `deep-learning/medvision_research/`. Les variantes principales en attente portent sur la résolution 256, ARA avec ResNet34, la référence à 120 époques et la sensibilité aux paramètres d'ARA.
2. Exécuter la campagne GPU sur les trois comptes Kaggle et fusionner les archives avec `fusionner_resultats.py`. Mettre les résultats GPU en regard des résultats CPU avant de modifier les conclusions et de choisir un nouveau modèle de plateforme.
3. Reprendre la mesure de la latence de bout en bout sur un poste dédié. Le [scénario du 24 décembre](jee/e2e/reports/E2E_REPORT_20261224.md) a réussi ses 41 contrôles dans une instance Docker isolée. Les tests FastAPI ont aussi retrouvé à l'identique les masques du notebook standard sur les 81 images de test pour chacun des deux modèles.
4. Compiler les sources LaTeX sur Overleaf avant le dépôt externe. Les PDF locaux de l'article et du rapport ont été exportés avec Edge à partir des sources LaTeX. Publier les sources et les métadonnées de dépôt quand l'équipe aura choisi l'espace de remise.
5. Réévaluer sur un jeu externe et lancer la validation croisée par groupes si le temps de calcul le permet.

Limite connue, à présenter honnêtement : segmentation p95 2,6 s avec 10 requêtes simultanées sur une seule instance CPU d'`ai-inference`. L'exigence BNF3 (< 2 s par image) est tenue pour un utilisateur seul.

## Journal

| Date | Réalisé | Reste ouvert |
|---|---|---|
| jusqu'au 4 déc. 2026 | Notebook de l'étape 1 corrigé, audit des fuites, partition stricte, paquet `medvision_research` et test de fumée, plateforme JEE complète, e2e, article et rapport rédigés (chiffres en attente) | campagne GPU ; run standard de l'étape 1 lancé le 4 déc. |
| 5 déc. 2026 | Outil de fusion et de vérification du plan (étape 2) ; validation croisée par groupes ; notebook GPU réparé ; références vérifiées ; Grafana corrigé ; bulkhead implémenté ; k6 (3 goulets corrigés : inférence bloquante, GC, h2c) ; e2e revalidé 41/41 ; CI GitHub Actions ; dossiers `equipe/` et `docs/` ; ce fichier de suivi | campagne GPU ; run standard de l'étape 1 constaté **interrompu** (arrêt le 4 déc. à 1 h 41 après U-Net) ; auteurs ; GitHub ; Overleaf |
| 13 déc. 2026 (nuit) | PDF des sprints 1 et 2 (diagrammes réels) ; collection Postman (non exécutée) ; README orienté correcteurs ; article recentré sur les six méthodes (résultats à écrire) ; partie II du notebook écrite et testée sur essais courts ; campagne CPU `campagne_cpu.py` (41 entraînements) ; bug du score de validation corrigé et testé ; fuite 29/78 recalculée | run standard terminé et exporté (U-Net Dice 0,695, U-Net++ 0,647) ; reste : fin de la campagne CPU ; textes d'interprétation ; notebook final ; rapport court, rapport, article, présentation ; e2e et captures (Docker ne répond pas) ; ZIP de dépôt |
| 13 déc. 2026 (17 h – 17 h 35) | Campagne CPU constatée à 0/41 (PC en veille puis éteint la nuit), relancée, puis passée à 4 processus ; durée minimale de 20 époques ajoutée pour toutes les configurations (un arrêt à l'époque 14 faussait ARA-U-Net++, premier essai conservé) ; audit 29/78 reconfirmé et cellule du notebook corrigée ; **notebook déposable** `MedVision_Etape1_SAI3_version_depot.ipynb` (six méthodes, 24 cellules exécutées, 0 erreur) ; **article IEEE en PDF** (5 pages) | fin de la campagne ; interprétation de la partie II ; version finale du notebook et de l'article ; rapport ; ZIP |
| 24 déc. 2026 | Notebook des deux études assemblé et exécuté, article et rapport actualisés, rapport court et présentation produits, archive locale préparée. Maven, tests de recherche, FastAPI et build React standard revérifiés. Docker relancé et E2E réussi 41/41 sur une instance isolée. Ouverture du disjoncteur capturée dans Grafana. La reprise CPU utilise un verrou système. L'essai `lambda_0.5`, plafonné à 22 minutes, s'est arrêté après 24 époques et reste à relancer. | Essais CPU, campagne GPU, latence REST, compilation LaTeX et dépôt externe |
| 24 déc. 2026 (soir) | Reprise CPU par point de contrôle vérifiée (courbes et poids identiques à un entraînement sans interruption). Les 13 entraînements restants sont lancés à 21 h 53 en deux processus. Rapport complet régénéré, car son PDF était antérieur au chapitre de validation. Archive locale refaite. Comparaison ARA / U-Net++ à budget égal (120 époques) préparée dans le notebook et l'article, script `bilan_campagne.py` testé. Sources LaTeX contrôlées sans compilation : renvois, citations et images tous résolus. Boucle de redémarrage de l'ancienne pile Docker `medvision` expliquée : PostgreSQL y est arrêté. | Fin des 13 entraînements, puis mise à jour du notebook, de l'article, du rapport et de la présentation ; arrêt de l'ancienne pile Docker ; campagne GPU ; dépôt externe |
| 25 déc. 2026 | Plateforme `medvision` relancée. Page d'accueil avec « Se connecter » et « S'inscrire » : inscription Keycloak, rôle Opérateur par défaut. Parcours inscription, déconnexion et reconnexion vérifié dans Edge. Port de l'API MinIO configurable (`MINIO_PORT`). Guide de soutenance en PDF : `equipe/suivi/Guide_Soutenance_MedVision.pdf` (36 pages, régénérable par `equipe/reprise_travail/documents/guide_soutenance/generer.py`). Interface refaite : Tabler pour la gestion (tableau de bord ajouté), visionneuse dans l'esprit d'OHIF pour les images (zoom, contraste, règle, 1 à 4 vues liées) ; 23 contrôles automatiques réussis avec API simulée, écrans vérifiés sur la vraie plateforme. Trois défauts d'interface corrigés : retouches au pinceau perdues en écrivant un commentaire, erreur affichée après un import réussi, scores absents de la page Modèles. Page de connexion refaite (accueil et thème Keycloak sur une vraie image de test). Page **Expériences** : 18 essais des notebooks Colab/Kaggle (3 séries), courbes, masques sur 78 images ; import des résultats GPU testé avec une archive factice. Lectures retentées quand le serveur ne répond pas (« Failed to fetch » sur le tableau de bord). Archive `MedVision_Smart_SAI3_G3.zip` refaite avec la nouvelle interface. | Campagne CPU interrompue par le redémarrage du PC à 8 h 45, à relancer ; captures du rapport et de la présentation encore à l'ancienne interface (`captures.py`) ; campagne GPU à 512 px des notebooks jamais lancée ; environ 4 % des connexions vers les ports Docker restent sans réponse sur ce poste, cause non établie (pages Keycloak : 5 chargements bloqués sur 14 avant l'activation du cache du thème, 0 sur 20 après ; une première visite, cache vide, reste exposée) ; faiblesses du code listées dans le guide (partie 5), non corrigées |
