# Rapport du TP6 : conteneuriser l'API et la déployer avec Docker Compose

Binôme : BELAYACHI Ilyass (travail sans binôme)
Dépôt et étiquette : https://github.com/IlyassBelayachi/Sentiment-app, `tp6`

## 1. Mesures

Builds à froid mesurés avec `docker build --no-cache`, image de base déjà téléchargée. Tailles : colonne `DISK USAGE` de `docker image ls`.

| Mesure | Valeur |
|---|---|
| Taille du contexte de build sans `.dockerignore` (T3) | 590,68 Mo (envoyés en 98,6 s) |
| Taille du contexte de build avec `.dockerignore` (T3) | 1,23 ko affiché (Docker ne renvoie que ce qui a changé depuis le build précédent) |
| Fichiers sensibles constatés dans l'image v1 (T3) | `.env` et `.git` ; `.venv` était aussi présent, inutilement |
| Taille de l'image v1 (T4) | 713 Mo |
| Taille de la couche `RUN pip install` (T4) | 377 Mo |
| v1 : build à froid / relancé sans changement / après modification du code (T4) | 35,4 s / 1,8 s / 52,5 s |
| v2 : build à froid / après modification du code / après modification de `requirements.txt` (T5) | 32,6 s / 1,5 s / 36,9 s |
| Taille de l'image v2 (T5) | 562 Mo |
| Taille de l'image v3 (T7) | 579 Mo |

## 2. Contrôles T6 à T11

| Contrôle | Ce que vous avez constaté |
|---|---|
| T6 : `/health`, `/predict`, utilisateur, état de santé | `{"status":"ok","model_loaded":true}` ; `{"label":"positif","confidence":0.6328}` ; `uid=10001(appuser)` ; `healthy` |
| T6 : panne 1 (modèle absent), message exact | `FileNotFoundError: [Errno 2] No such file or directory: '/models/model.joblib'`, puis `ERROR: Application startup failed. Exiting.` |
| T6 : panne 2 (`127.0.0.1`), constat | Conteneur `Up` et `healthy`, mais depuis le poste : `curl: (52) Empty reply from server` |
| T9 : prédiction écrite avant l'expérience de panne, puis résultat | Prédiction non notée avant l'essai ; raisonnement rédigé après coup : `ui` ne devait pas démarrer, car `depends_on` avec `condition: service_healthy` attend que `api` soit saine, ce qui est impossible sans modèle. Résultat : `api` ne démarre pas (`/models/absent.joblib` introuvable) et `ui` reste à l'état `Created` ; message `dependency failed to start: container sentiment-app-api-1 is unhealthy` |
| T10 : effet de `UVICORN_LOG_LEVEL=warning` | `/health` répond toujours, mais `docker compose logs api --since 1m` n'affiche plus rien ; ni le code ni l'image n'ont changé |
| T11 : code HTTP de MLflow, volume après `down` | `200` (port 5001) ; le volume `sentiment-app_mlflow-data` est toujours présent après `down` |

## 3. Test de réception (T12)

```
== Test de réception TP6 ==
1) Démarrage : docker compose up -d --wait --wait-timeout 180 --build
  [OK    ] docker compose up --wait (services healthy)
2) API
  [OK    ] GET /health répond 200 (code 200)
  [OK    ] le modèle est chargé ({"status":"ok","model_loaded":true})
  [OK    ] POST /predict avis positif ({"label":"positif","confidence":0.6211})
  [OK    ] POST /predict avis négatif ({"label":"négatif","confidence":0.6076})
  [OK    ] POST /predict texte vide refusé (422) (code 422)
3) Interface
  [OK    ] Streamlit répond (/_stcore/health) (code 200)
4) Hygiène de l'image
  [OK    ] l'API ne tourne pas en root (uid 10001)
  [OK    ] aucun .env dans l'image
5) Arrêt : docker compose down

Résultat : 9/9 vérifications réussies
```

`pytest -q` :

```
25 passed, 1 warning in 1.40s
```

## 4. Questions de compréhension

**Q1. Cache.**

