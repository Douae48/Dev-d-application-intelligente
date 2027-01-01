# Audit de sécurité • S11, p. 322

| Contrôle | Preuve | Limite ou précaution |
|---|---|---|
| Authentification | backend/security.py, test_security | Une clé serveur pour le client Streamlit, une autre pour les observations. Comparaison à temps constant. Remplacer les clés à chaque changement d’équipe. |
| Autorisation | backend/extra.py, test_observations | Ingestion réservée à l’administrateur. Promotion uniquement depuis la console opérateur. |
| Secrets | .gitignore et .dockerignore | Ne jamais inclure les clés dans une capture, un rapport ou un argument de ligne de commande. Vérifier l’historique avant publication. |
| Entrées | backend/schemas.py, tests/test_backend_api.py | 168 consommations positives ou nulles, nombres finis et heures entières. Une date seule reste insuffisante pour prouver la fraîcheur des relevés. |
| Confidentialité | energicast/monitoring.py | SQLite conserve valeurs et heures, sans clé ni identifiant personnel. Restreindre les fichiers et définir une rétention avant tout usage hors du groupe. |
| Modèles | energicast/release.py et scripts/verify_registry.py | Charger uniquement des Joblib provenant du registre contrôlé. Une empreinte ne remplace pas une signature de l’auteur. |
| Accès | docker-compose.yml | Ports sur 127.0.0.1. L’interface et MLflow ne demandent pas d’identifiant individuel. Ne pas exposer sur Internet sans contrôle d’accès et HTTPS. |

Aucun LLM ne reçoit d’entrée utilisateur. Le bonus documentaire reste hors livraison. Ne pas publier les PDF pédagogiques ou données sans vérifier les droits.
