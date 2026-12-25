# 5. Les questions du jury

Réponses courtes, à reformuler avec ses propres mots. Si la réponse n’est pas connue : dire ce que l’on sait, puis comment on le vérifierait.

## Architecture et JEE

<div class="q"><b class="t">Pourquoi une passerelle et pas des appels directs ?</b><div>

Un seul point d’entrée : une seule adresse, une première vérification du jeton, et `/internal/**` fermé à l’extérieur. {{loc:GatewayApplication.java|anyExchange().authenticated()}}

</div></div>

<div class="q"><b class="t">À quoi sert Eureka si Docker donne déjà des noms ?</b><div>

Eureka connaît les instances vivantes et permet la répartition de charge (`lb://`). Avec une instance par service sous Compose, son gain est limité ; il est demandé par le sujet et devient utile avec plusieurs instances.

</div></div>

<div class="q"><b class="t">Pourquoi RabbitMQ et pas Kafka ?</b><div>

Le volume est faible et nous avons besoin de routage, de nouvelles tentatives et de files mortes. Kafka vise surtout les gros flux et la relecture de l’historique.

</div></div>

<div class="q"><b class="t">Pourquoi ne pas envoyer l’événement directement après l’écriture en base ?</b><div>

Si le service s’arrête entre les deux, la donnée existe mais l’événement est perdu. L’outbox écrit les deux dans la même transaction. {{loc:OutboxWriter.java|Propagation.MANDATORY}}

</div></div>

<div class="q"><b class="t">Que se passe-t-il si RabbitMQ tombe ?</b><div>

Les événements restent dans `outbox_event`. Le relais réessaie toutes les 500 ms et les envoie au retour de RabbitMQ.

</div></div>

<div class="q"><b class="t">Que se passe-t-il si un message arrive deux fois ?</b><div>

Son identifiant est déjà dans `processed_event` : il est ignoré. La contrainte d’unicité sur `job_id` donne une seconde protection côté revue.

</div></div>

<div class="q"><b class="t">Vos données sont-elles toujours cohérentes entre services ?</b><div>

Elles le deviennent après un court délai : c’est la cohérence à terme. Le statut de l’examen peut avoir environ une seconde de retard sur la segmentation.

</div></div>

<div class="q"><b class="t">Feign ou WebClient ?</b><div>

Feign : une interface Java suffit, avec la découverte par Eureka. Les appels sont peu nombreux, le mode bloquant convient.

</div></div>

<div class="q"><b class="t">Comment le jeton passe-t-il d’un service à l’autre ?</b><div>

Un intercepteur Feign recopie le jeton de l’utilisateur. {{loc:ExamClient.java|RequestInterceptor bearerRelay}} Dans un traitement d’événement, il n’y a pas de jeton : c’est pour cela que la route `/internal` n’en exige pas.

</div></div>

<div class="q"><b class="t">Pourquoi revérifier le jeton dans chaque service ?</b><div>

Défense en profondeur : si quelqu’un contourne la passerelle, le service refuse quand même.

</div></div>

<div class="q"><b class="t">Pourquoi ne pas stocker les images dans PostgreSQL ?</b><div>

Un stockage objet est fait pour les gros fichiers, garde la base légère et permet des liens signés que le navigateur lit directement.

</div></div>

<div class="q"><b class="t">Un lien signé peut-il être partagé ?</b><div>

Oui, pendant 5 minutes. C’est un compromis : durée courte et données pseudonymes.

</div></div>

<div class="q"><b class="t">Que fait @Version ?</b><div>

Hibernate ajoute la version à la mise à jour. Si elle a changé, l’écriture échoue et l’utilisateur reçoit 409, au lieu d’écraser le travail d’un autre.

</div></div>

<div class="q"><b class="t">Quelle différence entre DTO et entité ?</b><div>

L’entité représente la table, le DTO le contrat de l’API. On peut changer l’une sans l’autre, et l’on n’expose pas de champ interne.

</div></div>

<div class="q"><b class="t">Peut-on ajouter un troisième modèle sans toucher à Java ?</b><div>

**Non, pas entièrement.** Le service Python accepte n’importe quel modèle du manifeste, mais l’énumération Java et une contrainte SQL se limitent à deux noms. {{loc:segmentation-service:Enums.java|UNET("unet")}} Le document du sprint 1 (BNF10) l’annonce : reconnaître cet écart.

</div></div>

<div class="q"><b class="t">Comment passer à l’échelle ?</b><div>

Ajouter d’abord des instances d’`ai-inference`, le point lent, puis les placer derrière une répartition de charge. Pour les services Java, deux points seraient à revoir : le relais d’outbox, qui enverrait des doublons, et la file de statut, prévue pour un seul consommateur.

