# Résultats et critères

| Mesure | Résultat initial | Interprétation |
|---|---:|---|
| Test chronologique | 2 607 heures | 14 septembre au 31 décembre 2017 |
| MAE H+1 | 5,4613 kWh | Gain de 46,96 % sur H−1 et 82,66 % sur H−24 |
| MAE H−1 / H−24 / H−168 | 10,2957 / 31,4978 / 38,7663 kWh | Objectif de gain de 10 % dépassé |
| RMSE / R² / MAPE | 14,5047 / 0,9729 / 2,1088 % | H+1 avec historique réel |
| MAE moyenne récursive | 17,2109 kWh | 108 fenêtres de 24 h, 15 heures exclues |
| MAE au seul pas 24 | 31,5423 kWh | Risque d'accumulation |

[Résultats horaires](../models/metrics.json) · [Baselines](../models/test_baseline_results.csv) · [Horizons](../models/forecast_horizon_metrics.csv) · [Erreurs mensuelles](../models/monthly_errors.csv).

MAE mensuelle de septembre à décembre en kWh : 9,12, 8,19, 2,73 et 3,41. Aucune conclusion annuelle ou multibâtiment. La météo observée reste une hypothèse de test. L’importance native de lag_1 est 68,70 %. La permutation sur échantillon donne la plus forte hausse de MAE pour lag_1. Une permutation peut rompre des corrélations temporelles.

Coût historique du réajustement enregistré : 14,42 s, artefact de 76,4 Mo. Évaluation récursive enregistrée en 117,35 s. Aucun appel payant à un LLM dans cette architecture. Les coûts d’hébergement et la consommation électrique du calcul n’ont pas été mesurés.
