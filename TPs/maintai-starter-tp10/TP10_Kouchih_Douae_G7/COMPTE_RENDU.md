# TP10 · MaintAI 1.0 — Mesurer, expliquer et livrer

**Kouchih Douae · Groupe 7 · Séance 12 · 30/12/2026**

## 1. Mise en place

Le générateur produit 5 000 relevés synthétiques avec la graine 42. L’apprentissage utilise 4 000 relevés et l’évaluation les 1 000 autres, en conservant la proportion de pannes.

La première tentative a été interrompue par des dépendances absentes. Le polycopié prévoit 27 échecs et 106 réussites sur le code initial.

## 2. Sprint 1 · Choix du seuil

**Prédiction avant mesure.** Je prévois un seuil inférieur à 0,30. Rater une panne coûte 10 000 DH, soit environ 6,7 fois le coût d’une fausse alerte. Il peut donc être rentable de contrôler davantage de machines.

### Résultats sur 1 000 relevés

| Critère | Seuil | Alertes | FP | FN | Rappel | Précision | F1 | Coût (DH) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ancien réglage | 0,30 | 164 | 62 | 34 | 0,750 | 0,622 | 0,680 | 433 000 |
| F1 maximal | 0,35 | 151 | 53 | 38 | 0,721 | 0,649 | 0,683 | 459 500 |
| Coût minimal | 0,15 | 238 | 119 | 17 | 0,875 | 0,500 | 0,636 | 348 500 |
| Milieu | 0,50 | 106 | 28 | 58 | 0,574 | 0,736 | 0,645 | 622 000 |

Sur 1 000 relevés, le seuil de 0,15 déclenche 238 alertes, dont 119 correspondent à des pannes. Il reste 17 pannes manquées. Le coût estimé atteint 348 500 DH (17 × 10 000 + 119 × 1 500). Par rapport à 0,30, l’équipe doit examiner 74 alertes supplémentaires pour repérer 17 pannes de plus et économiser 84 500 DH.

Le F1 combine précision et rappel sans intégrer le prix des erreurs. En passant du maximum de F1 à 0,15, on évite 21 pannes manquées au prix de 66 fausses alertes supplémentaires. Le gain net est de 111 000 DH.

Le seuil théorique résout 10 000 × p = 1 500 × (1 − p), soit p ≈ 0,1304. Il suppose des probabilités bien calibrées. La grille testée avance par pas de 0,05 et son minimum empirique est 0,15.

### Fonctions de maintai/evaluation.py

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    m = {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    for y, p in zip(y_vrai, proba, strict=True):
        if p >= seuil:
            m["vp" if y == 1 else "fp"] += 1
        else:
            m["fn" if y == 1 else "vn"] += 1
    return m


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * vp / (2 * vp + fp + fn) if 2 * vp + fp + fn else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def balayer(y_vrai, proba, cout_panne: float, cout_alerte: float, seuils=SEUILS) -> list[dict]:
    """Une ligne par seuil : la matrice, les métriques et le coût."""
    lignes = []
    for s in seuils:
        m = matrice_confusion(y_vrai, proba, s)
        lignes.append({"seuil": s, **m, **metriques(m), "cout": cout(m, cout_panne, cout_alerte)})
    return lignes


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    return cout_alerte / (cout_panne + cout_alerte)
```

### Sortie de python -m maintai.evaluation

```
seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

## 3. Sprint 2 · Expliquer une alerte

**Prédiction avant mesure.** J’attends, par ordre décroissant, la vibration, la température, la charge puis la durée de fonctionnement. Dans le générateur, il faut multiplier chaque coefficient par l’écart-type de la mesure pour tenir compte des unités. Les effets attendus sont environ 1,27, 0,80, 0,69 et 0,46.

### Sortie de python -m maintai.explain

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

Les deux méthodes confirment l’ordre prévu. Un écart-type de vibration augmente le logit de 2,164. Quand on mélange les vibrations entre les relevés, la précision moyenne baisse de 0,519. C’est la plus forte baisse observée.

### Vérification de POST /v1/explain

Requête envoyée avec le client de test FastAPI et une clé locale. Réponse HTTP 200.

```json
{"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85, "runtime_hours": 15000}
```

```json
{
  "probabilite": 0.9553,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 3.125,
    "temperature_c": 1.733,
    "load_pct": 1.313,
    "runtime_hours": 0.619
  }
}
```

La somme −3,728 + 3,125 + 1,733 + 1,313 + 0,619 donne 3,062. La sigmoïde donne 0,9553, comme le modèle.

**Au chef d’équipe** — « Le modèle estime le risque de panne à 95,53 %, principalement à cause des vibrations élevées dans le relevé, je recommande de contrôler cette machine en priorité. »

### Fonctions et route

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    coefficients = model.named_steps["clf"].coef_[0]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, coefficients, strict=True)}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    effets = dict(zip(FEATURES, clf.coef_[0] * z, strict=True))
    base = float(clf.intercept_[0])
    logit = base + float(sum(effets.values()))
    ordre = sorted(effets, key=lambda f: abs(effets[f]), reverse=True)
    return {
        "base": round(base, 3),
        "contributions": {f: round(float(effets[f]), 3) for f in ordre},
        "logit": round(logit, 3),
        "probabilite": round(1 / (1 + math.exp(-logit)), 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé")
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))
```

## 4. Sprint 3 · Tests et documentation

Les tests de direction augmentent une seule variable à la fois pour isoler son effet. Le test d’invariance inverse l’ordre des champs. Le dernier test vérifie qu’une machine très usée déclenche l’alerte.

```python
"""TP10 · sprint 3 : tester le comportement du modèle, et pas seulement le code.

Trois familles :
  - la qualité minimale : le modèle doit rester au-dessus d'un niveau convenu, sinon la CI est rouge ;
  - les tests de direction : plus de vibration ne doit jamais faire baisser le risque ;
  - les tests d'invariance : ce qui ne doit rien changer ne change rien.
"""
import joblib
import pandas as pd
import pytest

