# ADR 009 : Choisir le seuil d'alerte par le coût

Date : 30/12/2026 · Auteurs : Équipe MaintAI (à compléter)

## Contexte
Le chef d'atelier constate trop de pannes imprévues avec le seuil précédent (`0,30`). Pour décider quand alerter, les deux types d'erreurs n'ont pas le même prix : une panne ratée (faux négatif) coûte **10 000 DH** tandis qu'une fausse alerte / inspection inutile (faux positif) coûte **1 500 DH**.

## Options étudiées
Mesures sur le jeu de test (1 000 relevés, dont 136 pannes réelles) :

1. **Seuil 0,30 (avant)** :
   - Rappel : `0,750` (102 VP, 34 FN) · Précision : `0,622` (62 FP) · F1 : `0,680` · Alertes totales : 164
   - Coût : `34 × 10 000 + 62 × 1 500 = 433 000 DH`
   - Avantage : moins de fausses alertes à vérifier.
   - Inconvénient : 34 pannes ratées sur 136 (25 %), soit 84 500 DH plus cher que l'optimum.
2. **Seuil du meilleur F1 (0,35)** :
   - Rappel : `0,721` (98 VP, 38 FN) · Précision : `0,649` (53 FP) · F1 : `0,683` · Alertes totales : 151
   - Coût : `38 × 10 000 + 53 × 1 500 = 459 500 DH`
   - Avantage : meilleur équilibre statistique symétrique entre rappel et précision.
   - Inconvénient : le F1 traite faux positifs et faux négatifs comme s'ils coûtaient pareil ; il coûte 111 000 DH de plus que le seuil 0,15 et laisse passer 38 pannes (28 %).
3. **Seuil le moins cher (0,15)** :
   - Rappel : `0,875` (119 VP, 17 FN) · Précision : `0,500` (119 FP) · F1 : `0,636` · Alertes totales : 238
   - Coût : `17 × 10 000 + 119 × 1 500 = 348 500 DH`
   - Cohérence théorique : le seuil théorique `1 500 / (1 500 + 10 000) = 0,130` est très proche de `0,15`.
   - Avantage : divise par deux le nombre de pannes ratées (de 34 à 17) et minimise le coût total.
   - Inconvénient : augmente le nombre total d'alertes (de 164 à 238 pour 1 000 relevés), dont la moitié sont de fausses alertes (119 FP).

## Décision
Retenir le seuil **`0,15`** comme valeur par défaut de `MAINTAI_THRESHOLD` dans `maintai/config.py`. C'est le seuil mesuré de plus faible coût (`348 500 DH` pour 1 000 relevés), cohérent avec le seuil théorique (`0,130`).

## Conséquences
- **Pour l'atelier** : pour 1 000 relevés, l'équipe reçoit **238 alertes** (+74 par rapport au seuil 0,30) et environ **1 alerte sur 2** est une vraie panne (précision `0,500`). En contrepartie, **17 pannes** seulement passent entre les mailles (rappel `0,875`), contre 34 auparavant.
- **Économie estimée** : **84 500 DH** économisés pour 1 000 relevés par rapport à 0,30, et **111 000 DH** par rapport au seuil du meilleur F1 (0,35).
- **À surveiller** : la charge de vérification de l'atelier (si les techniciens ignorent les alertes par fatigue) et toute évolution des coûts métiers (un changement de prix d'une panne ou d'une inspection impose de relancer `python -m maintai.evaluation`).
- **Garde-fou CI** : `tests/test_comportement.py` vérifie que le modèle conserve un rappel >= `0,85` et une précision >= `0,45` au seuil choisi.
