# ADR 008 — Réponses et citations

**30/12/2026 · Kouchih Douae · Groupe 7 · Décision retenue pour MaintAI**

## Contexte

L’assistant doit trouver un passage utile sans révéler le contrat réservé à l’administrateur. Une réponse technique erronée peut paraître convaincante quand elle cite une notice réelle.

J’ai utilisé 18 documents, 23 passages de 150 mots au maximum, un chevauchement de 30 mots et les vecteurs de `qwen3-embedding:0.6b`. Pour chaque question du jeu de référence, un succès exige à la fois le bon fichier et le texte attendu dans un même passage autorisé. La dernière colonne compte les questions hors corpus pour lesquelles au moins un passage atteint le seuil.

## Options étudiées

| Passages k | Seuil | Succès sur 15 | Questions hors corpus transmises sur 5 |
|---:|---:|---:|---:|
| 1 | 0,35 | 10 | 3 |
| **3** | **0,35** | **13** | **3** |
| 5 | 0,35 | 14 | 3 |
| 3 | 0,45 | 12 | 2 |
| 3 | 0,55 | 7 | 1 |
| 3 | 0,65 | 1 | 0 |

Les cosinus maximaux hors corpus sont de 0,616 pour le couple de serrage, 0,394 pour le prix demandé par le technicien, 0,198 pour la capitale, 0,488 pour la batterie et 0,341 pour le directeur. Le vocabulaire de la presse suffit à rapprocher une question de la notice même quand celle-ci ne précise aucun couple de serrage.

## Décision

Je retiens **k = 3 et SCORE_MIN = 0,35**. Passer d’un à trois passages récupère trois réponses de référence supplémentaires. Passer de trois à cinq n’en récupère qu’une de plus et peut ajouter 300 mots de contexte. Élever le seuil à 0,45 élimine un appel hors corpus, mais perd aussi un passage attendu.

Le rôle provient de la clé API. La recherche masque les passages interdits avant le classement. Le modèle reçoit les passages autorisés entre balises et produit un objet JSON avec deux champs obligatoires, `reponse` et `sources`. Les citations sont des noms de fichiers présents dans le contexte, sans doublons, dans l’ordre de citation.

Sans passage admissible, aucun appel au modèle n’est effectué. Si le JSON est invalide, si le texte est vide, si le modèle s’abstient ou si aucune citation ne survit, le service retourne la même réponse.

```json
{"reponse":"Je ne trouve pas la réponse dans les documents.","sources":[]}
```

## Conséquences

Sur les cinq questions hors corpus, deux ont été bloquées avant génération et les trois autres ont abouti à une abstention. Sur les trois questions métier examinées, la vidange est correcte, la réponse sur les vibrations est incomplète et la surchauffe donne lieu à une abstention. La vérification des noms ne détecte pas l’omission du délai d’arrêt. Il faudra donc suivre séparément la recherche, les refus et la fidélité des affirmations lors d’un changement de modèle ou de corpus.

