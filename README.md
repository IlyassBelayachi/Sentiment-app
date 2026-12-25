# sentiment-app

Analyse de sentiment d'avis clients en français : modèle TF-IDF + régression logistique, API FastAPI (`/health`, `/predict`), interface Streamlit. Fil rouge du module « Développement et déploiement d'applications intelligentes ».

## Installation (PowerShell, une fois)

```powershell
cd C:\IA-DEV\sentiment-app
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

Attendu : `5 passed`. Le modèle `models\model.joblib` est fourni ; pour le régénérer : `python -m src.train`.

## Lancer en local, sans Docker

```powershell
uvicorn api.main:app --port 8000      # terminal 1 : l'API
streamlit run ui/app.py               # terminal 2 : l'interface, http://localhost:8501
```

## Organisation

| Dossier ou fichier | Contenu |
|---|---|
| `api/` | `main.py` (routes, chargement du modèle au démarrage), `model.py`, `schemas.py` |
| `ui/app.py` | Interface Streamlit ; l'adresse de l'API vient de `API_URL` |
| `src/train.py` | Entraînement sur `data/avis.csv` (40 avis), écrit `models/model.joblib` |
| `tests/test_api.py` | 5 tests de l'API |
| `requirements.txt` | Dépendances de l'API (utilisées par le Dockerfile du TP6) |
| `requirements-dev.txt` | En plus : tests, interface, lecture YAML |
| `appliquer_tp6.py` | Kit du TP6 : `python appliquer_tp6.py --check`, puis `python appliquer_tp6.py` |
