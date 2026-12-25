#!/usr/bin/env python3
"""Kit du TP6 : se pose sur le dépôt sentiment-app (état de fin du TP5).

Depuis la racine du dépôt, environnement virtuel activé :
    python appliquer_tp6.py --check   vérifie les prérequis, n'écrit rien
    python appliquer_tp6.py           dépose les fichiers du TP6
    python appliquer_tp6.py --force   remplace aussi un fichier déjà modifié

Fichiers déposés : scripts/smoke_test.py, tests/test_tp6_conformite.py,
ui/Dockerfile, .env.example, docs/RAPPORT_TP6.md. Le kit ajoute aussi .env
à .gitignore s'il n'y est pas. Il n'écrase jamais un fichier modifié sans --force.
"""
import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path

FICHIERS = {
    'scripts/smoke_test.py': '#!/usr/bin/env python3\n"""Test de réception du TP6 : démarre la pile Compose, vérifie l\'API, l\'interface et l\'image.\n\nUsage, depuis la racine du dépôt :\n    python scripts/smoke_test.py             construit, démarre, vérifie, arrête\n    python scripts/smoke_test.py --keep      laisse la pile démarrée à la fin\n    python scripts/smoke_test.py --no-build  réutilise les images existantes\n\nCode de sortie 0 si tout passe, 1 sinon : utilisable en intégration continue.\n"""\nimport argparse\nimport json\nimport subprocess\nimport sys\nimport urllib.error\nimport urllib.request\nfrom pathlib import Path\n\nRACINE = Path(__file__).resolve().parents[1]\nAVIS_POSITIF = "Excellent produit, je le recommande vivement"\nAVIS_NEGATIF = "Très déçu, le produit est arrivé cassé"\n\nresultats: list[bool] = []\n\n\ndef ligne(ok: bool, libelle: str, detail: str = "") -> None:\n    resultats.append(ok)\n    etat = "OK" if ok else "ECHEC"\n    print(f"  [{etat:<6}] {libelle}" + (f" ({detail})" if detail else ""), flush=True)\n\n\ndef lire_env() -> dict:\n    valeurs = {}\n    chemin = RACINE / ".env"\n    if chemin.exists():\n        for brut in chemin.read_text(encoding="utf-8-sig").splitlines():\n            brut = brut.strip()\n            if brut and not brut.startswith("#") and "=" in brut:\n                cle, val = brut.split("=", 1)\n                valeurs[cle.strip()] = val.strip()\n    return valeurs\n\n\ndef http(methode: str, url: str, corps: dict | None = None) -> tuple[int, str]:\n    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None\n    requete = urllib.request.Request(url, data=donnees, method=methode,\n                                     headers={"Content-Type": "application/json; charset=utf-8"})\n    try:\n        with urllib.request.urlopen(requete, timeout=10) as r:\n            return r.status, r.read().decode("utf-8")\n    except urllib.error.HTTPError as e:\n        return e.code, e.read().decode("utf-8", "replace")\n    except (urllib.error.URLError, OSError) as e:\n        return 0, str(e)\n\n\ndef compose(*args: str, timeout: int = 900) -> subprocess.CompletedProcess:\n    return subprocess.run(["docker", "compose", *args], cwd=RACINE, capture_output=True,\n                          text=True, encoding="utf-8", errors="replace", timeout=timeout)\n\n\ndef etiquette(texte: str) -> str:\n    try:\n        return json.loads(texte).get("label", "")\n    except (ValueError, AttributeError):\n        return ""\n\n\ndef main() -> int:\n    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])\n    parser.add_argument("--keep", action="store_true", help="laisser la pile démarrée")\n    parser.add_argument("--no-build", action="store_true", help="ne pas reconstruire les images")\n    args = parser.parse_args()\n\n    env = lire_env()\n    api = f"http://localhost:{env.get(\'API_PORT\', \'8000\')}"\n    ui = f"http://localhost:{env.get(\'UI_PORT\', \'8501\')}"\n\n    print("== Test de réception TP6 ==")\n    commande = ["up", "-d", "--wait", "--wait-timeout", "180"] + ([] if args.no_build else ["--build"])\n    print(f"1) Démarrage : docker compose {\' \'.join(commande)}", flush=True)\n    r = compose(*commande)\n    demarre = r.returncode == 0\n    derniere = (r.stderr.strip().splitlines() or [""])[-1]\n    ligne(demarre, "docker compose up --wait (services healthy)", "" if demarre else derniere)\n\n    if demarre:\n        print("2) API")\n        code, texte = http("GET", api + "/health")\n        ligne(code == 200, "GET /health répond 200", f"code {code}")\n        ligne(\'"model_loaded":true\' in texte.replace(" ", ""), "le modèle est chargé", texte.strip())\n        code, texte = http("POST", api + "/predict", {"text": AVIS_POSITIF})\n        ligne(code == 200 and etiquette(texte) == "positif", "POST /predict avis positif", texte.strip())\n        code, texte = http("POST", api + "/predict", {"text": AVIS_NEGATIF})\n        ligne(code == 200 and etiquette(texte) == "négatif", "POST /predict avis négatif", texte.strip())\n        code, _ = http("POST", api + "/predict", {"text": ""})\n        ligne(code == 422, "POST /predict texte vide refusé (422)", f"code {code}")\n\n        print("3) Interface")\n        code, _ = http("GET", ui + "/_stcore/health")\n        ligne(code == 200, "Streamlit répond (/_stcore/health)", f"code {code}")\n\n        print("4) Hygiène de l\'image")\n        r = compose("exec", "-T", "api", "id", "-u", timeout=60)\n        uid = r.stdout.strip()\n        ligne(r.returncode == 0 and uid not in ("", "0"), "l\'API ne tourne pas en root", f"uid {uid or \'?\'}")\n        r = compose("exec", "-T", "api", "sh", "-c", "test ! -e /app/.env", timeout=60)\n        ligne(r.returncode == 0, "aucun .env dans l\'image")\n    else:\n        print(r.stderr[-2000:])\n        print("Lisez la fin de : docker compose logs api")\n\n    if args.keep:\n        print("5) Pile laissée démarrée (--keep)")\n    else:\n        print("5) Arrêt : docker compose down", flush=True)\n        compose("down", timeout=300)\n\n    total, reussis = 9, sum(resultats)\n    print(f"\\nRésultat : {reussis}/{total} vérifications réussies")\n    return 0 if reussis == total else 1\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n',
    'tests/test_tp6_conformite.py': '"""Tests de conformité du TP6.\n\nIls lisent vos fichiers (Dockerfile, .dockerignore, docker-compose.yml, api/model.py) :\nils ne lancent pas Docker. Le test de réception (scripts/smoke_test.py) le fait.\n"""\nimport importlib\nimport re\nfrom pathlib import Path\n\nimport pytest\nimport yaml\n\nRACINE = Path(__file__).resolve().parents[1]\n\n\n# ---------------------------------------------------------------- outils\ndef lire(nom: str) -> str:\n    chemin = RACINE / nom\n    assert chemin.exists(), f"{nom} introuvable : il est à créer pendant le TP6"\n    return chemin.read_text(encoding="utf-8")\n\n\ndef instructions(texte: str) -> list[str]:\n    """Instructions du Dockerfile : continuations jointes, commentaires retirés."""\n    lignes, courant = [], ""\n    for brut in texte.splitlines():\n        ligne = brut.strip()\n        if not ligne or ligne.startswith("#"):\n            continue\n        if ligne.endswith("\\\\"):\n            courant += ligne[:-1] + " "\n            continue\n        lignes.append(courant + ligne)\n        courant = ""\n    if courant:\n        lignes.append(courant)\n    return lignes\n\n\ndef mot(instr: str) -> str:\n    return instr.split()[0].upper()\n\n\ndef etape_finale(texte: str) -> list[str]:\n    instrs = instructions(texte)\n    debuts = [i for i, l in enumerate(instrs) if mot(l) == "FROM"]\n    return instrs[debuts[-1]:] if debuts else instrs\n\n\ndef dockerfile() -> str:\n    return lire("Dockerfile")\n\n\ndef compose() -> dict:\n    return yaml.safe_load(lire("docker-compose.yml")) or {}\n\n\ndef service(nom: str) -> dict:\n    services = compose().get("services") or {}\n    assert nom in services, f"service {nom} absent de docker-compose.yml"\n    return services[nom] or {}\n\n\ndef environnement(svc: dict) -> dict:\n    env = svc.get("environment") or {}\n    if isinstance(env, list):\n        return dict(e.split("=", 1) for e in env if "=" in e)\n    return {k: str(v) for k, v in env.items()}\n\n\n# ---------------------------------------------------------------- T1, T2\ndef test_gitignore_contient_env():\n    lignes = [l.strip() for l in lire(".gitignore").splitlines()]\n    assert ".env" in lignes or "/.env" in lignes, ".env doit être ignoré par Git"\n\n\ndef test_chemin_du_modele_lu_dans_l_environnement(monkeypatch, tmp_path):\n    import api.model\n\n    attendu = tmp_path / "ailleurs.joblib"\n    monkeypatch.setenv("MODEL_PATH", str(attendu))\n    try:\n        module = importlib.reload(api.model)\n        assert Path(module.MODEL_PATH) == attendu, "MODEL_PATH doit être lu dans la variable d\'environnement"\n    finally:\n        monkeypatch.delenv("MODEL_PATH", raising=False)\n        importlib.reload(api.model)\n\n\n# ---------------------------------------------------------------- T3\n@pytest.mark.parametrize("entree", [".venv", ".env", ".git", "models/"])\ndef test_dockerignore_exclut(entree):\n    lignes = [l.strip() for l in lire(".dockerignore").splitlines() if l.strip() and not l.startswith("#")]\n    assert entree.rstrip("/") in [l.rstrip("/") for l in lignes], f"{entree} doit figurer dans .dockerignore"\n\n\n# ---------------------------------------------------------------- T5\ndef test_cache_dependances_avant_code():\n    instrs = instructions(dockerfile())\n    assert not any(re.fullmatch(r"COPY\\s+\\.\\s+\\.", l, re.I) for l in instrs), "COPY . . invalide le cache à chaque modification"\n    i_req = next((i for i, l in enumerate(instrs) if mot(l) == "COPY" and "requirements" in l), None)\n    i_pip = next((i for i, l in enumerate(instrs) if mot(l) == "RUN" and "pip install" in l), None)\n    i_api = next((i for i, l in enumerate(instrs) if mot(l) == "COPY" and re.search(r"COPY\\s+api\\b", l, re.I)), None)\n    assert None not in (i_req, i_pip, i_api), "il faut COPY requirements..., RUN pip install, puis COPY api"\n    assert i_req < i_pip < i_api, "les dépendances doivent être installées avant la copie du code"\n\n\ndef test_pip_sans_cache():\n    texte = dockerfile()\n    assert "PIP_NO_CACHE_DIR=1" in texte or "--no-cache-dir" in texte\n\n\ndef test_utilisateur_non_root():\n    users = [l.split()[1] for l in etape_finale(dockerfile()) if mot(l) == "USER"]\n    assert users, "aucune instruction USER dans l\'image finale"\n    assert users[-1] not in ("root", "0"), "l\'API ne doit pas tourner en root"\n\n\ndef test_healthcheck_present():\n    assert any(mot(l) == "HEALTHCHECK" and "/health" in l for l in etape_finale(dockerfile()))\n\n\ndef test_commande_forme_exec():\n    cmds = [l for l in etape_finale(dockerfile()) if mot(l) == "CMD"]\n    assert cmds, "aucune instruction CMD"\n    commande = cmds[-1][3:].strip()\n    assert commande.startswith("["), "CMD doit être écrit en forme exec (liste JSON)"\n    assert "0.0.0.0" in commande, "uvicorn doit écouter sur 0.0.0.0 dans le conteneur"\n\n\n# ---------------------------------------------------------------- T7\ndef test_construction_en_deux_etapes():\n    instrs = instructions(dockerfile())\n    assert sum(1 for l in instrs if mot(l) == "FROM") >= 2, "il faut deux instructions FROM"\n    assert any(mot(l) == "COPY" and "--from=" in l for l in instrs), "il faut un COPY --from=..."\n\n\n# ---------------------------------------------------------------- T10\ndef test_pas_de_secret_dans_le_dockerfile():\n    instrs = instructions(dockerfile())\n    suspects = re.compile(r"(KEY|SECRET|TOKEN|PASSWORD|PASSWD)", re.I)\n    for l in instrs:\n        if mot(l) in ("ENV", "ARG"):\n            assert not suspects.search(l), f"secret probable dans le Dockerfile : {l}"\n        if mot(l) in ("COPY", "ADD"):\n            assert ".env" not in l.split(), f".env ne doit pas être copié dans l\'image : {l}"\n\n\n# ---------------------------------------------------------------- T8, T9\ndef test_compose_services():\n    for nom in ("api", "ui"):\n        assert "build" in service(nom), f"le service {nom} doit être construit (clé build)"\n\n\ndef test_modele_en_volume_lecture_seule():\n    volumes = [str(v).replace(" ", "") for v in service("api").get("volumes") or []]\n    assert "./models:/models:ro" in volumes, "le modèle doit être monté en lecture seule : ./models:/models:ro"\n\n\ndef test_api_port_et_configuration():\n    api = service("api")\n    ports = [str(p) for p in api.get("ports") or []]\n    assert "${API_PORT:-8000}:8000" in ports, "port attendu : ${API_PORT:-8000}:8000"\n    env_file = api.get("env_file")\n    assert env_file == ".env" or (isinstance(env_file, list) and ".env" in env_file), "env_file: .env attendu"\n    assert environnement(api).get("MODEL_PATH") == "/models/model.joblib"\n\n\ndef test_ui_attend_que_l_api_soit_saine():\n    depends = service("ui").get("depends_on") or {}\n    assert isinstance(depends, dict) and (depends.get("api") or {}).get("condition") == "service_healthy"\n\n\ndef test_ui_joint_l_api_par_son_nom_de_service():\n    assert environnement(service("ui")).get("API_URL") == "http://api:8000"\n\n\n# ---------------------------------------------------------------- T11\ndef test_mlflow_est_facultatif():\n    mlflow = service("mlflow")\n    assert "tracking" in (mlflow.get("profiles") or []), "MLflow doit appartenir au profil tracking"\n    assert "mlflow-data" in (compose().get("volumes") or {}), "volume nommé mlflow-data attendu"\n\n\n# ---------------------------------------------------------------- T3 à T5\ndef test_versions_intermediaires_sauvegardees():\n    assert "COPY . ." in lire("etapes/Dockerfile.v1"), "etapes/Dockerfile.v1 doit garder la version naïve"\n    assert "USER" in lire("etapes/Dockerfile.v2"), "etapes/Dockerfile.v2 doit contenir la version 2"\n',
    'ui/Dockerfile': '# Image de l\'interface Streamlit (fournie par le kit du TP6).\nFROM python:3.12-slim\n\nENV PYTHONDONTWRITEBYTECODE=1 \\\n    PYTHONUNBUFFERED=1 \\\n    PIP_NO_CACHE_DIR=1 \\\n    PIP_DISABLE_PIP_VERSION_CHECK=1\n\nRUN useradd --create-home --uid 10001 appuser\nWORKDIR /app\n\nRUN pip install streamlit==1.68.0 requests==2.34.2\n\nCOPY ui ./ui\n\nUSER appuser\nEXPOSE 8501\n\nHEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \\\n  CMD ["python", "-c", "import urllib.request as u; u.urlopen(\'http://127.0.0.1:8501/_stcore/health\', timeout=2)"]\n\nCMD ["streamlit", "run", "ui/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]\n',
    '.env.example': "# Configuration locale du TP6 : copiez ce fichier en .env (jamais versionné).\n\n# Ports publiés sur votre poste (lus par Docker Compose)\nAPI_PORT=8000\nUI_PORT=8501\nMLFLOW_PORT=5000\n\n# Niveau de journalisation d'uvicorn (lu dans le conteneur de l'API)\nUVICORN_LOG_LEVEL=info\n",
    'docs/RAPPORT_TP6.md': "# Rapport du TP6 : conteneuriser l'API et la déployer avec Docker Compose\n\nBinôme : NOM Prénom, NOM Prénom\nDépôt et étiquette : `tp6`\n\n## 1. Mesures\n\nReportez **vos** mesures (les ordres de grandeur de la marche à suivre servent seulement à vérifier le sens).\n\n| Mesure | Valeur |\n|---|---|\n| Taille du contexte de build sans `.dockerignore` (T3) | |\n| Taille du contexte de build avec `.dockerignore` (T3) | |\n| Fichiers sensibles constatés dans l'image v1 (T3) | |\n| Taille de l'image v1 (T4) | |\n| Taille de la couche `RUN pip install` (T4) | |\n| v1 : build à froid / relancé sans changement / après modification du code (T4) | |\n| v2 : build à froid / après modification du code / après modification de `requirements.txt` (T5) | |\n| Taille de l'image v2 (T5) | |\n| Taille de l'image v3 (T7) | |\n\n## 2. Contrôles T6 à T11\n\n| Contrôle | Ce que vous avez constaté |\n|---|---|\n| T6 : `/health`, `/predict`, utilisateur, état de santé | |\n| T6 : panne 1 (modèle absent), message exact | |\n| T6 : panne 2 (`127.0.0.1`), constat | |\n| T9 : prédiction écrite avant l'expérience de panne, puis résultat | |\n| T10 : effet de `UVICORN_LOG_LEVEL=warning` | |\n| T11 : code HTTP de MLflow, volume après `down` | |\n\n## 3. Test de réception (T12)\n\nCollez ici la sortie complète de `python scripts/smoke_test.py`, puis le résumé de `pytest -q`.\n\n```\n```\n\n## 4. Questions de compréhension\n\n**Q1. Cache.**\n\n**Q2. Réseau.** (a) puis (b).\n\n**Q3. Construction en deux étapes.**\n\n**Q4. Modèle monté en volume.**\n\n**Q5. Hygiène et secrets.**\n\n## 5. Difficultés rencontrées\n\n| Étape | Message exact | Cause | Correction |\n|---|---|---|---|\n| | | | |\n\n## 6. Répartition du travail\n\n| Membre | Contributions (commits, étapes) |\n|---|---|\n| | |\n",
}


