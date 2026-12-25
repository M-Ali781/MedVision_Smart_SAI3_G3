# MedVision Smart — Conception complète au format draw.io

Tous les diagrammes de conception (Sprint 1 et Sprint 2) ont été recréés au format natif **draw.io** (`.drawio`), éditables directement sur [app.diagrams.net](https://app.diagrams.net/), dans **draw.io Desktop** ou avec l'extension **Draw.io Integration** de VS Code.

## Fichier complet (multi-onglets)

- `MedVision_Conception_Complete.drawio` : regroupe les **17 diagrammes** dans un seul fichier avec 17 onglets.

## Fichiers individuels

### Sprint 1 — Architecture & Déploiement (`sprint1/`)
- `01_architecture_globale.drawio` : Architecture microservices globale (React, Keycloak, Gateway, Eureka, Config, 3 services Spring Boot, FastAPI, PostgreSQL, MinIO, RabbitMQ, Prometheus/Grafana/Zipkin)
- `02_deploiement_docker.drawio` : Déploiement Docker Compose (15 conteneurs, réseau public vs `medvision-net`)

### Sprint 2 — Processus BPMN 2.0 (`sprint2_bpmn/`)
- `P1_import_examen.drawio` : Processus P1 — Import d'un examen
- `P2_segmentation_comparative.drawio` : Processus P2 — Segmentation comparative U-Net / U-Net++
- `P3_revue_experte.drawio` : Processus P3 — Revue experte du masque

### Sprint 2 — Diagrammes UML (`sprint2_uml/`)
- `architecture_interne.drawio` : Architecture interne type (`segmentation-service` + `medvision-common`)
- `classes_exam_image.drawio` : Diagramme de classes (`exam_db`)
- `classes_segmentation.drawio` : Diagramme de classes (`segmentation_db`)
- `classes_mask_review.drawio` : Diagramme de classes (`review_db`)
- `uc_global.drawio` : Cas d'utilisation globaux (UC1–UC15)
- `uc_exam_image.drawio` : Cas d'utilisation `exam-image-service`
- `uc_segmentation.drawio` : Cas d'utilisation `segmentation-service`
- `uc_mask_review.drawio` : Cas d'utilisation `mask-review-service`
- `seq_1_import.drawio` : Séquence SD1 — Importer un examen
- `seq_2_segmentation.drawio` : Séquence SD2 — Segmentation comparative U-Net / U-Net++
- `seq_3_revue.drawio` : Séquence SD3 — Revue experte d'un masque
- `seq_4_panne_ia.drawio` : Séquence SD4 — Panne d'`ai-inference` et disjoncteur Resilience4j
