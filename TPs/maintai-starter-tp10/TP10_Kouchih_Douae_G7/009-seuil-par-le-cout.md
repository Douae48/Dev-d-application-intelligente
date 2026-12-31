# ADR 009 · Choisir le seuil d’alerte selon le coût

30/12/2026 · Kouchih Douae · Groupe 7 · Décision adoptée

## Contexte

L’atelier estime une panne manquée à 10 000 DH et une fausse alerte à 1 500 DH. Nous comparons 19 seuils de 0,05 à 0,95 par pas de 0,05 sur les mêmes 1 000 relevés synthétiques de test.

## Options étudiées

| Critère | Seuil | Alertes | FP | FN | Rappel | Précision | F1 | Coût (DH) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ancien réglage | 0,30 | 164 | 62 | 34 | 0,750 | 0,622 | 0,680 | 433 000 |
| F1 maximal | 0,35 | 151 | 53 | 38 | 0,721 | 0,649 | 0,683 | 459 500 |
| Coût minimal | 0,15 | 238 | 119 | 17 | 0,875 | 0,500 | 0,636 | 348 500 |
| Milieu | 0,50 | 106 | 28 | 58 | 0,574 | 0,736 | 0,645 | 622 000 |

Conserver 0,30 limite la charge de contrôle. Le F1 combine précision et rappel sans intégrer le prix des erreurs. En passant du maximum de F1 à 0,15, on évite 21 pannes manquées au prix de 66 fausses alertes supplémentaires. Le gain net est de 111 000 DH.

## Décision

Nous retenons **0,15** comme valeur par défaut de `MAINTAI_THRESHOLD`. Dès que la probabilité atteint ce seuil, le modèle signale la machine. En cas d’égalité de coût, le seuil le plus élevé limite les alertes.

Si les probabilités sont calibrées, alerter coûte en moyenne (1 − p) × 1 500 DH et attendre coûte p × 10 000 DH. Les deux coûts sont égaux à p = 1 500 / 11 500 ≈ 0,1304. Le seuil théorique se situe entre deux valeurs de la grille. Le minimum observé dépend aussi de l’échantillon.

## Conséquences

Sur 1 000 relevés, le seuil de 0,15 déclenche 238 alertes, dont 119 correspondent à des pannes. Il reste 17 pannes manquées. Le coût estimé atteint 348 500 DH (17 × 10 000 + 119 × 1 500). Par rapport à 0,30, l’équipe doit examiner 74 alertes supplémentaires pour repérer 17 pannes de plus et économiser 84 500 DH.

Suivre le nombre d’alertes par poste, les pannes manquées et les coûts réels. Refaire le balayage si les tarifs ou le parc changent. Avant déploiement, choisir le seuil sur un jeu de validation et confirmer le résultat sur des données indépendantes.
