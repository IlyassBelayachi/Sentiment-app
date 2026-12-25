"""Chargement du modèle de sentiment et prédiction."""
from pathlib import Path

import joblib

MODEL_PATH = Path("models/model.joblib")

_modele = None


def load_model(path: Path = MODEL_PATH):
    """Charge le modèle depuis le disque et le garde en mémoire."""
    global _modele
    _modele = joblib.load(path)
    return _modele


def is_loaded() -> bool:
    """Vrai si le modèle est en mémoire."""
    return _modele is not None


def predict(text: str) -> dict:
    """Renvoie l'étiquette la plus probable et sa probabilité."""
    if _modele is None:
        raise RuntimeError("modèle non chargé")
    probas = _modele.predict_proba([text])[0]
    i = int(probas.argmax())
    return {"label": str(_modele.classes_[i]), "confidence": round(float(probas[i]), 4)}