def ligne(etat: str, code: str, message: str) -> None:
    print(f"  [{etat:<6}] {code}  {message}")


def verifier(racine: Path) -> dict:
    """Prérequis P1 à P4. Renvoie l'état de chacun."""
    etats = {}
    print("== Prérequis du TP6 ==")

    version = platform.python_version()
    ok = sys.version_info >= (3, 10)
    etats["P1"] = "OK" if ok else "ECHEC"
    ligne(etats["P1"], "P1", f"Python {version} (3.10 ou plus requis)")

    if (racine / "api" / "main.py").exists():
        etats["P2"] = "OK"
        ligne("OK", "P2", "api/main.py présent")
    else:
        etats["P2"] = "ECHEC"
        ligne("ECHEC", "P2", f"api/main.py introuvable dans {racine} : lancez le kit depuis la racine du dépôt sentiment-app")

    if (racine / "models" / "model.joblib").exists():
        etats["P3"] = "OK"
        ligne("OK", "P3", "modèle models/model.joblib présent")
    else:
        etats["P3"] = "ATTENTION"
        ligne("ATTENTION", "P3", "models/model.joblib absent : lancez python -m src.train")

    docker = shutil.which("docker")
    joignable = False
    if docker:
        try:
            joignable = subprocess.run([docker, "info"], capture_output=True, timeout=30).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            joignable = False
    etats["P4"] = "OK" if joignable else "ATTENTION"
    if joignable:
        ligne("OK", "P4", "démon Docker joignable")
    elif docker:
        ligne("ATTENTION", "P4", "démon Docker injoignable : démarrez Docker Desktop (Engine running)")
    else:
        ligne("ATTENTION", "P4", "commande docker introuvable : installez Docker Desktop")
    return etats


