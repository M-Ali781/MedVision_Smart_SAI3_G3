# MedVision Smart — SAI-3 (groupe G3)

Segmentation de lésions sur des échographies mammaires : comparaison de six méthodes sur BUSI, puis intégration de U-Net et U-Net++ dans une plateforme microservices où un radiologue valide chaque masque.

**Étudiants** : Nouha El Behja, Mohamed Hamza Ibntalib, Ali Mahraoui — EMSI, IIR 5ᵉ année.
**Encadrants** : Pr. LACHGAR, Pr. OUDGHIRI.

## Où se trouve chaque livrable demandé

| Demande | Livrable |
|---|---|
| Étape 1 : notebook exécuté, six méthodes et étude complémentaire CPU | [MedVision_Etape1_SAI3_Complet.ipynb](deep-learning/MedVision_Etape1_SAI3_Complet.ipynb) |
| Étape 1 : rapport court (4 pages) | [Rapport_Etape1.pdf](docs/02_livrables/Rapport_Etape1.pdf) |
| Tableau comparatif, métriques et graphiques | [deep-learning/resultats/](deep-learning/resultats/) |
| Modèles sauvegardés (poids et TorchScript) | [deep-learning/resultats/export_ai_inference/](deep-learning/resultats/export_ai_inference/) |
| Sprint 1 JEE (T1.1 à T1.14) : architecture | [Sprint1_Architecture_Microservices.pdf](docs/01_conception/sprint1_architecture/Sprint1_Architecture_Microservices.pdf) |
| Sprint 2 JEE (T2.1 à T2.15) : BPMN, UML, données, API | [Sprint2_Conception_Detaillee.pdf](docs/01_conception/sprint2_conception_detaillee/Sprint2_Conception_Detaillee.pdf) |
| Services Spring Boot, service d'IA, interface, Docker Compose | [medvision-platform/](jee/medvision-platform/), [ai-inference/](jee/ai-inference/), [medvision-web/](jee/medvision-web/) |
| Tests REST | [collection Postman](jee/tests-rest/MedVision.postman_collection.json), [validation du 24 décembre](jee/e2e/reports/E2E_REPORT_20261224.md) |
| Présentation du modèle et de son intégration | [Presentation_MedVision_Smart.pptx](docs/02_livrables/Presentation_MedVision_Smart.pptx) ([PDF](docs/02_livrables/Presentation_MedVision_Smart.pdf)) |
| Rapport complet du projet | [Rapport_MedVision_Smart.pdf](docs/02_livrables/rapport/Rapport_MedVision_Smart.pdf) |
| Article (anglais, format IEEE) | [MedVision_Article_IEEE.pdf](docs/02_livrables/article/MedVision_Article_IEEE.pdf), source [article.tex](docs/02_livrables/article/article.tex) |

## Résultats de l'étape 1

| Méthode | Dice | IoU | mAP50 |
|---|---:|---:|---:|
| **U-Net** | **0,695** | **0,603** | 0,758 |
| U-Net++ | 0,647 | 0,546 | 0,706 |
| YOLO-seg | 0,617 | 0,516 | 0,777 |
| CNN simple | 0,527 | 0,389 | 0,402 |
| Random Forest | 0,473 | 0,353 | 0,243 |
| Otsu | 0,168 | 0,102 | 0,021 |

U-Net a été choisi sur la validation. Les métriques du run standard et les mesures par image sont dans [resultats/](deep-learning/resultats/). L'étude complémentaire utilise des métriques à la taille d'origine et des configurations distinctes. Les essais manquants figurent dans le [suivi d'avancement](SUIVI_AVANCEMENT.md).

## Relancer le notebook

```bash
cd deep-learning
pip install -r requirements.txt
python executer_notebook.py standard     # environ 1 à 2 h sur CPU ; télécharge BUSI au premier lancement
python exporter_resultats.py             # tableaux et figures du rapport
python figures_article.py                # tableaux et figures de l'article
python figures_article_controle.py       # étude complémentaire CPU, à partir des résultats archivés
```

Le notebook de remise contient déjà les sorties du run standard et de l'analyse CPU. Pour recalculer la partie II, ouvrir le notebook depuis `deep-learning/`, installer aussi `medvision_research/requirements.txt` et commencer à la section 14.

## Démarrer la plateforme

Prérequis : Docker, Java 21, Maven, Node.js.

```bash
cd jee/medvision-platform
mvn -q package -DskipTests
(cd ../medvision-web && npm install && npm run build)
docker compose up -d --build             # 15 conteneurs
python ../e2e/e2e_platform.py            # scénario complet, sur une plateforme vierge
```

Interface : http://localhost:5173. Comptes de démonstration : `operateur1`, `radiologue1`, `radiologue2`, `datascientist1`, `admin1` (mot de passe `Demo!2026`). Le bouton « S'inscrire » crée un compte avec le rôle Opérateur ; un administrateur attribue les autres rôles dans Keycloak.

La page **Expériences** présente les essais des notebooks `MedVision_Smart_Colab_Kaggle` et `MedVision_Kaggle_GPU_60ep` : métriques avec intervalles de confiance, courbes, masques sur les 78 images de test. Ses données sont dans `jee/medvision-web/public/experiences/`. Pour y ajouter les résultats de la campagne GPU :

```bash
cd jee/medvision-web
python scripts/experiences.py --projet <dossier DL_Projet> --ajouter MedVision_resultats_GPU_60ep.zip
npm run build
cd ../medvision-platform && docker compose up -d --build medvision-web
```

Les pages de connexion et d'inscription sont un thème Keycloak : `jee/medvision-platform/deploy/keycloak/themes/medvision/`.

Le scénario E2E importe des examens et prend des décisions de revue. Utiliser une instance de test avec ses propres volumes. Si le port de la passerelle diffère de `8080`, définir `GATEWAY_URL` pour le script E2E.

| Outil | Adresse |
|---|---|
| Passerelle API | http://localhost:8080 (variable `GATEWAY_PORT`) |
| Keycloak | http://localhost:8180 |
| Eureka | http://localhost:8761 |
| RabbitMQ | http://localhost:15672 |
| MinIO | http://localhost:9001 (API : port 9000, variable `MINIO_PORT`) |
| Zipkin | http://localhost:9411 |

## Organisation

```
deep-learning/   notebook de l'étape 1, résultats, scripts d'export, étude complémentaire ARA-U-Net++
docs/            conception des sprints 1 et 2, rapport, rapport court, présentation, article
jee/             services Spring Boot, service d'IA, interface web, tests REST et de bout en bout
```
