# Exploitation et retour aux données

## Contrats et surveillance
Le seul bâtiment est Hog_office_Bill. Les heures sont alignées et sans fuseau. Utiliser l’heure locale du site de façon cohérente pour les données et le processus. Une observation reçue est définitive, le lot entier est rejeté sur doublon. Enregistrer uniquement des mesures vérifiées.

```python
import os
import httpx
from dotenv import load_dotenv
load_dotenv(".env")
# rows provient de la collecte du compteur et de la météo du site.
def envoyer(rows):
    url = os.getenv("ENERGICAST_API_URL", "http://127.0.0.1:8000")
    response = httpx.post(url+"/v1/observations", json=rows,
        headers={"X-API-Key": os.environ["ENERGICAST_ADMIN_KEY"]}, timeout=30)
    response.raise_for_status()
    return response.json()
```

Un enregistrement contient timestamp ISO, electricity_kwh et temperature. Un lot accepte 1 à 8 760 lignes. Conserver les données hors Git. L’API ne collecte pas automatiquement les mesures d’un compteur physique.

GET /v1/monitoring agrège le nombre de requêtes et les erreurs depuis la création de SQLite, les percentiles 50 et 95 sur les 1 000 dernières requêtes et les observations récentes. Les prévisions rétrospectives apparaissent dans le volume de prédictions. Seules les prédictions enregistrées avant l’heure cible et associées à une observation alimentent la MAE et la RMSE par horizon. Le dernier envoi par cible et horizon est retenu pour la version active.

Les alertes sont calculées et journalisées dès chaque ingestion puis recalculées à la consultation. Examiner données constantes ou discontinues, dérive et dégradation de la MAE. À partir de 24 relevés, comparer la moyenne des écarts à la référence horaire, mensuelle et semaine/week-end avec la dispersion résiduelle de l’entraînement. Seuil proposé de 1 écart-type. Dégradation H+1 si au moins 24 erreurs et MAE supérieure à 1,5 fois le test de référence. Ces seuils sont à calibrer sur le site. Les journées exceptionnelles peuvent générer une alerte. Le test de moyenne peut manquer un changement de variance.

## Remplacement contrôlé
1. Vérifier compteur, emplacement du capteur, température, saison, occupation et unités. Consigner la cause et corriger la source avant tout entraînement.
2. Examiner les mesures. Le processus local lit runtime/events.db. Pour les données Docker, extraire la base dans une copie cohérente avec la commande suivante depuis la racine du projet.
3. Exiger au moins 672 heures consécutives nouvelles, postérieures au test historique. Le pipeline utilise 168 h de contexte et garde les dernières 168 h comme test commun. DVC enregistre le lot puis MLflow le candidat. Revoir le candidat dans la même instance de MLflow.
4. Accepter uniquement si la MAE H+1 et la MAE récursive moyenne ne régressent pas face au modèle actif, avec au moins 10 % de gain sur la veille. Revoir aussi les pics, les tests et les erreurs mensuelles. Le seuil ne constitue pas une approbation.
5. Après validation humaine, exporter la version, fixer ENERGICAST_RELEASE dans .env et recréer le backend. Contrôler la version et une prévision. Pour annuler, remettre la version précédente ou initial et recréer le service. Ne jamais effacer les volumes pour un rollback.

```powershell
docker compose exec backend python -c "import sqlite3; sqlite3.connect('/app/runtime/events.db').backup(sqlite3.connect('/tmp/review.db'))"
docker compose cp backend:/tmp/review.db runtime/review.db
$env:ENERGICAST_DB="runtime/review.db"
$env:MLFLOW_TRACKING_URI="http://127.0.0.1:5000"
python -m energicast.retrain
# Après revue, N est le numéro réel du candidat dans le registre sélectionné.
python -m energicast.retrain --approve N
# Renseigner ENERGICAST_RELEASE dans .env puis
docker compose up -d --force-recreate --wait backend
```

Lors des cycles suivants, définir aussi ENERGICAST_RELEASE dans le terminal d’entraînement pour charger le bon parent. La version initiale reste conservée. Le rapport historique de /v1/metrics concerne toujours le modèle initial. La référence de dérive est le train historique.

## Déploiement des images
Le workflow EnergiCast valide les tests et les conteneurs avant publication sur un tag vX.Y ou vX.Y.Z. Vérifier les déclencheurs des autres workflows du dépôt avant tout tag. Sur la machine cible avec Docker Compose, Python, .env et accès en lecture à GHCR, lancer `python scripts/deploy.py v1.0` seulement après publication de cette version. Pour restaurer la livraison précédente, rejouer la commande avec son tag existant et restaurer aussi ENERGICAST_RELEASE. Les volumes sont conservés. Vérifier /health, le registre, la clé et un scénario métier avant de déclarer la livraison réussie.
