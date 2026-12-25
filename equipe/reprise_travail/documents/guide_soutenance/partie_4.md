# 4. La démonstration

## Préparer (30 minutes avant)

1. Démarrer Docker Desktop, puis attendre qu’il soit prêt.
2. Lancer la plateforme :

```
cd jee/medvision-platform
docker compose up -d
docker compose ps
```

3. Attendre que les services soient `healthy`. Compter plusieurs minutes si Docker vient de démarrer.
4. Se connecter une fois avec chaque compte et lancer une segmentation : la première est plus lente.
5. Fermer les applications inutiles et ne lancer aucun entraînement : la mémoire de ce PC est juste.
6. Garder les captures et une vidéo de secours sur le bureau.

| Adresse sur ce PC | Usage | Compte |
|---|---|---|
| `localhost:5173` | L’application | `operateur1`, `radiologue1`, `radiologue2`, `datascientist1`, `admin1` ; mot de passe `Demo!2026` |
| `localhost:3001` | Grafana | aucun, lecture seule |
| `localhost:8761` | Eureka | aucun |
| `localhost:9411` | Zipkin | aucun |
| `localhost:15672` | RabbitMQ | `medvision` / `medvision` |

::: piege
Sur ce PC, trois ports diffèrent des valeurs par défaut, car d’autres projets les utilisent : passerelle **18080**, Grafana **3001**, MinIO **19000**. Le fichier `.env` les règle. Ne pas chercher Grafana sur 3000.
:::

## Choisir les images

Ces images font partie du **test** : le modèle ne les a jamais vues. Elles se trouvent dans le dossier BUSI. Les Dice sont ceux de la partie I.

| Image | Ce qu’elle montre | U-Net | U-Net++ |
|---|---|---:|---:|
| `benign (9).png` | Les deux modèles réussissent | 0,98 | 0,97 |
| `benign (70).png` | **Désaccord** : la tâche doit devenir prioritaire | 0,93 | 0,28 |
| `normal (33).png` | Fausse alarme des deux modèles | – | – |
| `normal (2).png` | Image normale, aucun masque | – | – |

::: piege
Une image ne peut être importée qu’une fois. À la répétition suivante, elle donne une erreur 409. Pour rejouer la démonstration, `admin1` peut supprimer l’examen par l’API, tant qu’il n’est ni en segmentation ni en revue. Sinon, prévoir d’autres images, comme `benign (168).png` et `benign (193).png`.
:::

## Le scénario (6 minutes)

| Temps | Compte | Action | Phrase à dire |
|---|---|---|---|
| 0:00 | – | Montrer l’accueil | « L’inscription et la connexion passent par Keycloak. L’application ne voit jamais le mot de passe. » |
| 0:30 | `operateur1` | **Examens**, **Nouvel examen** : importer `benign (9).png`, code `P-0009` | « Le format est lu dans le fichier et l’image reçoit une empreinte unique. » |
| 1:15 | `operateur1` | Ouvrir l’examen, cliquer sur **Segmenter** | « Deux modèles répondent. Leur accord est élevé. » |
| 2:00 | `operateur1` | Refaire avec `benign (70).png` | « Ici, les modèles divergent. L’examen devient prioritaire. » |
| 3:00 | `radiologue1` | Ouvrir **Revue**, prendre la tâche prioritaire | « La tâche a été créée par un événement, sans action de l’opérateur. » |
| 3:45 | `radiologue1` | **Corriger** au pinceau, puis **Enregistrer la correction** | « Le masque corrigé est gardé, avec l’auteur et la date. » |
| 4:30 | `radiologue1` | Rouvrir l’examen, puis **Modèles** | « L’examen est validé et l’accord humain-modèle est mis à jour. » |
| 5:15 | – | Montrer Grafana | « Voici les prédictions et l’état du disjoncteur. » |

L’opérateur n’a pas de menu **Revue** : c’est normal, et c’est un bon exemple de contrôle par rôle.

Utiliser une fenêtre de navigation privée pour le second compte : les deux restent ouverts en même temps.

## En option : couper l’IA

```
docker compose stop ai-inference
docker compose start ai-inference
```

1. Arrêter l’IA, puis cliquer sur **Segmenter** : erreur 503, statut de l’examen restauré.
2. Montrer que la liste et la revue marchent toujours.
3. Recommencer au moins 5 fois pour ouvrir le disjoncteur, puis le montrer dans Grafana.
4. Redémarrer l’IA, attendre 30 secondes, segmenter de nouveau.

À faire seulement si elle a été répétée : c’est la partie la plus risquée.

## Si quelque chose casse

| Symptôme | Cause probable | Geste |
|---|---|---|
| La page de connexion ne s’ouvre pas | Keycloak démarre encore | `docker compose ps`, attendre `healthy` |
| Erreur 503 juste après le démarrage | Un service n’est pas encore dans Eureka | Attendre 30 s, réessayer |
| L’image ne s’affiche pas | MinIO arrêté, ou lien de plus de 5 min | Recharger la page |
| Erreur 409 à l’import | Image déjà importée | En choisir une autre |
| « Une segmentation est déjà en cours » | Job resté bloqué | Utiliser un autre examen |
| Un conteneur ne démarre pas, « port already allocated » | Port pris par un autre projet | Changer le port dans `.env` |
| Lenteur générale | Mémoire pleine | Fermer les autres conteneurs et applications |

Lire les messages d’un service : `docker compose logs --tail 50 segmentation-service`.

## Se répartir la parole

| Personne | Sujet principal | Doit aussi savoir expliquer |
|---|---|---|
| 1 | Problème, données, fuite, six méthodes | Le parcours d’un examen dans la plateforme |
| 2 | U-Net, U-Net++, statistiques, ARA | Pourquoi un désaccord rend la revue prioritaire |
| 3 | Architecture, événements, sécurité, démonstration | Dice, choix sur la validation, limites |

La présentation de 16 diapositives est dans `docs/02_livrables/Presentation_MedVision_Smart.pptx`. Prévoir 18 minutes, démonstration comprise.
