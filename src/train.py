"""Entraîne le modèle de sentiment (TF-IDF + régression logistique).

Usage, depuis la racine du dépôt :  python -m src.train
Le modèle est écrit dans models/model.joblib.
"""
import csv
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data" / "avis.csv"
SORTIE = RACINE / "models" / "model.joblib"


def charger(chemin: Path = DONNEES) -> tuple[list[str], list[str]]:
    """Lit le jeu d'avis : une colonne texte, une colonne label."""
    with open(chemin, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    return [l["texte"] for l in lignes], [l["label"] for l in lignes]


def construire() -> Pipeline:
    """TF-IDF sur les mots et les paires de mots, puis régression logistique."""
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000)),
        ]
    )


def main() -> None:
    textes, labels = charger()
    modele = construire().fit(textes, labels)
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modele, SORTIE)
    print(f"{len(textes)} avis, exactitude sur l'entraînement : {modele.score(textes, labels):.2f}")
    print(f"modèle enregistré : {SORTIE.relative_to(RACINE).as_posix()}")


if __name__ == "__main__":
    main()
