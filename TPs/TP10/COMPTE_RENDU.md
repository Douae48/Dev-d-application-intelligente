# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** (à compléter)  ·  **Membres :** (à compléter)  ·  **Date :** 30/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
27 failed, 106 passed, 4 warnings in 10.41s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Il sera **plus bas** que `0,3` (autour de `0,13` en théorie : `1 500 / (1 500 + 10 000) ≈ 0,130`). Une panne ratée coûte environ `6,7` fois plus cher qu'une fausse alerte : pour minimiser le coût total, il vaut mieux déclencher davantage d'alertes (baisser le seuil) afin de rater moins de pannes.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1
        elif alerte and y == 0:
            fp += 1
        elif not alerte and y == 1:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if (vp + fn) > 0 else 0.0
    precision = vp / (vp + fp) if (vp + fp) > 0 else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if (rappel + precision) > 0 else 0.0
    return {
        "rappel": round(rappel, 3),
        "precision": round(precision, 3),
        "f1": round(f1, 3),
    }


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` :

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

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Parce que le F1 traite les faux négatifs et les faux positifs de façon **symétrique**, comme s'ils coûtaient le même prix. Or, ici, une panne ratée (10 000 DH) coûte beaucoup plus cher qu'une fausse alerte (1 500 DH). Le seuil `0,35` laisse passer `38` pannes pour éviter des fausses alertes, ce qui coûte **111 000 DH** de plus que le seuil `0,15` (qui ne rate que `17` pannes).

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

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

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Oui, les deux méthodes donnent exactement le même ordre : **`vibration_mm_s` > `temperature_c` > `load_pct` > `runtime_hours`**. Cela correspond à la prédiction faite à partir des lois et poids de `maintai/dataset.py` (contribution approximative d'un écart-type : vibration `0,6 × √2 × 1,5 ≈ 1,27`, température `0,08 × 10 = 0,80`, charge `0,03 × 80/√12 ≈ 0,69`, heures `0,00008 × 20000/√12 ≈ 0,46`).

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    coefs = model.named_steps["clf"].coef_[0]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, coefs)}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    scale = model.named_steps["scale"]
    clf = model.named_steps["clf"]
    z = scale.transform(pd.DataFrame([releve])[FEATURES])[0]
    coefs = clf.coef_[0]
    brutes = {f: float(c * zi) for f, c, zi in zip(FEATURES, coefs, z)}
    base = float(clf.intercept_[0])
    logit = base + sum(brutes.values())
    probabilite = 1.0 / (1.0 + math.exp(-logit))
    triees = {f: round(v, 3) for f, v in sorted(brutes.items(), key=lambda kv: abs(kv[1]), reverse=True)}
    return {
        "base": round(base, 3),
        "contributions": triees,
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(
        probabilite=e["probabilite"],
        base=e["base"],
        contributions=e["contributions"],
    )
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```json
POST /v1/explain
Relevé : {"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}
Réponse (200 OK) :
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

« Cette machine présente un risque de panne estimé à 95,5 %, principalement tiré vers le haut par sa vibration élevée (6,1 mm/s, premier facteur du score), suivie de sa température (72,5 °C), de sa charge (85 %) et de son ancienneté (15 000 h) : il faut l'inspecter en priorité, en gardant à l'esprit que cela décrit le score du modèle et non la cause physique certaine. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    hausse = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, hausse) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_assistant_api.py`, `test_explain_api.py` |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_ui.py`, `test_cli.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : **oui** (`133 passed`, `ruff check maintai tests ui` : `All checks passed!`).

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

(À compléter après intégration dans le dépôt Git du groupe, fusion de la PR `tp10 -> main` et `git tag v1.0.0 && git push --tags`.)

## 5. Décision : l'ADR 009 « le seuil par le coût »

Fichier créé : `docs/adr/009-seuil-par-le-cout.md` (copié à partir de `docs/adr/000-modele.md`).
- **Coûts retenus** : `10 000 DH` par panne ratée (FN), `1 500 DH` par fausse alerte (FP).
- **Seuil choisi** : `0,15` (proche du seuil théorique `0,130`).
- **Coût mesuré (1 000 relevés)** : `348 500 DH` (contre `433 000 DH` à `0,30` et `459 500 DH` à `0,35`).
- **Changement pour l'atelier** : `238` alertes pour `1 000` relevés (`119` VP + `119` FP, soit ~1 alerte sur 2 pertinente), et seulement `17` pannes ratées (contre `34` au seuil `0,30`).

## 6. Questions de compréhension

1. **Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**
   Non. Comme les pannes sont rares (`13,6 %`), prédire toujours « pas de panne » donne mécaniquement `86,4 %` d'exactitude mais un **rappel de 0,0** (toutes les pannes sont ratées : `1 360 000 DH` de coût pour `1 000` relevés). Au seuil `0,15`, MaintAI détecte **`87,5 %` des pannes** (`119/136`) et ramène le coût à **`348 500 DH`**.

2. **Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**
   Sur le jeu de test (`1 000` relevés), le seuil `0,50` ne détecte que `78` pannes sur `136` (rappel `0,574`), laisse passer `58` pannes (FN) et génère `28` fausses alertes (FP), soit un coût de **`622 000 DH`**. C'est **`273 500 DH` plus cher** que le seuil `0,15` (`348 500 DH`). Le seuil `0,5` n'est optimal que si les deux erreurs ont exactement le même coût.

3. **Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**
   Parce qu'une forêt aléatoire n'est pas additive/linéaire en les variables standardisées : elle combine des arbres de décision non linéaires (seuils successifs et interactions entre variables) et n'a ni intercept ni coefficients linéaires uniques. Pour l'expliquer localement, on doit recourir à des méthodes dédiées (par exemple TreeSHAP).

4. **Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**
   Le code fonctionne correctement techniquement (pas de bug de syntaxe ni de contrat d'API), mais le **comportement appris par le modèle a régressé** : par exemple, les nouvelles données sont biaisées ou bruitées, une dérive ou un changement d'hyperparamètres a dégradé le rappel/la précision sous le plancher (`0,85` / `0,45`), inversé le signe d'une relation attendue (test de direction), ou empêché d'alerter une machine très usée.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

Ce workspace (`/Users/novus/Downloads/maintai-starter-tp10`) n'est pas un dépôt Git (`.git` absent). Une fois le contenu copié dans `TP/TP10` (et `.github/workflows/ci.yml` déplacé à la racine du dépôt) :
- créer la branche `tp10`, committer et pousser ;
- ouvrir la PR `tp10 -> main`, vérifier la CI verte, relire et fusionner ;
- créer et pousser le tag : `git tag v1.0.0 && git push --tags` (publie `ghcr.io/<compte>/maintai:v1.0.0`).

## 8. Ce qui reste flou

(À compléter personnellement avant la soutenance — séance 13.)
