#!/usr/bin/env python3
"""Test de réception du TP6 : démarre la pile Compose, vérifie l'API, l'interface et l'image.

Usage, depuis la racine du dépôt :
    python scripts/smoke_test.py             construit, démarre, vérifie, arrête
    python scripts/smoke_test.py --keep      laisse la pile démarrée à la fin
    python scripts/smoke_test.py --no-build  réutilise les images existantes

Code de sortie 0 si tout passe, 1 sinon : utilisable en intégration continue.
"""
import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
AVIS_POSITIF = "Excellent produit, je le recommande vivement"
AVIS_NEGATIF = "Très déçu, le produit est arrivé cassé"

resultats: list[bool] = []


def ligne(ok: bool, libelle: str, detail: str = "") -> None:
    resultats.append(ok)
    etat = "OK" if ok else "ECHEC"
    print(f"  [{etat:<6}] {libelle}" + (f" ({detail})" if detail else ""), flush=True)


def lire_env() -> dict:
    valeurs = {}
    chemin = RACINE / ".env"
    if chemin.exists():
        for brut in chemin.read_text(encoding="utf-8-sig").splitlines():
            brut = brut.strip()
            if brut and not brut.startswith("#") and "=" in brut:
                cle, val = brut.split("=", 1)
                valeurs[cle.strip()] = val.strip()
    return valeurs


def http(methode: str, url: str, corps: dict | None = None) -> tuple[int, str]:
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    requete = urllib.request.Request(url, data=donnees, method=methode,
                                     headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(requete, timeout=10) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        return 0, str(e)


def compose(*args: str, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "compose", *args], cwd=RACINE, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)


def etiquette(texte: str) -> str:
    try:
        return json.loads(texte).get("label", "")
    except (ValueError, AttributeError):
        return ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true", help="laisser la pile démarrée")
    parser.add_argument("--no-build", action="store_true", help="ne pas reconstruire les images")
    args = parser.parse_args()

    env = lire_env()
    api = f"http://localhost:{env.get('API_PORT', '8000')}"
    ui = f"http://localhost:{env.get('UI_PORT', '8501')}"

    print("== Test de réception TP6 ==")
    commande = ["up", "-d", "--wait", "--wait-timeout", "180"] + ([] if args.no_build else ["--build"])
    print(f"1) Démarrage : docker compose {' '.join(commande)}", flush=True)
    r = compose(*commande)
    demarre = r.returncode == 0
    derniere = (r.stderr.strip().splitlines() or [""])[-1]
    ligne(demarre, "docker compose up --wait (services healthy)", "" if demarre else derniere)

    if demarre:
        print("2) API")
        code, texte = http("GET", api + "/health")
        ligne(code == 200, "GET /health répond 200", f"code {code}")
        ligne('"model_loaded":true' in texte.replace(" ", ""), "le modèle est chargé", texte.strip())
        code, texte = http("POST", api + "/predict", {"text": AVIS_POSITIF})
        ligne(code == 200 and etiquette(texte) == "positif", "POST /predict avis positif", texte.strip())
        code, texte = http("POST", api + "/predict", {"text": AVIS_NEGATIF})
        ligne(code == 200 and etiquette(texte) == "négatif", "POST /predict avis négatif", texte.strip())
        code, _ = http("POST", api + "/predict", {"text": ""})
        ligne(code == 422, "POST /predict texte vide refusé (422)", f"code {code}")

        print("3) Interface")
        code, _ = http("GET", ui + "/_stcore/health")
        ligne(code == 200, "Streamlit répond (/_stcore/health)", f"code {code}")

        print("4) Hygiène de l'image")
        r = compose("exec", "-T", "api", "id", "-u", timeout=60)
        uid = r.stdout.strip()
        ligne(r.returncode == 0 and uid not in ("", "0"), "l'API ne tourne pas en root", f"uid {uid or '?'}")
        r = compose("exec", "-T", "api", "sh", "-c", "test ! -e /app/.env", timeout=60)
        ligne(r.returncode == 0, "aucun .env dans l'image")
    else:
        print(r.stderr[-2000:])
        print("Lisez la fin de : docker compose logs api")

    if args.keep:
        print("5) Pile laissée démarrée (--keep)")
    else:
        print("5) Arrêt : docker compose down", flush=True)
        compose("down", timeout=300)

    total, reussis = 9, sum(resultats)
    print(f"\nRésultat : {reussis}/{total} vérifications réussies")
    return 0 if reussis == total else 1


if __name__ == "__main__":
    sys.exit(main())
