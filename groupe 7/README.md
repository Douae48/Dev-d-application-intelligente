# EnergiCast • Groupe 7

Prévoir la consommation horaire du bureau **Hog_office_Bill** et repérer les pointes. Une forêt de régression produit les kWh. L’utilisateur choisit la température, l’horizon de 1 à 24 heures et le seuil de pointe. Le scénario du 31 décembre 2017 utilise l’historique du site et une hypothèse météo modifiable.

## Démonstration sur le poste du groupe

[Ouvrir EnergiCast](http://127.0.0.1:8507) · [Swagger](http://127.0.0.1:8107/docs) · [Expériences MLflow](http://127.0.0.1:5000/#/experiments/1). Ce poste utilise API_PORT=8107, UI_PORT=8507 et ENERGICAST_API_URL=http://127.0.0.1:8107 dans .env pour éviter un conflit de ports. La section suivante donne les valeurs par défaut d’une installation neuve. Les adresses sont locales au poste Docker.

## Démarrer sur une machine propre

Prérequis : Git LFS et Docker Desktop avec Compose v2. Depuis la racine du dépôt, récupérer le modèle et entrer dans le sous-dossier. Pour une livraison, sélectionner au préalable le tag validé. Ne pas écraser un fichier .env existant.

```powershell
git lfs install
git lfs pull
cd "groupe 7"
Copy-Item .env.example .env
```

Renseigner dans .env deux secrets aléatoires et distincts pour ENERGICAST_API_KEY et ENERGICAST_ADMIN_KEY. Garder les clés sur le serveur. Les ports locaux doivent être libres.

```powershell
docker compose up --build -d --wait --wait-timeout 240
docker compose ps
docker compose logs --tail 30 backend
```

- [Interface](http://127.0.0.1:8501) • ouvrir Prévisions et lancer le formulaire par défaut.
- [API](http://127.0.0.1:8000/docs) • Authorize avec la clé client. Pour déposer des observations, utiliser uniquement la clé administrateur.
- [Santé](http://127.0.0.1:8000/health) • contrôle public du modèle.
- [MLflow](http://127.0.0.1:5000) • un registre neuf est vide jusqu’au premier import ou entraînement.

La commande `docker compose down` arrête les services sans supprimer les volumes. Les services utilisent le réseau Compose, les journaux SQLite et le registre disposent de volumes persistants. Les versions approuvées restent dans releases. Le backend reste disponible avec le modèle Git LFS même si le registre est arrêté.

## Installer les outils de développement

Utiliser Python 3.11 et un environnement distinct pour DVC. Les commandes suivantes sont pour PowerShell dans groupe 7. Sous Linux, activer .venv/bin/activate et remplacer les affectations PowerShell par export.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8="1"
python -m pip install -e . -r requirements-test.txt -r requirements-frontend.txt -r requirements-ml.txt
python -m pip check
uv tool install dvc==3.68.0
```

Avec un environnement uv déjà créé, utiliser `uv pip install -e . -r requirements-test.txt -r requirements-frontend.txt -r requirements-ml.txt` puis `uv pip check`. Les requirements ML incluent les dépendances des notebooks. Le package attend les dossiers de données du dépôt en installation éditable.

## Données et entraînement

Le dépôt conserve les CSV historiques existants. DVC suit une copie de référence sous data/snapshot. Le stockage local .dvc-store ne voyage pas avec Git. Si un remote partagé existe, le configurer et lancer dvc pull. Sinon, amorcer la première copie à partir des CSV fournis avec les commandes suivantes.

```powershell
python scripts/snapshot.py
dvc commit data/snapshot.dvc
dvc push
dvc status -c
python -m energicast.prepare
```

`prepare` reconstruit les découpages dans runtime/prepared. Avec les deux fichiers BDG2 electricity.csv et weather.csv dans data/raw, `python -m energicast.prepare --raw` sélectionne le bâtiment, joint la météo et limite le report de température aux trois heures précédentes. Inspecter les contrôles avant toute nouvelle référence. Le notebook 01 documente le choix initial via metadata.csv. Pour un stockage partagé, `dvc remote add --local -d equipe CHEMIN_PARTAGE`, puis `dvc push`. Conserver les métadonnées .dvc avec le code et les données volumineuses dans le remote.

Pour utiliser le registre Docker depuis le poste de développement, lancer les commandes suivantes avec les services démarrés.

```powershell
$env:MLFLOW_TRACKING_URI="http://127.0.0.1:5000"
python -m energicast.import_initial
python scripts/verify_registry.py
python -m energicast.tracking
docker compose restart backend
```

Le premier import mesure le Joblib historique et documente sa provenance. Le second pipeline entraîne et compare régression linéaire, forêt, XGBoost et forêt avec les réglages historiques, puis réajuste le modèle historique sur train et validation. L’alias initial désigne l’import, candidate un modèle à examiner. Les numéros dépendent du registre. Les run IDs sont consultables dans MLflow. L’import est à faire une seule fois par registre. En local sans variable MLFLOW_TRACKING_URI, la base est runtime/mlflow.db et la commande d’interface est `mlflow server --backend-store-uri sqlite:///runtime/mlflow.db --host 127.0.0.1 --port 5001`.

Pour refaire la recherche des hyperparamètres, exécuter dans l’ordre les modules ci-dessous. Ils régénèrent les rapports de travail. Comparer les changements Git avant toute conservation. Le modèle de service initial reste protégé. Le calcul des permutations est distinct de l’explication d’une requête.

```powershell
python -m energicast.baseline
python -m energicast.train
python -m energicast.tune
python -m energicast.evaluate
python -m energicast.evaluate_forecast
python -m energicast.explain
```

Le nouveau candidat et ses rapports H+1 sont dans runtime/evaluation. evaluate_forecast et explain chargent le modèle de service sélectionné. Le test historique est réservé à l’évaluation finale.

## Exécution locale sans Docker

Dans deux terminaux activés, démarrer respectivement `python -m uvicorn backend.main:app --env-file .env --port 8001` et `python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8502`. Pour le second, définir ENERGICAST_API_URL=http://127.0.0.1:8001 et ENERGICAST_API_KEY dans l’environnement. La clé reste côté serveur.

## Tests et surveillance

```powershell
ruff check .
python -m pytest -q
python -m energicast.monitoring
python scripts/check_ui.py
```

Le test UI appelle une vraie API et crée 24 valeurs de prévision historiques dans son journal. Utiliser une instance de validation. Le scénario de dérive en console injecte uniquement en mémoire un décalage de +200 kWh sur 168 heures. Aucune donnée simulée n’est enregistrée comme observation réelle.

## Architecture

```mermaid
flowchart LR
  U[Gestionnaire] --> UI[Streamlit]
  UI -->|HTTPX et clé| A[FastAPI]
  A --> P[Forêt et explication]
  A --> J[SQLite]
  O[Mesures validées] -->|clé admin| A
  J --> M[Qualité, dérive, MAE]
  M -->|revue des capteurs| D[Données DVC]
  D --> T[Entraînement et comparaison]
  T --> R[MLflow Registry]
  R -->|revue humaine et export| P
  G[GitHub Actions] -->|tests et tag| H[GHCR]
  H --> C[Compose]
```

## Validation hors production

Depuis le clone Git, lancer `python scripts/rehearse.py` avec les outils ML et DVC. Un registre temporaire et une base temporaire isolent le test de la production. La simulation ne constitue pas une mesure terrain. Voir [la livraison](docs/livraison.md) et [la licence des données](NOTICE.md).

## Dossier de livraison

[Contrat API](docs/API_CONTRACT.md) · [Exploitation et retour arrière](docs/operations.md) · [ADR](docs/adr/) · [Fiche du modèle](docs/model_card.md) · [Résultats](docs/results.md) · [Tests](docs/tests.md) · [Audit sécurité](docs/security_audit.md) · [Soutenance](docs/demo.md).

La version de travail est 1.0.0. Une livraison v1.0 nécessite une CI verte, la validation de l’équipe, une répétition sur un autre poste et une publication autorisée. L’assistant documentaire et les agents facultatifs ne sont pas activés.
