"""Tests de conformité du TP6.

Ils lisent vos fichiers (Dockerfile, .dockerignore, docker-compose.yml, api/model.py) :
ils ne lancent pas Docker. Le test de réception (scripts/smoke_test.py) le fait.
"""
import importlib
import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- outils
def lire(nom: str) -> str:
    chemin = RACINE / nom
    assert chemin.exists(), f"{nom} introuvable : il est à créer pendant le TP6"
    return chemin.read_text(encoding="utf-8")


def instructions(texte: str) -> list[str]:
    """Instructions du Dockerfile : continuations jointes, commentaires retirés."""
    lignes, courant = [], ""
    for brut in texte.splitlines():
        ligne = brut.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if ligne.endswith("\\"):
            courant += ligne[:-1] + " "
            continue
        lignes.append(courant + ligne)
        courant = ""
    if courant:
        lignes.append(courant)
    return lignes


def mot(instr: str) -> str:
    return instr.split()[0].upper()


def etape_finale(texte: str) -> list[str]:
    instrs = instructions(texte)
    debuts = [i for i, l in enumerate(instrs) if mot(l) == "FROM"]
    return instrs[debuts[-1]:] if debuts else instrs


def dockerfile() -> str:
    return lire("Dockerfile")


def compose() -> dict:
    return yaml.safe_load(lire("docker-compose.yml")) or {}


def service(nom: str) -> dict:
    services = compose().get("services") or {}
    assert nom in services, f"service {nom} absent de docker-compose.yml"
    return services[nom] or {}


def environnement(svc: dict) -> dict:
    env = svc.get("environment") or {}
    if isinstance(env, list):
        return dict(e.split("=", 1) for e in env if "=" in e)
    return {k: str(v) for k, v in env.items()}


# ---------------------------------------------------------------- T1, T2
def test_gitignore_contient_env():
    lignes = [l.strip() for l in lire(".gitignore").splitlines()]
    assert ".env" in lignes or "/.env" in lignes, ".env doit être ignoré par Git"


def test_chemin_du_modele_lu_dans_l_environnement(monkeypatch, tmp_path):
    import api.model

    attendu = tmp_path / "ailleurs.joblib"
    monkeypatch.setenv("MODEL_PATH", str(attendu))
    try:
        module = importlib.reload(api.model)
        assert Path(module.MODEL_PATH) == attendu, "MODEL_PATH doit être lu dans la variable d'environnement"
    finally:
        monkeypatch.delenv("MODEL_PATH", raising=False)
        importlib.reload(api.model)


# ---------------------------------------------------------------- T3
@pytest.mark.parametrize("entree", [".venv", ".env", ".git", "models/"])
def test_dockerignore_exclut(entree):
    lignes = [l.strip() for l in lire(".dockerignore").splitlines() if l.strip() and not l.startswith("#")]
    assert entree.rstrip("/") in [l.rstrip("/") for l in lignes], f"{entree} doit figurer dans .dockerignore"


# ---------------------------------------------------------------- T5
def test_cache_dependances_avant_code():
    instrs = instructions(dockerfile())
    assert not any(re.fullmatch(r"COPY\s+\.\s+\.", l, re.I) for l in instrs), "COPY . . invalide le cache à chaque modification"
    i_req = next((i for i, l in enumerate(instrs) if mot(l) == "COPY" and "requirements" in l), None)
    i_pip = next((i for i, l in enumerate(instrs) if mot(l) == "RUN" and "pip install" in l), None)
    i_api = next((i for i, l in enumerate(instrs) if mot(l) == "COPY" and re.search(r"COPY\s+api\b", l, re.I)), None)
    assert None not in (i_req, i_pip, i_api), "il faut COPY requirements..., RUN pip install, puis COPY api"
    assert i_req < i_pip < i_api, "les dépendances doivent être installées avant la copie du code"


def test_pip_sans_cache():
    texte = dockerfile()
    assert "PIP_NO_CACHE_DIR=1" in texte or "--no-cache-dir" in texte


def test_utilisateur_non_root():
    users = [l.split()[1] for l in etape_finale(dockerfile()) if mot(l) == "USER"]
    assert users, "aucune instruction USER dans l'image finale"
    assert users[-1] not in ("root", "0"), "l'API ne doit pas tourner en root"


def test_healthcheck_present():
    assert any(mot(l) == "HEALTHCHECK" and "/health" in l for l in etape_finale(dockerfile()))


def test_commande_forme_exec():
    cmds = [l for l in etape_finale(dockerfile()) if mot(l) == "CMD"]
    assert cmds, "aucune instruction CMD"
    commande = cmds[-1][3:].strip()
    assert commande.startswith("["), "CMD doit être écrit en forme exec (liste JSON)"
    assert "0.0.0.0" in commande, "uvicorn doit écouter sur 0.0.0.0 dans le conteneur"


# ---------------------------------------------------------------- T7
def test_construction_en_deux_etapes():
    instrs = instructions(dockerfile())
    assert sum(1 for l in instrs if mot(l) == "FROM") >= 2, "il faut deux instructions FROM"
    assert any(mot(l) == "COPY" and "--from=" in l for l in instrs), "il faut un COPY --from=..."


# ---------------------------------------------------------------- T10
def test_pas_de_secret_dans_le_dockerfile():
    instrs = instructions(dockerfile())
    suspects = re.compile(r"(KEY|SECRET|TOKEN|PASSWORD|PASSWD)", re.I)
    for l in instrs:
        if mot(l) in ("ENV", "ARG"):
            assert not suspects.search(l), f"secret probable dans le Dockerfile : {l}"
        if mot(l) in ("COPY", "ADD"):
            assert ".env" not in l.split(), f".env ne doit pas être copié dans l'image : {l}"


# ---------------------------------------------------------------- T8, T9
def test_compose_services():
    for nom in ("api", "ui"):
        assert "build" in service(nom), f"le service {nom} doit être construit (clé build)"


def test_modele_en_volume_lecture_seule():
    volumes = [str(v).replace(" ", "") for v in service("api").get("volumes") or []]
    assert "./models:/models:ro" in volumes, "le modèle doit être monté en lecture seule : ./models:/models:ro"


def test_api_port_et_configuration():
    api = service("api")
    ports = [str(p) for p in api.get("ports") or []]
    assert "${API_PORT:-8000}:8000" in ports, "port attendu : ${API_PORT:-8000}:8000"
    env_file = api.get("env_file")
    assert env_file == ".env" or (isinstance(env_file, list) and ".env" in env_file), "env_file: .env attendu"
    assert environnement(api).get("MODEL_PATH") == "/models/model.joblib"


def test_ui_attend_que_l_api_soit_saine():
    depends = service("ui").get("depends_on") or {}
    assert isinstance(depends, dict) and (depends.get("api") or {}).get("condition") == "service_healthy"


def test_ui_joint_l_api_par_son_nom_de_service():
    assert environnement(service("ui")).get("API_URL") == "http://api:8000"


# ---------------------------------------------------------------- T11
def test_mlflow_est_facultatif():
    mlflow = service("mlflow")
    assert "tracking" in (mlflow.get("profiles") or []), "MLflow doit appartenir au profil tracking"
    assert "mlflow-data" in (compose().get("volumes") or {}), "volume nommé mlflow-data attendu"


# ---------------------------------------------------------------- T3 à T5
def test_versions_intermediaires_sauvegardees():
    assert "COPY . ." in lire("etapes/Dockerfile.v1"), "etapes/Dockerfile.v1 doit garder la version naïve"
    assert "USER" in lire("etapes/Dockerfile.v2"), "etapes/Dockerfile.v2 doit contenir la version 2"