from maintai.config import FEATURES, get_settings
from maintai.evaluation import matrice_confusion, metriques

NORMAL = {"temperature_c": 60.0, "vibration_mm_s": 3.0, "load_pct": 60.0, "runtime_hours": 10000}
HAUSSES = {"temperature_c": 10, "vibration_mm_s": 2, "load_pct": 20, "runtime_hours": 5000}


@pytest.fixture
def model(trained_model):
    return joblib.load(trained_model / "models" / "model.joblib")


def proba(model, releve: dict) -> float:
    return float(model.predict_proba(pd.DataFrame([releve])[FEATURES])[0, 1])


def test_qualite_minimale_au_seuil_choisi(model, trained_model):
    from maintai.data import load_data, split

    _, X_test, _, y_test = split(load_data(trained_model / "sensors.csv"))
    p = model.predict_proba(X_test)[:, 1]
    m = metriques(matrice_confusion(list(y_test), list(p), get_settings().threshold))
    assert m["rappel"] >= 0.85        # au plus 15 % des pannes ratées (ADR 009)
    assert m["precision"] >= 0.45     # au moins une alerte sur deux est une vraie panne, à peu près



@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    assert proba(model, dict(reversed(NORMAL.items()))) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    use = {"temperature_c": 85, "vibration_mm_s": 9, "load_pct": 95, "runtime_hours": 19000}
    assert proba(model, use) >= get_settings().threshold
```

### Classement des fichiers de tests

| Niveau | Fichiers de tests/ |
|---|---|
| Données | test_data.py |
| Modèle et suivi | test_train.py, test_evaluation.py, test_explain.py, test_comportement.py, test_tracking.py, test_monitoring.py |
| API | test_api.py, test_security.py, test_explain_api.py, test_assistant_api.py, test_monitoring.py, test_securite_rag.py |
| Client et interface | test_client.py, test_cli.py, test_ui.py |
| RAG et LLM | test_rag.py, test_answer.py, test_llm.py, test_assistant_api.py, test_securite_rag.py |
| Livraison | test_package.py, test_docker.py, test_ci.py, test_model_card.py |

La fiche du modèle figure dans `docs/model_card.md`. La version du code et celle de la fiche sont 1.0.0.

## 5. Décision · ADR 009

Nous retenons le seuil de 0,15 dans `maintai/config.py`. L’ADR 009 détaille le calcul. La moitié des 238 alertes sont de fausses alertes. Il faudra vérifier que l’équipe peut absorber ce volume et suivre les 17 pannes manquées.

## 6. Questions de compréhension

**1. Le modèle est-il utile malgré la même exactitude que la référence ?**

Oui. Les deux méthodes classent 864 relevés correctement. La référence manque les 136 pannes, pour 1 360 000 DH. MaintAI en détecte 119 et produit 119 fausses alertes. Le coût diminue de 1 011 500 DH selon les hypothèses du TP.

**2. Pourquoi écarter 0,50 ?**

À 0,50, les 58 pannes manquées et les 28 fausses alertes coûtent 622 000 DH. À 0,15, les contrôles supplémentaires permettent de détecter 41 pannes de plus et d’économiser 273 500 DH. Le milieu de l’intervalle ignore l’écart entre les coûts.

**3. Pourquoi la même décomposition ne fonctionne-t-elle pas pour une forêt aléatoire ?**

Chaque arbre suit des branches selon des seuils. L’effet de la température peut dépendre de la vibration et changer d’une feuille à l’autre. La forêt moyenne les probabilités des arbres et ne possède pas de coefficient fixe par variable. Une méthode comme TreeSHAP peut expliquer ces interactions.

**4. Que vérifier si un test de comportement échoue après réentraînement ?**

Le code peut encore fonctionner alors que les données ou les paramètres appris ont changé. Je comparerais les deux entraînements sur les mêmes relevés, puis les distributions, les étiquettes, le prétraitement et le seuil. Je conserverais la version précédente jusqu’à identification de la régression.

## 7. Vérification et livraison Git

Ruff valide le code et les tests. La vérification locale utilise une copie dans TP/TP10 avec le workflow fourni à la racine.

Le dossier de travail se trouve sur la branche `main` du dépôt parent. Aucun commit, aucune pull request, aucun tag ni aucune image GHCR n’ont été publiés pour ce rendu. La CI distante reste à vérifier.

## 8. Point à approfondir

Le coût de 348 500 DH est mesuré sur les données ayant servi à choisir le seuil. Pour estimer le gain réel, je réserverais une période indépendante et je vérifierais la calibration des probabilités ainsi que le nombre de contrôles réalisables par poste.