def appliquer(racine: Path, force: bool) -> None:
    print("== Application du kit TP6 ==")
    for chemin, contenu in FICHIERS.items():
        cible = racine / chemin
        if cible.exists():
            actuel = cible.read_text(encoding="utf-8").replace("\r\n", "\n")
            if actuel == contenu:
                print(f"  inchangé   {chemin}")
                continue
            if not force:
                print(f"  conservé   {chemin} (modifié : --force pour le remplacer)")
                continue
            etat = "remplacé"
        else:
            etat = "créé"
        cible.parent.mkdir(parents=True, exist_ok=True)
        with open(cible, "w", encoding="utf-8", newline="\n") as f:
            f.write(contenu)
        print(f"  {etat:<10} {chemin}")

    gitignore = racine / ".gitignore"
    lignes = gitignore.read_text(encoding="utf-8").splitlines() if gitignore.exists() else []
    if ".env" not in [l.strip() for l in lignes]:
        with open(gitignore, "a", encoding="utf-8", newline="\n") as f:
            f.write(("\n" if lignes and lignes[-1].strip() else "") + "# Secrets et configuration locale\n.env\n")
        print("  ajouté     .env dans .gitignore")
    print("Kit appliqué. Étape suivante : Copy-Item .env.example .env (bash : cp .env.example .env)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Kit du TP6 (sentiment-app)")
    parser.add_argument("--check", action="store_true", help="vérifier les prérequis sans rien écrire")
    parser.add_argument("--force", action="store_true", help="remplacer aussi un fichier déjà modifié")
    parser.add_argument("--repo", default=".", help="racine du dépôt (par défaut : dossier courant)")
    args = parser.parse_args()

    racine = Path(args.repo).resolve()
    etats = verifier(racine)
    if args.check:
        return 1 if "ECHEC" in etats.values() else 0
    if etats["P1"] == "ECHEC" or etats["P2"] == "ECHEC":
        print("Kit non appliqué : corrigez les lignes ECHEC ci-dessus.")
        return 1
    appliquer(racine, args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
