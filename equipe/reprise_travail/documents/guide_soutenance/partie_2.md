# 2. La plateforme JEE

## Pourquoi des microservices

| Service | Sa seule responsabilité | Sa base | Il ne fait pas |
|---|---|---|---|
| **exam-image-service** | L’examen, son image, son statut | `exam_db` | Aucun calcul d’IA |
| **segmentation-service** | Lancer les modèles, stocker masques et scores | `segmentation_db` | Aucune décision médicale |
| **mask-review-service** | La file de revue et la décision humaine | `review_db` | Ne modifie pas l’examen lui-même |
| **ai-inference** | Image → masque | aucune | Ne connaît ni examen ni patient |

::: pourquoi
- **Trois services** : l’énoncé demande 2 à 3 services. Chacun correspond à un métier : gérer, calculer, juger.
- **IA en Python** : le sujet interdit l’entraînement dans la JVM, et Python garantit le même prétraitement que le notebook.
- **Une base par service** : un service peut changer ses tables sans casser les autres. Un identifiant d’examen dans une autre base est une simple référence, sans clé étrangère.
:::

::: piege
« N’est-ce pas trop pour un petit projet ? » Répondre franchement : un monolithe serait plus simple à exploiter. Le découpage est demandé par le sujet, et il apporte un vrai gain ici : une panne de l’IA n’empêche ni l’import ni la revue.
:::

## Étape 1 : importer un examen

L’opérateur envoie une image et un code pseudonyme. Voici le trajet complet :