</div></div>

## Deep learning

<div class="q"><b class="t">Pourquoi Dice plutôt que l’exactitude ?</b><div>

Le fond occupe presque toute l’image. Ne rien prédire donnerait déjà une très bonne exactitude, mais un Dice de 0.

</div></div>

<div class="q"><b class="t">Pourquoi 0,695 seulement ?</b><div>

Petit jeu de données, réseaux légers entraînés sur CPU à 128 px, et un découpage sans quasi-doublons, plus exigeant. La médiane est de 0,843 : ce sont quelques échecs complets qui font baisser la moyenne.

</div></div>

<div class="q"><b class="t">Des articles annoncent des Dice plus élevés sur BUSI. Pourquoi ?</b><div>

Une comparaison directe n’est pas possible sans le même découpage. Un découpage qui sépare des quasi-doublons, un réseau plus grand ou l’exclusion des images normales changent le score.

</div></div>

<div class="q"><b class="t">U-Net++ est-il meilleur que U-Net ?</b><div>

Aucune différence établie à capacité comparable : −0,002, intervalle [−0,023 ; +0,024], trois graines.

</div></div>

<div class="q"><b class="t">Alors pourquoi garder les deux ?</b><div>

L’énoncé demande la comparaison, et leur désaccord signale les cas difficiles (corrélation de 0,77 avec la qualité).

</div></div>

<div class="q"><b class="t">Pourquoi un seuil de 0,5 ?</b><div>

C’est la frontière naturelle d’une probabilité, fixée avant le test pour les réseaux de la partie I. La partie II calibre le seuil sur la validation.

</div></div>

<div class="q"><b class="t">Pourquoi ne pas pré-entraîner les réseaux ?</b><div>

Partie I : départ aléatoire pour une comparaison équitable. Partie II : ResNet34 pré-entraîné ne donne pas de gain établi, YOLO pré-entraîné si (+0,076, une graine).

</div></div>

<div class="q"><b class="t">Une image de 500 × 400 étirée en 128 × 128 : n’est-ce pas gênant ?</b><div>

Si, la lésion est déformée. La partie II utilise donc le letterbox. {{loc:data.py|def letterbox_params}} Les modèles de la plateforme viennent encore de la partie I, avec le même étirement qu’à leur entraînement.

</div></div>

<div class="q"><b class="t">Comment savez-vous qu’il n’y a pas de surapprentissage ?</b><div>

Il y en a un peu : après l’époque 20 environ, la perte d’entraînement baisse encore et celle de validation stagne. L’arrêt précoce et la reprise des meilleurs poids le limitent.

</div></div>

<div class="q"><b class="t">Pourquoi le Random Forest est-il si loin ?</b><div>

Il décide pixel par pixel avec dix descripteurs. Son Dice de validation reste à 0,42 avec 153 comme avec 613 images : ce n’est pas un manque de données.

</div></div>

<div class="q"><b class="t">Combien de fausses alarmes, et est-ce acceptable ?</b><div>

10 images normales sur 14 pour U-Net. Ce n’est pas acceptable pour un usage autonome : un radiologue relit donc chaque masque. Avec 14 images, le taux exact reste très incertain.

</div></div>

<div class="q"><b class="t">Qu’est-ce qui est nouveau dans ARA ?</b><div>

La combinaison, et son étude par ablation. Chaque idée existait déjà.

</div></div>

<div class="q"><b class="t">Pourquoi ARA échoue-t-il ?</b><div>

La pénalité sur les négatifs difficiles rend tout le réseau plus prudent, car les poids sont partagés. L’ablation désigne ce composant.

</div></div>

<div class="q"><b class="t">À quoi sert la correction de Holm ?</b><div>

Plus on fait de tests, plus on risque un faux « significatif ». Holm rend le critère plus strict selon le nombre de comparaisons.

</div></div>

<div class="q"><b class="t">Les corrections du radiologue réentraînent-elles le modèle ?</b><div>

Non. Elles sont stockées et comptées ; un réentraînement serait une suite, avec contrôle de version et nouvelle évaluation.

</div></div>

## Méthode, éthique et limites

<div class="q"><b class="t">Est-ce un outil de diagnostic ?</b><div>

Non. Il délimite une zone et ne dit pas si elle est bénigne ou maligne. L’avertissement est sur la page d’accueil.

</div></div>

<div class="q"><b class="t">Qu’avez-vous fait pour les données personnelles ?</b><div>

