"""T3 : embeddings et matrice de similarités cosinus entre cinq phrases."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from rag.index import encoder  # noqa: E402

PHRASES = [
    "Comment entraîner un modèle à classer des avis ?",
    "Apprendre à une machine à reconnaître les commentaires positifs et négatifs",
    "Lancer les conteneurs avec Docker Compose",
    "Démarrer plusieurs services isolés en une seule commande",
    "Le match de football commence à 20 heures",
]

vecteurs = encoder(PHRASES)
print(f"{len(PHRASES)} phrases, vecteurs de dimension {vecteurs.shape[1]}, "
      f"norme de la première : {np.linalg.norm(vecteurs[0]):.2f}\n")
print(np.round(vecteurs @ vecteurs.T, 2))
print()
for i, phrase in enumerate(PHRASES):
    print(f"  {i} : {phrase}")