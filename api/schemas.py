"""Schémas Pydantic des requêtes et réponses de l'API."""
from pydantic import BaseModel, Field, field_validator


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, description="Avis à analyser")

    @field_validator("text")
    @classmethod
    def non_vide(cls, valeur: str) -> str:
        if not valeur.strip():
            raise ValueError("le texte ne doit pas être vide")
        return valeur.strip()


class PredictResponse(BaseModel):
    label: str
    confidence: float


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