Un jeu public, des codes pseudonymes, un refus de tout champ inconnu, des images privées. Un usage réel demanderait aussi le chiffrement des échanges et un cadre juridique.

</div></div>

<div class="q"><b class="t">Qu’est-ce qui manque pour la production ?</b><div>

HTTPS, des secrets forts (ceux du dépôt sont des valeurs de démonstration), Keycloak en mode production, des sauvegardes, plusieurs instances, une validation clinique.

</div></div>

<div class="q"><b class="t">Avec six mois de plus ?</b><div>

YOLO pré-entraîné sur plusieurs graines, campagne GPU, plus d’images normales, un second jeu de données, puis une étude avec des radiologues.

</div></div>

## Les faiblesses de notre code, à connaître avant le jury

Le jury apprécie une équipe qui connaît ses limites. Celles-ci ont été relevées en relisant le code.

| Limite | Emplacement | Amélioration possible |
|---|---|---|
| Si MinIO échoue ou si le service s’arrête entre les deux transactions, le job reste `RUNNING` et l’examen ne peut plus être segmenté | {{loc:SegmentationService.java|byte[] image = storage.get}} | Clore les jobs trop anciens avec une tâche planifiée |
| Les deux modèles sont appelés l’un après l’autre | {{loc:SegmentationService.java|for (ModelName model : distinct)}} | Appels en parallèle |
| Supprimer un examen n’efface ni ses masques prédits ni sa tâche de revue | {{loc:ExamService.java|public void delete}} | Publier un événement `exam.deleted` |
| Si la base échoue après l’envoi à MinIO, un fichier orphelin reste | {{loc:ExamService.java|storage.put(MinioStorage.IMAGES}} | Nettoyage périodique |
| Le champ `trace_id` du job reste vide ; la trace est dans l’enveloppe des événements | {{loc:SegmentationService.java|new SegmentationJob(examId}} | Lire l’identifiant courant à la création |
| Les statistiques de revue lisent toutes les tâches en mémoire | {{loc:ReviewService.java|var all = tasks.findAll()}} | Compter en SQL |
| `/internal/**` n’est protégé que par le réseau et la passerelle | {{loc:SecurityCommon.java|requestMatchers("/internal/**")}} | Jeton de service |

## Les mots à choisir

| Ne pas dire | Dire |
|---|---|
| « Le modèle détecte le cancer » | « Le modèle délimite une lésion, le radiologue décide » |
| « U-Net est meilleur que U-Net++ » | « U-Net a été retenu sur la validation ; à capacité égale, aucune différence n’est établie » |
| « ARA est meilleur » | « ARA réduit les fausses alarmes, mais manque plus de lésions » |
| « Il n’y a aucune fuite » | « Aucun quasi-doublon n’est partagé, selon nos critères » |
| « 95 % de précision » | « Un Dice de 0,695 » : l’exactitude de 0,957 est trompeuse |
| « Le système est sécurisé » | « Voici nos contrôles, et voici ce qui manque pour la production » |

## La page à relire juste avant

| Chiffre | Valeur |
|---|---|
| Images BUSI / groupes | 780 / 589 |
| Entraînement / validation / test | 613 / 86 / 81 (dont 14 normales) |
| Fuite de la première version | 29 images de test sur 78 |
| Dice de test : U-Net, U-Net++ | 0,695 et 0,647 (partie I) |
| Même capacité, trois graines | 0,704 et 0,702, écart non établi |
| Fausses alarmes de U-Net | 10 sur 14 |
| ARA contre U-Net++ | fausses alarmes de 54,8 % à 16,7 %, Dice −0,118 |
| Accord des modèles et qualité | corrélation 0,77 |
| Revue prioritaire | Dice entre modèles < 0,70 |
| Conteneurs / services métier | 15 / 3 |
| Disjoncteur | 50 % d’échecs, 30 s, délai de 10 s |
| Outbox / file morte | toutes les 500 ms / après 3 essais |
| Jeton / lien d’image | 5 minutes chacun |
| Tests | 24 JUnit, 41 / 41 de bout en bout |

### Dix choses à savoir faire sans notes

1. Présenter le projet en trente secondes.
2. Dessiner l’architecture au tableau.
3. Raconter le trajet d’une image, de l’import à la validation.
4. Calculer un Dice et un IoU sur un petit exemple.
5. Dessiner U-Net et expliquer les connexions de saut.
6. Expliquer la fuite de données et sa correction.
7. Expliquer pourquoi l’écart entre U-Net et U-Net++ n’est pas établi.
8. Expliquer l’outbox et l’idempotence.
9. Expliquer ce qui se passe quand l’IA tombe.
10. Citer trois limites du travail.
