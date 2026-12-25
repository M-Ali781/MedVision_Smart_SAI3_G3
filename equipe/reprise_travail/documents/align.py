import pathlib,re
R=pathlib.Path('docs/01_conception')
def edit(f,reps):
    s=f.read_text(encoding='utf8')
    for a,b in reps:
        if a not in s: print('ABSENT',f.name,a[:70]); continue
        s=s.replace(a,b)
    f.write_text(s,encoding='utf8',newline='\n')
edit(R/'sprint1_architecture/SPRINT1_Architecture_Microservices.md',[
('§13 + [diagrammes/architecture_globale.puml](diagrammes/architecture_globale.puml) + [diagrammes/deploiement.puml](diagrammes/deploiement.puml)','§13 (images et sources PlantUML dans `diagrammes/`)'),
('Responsabilités | Charger au démarrage les modèles TorchScript et `preprocessing.json` exportés par le notebook ; appliquer **exactement** le prétraitement d\'entraînement (RGB, redimensionnement bilinéaire 128 × 128, `/255`) ;','Responsabilités | Charger au démarrage les modèles TorchScript et `preprocessing.json` exportés par le notebook ; appliquer **exactement** le prétraitement d\'entraînement décrit par ce fichier (taille, mode de redimensionnement, `/255`, seuil), puis ramener le masque à la taille d\'origine ;'),
('CORS ; limitation de débit (Redis, facultatif) ; propagation du `traceId`.','CORS ; refus des chemins `/internal/**` ; propagation du `traceId`.'),
('Flyway, MapStruct, Lombok, springdoc-openapi, Actuator, Micrometer (Prometheus + Tracing OTel), Eureka Client, Config Client, Testcontainers','Flyway, MapStruct, springdoc-openapi, Actuator, Micrometer (Prometheus et traces Brave), Eureka Client, Config Client, JUnit 5, Mockito'),
('idem + **Spring Cloud OpenFeign**, **RestClient** (multipart vers ai-inference), **Resilience4j** (CircuitBreaker, Retry, TimeLimiter), ImageIO (calcul Dice/IoU)','idem (sans MapStruct) + **Spring Cloud OpenFeign**, **RestClient** (multipart vers ai-inference), **Resilience4j** (CircuitBreaker, TimeLimiter, Bulkhead), ImageIO (calcul Dice/IoU)'),
('| idem + OpenFeign, Resilience4j |','| idem (sans MapStruct) + OpenFeign |'),
('PyTorch (TorchScript), Pillow, NumPy, Uvicorn, prometheus-fastapi-instrumentator, OpenTelemetry, pytest','PyTorch (TorchScript), OpenCV, Pillow, NumPy, Uvicorn, prometheus-client, pytest'),
('OAuth2 Resource Server, Eureka Client, Redis Rate Limiter (option)','OAuth2 Resource Server, Eureka Client'),
('keycloak-js, React Router, TanStack Query, Axios, Konva (superposition et édition des masques), Recharts','oidc-client-ts (PKCE), React Router, `fetch`, canvas HTML5 (superposition et édition des masques)'),
('JaCoCo, Trivy (scan d\'images), OWASP Dependency-Check','JaCoCo (couverture) ; 5 jobs : plateforme, recherche, inférence, web, images'),
('PostgreSQL 16','PostgreSQL 17'),
('`JSONB` pour les hyperparamètres','`JSONB` pour les événements de l\'outbox'),
('| Résilience4j CB + Retry (GET idempotent), relais du JWT |','| Délais Feign (connexion 2 s, lecture 5 s), erreur 503 explicite, relais du JWT |'),
('| Lire les résultats et URL des masques à comparer | CB + Retry |','| Lire les résultats et URL des masques à comparer | Délais Feign (2 s / 5 s), relais du JWT |'),
('| Identifiants par service, buckets privés |','| Buckets privés, identifiants par variables d\'environnement |'),
('`exam.segmentation-requested.q`','`exam.status.q`'),('`exam.segmentation-completed.q`','`exam.status.q`'),('`exam.segmentation-failed.q`','`exam.status.q`'),('`exam.review-completed.q`','`exam.status.q`'),
('Garanties : *publisher confirms* ; ','Les événements qui changent le statut d\'un examen passent par **une seule file** (`exam.status.q`) : l\'ordre de publication est conservé.\n\nGaranties : '),
('Filtres : `TokenRelay`, `RequestRateLimiter` (option), `Retry` (GET), en-tête `X-Request-Id`.','Le jeton `Authorization` est transmis tel quel aux services ; `/internal/**` est refusé ; délai de réponse 60 s.'),
('`/api/exams/**`, `/api/data/**` → `lb://exam-image-service`','`/api/exams/**`, `/api/data/**`, `/api/observations/**` → `lb://exam-image-service`'),
('Heartbeat 10 s ; `ai-inference`','`ai-inference`'),
('Un fichier par service et par profil ; secrets','Configuration commune dans `config-repo/application.yml`, valeurs propres dans chaque service ; secrets'),
(' ; Trivy et OWASP Dependency-Check en CI.','.'),
('| Feign (GET) | Retry + circuit breaker | 3 tentatives, back-off 200 ms × 2 |','| segmentation → ai-inference | Bulkhead (sémaphore) | 4 appels simultanés, attente 10 s | Même repli |\n| Feign (GET) | Délais courts | connexion 2 s, lecture 5 s |'),
('| Message en `*.dlq`, alerte Grafana |','| Message en `*.dlq`, visible dans Grafana |'),
('`prometheus-fastapi-instrumentator` pour `ai-inference`','`prometheus-client` (`/metrics`) pour `ai-inference`'),
('affiche trois tableaux : technique (latence p95, erreurs 5xx, état des disjoncteurs), IA (latence par modèle, nombre de prédictions, taux de rejet humain par modèle), RabbitMQ (profondeur des files, DLQ).','affiche un tableau de bord provisionné au démarrage, « MedVision Smart — supervision », avec huit panneaux : débit HTTP, latence p95, erreurs 5xx, état du disjoncteur, prédictions par modèle, décisions de revue, latence de l\'inférence, files RabbitMQ et DLQ.'),
('Micrometer Tracing (pont OpenTelemetry) → Zipkin','Micrometer Tracing (pont Brave) → Zipkin'),
('un `traceId` couvre gateway → services → ai-inference.','un `traceId` couvre la passerelle, les services et leurs appels sortants.'),
('- Le `traceId` est copié dans l\'en-tête des messages RabbitMQ pour relier les traitements asynchrones.','- Le `traceId` est porté par l\'enveloppe des événements RabbitMQ pour relier les traitements asynchrones.'),
('- Logs JSON avec `traceId`/`spanId` (motif Logback) ; journal','- Logs avec `traceId`/`spanId` ; journal'),
('Feign donne un client déclaratif intégré à Eureka et Resilience4j.','Feign donne un client déclaratif intégré à Eureka.'),
('| **U-Net++ retenu pour la production, U-Net conservé** | Un seul modèle |','| **U-Net et U-Net++ servis tous les deux** | Un seul modèle |'),
])
f=R/'sprint1_architecture/SPRINT1_Architecture_Microservices.md'; s=f.read_text(encoding='utf8')
i=s.index('Sources PlantUML : [diagrammes/arch'); j=s.index('---\n\n## 14.')
s=s[:i]+'''**Vue logique** : acteurs, passerelle, microservices, bases, broker et supervision.

![Architecture microservices globale](diagrammes/png/architecture_globale.png)

**Vue de déploiement** : les conteneurs de `docker-compose.yml`, ports publiés et réseau interne.

![Déploiement Docker Compose](diagrammes/png/deploiement.png)

Sources modifiables : [architecture_globale.puml](diagrammes/architecture_globale.puml) et [deploiement.puml](diagrammes/deploiement.puml).

'''+s[j:]
f.write_text(s,encoding='utf8',newline='\n')
g=R/'sprint2_conception_detaillee/SPRINT2_Conception_Detaillee.md'
edit(g,[
(' (ouvrir sur <https://demo.bpmn.io>)',' ; images au §2'),
('la lane montre directement quel service intervient à quelle étape (T2.3). Ils s\'ouvrent et s\'exportent en SVG/PNG sur <https://demo.bpmn.io> (glisser-déposer le fichier).','la lane montre directement quel service intervient à quelle étape (T2.3). Les fichiers sources `.bpmn` s\'ouvrent dans Camunda Modeler ou bpmn.io.'),
('### P1 — Import d\'un examen\n','### P1 — Import d\'un examen\n\n![BPMN P1 — import d\'un examen](bpmn/png/P1_import_examen.png)\n'),
('### P2 — Segmentation comparative\n','### P2 — Segmentation comparative\n\n![BPMN P2 — segmentation comparative](bpmn/png/P2_segmentation_comparative.png)\n'),
('### P3 — Revue experte\n','### P3 — Revue experte\n\n![BPMN P3 — revue experte](bpmn/png/P3_revue_experte.png)\n'),
('Source : [uml/uc_global.puml](uml/uc_global.puml).\n','![Diagramme global des cas d\'utilisation](uml/png/uc_global.png)\n'),
('Les diagrammes de classes détaillés (attributs typés, énumérations, cardinalités) sont dans [uml/](uml/). Les schémas physiques','Les schémas physiques'),
('### 6.1 exam-image-service — `exam_db`\n','### 6.1 exam-image-service — `exam_db`\n\n![Classes exam-image-service](uml/png/classes_exam_image.png)\n'),
('### 6.2 segmentation-service — `segmentation_db`\n','### 6.2 segmentation-service — `segmentation_db`\n\n![Classes segmentation-service](uml/png/classes_segmentation.png)\n'),
('### 6.3 mask-review-service — `review_db`\n','### 6.3 mask-review-service — `review_db`\n\n![Classes mask-review-service](uml/png/classes_mask_review.png)\n'),
('{ "imported": 78, "skipped": 2, "errors":','{ "imported": 78, "skipped": 2, "examIds": [ "3f6c…" ], "errors":'),
('"referenceMaskKey?}`','"referenceMaskKey?}`') if False else ('`ImageLocation {bucket, objectKey, width, height, referenceMaskKey?}`','`ImageLocation {examId, bucket, objectKey, width, height, referenceMaskBucket?, referenceMaskKey?, status}`'),
('`List<ModelInfo>` (depuis ai-inference, cache 60 s)','manifeste des modèles servi par ai-inference (version, taille, seuil, métriques)'),
('`List<ModelFeedbackStat>`','`List<FeedbackDto>`'),
('"modelVersion": "unet-20261201"','"modelVersion": "unet-…"'),('"modelVersion": "unetpp-20261201"','"modelVersion": "unetpp-…"'),
('''// ModelInfo
{ "name": "UNETPP", "version": "unetpp-20261201", "inputSize": 128, "threshold": 0.5,
  "diceTest": 0.70, "iouTest": 0.60, "latencyMsCpu": 28.0, "paramsM": 0.55 }
''',''),
('// PredictionResponse\n','// PredictionResponse (valeurs d\'illustration)\n'),
('{ "total": 40, "validated": 27, "corrected": 10, "rejected": 3,\n  "byModel": { "UNET": { "chosen": 12 }, "UNETPP": { "chosen": 25 } }, "meanTimeToDecisionMin": 2.4 }','{ "total": 40, "todo": 0, "inProgress": 0, "validated": 27, "corrected": 10, "rejected": 3,\n  "chosenByModel": { "UNET": 12, "UNETPP": 25 }, "meanMinutesClaimToDecision": 2.4 }'),
('// ReviewStats\n','// ReviewStats (valeurs d\'illustration)\n'),
('`{model, version, threshold, mask_png_base64, mean_prob, lesion_ratio, latency_ms}` | 200, 400, 401, 415, 422 |','`{model, version, threshold, mask_png_base64, mean_prob, lesion_ratio, latency_ms, …}` | 200, 401, 413, 415, 422 |'),
('Politique : 3 tentatives (1 s, 2 s, 4 s) puis','Politique : 3 tentatives (attente de 1 s puis 2 s) puis'),
('| GET | `/api/reviews/stats` | RADIOLOGUE, DATA_SCIENTIST, ADMIN | `from`, `to` |','| GET | `/api/reviews/stats` | RADIOLOGUE, DATA_SCIENTIST, ADMIN | — |'),
('| GET | `/api/reviews` | RADIOLOGUE, ADMIN |','| GET | `/api/reviews` | RADIOLOGUE, DATA_SCIENTIST, ADMIN |'),
])
s=g.read_text(encoding='utf8')
# séquences : nouvelle section avant §7 ; UC par service
s=s.replace('''## 5. Descriptions textuelles''','''![Cas d'utilisation — exam-image-service](uml/png/uc_exam_image.png)

![Cas d'utilisation — segmentation-service](uml/png/uc_segmentation.png)

![Cas d'utilisation — mask-review-service](uml/png/uc_mask_review.png)

## 5. Descriptions textuelles''',1)
s=s.replace('''## 7. Catalogue des API REST (T2.12)''','''### 6.5 Diagrammes de séquence (T2.9, T2.10)

| Code | Scénario | Ce que le diagramme montre |
|---|---|---|
| SD1 | Import d'un examen | Validation, MinIO, outbox transactionnelle, publication de `exam.imported` |
| SD2 | Segmentation comparative | Feign, appels à `ai-inference` pour chaque modèle, calcul des métriques, création de la revue |
| SD3 | Revue experte | Prise en charge, verrou optimiste, décision, propagation par `review.completed` |
| SD4 | Panne de l'IA | Délai de 10 s, disjoncteur, job `FAILED`, retour de l'examen à `IMPORTED` |

![SD1 — import d'un examen](uml/png/seq_1_import.png)

![SD2 — segmentation comparative](uml/png/seq_2_segmentation.png)

![SD3 — revue experte](uml/png/seq_3_revue.png)

![SD4 — panne du service d'inférence](uml/png/seq_4_panne_ia.png)

## 7. Catalogue des API REST (T2.12)''',1)
i=s.index('## 9. Architecture interne'); j=s.index('## 10. Vérification')
s=s[:i]+'''## 9. Architecture interne de chaque microservice (T2.14)

Les trois services suivent la même architecture en couches.

![Architecture interne en couches](uml/png/architecture_interne.png)

```
com.medvision.<service>
├── web/            @RestController ; erreurs RFC 7807 traduites par le module commun
├── dto/            records Java immuables + Bean Validation (Dtos.java)
├── mapper/         MapStruct (exam-image) ; PredictionMapper dans web/ (segmentation)
├── service/        @Service @Transactional : règles métier
├── repository/     Spring Data JPA
├── entity/         @Entity, énumérations, transitions d'état, @Version (verrou optimiste)
├── messaging/      consommateurs @RabbitListener
├── client/         @FeignClient ; RestClient + disjoncteur vers l'IA
└── config/         JPA, création des buckets MinIO
com.medvision.common   module partagé : enveloppe des événements, outbox, idempotence,
                       topologie RabbitMQ, sécurité JWT, stockage MinIO, MaskUtils (Dice, IoU)
```

| Couche | exam-image-service | segmentation-service | mask-review-service |
|---|---|---|---|
| Controller | `ExamController`, `DataImportController`, `InternalExamController` | `PredictionController` (prédictions et modèles) | `ReviewController` |
| Service | `ExamService`, `ImageValidator`, `BusiImportService` | `SegmentationService` | `ReviewService` |
| Repository | `ExamRepository`, `ExamImageRepository` | `JobRepository`, `ResultRepository`, `FeedbackRepository` | `TaskRepository` |
| Entity | `Exam`, `ExamImage`, `ReferenceMask`, `ExamStatusHistory` | `SegmentationJob`, `SegmentationResult`, `ModelFeedbackStat` | `ReviewTask`, `ReviewDecision`, `ReviewAuditEntry` |
| DTO | `ExamCreateRequest`, `ExamResponse`, `ExamSummary`, `PresignedUrlResponse`, `ImportReport`, `ImageLocation` | `PredictionRequest`, `PredictionResponse`, `ResultDto`, `FeedbackDto` | `ReviewTaskSummary`, `ReviewTaskDetail`, `DecisionRequest`, `ReviewDecisionResponse`, `AuditEntryDto`, `ReviewStats` |
| Mapper | `ExamMapper` (MapStruct) | `PredictionMapper` | conversion dans `ReviewService` |
| Messaging | `ExamStatusListener` | `SegmentationListeners` | `ReviewListener` |
| Client | `MinioStorage` (commun) | `ExamClient` (Feign), `AiInferenceClient` (RestClient + disjoncteur), `MinioStorage` | `SegmentationClient`, `ExamClient` (Feign), `MinioStorage` |

'''+s[j:]
g.write_text(s,encoding='utf8',newline='\n')
a=R/'sprint2_conception_detaillee/uml/architecture_interne.puml'
a.write_text('''@startuml architecture_interne
' Architecture interne type d'un microservice (T2.14) — exemple segmentation-service
skinparam shadowing false
skinparam defaultFontName Arial
skinparam packageStyle rectangle
title Architecture interne — segmentation-service

package "web" {
  class PredictionController <<RestController>>
  class PredictionMapper
}
package "dto" {
  class PredictionRequest <<record>>
  class PredictionResponse <<record>>
}
package "service" {
  class SegmentationService <<Service>>
}
package "repository" {
  interface JobRepository <<JpaRepository>>
  interface ResultRepository <<JpaRepository>>
  interface FeedbackRepository <<JpaRepository>>
}
package "entity" {
  class SegmentationJob <<Entity>>
  class SegmentationResult <<Entity>>
  class ModelFeedbackStat <<Entity>>
}
package "client" {
  interface ExamClient <<FeignClient>>
  class AiInferenceClient <<RestClient + CircuitBreaker>>
}
package "messaging" {
  class SegmentationListeners <<RabbitListener>>
}
package "medvision-common" {
  class GlobalExceptionHandler <<RestControllerAdvice>>
  class OutboxWriter
  class OutboxRelay <<Scheduled>>
  class Idempotency
  class MinioStorage
  class MaskUtils
}

PredictionController --> SegmentationService
PredictionController ..> PredictionRequest
PredictionController --> PredictionMapper
PredictionMapper ..> PredictionResponse
SegmentationListeners --> SegmentationService
SegmentationListeners --> Idempotency
SegmentationService --> JobRepository
SegmentationService --> ResultRepository
SegmentationService --> FeedbackRepository
SegmentationService --> ExamClient
SegmentationService --> AiInferenceClient
SegmentationService --> MinioStorage
SegmentationService --> MaskUtils
SegmentationService --> OutboxWriter
JobRepository ..> SegmentationJob
ResultRepository ..> SegmentationResult
FeedbackRepository ..> ModelFeedbackStat
@enduml
''',encoding='utf8',newline='\n')
