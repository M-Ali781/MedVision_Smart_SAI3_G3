# 1. Vue d’ensemble

## Le projet en trente secondes

::: dire
« MedVision Smart délimite des lésions sur des échographies mammaires. Nous avons comparé six méthodes de segmentation sur le jeu de données BUSI. U-Net a été retenu sur la validation, avec un Dice de 0,695 sur le test. Nous avons ensuite intégré U-Net et U-Net++ dans une plateforme de microservices, où un radiologue valide, corrige ou rejette chaque masque. L’outil ne pose aucun diagnostic. »
:::

{{svg:parcours}}

Le projet a deux moitiés, et le jury peut interroger chacun sur les deux :

| Moitié | Question posée | Réponse courte |
|---|---|---|
| **Deep learning** | Quelle méthode délimite le mieux une lésion ? | U-Net dans la comparaison des six méthodes ; à capacité égale et avec trois graines, U-Net et U-Net++ font jeu égal. |
| **JEE** | Comment rendre ce modèle utilisable et contrôlable ? | Trois services métier Spring Boot, un service d’IA en Python, des événements RabbitMQ, une revue humaine obligatoire. |

## Le vocabulaire minimum

| Mot | Sens |
|---|---|
| **Segmentation** | Décider pour chaque pixel : lésion ou fond. Le résultat est un **masque**, une image noire et blanche. |
| **BUSI** | Jeu public de 780 échographies : 437 bénignes, 210 malignes, 133 normales, avec les masques dessinés par des experts. |
| **Dice** | Note de recouvrement entre deux masques, de 0 (aucun) à 1 (identiques). |
| **Fausse alarme** | Image normale sur laquelle le modèle dessine au moins un pixel. |
| **Microservice** | Petite application autonome, avec sa propre base, qui fait une seule chose. |
| **Événement** | Message « il s’est passé ceci », envoyé sans attendre de réponse. |

## L’architecture sur une page

{{svg:architecture}}

**Apprendre à redessiner ce schéma au tableau.** Procéder dans cet ordre : le navigateur, la passerelle, les trois services verts, une base sous chacun, l’IA à côté de la segmentation, RabbitMQ en dessous, Keycloak à droite.

## Tous les outils et leur rôle

| Outil | À quoi il sert ici | Où il est configuré |
|---|---|---|
| **Java 21, Spring Boot 3.5** | Écrire les services métier | {{loc:medvision-platform/pom.xml:pom.xml|<version>3.5.16}} |
| **Spring Cloud Gateway** | Porte d’entrée unique de l’API | {{loc:GatewayApplication.java|RouteLocator routes}} |
| **Eureka** | Annuaire : trouver un service par son nom | {{loc:discovery-service:application.yml|port: 8761}} |
| **Config Server** | Réglages communs à un seul endroit | {{loc:config-repo:application.yml|eureka:}} |
| **OpenFeign** | Appeler un autre service comme une méthode Java | {{loc:ExamClient.java|@FeignClient}} |
| **Resilience4j** | Disjoncteur, délai et limite d’appels vers l’IA | {{loc:config-repo:segmentation-service.yml|resilience4j:}} |
| **RabbitMQ** | Transporter les événements | {{loc:RabbitTopology.java|class RabbitTopology}} |
| **PostgreSQL 17, Flyway** | Une base par service, tables versionnées | {{loc:init-databases.sql|CREATE DATABASE exam_db}} |
| **JPA / Hibernate, MapStruct** | Objet Java ↔ table, entité ↔ DTO | {{loc:Exam.java|@Entity}}, {{loc:ExamMapper.java|interface ExamMapper}} |
| **MinIO** | Stocker images et masques (compatible S3) | {{loc:MinioStorage.java|class MinioStorage}} |
| **Keycloak 26** | Inscription, connexion, rôles | {{loc:medvision-realm.json|"registrationAllowed"}} |
| **FastAPI, PyTorch** | Exécuter les réseaux | {{loc:app.py|app = FastAPI}} |
| **React 18, TypeScript, Vite** | Interface | {{loc:App.tsx|export function App}} |
| **nginx** | Servir l’interface et relayer `/api` | {{loc:nginx.conf|location /api/}} |
| **Prometheus, Grafana, Zipkin** | Mesures, tableaux de bord, traces | {{loc:deploy/prometheus/:prometheus.yml|scrape_configs}} |
| **Docker Compose** | Lancer les 15 conteneurs ensemble | {{loc:medvision-platform/docker-compose.yml:docker-compose.yml|name: medvision}} |
| **JUnit, pytest, k6, Playwright** | Tests et captures | voir le chapitre « Tests » |
| **GitHub Actions** | Tests automatiques (5 jobs) | {{loc:ci.yml|name: CI}} |

## Se repérer dans les dossiers

| Dossier | Contenu |
|---|---|
| `jee/medvision-platform/` | Les 7 modules Maven et `docker-compose.yml` |
| `…/medvision-common/` | Code partagé : événements, outbox, sécurité, MinIO, erreurs |
| `…/exam-image-service/`, `segmentation-service/`, `mask-review-service/` | Les trois services métier |
| `…/config-service/`, `discovery-service/`, `api-gateway/` | Infrastructure Spring Cloud |
| `…/deploy/` | Bases, realm Keycloak, Prometheus, Grafana, Dockerfile commun |
| `jee/ai-inference/` | Service d’IA : tout est dans `app.py` |
| `jee/medvision-web/src/` | Interface : `pages/`, `components/`, `auth.ts`, `api.ts` |
| `jee/e2e/` | Scénario complet, test de charge, rapports |
| `deep-learning/MedVision_Etape1_SAI3_Complet.ipynb` | Le notebook de remise : parties I et II |
| `deep-learning/medvision_research/mvr/` | Code de recherche : réseaux, pertes, métriques, entraînement |
| `deep-learning/resultats/` | Tableaux, figures et modèles exportés |

### Dans chaque service Java, les mêmes couches

{{img:architecture/architecture_interne.png|Les couches du segmentation-service. Les deux autres services suivent le même modèle.|92}}

| Paquet | Rôle | Exemple |
|---|---|---|
| `web` | Reçoit la requête HTTP, vérifie le rôle | `ExamController` |
| `dto` / `mapper` | Forme des données échangées, jamais l’entité elle-même | `Dtos`, `ExamMapper` |
| `service` | Règles métier et transactions | `ExamService` |
| `repository` | Accès à la base | `ExamRepository` |
| `entity` | Tables et règles internes (statuts) | `Exam` |
| `messaging` | Écoute des événements | `ExamStatusListener` |
| `client` | Appels vers d’autres services | `ExamClient` |

::: clair
Pour retrouver n’importe quoi : une URL se cherche dans `web`, une règle dans `service`, un statut dans `entity`, une réaction automatique dans `messaging`.
:::
