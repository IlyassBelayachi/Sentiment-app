"""Tests de l'API (TP3 à TP5)."""
import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture(scope="module")
def client():
    # Le bloc with déclenche le lifespan : le modèle est chargé comme en production.
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model_loaded": True}


def test_predict_positif(client):
    r = client.post("/predict", json={"text": "Excellent produit, je le recommande vivement"})
    assert r.status_code == 200
    assert r.json()["label"] == "positif"
    assert 0.5 <= r.json()["confidence"] <= 1.0


def test_predict_negatif(client):
    r = client.post("/predict", json={"text": "Très déçu, le produit est arrivé cassé"})
    assert r.status_code == 200
    assert r.json()["label"] == "négatif"


def test_texte_vide_refuse(client):
    assert client.post("/predict", json={"text": ""}).status_code == 422
    assert client.post("/predict", json={"text": "   "}).status_code == 422


def test_champ_manquant_refuse(client):
    assert client.post("/predict", json={}).status_code == 422
