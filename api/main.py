"""API de sentiment : routes /health et /predict, plus le RAG du cours (/v1/rag)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import model
from api.rag_router import router as rag_router
from api.schemas import HealthResponse, PredictRequest, PredictResponse
from rag.generate import RagPipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Le modèle est chargé une fois, au démarrage : s'il manque, l'API refuse de démarrer.
    model.load_model()
    # Le pipeline RAG aussi : le recréer à chaque requête coûterait plusieurs secondes.
    app.state.rag = RagPipeline()
    yield


app = FastAPI(title="sentiment-app", version="0.7.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(rag_router)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", model_loaded=model.is_loaded())


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    return PredictResponse(**model.predict(req.text))
