# Dossier de livraison EnergiCast 1.0

## Parcours de validation

L’objectif métier est une réduction de MAE d’au moins 10 % face à la veille, sur les mêmes heures tenues à l’écart de l’entraînement. Le modèle conservé atteint une MAE de 5,4613 kWh contre 31,4978 pour H−24. La comparaison complémentaire à H−1, plus exigeante, donne 46,96 % de gain. Le gestionnaire doit confirmer toute action sur une pointe annoncée. Voir [résultats et coûts](results.md), [fiche modèle](model_card.md), [architecture](../README.md), [décisions](adr/), [API](API_CONTRACT.md), [sécurité](security_audit.md), [tests](tests.md) et [démonstration](demo.md).

Critères techniques de livraison : aucune erreur pytest ni Ruff, trois services sains, appel de prévision et explication via HTTP authentifié, restauration des quatre tables, cohérence des empreintes modèle et conservation des volumes. Pour la version taguée, vérifier le workflow EnergiCast sur GitHub. L’adresse de démonstration est locale à la machine hôte. Communiquer les clés séparément.

## Données de groupe

Le stockage de travail DVC local reste indépendant sur chaque machine. Le transport partagé du snapshot public est une archive des seuls objets de data/snapshot.dvc dans la livraison GitHub. Les observations du compteur, les registres de travail et les clés ne doivent jamais y être ajoutés. Depuis groupe 7 après installation de DVC et PyYAML :

```powershell
gh release download v1.0 --repo Douae48/Dev-d-application-intelligente --pattern energicast-data.zip
python scripts/share_data.py energicast-data.zip --restore
dvc status -c
```

En absence d’archive, utiliser la reconstruction du README. Pour constituer une archive sur le poste de référence après dvc push, exécuter python scripts/share_data.py runtime/energicast-data.zip. Les contrôles DVC vérifient le contenu sans remplacer les objets existants.

## Validation du cycle

Exécuter python scripts/rehearse.py dans un clone Git avec les outils ML et DVC. Le scénario génère 1 008 heures synthétiques dans un répertoire temporaire. Il utilise l’API d’ingestion, le calcul de dérive, DVC, la forêt réentraînée, la comparaison sur la dernière semaine, un registre isolé et deux démarrages de l’API. Les mesures injectées ne sont pas des observations du site. En exploitation appliquer [la procédure avec approbation humaine](operations.md). Le retour à la version précédente de l’application utilise les images publiées, indépendamment du choix du modèle.

## Limites et réception

La validation locale sur environnement isolé ne remplace pas la répétition sur le poste d’un autre membre. La mesure réelle des erreurs récentes dépend de la collecte future. Les séances LLM et RAG sont étudiées comme extension documentaire facultative. Une éventuelle demande en langage naturel devra être convertie en JSON validé avec Pydantic avant appel au modèle. Aucune valeur de consommation ne sera produite par un LLM. Les agents sont hors périmètre.
