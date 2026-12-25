# Jenkins — MedVision Smart

Le dépôt contient un pipeline Jenkins déclaratif dans `Jenkinsfile`.

## Prérequis de l'agent Jenkins

- Java 21 et Maven ;
- Python 3.10+ ;
- Node.js 22 et npm ;
- Docker Engine et le plugin Docker Compose ;
- accès Internet pour télécharger les dépendances Python et npm.

## Création du job

1. Dans Jenkins, choisir **New Item → Pipeline**.
2. Dans **Pipeline**, choisir **Pipeline script from SCM**.
3. Choisir **Git** et renseigner l'URL :
   `https://github.com/M-Ali781/MedVision_Smart_SAI3_G3.git`
4. Choisir la branche `*/main`.
5. Laisser le chemin du script à `Jenkinsfile`.
6. Lancer **Build Now**.

Le pipeline exécute en parallèle les tests Spring Boot, la recherche Python,
`ai-inference` et le build React, puis construit les images Docker. Les rapports
JUnit et JaCoCo sont publiés dans Jenkins lorsqu'ils sont produits.