1. L’interface envoie l’image et les métadonnées dans la même requête : {{loc:ExamsPage.tsx|async function upload}}.
2. La passerelle vérifie le jeton puis route vers le service : {{loc:GatewayApplication.java|"exam-image"}}.
3. Le contrôleur vérifie le rôle et les champs : {{loc:ExamController.java|public ResponseEntity<ExamResponse> create}}.
4. L’image est contrôlée : signature du fichier, 10 Mo au plus, 64 px au moins, empreinte SHA-256 : {{loc:ImageValidator.java|public Checked check}}.
5. Une image déjà connue est refusée avec un code 409 : {{loc:ExamService.java|duplicate-image}}.
6. L’image va dans MinIO : {{loc:ExamService.java|storage.put(MinioStorage.IMAGES}}.
7. L’examen et l’événement `exam.imported` sont écrits dans la même transaction : {{loc:ExamService.java|outbox.write(Events.EXAM_IMPORTED}}.

{{code:ImageValidator.java|if (data.length > 8|8}}

::: dire
« Nous ne faisons pas confiance à l’extension du fichier. Nous lisons ses premiers octets : un fichier texte renommé en .png est refusé avec un code 415. »
:::

**Confidentialité.** Le code patient doit respecter le format `P-0001` ({{loc:exam-image-service:V1__init.sql|pseudo_patient_code}}). Tout champ inconnu, comme un nom, est refusé avec un code 400, grâce à {{loc:config-repo:application.yml|fail-on-unknown-properties}}.

**Import d’un lot BUSI** (ZIP) : {{loc:BusiImportService.java|public ImportReport importZip}}. Chaque image a sa propre transaction, donc un fichier abîmé n’annule pas les autres.

## Étape 2 : la segmentation comparative

C’est la méthode la plus importante de la plateforme : {{loc:SegmentationService.java|public SegmentationJob segment}}. Il faut pouvoir la raconter sans notes.

| Ordre | Ce qui se passe | Emplacement |
|---|---|---|
| 1 | Demander l’emplacement de l’image au service des examens (Feign) | {{loc:SegmentationService.java|loc = examClient.location}} |
| 2 | **Transaction 1** : créer le job `RUNNING` et l’événement `segmentation.requested` ; refuser si un job tourne déjà | {{loc:SegmentationService.java|existsByExamIdAndStatus}} |
| 3 | Lire l’image dans MinIO | {{loc:SegmentationService.java|byte[] image = storage.get}} |
| 4 | Pour U-Net puis U-Net++ : appeler l’IA, stocker le masque, calculer les scores | {{loc:SegmentationService.java|for (ModelName model : distinct)}} |
| 5 | Calculer le Dice **entre les deux modèles** | {{loc:SegmentationService.java|Double inter =}} |
| 6 | **Transaction 2** : enregistrer les résultats et l’événement `completed` ou `failed` | {{loc:SegmentationService.java|SegmentationJob done = tx.execute}} |
| 7 | Si tout a échoué : répondre 503 | {{loc:SegmentationService.java|"ai-unavailable"}} |

{{code:SegmentationService.java|var p = ai.predict(model.aiName|13}}

::: pourquoi
**Pourquoi deux transactions ?** L’appel à l’IA peut durer jusqu’à 10 secondes. Garder une transaction ouverte pendant ce temps bloquerait une connexion à la base. On écrit donc avant, on calcule hors transaction, puis on écrit après.
:::

**Statut final du job** ({{loc:SegmentationJob.java|public void finish}}) : deux masques → `COMPLETED` ; un seul → `PARTIAL` ; aucun → `FAILED`.

**Deux Dice à ne pas confondre.**

- `diceVsReference` compare le masque au tracé de l’expert. Il n’existe que pour les images importées avec un masque BUSI.
- `interModelDice` compare U-Net à U-Net++. Il est toujours disponible, et sert à repérer les cas douteux.

{{img:guide:visionneuse.png|La visionneuse : image, U-Net, U-Net++ et superposition. Ici, le désaccord est total (Dice entre modèles de 0,000).|80}}

## Étape 3 : la revue par le radiologue

1. L’événement `segmentation.completed` crée la tâche tout seul : {{loc:ReviewListener.java|public void onSegmentationCompleted}}.
2. La priorité est `HIGH` si le Dice entre modèles est inférieur à 0,70 : {{loc:ReviewTask.java|Priority.HIGH : Priority.NORMAL}}. Le seuil est réglable : {{loc:ReviewService.java|high-priority-below-dice}}.
3. Un radiologue prend la tâche ; un second reçoit un code 409 : {{loc:ReviewTask.java|public void claim}}.
4. Il décide : `VALIDATED`, `CORRECTED` ou `REJECTED` : {{loc:ReviewService.java|public ReviewTask decide}}.
5. L’événement `review.completed` met à jour l’examen et les statistiques du modèle.

| Règle | Code renvoyé | Emplacement |
|---|---|---|
| Un rejet demande un commentaire | 400 | {{loc:ReviewService.java|"comment-required"}} |
| Le masque corrigé a la taille de l’image d’origine | 422 | {{loc:ReviewService.java|"mask-size"}} |
| Seul celui qui a pris la tâche peut décider | 403 | {{loc:ReviewTask.java|"not-assignee"}} |
| La tâche n’a pas changé entre-temps | 409 | {{loc:ReviewService.java|"stale-version"}} |

**Verrou optimiste.** Chaque tâche porte un numéro de version ({{loc:ReviewTask.java|@Version}}). L’interface renvoie la version qu’elle a lue. Si elle ne correspond plus, quelqu’un est passé avant : la décision est refusée.

**Journal d’audit.** Chaque action est ajoutée à `review_audit_entry`. La base elle-même ignore toute modification ou suppression : {{loc:mask-review-service:V1__init.sql|no_update_audit}}.

**La correction au pinceau** est dessinée dans le navigateur, sur un canevas : {{loc:MaskCanvas.tsx|function paint}}. Elle est exportée en PNG noir et blanc à la taille d’origine : {{loc:MaskCanvas.tsx|async exportMask}}.

{{img:guide:revue.png|Écran de revue : la file à gauche, les deux masques au centre, la décision à droite.|70}}

## Les statuts d’un examen

{{svg:etats}}

Les passages autorisés sont dans une seule table : {{loc:Exam.java|ALLOWED = java.util.Map.of}}. Tout autre passage est ignoré par {{loc:Exam.java|public boolean changeStatus}}. En cas d’échec, l’examen retrouve son statut d’avant : {{loc:Exam.java|public ExamStatus statusBeforeSegmenting}}.

::: pourquoi
**Une seule file pour tous les changements de statut** ({{loc:ExamStatusListener.java|exam.status.q}}), avec un seul consommateur ({{loc:ExamStatusListener.java|concurrency = "1"}}). Ainsi « terminé » n’est pas traité avant « demandé ».
:::

## Les événements RabbitMQ

{{svg:evenements}}

Un événement ne contient que des identifiants et des clés, jamais d’image. Son enveloppe porte un identifiant unique, un type, une version et une date : {{loc:EventEnvelope.java|public record EventEnvelope}}. Les noms sont centralisés dans {{loc:Events.java|EXCHANGE = "medvision.events"}}.

| Direct (REST, Feign) | Événement (RabbitMQ) |
|---|---|
| J’ai besoin de la réponse maintenant | J’informe, les autres réagissent quand ils peuvent |
| Exemple : où est l’image ? | Exemple : la segmentation est terminée |
| Si l’autre est arrêté, j’échoue | Si l’autre est arrêté, le message attend |

::: clair
Aucun chef d’orchestre ne dirige les trois services. Chacun réagit aux événements des autres : on parle de **chorégraphie**. En cas d’échec, `segmentation.failed` ramène l’examen à son statut précédent : c’est une **compensation**.
:::

### Outbox, idempotence, file morte : les trois protections

{{svg:outbox}}

**1. Outbox : ne pas perdre d’événement.** Si l’on écrit en base puis que RabbitMQ tombe, l’événement disparaît. On écrit donc l’événement dans une table, dans la même transaction que les données ({{loc:OutboxWriter.java|public EventEnvelope write}}). Un relais l’envoie ensuite, toutes les 500 ms.

{{code:OutboxRelay.java|@Scheduled|17}}

**2. Idempotence : ne pas traiter deux fois.** Le relais peut renvoyer un message déjà envoyé. Chaque consommateur note donc l’identifiant des événements traités : {{loc:Idempotency.java|public boolean firstTime}}.

**3. File morte (DLQ) : ne pas bloquer.** Après 3 essais ({{loc:config-repo:application.yml|max-attempts}}), le message part dans une file `.dlq`, visible dans Grafana : {{loc:RabbitTopology.java|deadLetterExchange}}.

::: dire
« La livraison est *au moins une fois*. Les doublons sont possibles, mais sans effet, car nos consommateurs sont idempotents. »
:::

## Quand l’IA tombe en panne

{{svg:disjoncteur}}

Tout est dans {{loc:AiInferenceClient.java|public Prediction predict}}, avec les réglages dans {{loc:config-repo:segmentation-service.yml|circuitbreaker:}}.

| Protection | Réglage | Ce qu’elle évite |
|---|---|---|
| **Délai** | 2 s pour se connecter, 10 s pour répondre | Attendre sans fin |
| **Disjoncteur** | Ouvert à 50 % d’échecs, pendant 30 s | Insister sur un service en panne |
| **Bulkhead** (cloison) | 4 appels en même temps, attente de 10 s au plus | Noyer l’IA sous les demandes |

Effet visible : réponse 503, job `FAILED` conservé, examen remis à son statut précédent, relance possible par l’API : {{loc:SegmentationService.java|public SegmentationJob retry}}.

## La sécurité

{{svg:connexion}}

| Étage | Contrôle | Emplacement |
|---|---|---|
| Interface | Flux avec PKCE, jeton gardé dans `sessionStorage` | {{loc:auth.ts|response_type: 'code'}} |
| Passerelle | Signature, émetteur, expiration, sinon 401 ; `/internal/**` interdit | {{loc:GatewayApplication.java|denyAll}} |
| Chaque service | **Revérifie** le jeton | {{loc:SecurityCommon.java|SecurityFilterChain securityFilterChain}} |
| Chaque méthode | Rôle exigé, sinon 403 | {{loc:ReviewController.java|hasRole('RADIOLOGUE')}} |
| Service d’IA | Clé `X-API-Key` | {{loc:app.py|def check_key}} |
| Images | Buckets privés, lien signé valable 5 minutes | {{loc:MinioStorage.java|public PresignedUrl presign}} |

**401 ou 403 ?** 401 : je ne sais pas qui vous êtes. 403 : je le sais, mais vous n’avez pas le droit.

| Action | Opérateur | Radiologue | Data scientist | Admin |
|---|:-:|:-:|:-:|:-:|
| Importer un examen | oui | oui | non | oui |
| Importer un lot BUSI | non | non | oui | oui |
| Lancer une segmentation | oui | oui | oui | oui |
| Voir la file de revue | non | oui | oui | oui |
| Prendre une tâche et décider | non | **oui** | non | non |
| Supprimer un examen | non | non | non | oui |

**Inscription.** Le bouton « S’inscrire » ouvre le formulaire de Keycloak : {{loc:auth.ts|registrationManager}}. Le nouveau compte rejoint le groupe `inscrits`, qui donne le rôle Opérateur : {{loc:medvision-realm.json|"defaultGroups"}}. Les autres rôles sont donnés par un administrateur.

::: pourquoi
**Pourquoi l’administrateur ne peut-il pas valider un masque ?** Administrer est un rôle technique, valider est un acte médical. Les deux sont séparés.

**Pourquoi désactiver la protection CSRF ?** Elle protège les sessions par cookie. Ici, l’API est sans session : le jeton est ajouté à chaque appel par le code de l’interface ({{loc:api.ts|Authorization}}).
:::

## Les données

| Base | Tables principales | À remarquer |
|---|---|---|
| `exam_db` | `exam`, `exam_image`, `reference_mask`, `exam_status_history` | Une seule image par examen ; empreinte `sha256` unique |
| `segmentation_db` | `segmentation_job`, `segmentation_result`, `model_feedback_stat` | Un résultat par modèle et par job |
| `review_db` | `review_task`, `review_decision`, `review_audit_entry` | Une tâche par job ; audit non modifiable |
| Les trois | `outbox_event`, `processed_event` | Tables techniques des événements |

Les fichiers `V1__init.sql` de Flyway créent les tables. Hibernate vérifie seulement que les entités correspondent ({{loc:exam-image-service/src/main:application.yml|ddl-auto: validate}}) : il ne modifie jamais la base.

**MinIO** a quatre buckets : `exam-images`, `masks`, `corrected-masks`, `reference-masks` ({{loc:MinioStorage.java|IMAGES = "exam-images"}}). Il utilise deux clients : l’un sur le réseau Docker, l’autre avec l’adresse publique, pour signer des liens lisibles par le navigateur.

## Le service d’IA en Python

Tout tient dans `app.py` :

1. Au démarrage, charger les modèles et `preprocessing.json` : {{loc:app.py|def load_models}}.
2. Vérifier la clé, la taille et le format : {{loc:app.py|async def predict}}.
3. Préparer l’image : 128 × 128, valeurs divisées par 255 : {{loc:app.py|def network_probability}}.
4. Passer dans le réseau, puis dans une sigmoïde : une probabilité par pixel.
5. Revenir à la taille d’origine, puis garder les pixels ≥ 0,5 : {{loc:app.py|def predict_array}}.
6. Renvoyer le masque en PNG encodé en base64, avec la version et la latence.

{{code:app.py|def network_probability|7}}

::: pourquoi
**TorchScript** enregistre le réseau et ses poids dans un fichier que l’on charge sans le code du notebook. Le fichier `preprocessing.json` voyage avec lui : la préparation reste la même à l’entraînement et en production. Deux tests le vérifient : {{loc:test_api.py|def test_equivalence_with_notebook}} et {{loc:test_api.py|def test_equivalence_with_research_protocol}}.
:::

Le calcul tourne dans un fil séparé ({{loc:app.py|run_in_threadpool(predict_array}}). Sinon, une inférence bloquerait toutes les autres requêtes, y compris le contrôle de santé.

## L’interface React

L’interface combine deux styles :

- **Tabler** pour la gestion : tableau de bord, examens, file de revue, modèles. C’est une vraie bibliothèque, chargée dans {{loc:main.tsx|@tabler/core}}.
- **OHIF** comme modèle visuel pour les images : fond noir, études à gauche, vues au centre, résultats à droite. Le composant est le nôtre : {{loc:Viewer.tsx|export function ViewerShell}}.

{{img:guide:connexion.png|La page de connexion : une vraie image de test, avec le contour de référence en bleu et celui de U-Net++ en orange.|54}}

Cette page appartient à **Keycloak**, pas à React : le mot de passe ne passe jamais par notre code. Nous avons seulement changé son apparence, avec un thème dans `deploy/keycloak/themes/medvision/`.

{{img:guide:tableau_de_bord.png|Le tableau de bord, vu par l’opérateur.|54}}

| Écran | Fichier | Appels principaux |
|---|---|---|
| Accueil, connexion, inscription | {{loc:App.tsx|S'inscrire}} | Keycloak |
| Tableau de bord | {{loc:DashboardPage.tsx|export function DashboardPage}} | `/api/exams`, `/api/reviews/stats` |
| Liste et import | {{loc:ExamsPage.tsx|export function ExamsPage}} | `/api/exams`, `/api/data/import` |
| Détail et segmentation | {{loc:ExamDetailPage.tsx|async function segment}} | `/api/predictions` |
| File de revue | {{loc:ReviewQueuePage.tsx|export function ReviewQueuePage}} | `/api/reviews` |
| Revue et correction | {{loc:ReviewPage.tsx|async function decide}} | `/api/reviews/{id}/decision` |
| Modèles et accord humain | {{loc:ModelsPage.tsx|export function ModelsPage}} | `/api/models`, `/api/models/stats` |
| Expériences des notebooks | {{loc:ExperimentsPage.tsx|export function ExperimentsPage}} | aucun : fichiers `experiences/` |

Les outils de la visionneuse sont le zoom, le déplacement, le contraste, la règle, la capture PNG et l’affichage en 1, 2 ou 4 vues. Les vues sont **liées** : agrandir l’une agrandit les autres, pour comparer au même endroit ({{loc:Viewer.tsx|export function useViewer}}). Le contraste change l’image, jamais les masques : {{loc:MaskCanvas.tsx|ctx.filter = filter}}.

::: piege
Ne pas dire « nous utilisons OHIF ». Dire : « notre visionneuse reprend l’organisation d’OHIF ». OHIF lit des séries DICOM, alors que nos images sont des PNG ou des JPEG. Pour la même raison, la règle mesure en **pixels** : l’échelle en millimètres n’est pas connue.
:::

Un seul point fait tous les appels et transforme les erreurs : {{loc:api.ts|export async function api}}. Une lecture sans réponse est retentée deux fois ; une écriture ne l’est jamais, pour ne pas créer de doublon : {{loc:api.ts|export async function send}}. Cacher un bouton selon le rôle est un confort ; la vraie protection est côté serveur.

## Les erreurs

Toutes les erreurs métier ont le même format, Problem Details (RFC 7807) : un type, un titre, un détail et un identifiant de trace. Le code est dans {{loc:GlobalExceptionHandler.java|private ProblemDetail problem}}.

| Code | Sens | Exemple |
|---|---|---|
| 400 | Requête invalide | Rejet sans commentaire |
| 401 / 403 | Non connecté / rôle insuffisant | Opérateur sur la file de revue |
| 404 | Introuvable | Examen inconnu |
| 409 | Conflit | Image déjà importée, tâche déjà prise |
| 413 / 415 | Trop gros / mauvais format | Fichier texte renommé en .png |
| 422 | Bien écrit mais incohérent | Masque de mauvaise taille |
| 503 | Dépendance en panne | IA arrêtée |

## Observer le système

| Outil | Question à laquelle il répond | Adresse |
|---|---|---|
| **Prometheus** | Combien, à quelle vitesse ? Il lit les mesures toutes les 10 s | `localhost:9090` |
| **Grafana** | Montrer ces mesures : 8 panneaux, dont le disjoncteur | `localhost:3001` sur ce PC |
| **Zipkin** | Où le temps est-il passé dans une requête ? | `localhost:9411` |
| **Eureka** | Quels services sont vivants ? | `localhost:8761` |

Deux compteurs métier ont été ajoutés : {{loc:SegmentationService.java|medvision_predictions_total}} et {{loc:ReviewService.java|medvision_review_decisions_total}}.

{{img:interface/07_disjoncteur.png|Grafana : le disjoncteur passe de fermé à ouvert pendant une panne provoquée de l’IA.|70}}

## Docker et démarrage

Un seul Dockerfile sert à tous les services Java ({{loc:spring.Dockerfile|ARG MODULE}}). Les conteneurs tournent avec un utilisateur sans privilège. Compose attend que chaque dépendance soit saine avant de lancer la suite : {{loc:medvision-platform/docker-compose.yml:docker-compose.yml|depends_on: &spring-deps}}.

## Les tests

| Niveau | Ce qui est vérifié | Résultat |
|---|---|---|
| **24 tests JUnit** | Règles métier, sécurité, statuts, masques | réussis le 24 décembre |
| **Tests FastAPI** | Masques identiques à ceux du notebook, sur 81 images et 2 modèles | réussis le 24 décembre |
| **13 tests de recherche** | Pertes, métriques, reprise d’entraînement | réussis le 24 décembre |
| **Bout en bout** : {{loc:e2e_platform.py|def check(}} | Parcours, droits, erreurs, panne de l’IA | **41 / 41** le 24 décembre |
| **Charge (k6)** : {{loc:predictions.js|export }} | 10 utilisateurs simultanés | 0 % d’erreur ; p95 : 247 ms en consultation, 2,6 s en segmentation |

::: piege
**Trois mesures de latence existent, dans des conditions différentes.** Pour un utilisateur seul : p95 de 659 ms le 5 décembre, et de 4,6 s le 24 décembre. Avec 10 utilisateurs : 2,6 s. L’objectif était moins de 2 s.

À dire : « L’objectif est tenu dans la mesure du 5 décembre, pas dans celle du 24. Le calcul de l’IA restait court, avec une médiane de 122 ms pour U-Net++. Nous avons vu que l’ouverture répétée de connexions vers *localhost* sous Windows ralentit la mesure, mais il faut la refaire sur une machine dédiée pour conclure. »
:::
