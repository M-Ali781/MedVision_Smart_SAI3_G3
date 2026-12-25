# ai-inference (FastAPI) — MedVision Smart

Service Python sans état qui charge U-Net, U-Net++ (et le CNN simple) exportés par le notebook (`deep-learning/resultats/export_ai_inference/`) et applique **exactement** le prétraitement d'entraînement.

## Lancer en local

```bash
pip install -r requirements.txt
uvicorn app:app --port 8000          # MODELS_DIR et API_KEY optionnels
# documentation interactive : http://localhost:8000/docs
curl -F "file=@image.png" "http://localhost:8000/predict?model=unetpp"
```

## Docker

```bash
docker build -t medvision/ai-inference .
docker run -p 8000:8000 -e API_KEY=secret \
  -v "$(pwd)/../../deep-learning/resultats/export_ai_inference:/models:ro" medvision/ai-inference
```

## Points d'accès

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | `/health` | état du service et modèles chargés, ou 503 |
| GET | `/models` | contenu de `preprocessing.json` (taille d'entrée, seuil, versions) |
| GET | `/metrics` | métriques Prometheus |
| POST | `/predict?model=unet\|unetpp\|cnn_simple` | fichier PNG ou JPEG (champ `file`, 10 Mo au plus), en-tête `X-API-Key` si une clé est configurée ; renvoie le masque en base64, le seuil et la latence |

Erreurs : 401 (clé absente ou fausse), 413 (fichier trop gros), 415 (type refusé), 422 (image illisible ou modèle inconnu).

## Tests

```bash
python -m pytest -q tests
```

`python tests/test_api.py` comprend les contrôles HTTP et les comparaisons de masques. Le manifeste détermine le contrôle applicable. Avec les exports de l'étape 1, les 81 masques de test sont comparés à ceux du notebook pour U-Net et U-Net++. Avec les exports au format `letterbox`, le Dice de l'API est comparé aux mesures du run de recherche associé lorsqu'il est disponible.
