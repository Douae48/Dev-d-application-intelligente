# Vérifications du groupe 7

Les tests Python s’exécutent à la racine de groupe 7. Les fixtures isolent les clés et la base de télémétrie. La suite teste le découpage, les variables, les métriques, les prédictions réelles, les routes, les exceptions, la sécurité, l’additivité des explications, les lots invalides, les alertes et les décisions de promotion. Exécuter `python -m pytest -q --junitxml=runtime/tests.xml` pour un rapport machine.

Le contrôle de non-régression utilise le modèle initial et la période historique. La simulation de dérive est un test de comportement. scripts/check_ui.py utilise Streamlit AppTest avec HTTPX et une API démarrée. scripts/verify_registry.py télécharge l’artefact du registre et vérifie son empreinte. Ces contrôles supplémentaires sont distincts de la suite pytest.

La CI est configurée dans .github/workflows/energicast-ci.yml à la racine du dépôt. Un passage local réussi ne prouve pas une exécution GitHub. Aucun test avec de véritables futures observations ni aucune promotion du modèle de production ne sont revendiqués.

## Résultats locaux du 31 décembre 2026

| Vérification | Résultat observé |
|---|---|
| Pytest Python 3.11 | 120 réussis, 0 échec, 0 ignoré en 90,55 s. Rapport local runtime/tests.xml. Avertissement de dépréciation Starlette pour HTTPX TestClient. |
| Ruff | Aucune violation avec la configuration du dépôt. |
| Données | Les quatre tableaux reconstruits sont équivalents aux références. Cache DVC et remote local synchronisés. |
| Docker Compose | Images construites, trois services sains. Le client dans le conteneur frontend a interrogé le backend. |
| Streamlit AppTest avec API Docker | Consommation, Prévisions, Évaluation et Surveillance validées. 24 valeurs sur le scénario historique du 31 décembre 2017, météo constante supposée à 5 °C, total prédit 4 231,6 kWh. |
| MLflow Docker | Six runs terminés dont un import. Premier import interrompu par encodage console puis marqué échoué et rejoué en UTF-8. Empreinte du modèle téléchargé identique au Joblib historique. |
| Drift contrôlé | Simulation +200 kWh, 168 heures, décalage standardisé 4,474 et alerte. Aucune preuve de dérive réelle. |

Dans le registre Docker de cette démonstration, l’import 48ebbfec2ed440b49b3a89162c4e1081 correspond à la version 2 utilisée. La version 3 issue du run e24e04f344be4048b7c06cb76140a4d6 reste candidate. Ces identifiants changent lors d’une nouvelle installation. Aucun tag distant, rollback GHCR ou déploiement externe vérifié.

## Répétition du 1er janvier 2027

- Clone indépendant de la branche de livraison sur le même ordinateur, sous un autre chemin. Git LFS a restitué le Joblib attendu. L’import de l’archive DVC a récupéré cinq objets pour quatre tables.
- Nouvel environnement Python 3.11.14, 179 paquets compatibles. 120 tests réussis dans cet environnement et contrôle AppTest des quatre pages avec une deuxième pile Docker isolée.
- Le scénario synthétique de 1 008 heures a déclenché l’alerte. DVC et un registre temporaire ont conservé la nouvelle expérience pendant le test. Le service a chargé la version 1 de ce registre de test puis le modèle initial. Les deux appels de prévision ont répondu en HTTP 200. La règle de comparaison rejette aussi un score dégradé injecté dans le test. Ces mesures ne décrivent pas les performances réelles du bâtiment.
- [Validation initiale GitHub Actions](https://github.com/Douae48/Dev-d-application-intelligente/actions/runs/53173589593) et [historique des vérifications de la livraison](https://github.com/Douae48/Dev-d-application-intelligente/pull/13/checks). Les publications versionnées et le test de retour arrière sont suivis séparément sur le workflow du tag final.
