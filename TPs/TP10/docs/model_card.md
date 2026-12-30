# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : Équipe MaintAI (à compléter)

## Ce que fait le modèle
MaintAI reçoit un relevé de quatre mesures capteurs d'une machine et renvoie une probabilité de panne estimée entre `0` et `1`, accompagnée d'un indicateur d'alerte binaire selon le seuil configuré et d'une explication par contribution de chaque variable via `/v1/explain`. C'est un pipeline scikit-learn composé d'une standardisation (`StandardScaler`) suivie d'une régression logistique (`LogisticRegression`). Le modèle signale un risque ; le chef d'atelier et les techniciens décident ensuite d'inspecter ou d'arrêter la machine.

## Données
- **Origine** : données synthétiques générées par `python -m maintai.dataset` (graine `SEED = 42`) pour permettre la reproductibilité sans dépendre d'un jeu réel privé.
- **Volume** : `5 000` relevés.
- **Variables d'entrée** (`FEATURES`) :
  - `temperature_c` : température du moteur (°C, normale moyenne 60, écart-type 10)
  - `vibration_mm_s` : vitesse de vibration (mm/s, gamma k=2,0, θ=1,5)
  - `load_pct` : charge en % de la capacité nominale (uniforme 20 à 100)
  - `runtime_hours` : heures de fonctionnement cumulées (uniforme 0 à 20 000)
- **Cible** : `failure` (`0` = machine saine, `1` = panne), taux de panne `13,6 %` (136 pannes dans le jeu de test de 1 000 relevés).
- **Découpage** : découpage stratifié entraînement / test `80 % / 20 %` (`4 000` relevés d'entraînement, `1 000` relevés de test).

## Performances
Mesures sur le jeu de test (1 000 relevés, 136 pannes réelles) :

| Modèle / seuil | Rappel | Précision | F1 | Exactitude | Coût (1 000 relevés) |
|---|---|---|---|---|---|
| Baseline « jamais de panne » | 0,000 | 0,000 | 0,000 | 0,864 | 1 360 000 DH |
| MaintAI (seuil 0,30, avant) | 0,750 | 0,622 | 0,680 | 0,904 | 433 000 DH |
| MaintAI (seuil 0,35, meilleur F1) | 0,721 | 0,649 | 0,683 | — | 459 500 DH |
| **MaintAI (seuil 0,15, retenu)** | **0,875** | **0,500** | **0,636** | **0,864** | **348 500 DH** |

Matrice de confusion au seuil retenu (`0,15`) : `119` vrais positifs (VP), `119` faux positifs (FP), `17` faux négatifs (FN), `745` vrais négatifs (VN). Mesures indépendantes du seuil de référence (polycopié) : AUC `0,944`, Average Precision `0,76`.

L'exactitude seule (`0,864`) est identique à la baseline « jamais de panne » : elle est trompeuse car la panne est rare (`13,6 %`). Le rappel (`0,875` contre `0,000`) montre que le modèle détecte 87,5 % des pannes.

## Seuil d'alerte
Seuil utilisé : 0,15

Le seuil a été choisi par minimisation du coût métier (voir `docs/adr/009-seuil-par-le-cout.md`) avec une panne ratée estimée à **10 000 DH** et une fausse alerte estimée à **1 500 DH**. Le seuil théorique optimal pour des probabilités calibrées vaut `1 500 / (1 500 + 10 000) = 0,130` ; le balayage de `0,05` à `0,95` donne `0,15` comme minimum mesuré (`348 500 DH` pour 1 000 relevés), soit `84 500 DH` d'économie par rapport à `0,30` et `111 000 DH` par rapport au meilleur F1 (`0,35`).

En contrepartie, l'atelier reçoit `238` alertes pour `1 000` relevés (dont `119` fausses alertes, soit environ 1 vraie panne sur 2 alertes), et `17` pannes restent non détectées.

## Ce qui compte pour le modèle
L'importance globale (coefficients standardisés et importance par permutation sur l'average precision) classe les quatre variables dans le même ordre :

| Rang | Variable | Coefficient (effet d'1 écart-type sur le logit) | Permutation (baisse de l'AP) |
|---|---|---|---|
| 1 | `vibration_mm_s` | +2,164 | 0,519 |
| 2 | `temperature_c` | +1,370 | 0,171 |
| 3 | `load_pct` | +1,248 | 0,162 |
| 4 | `runtime_hours` | +0,718 | 0,055 |

Localement, l'endpoint `POST /v1/explain` fournit les valeurs SHAP exactes sur l'échelle du logit (`base + somme des contributions = logit`, puis sigmoïde pour retrouver exactement la probabilité de `/v1/predict`). Par exemple, pour `temperature_c = 72,5`, `vibration_mm_s = 6,1`, `load_pct = 85,0`, `runtime_hours = 15 000` : base `-3,728` + vibration `+3,125` + température `+1,733` + charge `+1,313` + heures `+0,619` = logit `+3,062` → probabilité `0,9553`.

Ces contributions décrivent le comportement mathématique du modèle, pas la cause physique réelle d'une panne.

## Limites
1. **Données synthétiques** : le modèle est entraîné sur des données générées artificiellement (`maintai/dataset.py`). Ses performances et seuils devront être entièrement réévalués sur des historiques réels avant tout usage en production.
2. **Variables absentes** : la maintenance passée, le type/modèle de machine, l'humidité ambiante, la qualité de lubrification ou l'historique temporel (dérive progressive des capteurs) ne sont pas pris en compte.
3. **Hypothèse de linéarité** : la régression logistique suppose une relation linéaire monotone sur l'échelle du logit et ne capture pas d'interactions complexes (par exemple une surchauffe critique uniquement à forte charge).
4. **Valeurs hors plages et dérive** : des relevés éloignés des distributions d'entraînement (ou des capteurs défaillants) peuvent produire des probabilités mal calibrées ; les bornes de l'API (`SensorReading`) ne garantissent pas que le relevé reste dans la distribution apprise.
5. **Coûts supposés fixes** : le seuil `0,15` dépend directement du ratio `1 500 DH / 10 000 DH`. Si le coût réel d'un arrêt machine ou d'une inspection varie, le seuil optimal change.

## Usage prévu
- **Usage prévu** : outil d'aide à la décision pour prioriser les inspections préventives en atelier à partir des quatre relevés capteurs, en accompagnant chaque alerte de son explication `/v1/explain`.
- **Hors usage** : ne doit pas être utilisé pour arrêter automatiquement une ligne de production sans validation humaine, ni pour diagnostiquer de manière certaine la cause physique d'une panne, ni pour des équipements critiques de sécurité des personnes sans certification et validation sur données réelles.