Docker réutilise les couches déjà construites, mais dès qu'une couche change, il la refait ainsi que toutes les suivantes. Dans la v1, `COPY . .` est placé avant `pip install` : un simple commentaire dans `main.py` invalide la copie, donc toutes les dépendances sont réinstallées (52,5 s). Dans la v2, on copie d'abord `requirements.txt`, on installe, puis on copie le code : seule la dernière copie est refaite (1,5 s). Si c'est `requirements.txt` qui change, l'installation est bien relancée (36,9 s).

**Q2. Réseau.** (a) puis (b).

(a) Dans un conteneur, `127.0.0.1` désigne le conteneur lui-même. Si uvicorn n'écoute que sur cette adresse, les requêtes venant du poste par le port publié ne l'atteignent pas (`curl: (52) Empty reply from server`). Le conteneur reste pourtant `healthy`, car la sonde s'exécute à l'intérieur. Avec `0.0.0.0`, l'API écoute sur toutes les interfaces du conteneur.

(b) Pour la même raison, `localhost` dans le conteneur `ui` désigne `ui`, pas l'API. Compose place les deux services sur le réseau `backend`, où chacun est joignable par son nom de service : l'interface utilise donc `http://api:8000`.

**Q3. Construction en deux étapes.**

La v3 n'est pas plus légère : 579 Mo contre 562 Mo pour la v2. Une construction en deux étapes fait gagner de la place quand la première contient des outils inutiles à l'exécution. Ici, l'étape `builder` n'installe aucun compilateur et le cache de pip est déjà désactivé dans la v2 : il n'y a presque rien à jeter. En revanche, l'environnement virtuel `/opt/venv` ajoute ses propres fichiers, dont une copie de pip, ce qui explique probablement l'écart de 17 Mo. La méthode serait utile avec des dépendances à compiler (gcc, en-têtes de développement), qui resteraient dans l'étape jetable.

**Q4. Modèle monté en volume.**

Le modèle peut être remplacé sans reconstruire l'image : il suffit de changer le fichier et de redémarrer l'API. L'image reste aussi indépendante du modèle, et le montage en lecture seule (`:ro`) empêche l'API de le modifier. En contrepartie, l'image ne suffit plus à elle seule : si le volume manque, l'API refuse de démarrer (panne 1, `FileNotFoundError`). Il faut donc fournir le bon fichier au déploiement et suivre sa version séparément.

**Q5. Hygiène et secrets.**

Dans la v1 sans `.dockerignore`, `.env` était copié dans l'image : toute personne qui obtient l'image peut lire son contenu. Le supprimer dans une couche suivante ne suffit pas, car il reste dans la couche précédente. Une valeur écrite avec `ENV` est elle aussi visible avec `docker inspect`. J'ai donc exclu `.env` avec `.dockerignore` et de Git avec `.gitignore`, et la configuration est fournie à l'exécution par `env_file`. De plus, l'API tourne avec `appuser` (uid 10001) et non root, ce qui limite les dégâts en cas de faille. Le test de réception vérifie ces deux points.

## 5. Difficultés rencontrées

| Étape | Message exact | Cause | Correction |
|---|---|---|---|
| T2 | `Failed to save 'model.py': File is read-only. Select 'Overwrite' to attempt to make it writeable.` | `attrib` ne montrait pas d'attribut lecture seule sur le fichier du projet ; cause exacte non identifiée | Fichier enregistré lors d'un nouvel essai, puis vérifié avec `pytest` (`18 failed, 7 passed`, attendu au T2) |
| T7 | Pas de message relevé : `sentiment-api:v3` absente de `docker image ls` | Image v3 non construite au premier passage | `docker build -t sentiment-api:v3 .` relancé |
| T8 | Pas d'erreur : conflit évité grâce à `docker ps` | Ports 8501 et 5000 déjà utilisés par un autre projet | `UI_PORT=8502` et `MLFLOW_PORT=5001` dans `.env` |

## 6. Répartition du travail

| Membre | Contributions (commits, étapes) |
|---|---|
| BELAYACHI Ilyass | Étapes T1 à T14 ; commits `88a2c3d` (base de départ) et `f323e08` (conteneurisation) |
