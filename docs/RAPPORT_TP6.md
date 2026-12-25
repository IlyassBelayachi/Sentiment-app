# Rapport du TP6 : conteneuriser l'API et la déployer avec Docker Compose

Binôme : NOM Prénom, NOM Prénom
Dépôt et étiquette : `tp6`

## 1. Mesures

Reportez **vos** mesures (les ordres de grandeur de la marche à suivre servent seulement à vérifier le sens).

| Mesure | Valeur |
|---|---|
| Taille du contexte de build sans `.dockerignore` (T3) | |
| Taille du contexte de build avec `.dockerignore` (T3) | |
| Fichiers sensibles constatés dans l'image v1 (T3) | |
| Taille de l'image v1 (T4) | |
| Taille de la couche `RUN pip install` (T4) | |
| v1 : build à froid / relancé sans changement / après modification du code (T4) | |
| v2 : build à froid / après modification du code / après modification de `requirements.txt` (T5) | |
| Taille de l'image v2 (T5) | |
| Taille de l'image v3 (T7) | |

## 2. Contrôles T6 à T11

| Contrôle | Ce que vous avez constaté |
|---|---|
| T6 : `/health`, `/predict`, utilisateur, état de santé | |
| T6 : panne 1 (modèle absent), message exact | |
| T6 : panne 2 (`127.0.0.1`), constat | |
| T9 : prédiction écrite avant l'expérience de panne, puis résultat | |
| T10 : effet de `UVICORN_LOG_LEVEL=warning` | |
| T11 : code HTTP de MLflow, volume après `down` | |

## 3. Test de réception (T12)

Collez ici la sortie complète de `python scripts/smoke_test.py`, puis le résumé de `pytest -q`.

```
```

## 4. Questions de compréhension

**Q1. Cache.**

**Q2. Réseau.** (a) puis (b).

**Q3. Construction en deux étapes.**

**Q4. Modèle monté en volume.**

**Q5. Hygiène et secrets.**

## 5. Difficultés rencontrées

| Étape | Message exact | Cause | Correction |
|---|---|---|---|
| | | | |

## 6. Répartition du travail

| Membre | Contributions (commits, étapes) |
|---|---|
| | |
