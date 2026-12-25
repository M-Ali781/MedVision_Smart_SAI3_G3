<div align="center">

<img src="docs/logo_projet.png" alt="Logo MedVision Smart" width="460">

# MedVision Smart

**Plateforme microservices de segmentation comparative de lésions mammaires sur échographies BUSI (U-Net & U-Net++) avec revue experte humaine.**

[![Java 21](https://img.shields.io/badge/Java-21-007396?logo=openjdk&logoColor=white)](https://openjdk.org/projects/jdk/21/)
[![Spring Boot 3.5](https://img.shields.io/badge/Spring%20Boot-3.5-6DB33F?logo=springboot&logoColor=white)](https://spring.io/projects/spring-boot)
[![Spring Cloud](https://img.shields.io/badge/Spring%20Cloud-Gateway%20%7C%20Eureka%20%7C%20Config-6DB33F?logo=spring&logoColor=white)](https://spring.io/projects/spring-cloud)
[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-TorchScript-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![RabbitMQ 3.13](https://img.shields.io/badge/RabbitMQ-3.13-FF6600?logo=rabbitmq&logoColor=white)](https://www.rabbitmq.com/)
[![Keycloak 26](https://img.shields.io/badge/Keycloak-26-4D4D4D?logo=keycloak&logoColor=white)](https://www.keycloak.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-15%20conteneurs-2496ED?logo=docker&logoColor=white)](jee/medvision-platform/docker-compose.yml)
[![E2E](https://img.shields.io/badge/E2E-41%2F41%20contr%C3%B4les-brightgreen)](jee/e2e/reports/E2E_REPORT_20261224.md)

[Démarrage](#demarrage) · [Architecture](#architecture) · [Captures](#captures) · [Deep Learning](#deep-learning) · [Validation](#validation) · [Résultats](#resultats)

</div>

---

<a id="apercu"></a>
## 🩺 Aperçu en 30 secondes

- **Importe** des échographies mammaires (PNG/JPEG ou lots BUSI) avec validation MIME par signature, déduplication SHA-256 et stockage objet **MinIO** (URLs présignées $\le 5$ min).
- **Segmente** comparativement chaque examen avec **U-Net** et **U-Net++** (exportés en **TorchScript** avec prétraitement figé `preprocessing.json`) via un service **FastAPI**.
- **Orchestre** les revues expertes : un désaccord inter-modèles ($\text{Dice} < 0{,}70$) passe automatiquement la tâche en priorité **HAUTE** dans la file du radiologue.
- **Permet** au radiologue de **valider**, **corriger au pinceau** ou **rejeter** les masques dans une visionneuse inspirée d'**OHIF**, avec verrou optimiste et journal d'audit complet.
- **Communique** par événements **RabbitMQ** (Outbox transactionnel, DLX `medvision.dlx`, idempotence) et par **OpenFeign** via Eureka.
- **Sécurise** et **observe** la plateforme : **Keycloak 26** (OIDC + PKCE, JWT, 4 rôles), **Resilience4j** (disjoncteur + bulkhead + timeout 10 s), **Prometheus**, **Grafana** (8 panneaux) et **Zipkin**.

<img src="equipe/reprise_travail/documents/guide_soutenance/captures/visionneuse.png" alt="Visionneuse comparative MedVision Smart (U-Net et U-Net++)" width="100%">

<a id="sommaire"></a>
### Sommaire

1. [Résultats clés](#resultats)
2. [Architecture](#architecture)
3. [Captures d'écran](#captures)
4. [Deep Learning (BUSI)](#deep-learning)
5. [Démarrage rapide](#demarrage)
6. [Accès et comptes de démonstration](#acces)
7. [Sécurité, résilience, observabilité](#securite)
8. [Validation et tests](#validation)
9. [Structure du dépôt](#structure)
10. [Documentation et livrables](#documentation)
11. [Auteurs et encadrement](#auteurs)

---

<a id="resultats"></a>
## 📊 Résultats clés

| Domaine | Indicateur | Valeur |
|---|---|---|
| 🧠 **Deep Learning (Étape 1)** | Dice test de **U-Net** (modèle retenu sur validation) | **0,695** (IC 95 % `[0,598, 0,785]`, IoU **0,603**) |
| | Dice test de **U-Net++** / **YOLO11n-seg** / **CNN** / **RF** / **Otsu** | **0,647** / 0,617 / 0,527 / 0,473 / 0,168 |
| | Audit de fuite sur BUSI | **29 / 78** images de test avaient un quasi-doublon → partition stricte figée en **589 groupes** (613 / 86 / 81) |
| 🔬 **Étude contrôlée CPU** | U-Net vs U-Net++ à capacité proche (3 graines) | **0,704** vs **0,702** ($\Delta = -0{,}002$, $p = 0{,}666$) |
| | **ARA-U-Net++** (réduction des fausses alarmes normales) | FA réduites de **54,8 % à 16,7 %** (au coût de $-0{,}118$ de Dice) |
| 🏗️ **Plateforme JEE** | Suite de bout en bout (`e2e_platform.py`) | **41 / 41** contrôles réussis |
| | Équivalence Dice plateforme $\leftrightarrow$ FastAPI direct | écart max **$4{,}31 \times 10^{-6}$** sur 8 masques |
| | Latence passerelle (utilisateur seul) | **437 ms** (p50) · **659 ms** (p95) |
| | Charge **k6** (10 utilisateurs simultanés) | lecture p95 **247 ms** · segmentation CPU p95 **2 600 ms** · **0 %** d'erreur |
| | Panne d'`ai-inference` (disjoncteur Resilience4j) | **6/6** retours **HTTP 503** `ProblemDetail`, jobs `FAILED`, statut examen restauré, relance OK (`201`) |

<sub>Sources : [E2E_REPORT_20261224.md](jee/e2e/reports/E2E_REPORT_20261224.md), [SUIVI_AVANCEMENT.md](SUIVI_AVANCEMENT.md) et [deep-learning/resultats/](deep-learning/resultats/).</sub>

---

<a id="architecture"></a>
## 🏛️ Architecture

![Architecture globale](docs/01_conception/drawio/png/sprint1/01_architecture_globale.png)

```mermaid
flowchart LR
    WEB["medvision-web<br/>React + OHIF (:5173)"] --> GW["api-gateway<br/>Spring Cloud (:8080)"]
    WEB -. "OIDC + PKCE" .-> KC["Keycloak 26 (:8180)"]
    GW --> EX["exam-image-service<br/>(:8081)"]
    GW --> SEG["segmentation-service<br/>(:8082)"]
    GW --> REV["mask-review-service<br/>(:8083)"]
    SEG -- "Feign" --> EX
    REV -- "Feign" --> SEG
    SEG -- "REST + Resilience4j CB" --> AI["ai-inference<br/>FastAPI TorchScript (:8000)"]
    EX -. "Outbox" .-> MQ["RabbitMQ<br/>medvision.events"]
    SEG -. "Outbox" .-> MQ
    REV -. "Outbox" .-> MQ
    EX --> S3["MinIO S3 (:9000)"]
    SEG --> S3
    REV --> S3
```

| Service | Rôle | Port | Base / Stockage |
|---|---|---|---|
| `exam-image-service` | Cycle de vie des examens, validation MIME/SHA-256, lots BUSI | `8081` | `exam_db` (PostgreSQL) + MinIO |
| `segmentation-service` | Orchestration U-Net / U-Net++, métriques, catalogue, stats | `8082` | `segmentation_db` (PostgreSQL) + MinIO |
| `mask-review-service` | File de revue, verrou optimiste, correction, audit | `8083` | `review_db` (PostgreSQL) + MinIO |
| `ai-inference` | Inférence TorchScript déterministe (`preprocessing.json`) | `8000` | Modèles en lecture seule |
| `api-gateway` | Routage, validation JWT (JWKS), CORS, blocage `/internal/**` | `8080` | — |
| `discovery-service` / `config-service` | Annuaire Eureka & configuration centralisée | `8761` / `8888` | — |
| `medvision-web` | Interface React + Tabler + visionneuse OHIF + page Expériences | `5173` | — |

---

<a id="captures"></a>
## 🖼️ Captures d'écran

| Écran de connexion (Keycloak) | Tableau de bord (Tabler) |
|---|---|
| <img src="equipe/reprise_travail/documents/guide_soutenance/captures/connexion.png" alt="Connexion Keycloak" width="100%"> | <img src="equipe/reprise_travail/documents/guide_soutenance/captures/tableau_de_bord.png" alt="Tableau de bord" width="100%"> |

| Visionneuse comparative (4 vues liées) | Revue experte & décision radiologue |
|---|---|
| <img src="equipe/reprise_travail/documents/guide_soutenance/captures/visionneuse.png" alt="Visionneuse" width="100%"> | <img src="equipe/reprise_travail/documents/guide_soutenance/captures/revue.png" alt="Revue experte" width="100%"> |

| Page Expériences (courbes & masques BUSI) | Disjoncteur Resilience4j dans Grafana |
|---|---|
| <img src="equipe/reprise_travail/documents/guide_soutenance/captures/experiences.png" alt="Expériences" width="100%"> | <img src="docs/02_livrables/rapport/figures/interface/07_disjoncteur.png" alt="Disjoncteur Grafana" width="100%"> |

---

<a id="deep-learning"></a>
## 🧠 Deep Learning (BUSI)

Comparaison de **six méthodes** sur le jeu public **BUSI** (780 échographies : 437 bénignes, 210 malignes, 133 normales) après regroupement strict des quasi-doublons (589 groupes) :

| Méthode | Dice | IC 95 % | IoU | mAP@50 | Fausses alarmes (normales) |
|---|---:|---|---:|---:|---:|
| **U-Net** ($\star$ retenu) | **0,695** | `[0,598, 0,785]` | **0,603** | 0,758 | 71,4 % |
| U-Net++ | 0,647 | `[0,547, 0,738]` | 0,546 | 0,706 | 71,4 % |
| YOLO11n-seg | 0,617 | `[0,522, 0,708]` | 0,516 | **0,777** | **28,6 %** |
| CNN simple | 0,527 | `[0,461, 0,594]` | 0,389 | 0,402 | 92,9 % |
| Random Forest | 0,473 | `[0,390, 0,554]` | 0,353 | 0,243 | 100,0 % |
| Otsu | 0,168 | `[0,126, 0,214]` | 0,102 | 0,021 | 100,0 % |

Pour relancer le notebook et exporter tableaux/figures :

```bash
cd deep-learning
pip install -r requirements.txt
python executer_notebook.py standard
python exporter_resultats.py
python figures_article.py
```

---

<a id="demarrage"></a>
## 🚀 Démarrage rapide

**Prérequis** : Docker, Java 21, Maven, Node.js.

```bash
cd jee/medvision-platform
mvn -q package -DskipTests
(cd ../medvision-web && npm install && npm run build)
docker compose up -d --build             # Démarre les 15 conteneurs
python ../e2e/e2e_platform.py            # Scénario complet (41 contrôles)
```

---

<a id="acces"></a>
## 🔐 Accès et comptes de démonstration

| Interface | Adresse |
|---|---|
| Front-end (`medvision-web`) | http://localhost:5173 |
| Passerelle API (`api-gateway`) | http://localhost:8080 |
| Keycloak (`medvision` realm) | http://localhost:8180 |
| Eureka | http://localhost:8761 |
| RabbitMQ | http://localhost:15672 |
| MinIO (Console / API) | http://localhost:9001 / http://localhost:9000 |
| Grafana / Prometheus / Zipkin | http://localhost:3000 / http://localhost:9090 / http://localhost:9411 |

Comptes de démonstration (mot de passe **`Demo!2026`**) : `operateur1`, `radiologue1`, `radiologue2`, `datascientist1`, `admin1`.

---

<a id="securite"></a>
## 🛡️ Sécurité, résilience et observabilité

- **Sécurité** : OIDC Authorization Code + PKCE via Keycloak 26, validation JWT par JWKS sur la passerelle, `@PreAuthorize` sur les endpoints métier, blocage de `/internal/**`, URLs MinIO présignées $\le 5$ min.
- **Messagerie fiable** : Outbox transactionnel (`outbox_event` + relais toutes les 500 ms), consommateurs idempotents (`processed_event`), échange `medvision.events` et DLX `medvision.dlx`.
- **Résilience** : `CircuitBreaker` (seuil 50 % sur 20 appels, ouverture 30 s), `Bulkhead` et `TimeLimiter` (10 s) autour d'`ai-inference`.
- **Observabilité** : métriques Prometheus, tableau de bord Grafana (8 panneaux), traces distribuées Zipkin (`traceId`).

---

<a id="validation"></a>
## ✅ Validation et tests

- **Tests Java** : `mvn verify` (24 tests unitaires/intégration dans `jee/medvision-platform/`).
- **Tests recherche DL** : `python tests/test_core.py` (13 tests dans `deep-learning/medvision_research/`).
- **Validation E2E** : [E2E_REPORT_20261224.md](jee/e2e/reports/E2E_REPORT_20261224.md) (**41/41 contrôles réussis**).
- **Charge k6** : `jee/e2e/load/predictions.js`.
- **CI GitHub Actions** : [.github/workflows/ci.yml](.github/workflows/ci.yml) (5 jobs).

---

<a id="structure"></a>
## 📁 Structure du dépôt

<details>
<summary>Afficher l'arborescence</summary>

```
MedVision_Smart_SAI3_G3/
├── deep-learning/              # Notebook étape 1, résultats, export TorchScript, medvision_research
├── docs/
│   ├── 01_conception/          # Sprints 1 & 2 (PDF, PlantUML, BPMN, draw.io + PNG)
│   └── 02_livrables/           # Rapport, présentation, Overleaf (DL & Microservices)
├── equipe/                     # Consignes, suivi d'avancement, guide de soutenance, captures
├── jee/
│   ├── ai-inference/           # Service FastAPI + PyTorch TorchScript
│   ├── medvision-platform/     # Spring Cloud + 3 services Spring Boot + Docker Compose (15 conteneurs)
│   ├── medvision-web/          # Interface React + TypeScript + OHIF viewer
│   ├── e2e/                    # Suite E2E (41 contrôles) & tests de charge k6
│   └── tests-rest/             # Collection Postman
├── README.md
└── SUIVI_AVANCEMENT.md
```

</details>

---

<a id="documentation"></a>
## 📚 Documentation et livrables

| Livrable | Lien |
|---|---|
| Conception Sprint 1 & Sprint 2 | [Sprint1_Architecture_Microservices.pdf](docs/01_conception/sprint1_architecture/Sprint1_Architecture_Microservices.pdf) · [Sprint2_Conception_Detaillee.pdf](docs/01_conception/sprint2_conception_detaillee/Sprint2_Conception_Detaillee.pdf) |
| Diagrammes draw.io (17 onglets + PNG) | [MedVision_Conception_Complete.drawio](docs/01_conception/drawio/MedVision_Conception_Complete.drawio) · [MedVision_Drawio_PNG.zip](docs/01_conception/drawio/MedVision_Drawio_PNG.zip) |
| Rapport complet & Présentation | [Rapport_MedVision_Smart.pdf](docs/02_livrables/rapport/Rapport_MedVision_Smart.pdf) · [Presentation_MedVision_Smart.pdf](docs/02_livrables/Presentation_MedVision_Smart.pdf) |
| Articles Overleaf (DL & Microservices) | [MedVision_Overleaf_Article.zip](docs/02_livrables/MedVision_Overleaf_Article.zip) · [MedVision_Overleaf_Microservices.zip](docs/02_livrables/MedVision_Overleaf_Microservices.zip) |
| Suivi d'avancement détaillé | [SUIVI_AVANCEMENT.md](SUIVI_AVANCEMENT.md) |

---

<a id="auteurs"></a>
## 👥 Auteurs et encadrement

**Nouha El Behja** · **Mohamed Hamza Ibntalib** · **Ali Mahraoui** — EMSI, IIR 5ᵉ année (groupe G3, sujet SAI-3).

**Encadrants** : Pr. LACHGAR · Pr. OUDGHIRI.
