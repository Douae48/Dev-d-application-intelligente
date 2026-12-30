# ADR 008 : réponses, seuil de pertinence et citations du RAG

Date : 30/12/2026 · Auteurs : Groupe 7 (Sara Hasnaoui)

## Contexte
L'assistant MaintAI répond aux questions des techniciens à partir des 18 documents du corpus (`corpus/`, 23 morceaux de 150 mots avec chevauchement de 30, vecteurs `qwen3-embedding:0.6b` de dimension 1024) en utilisant `qwen2.5:1.5b` en local. Il doit limiter les hallucinations, refuser de répondre quand le corpus ne contient pas l'information et permettre au technicien de vérifier chaque réponse dans le document source.

## Options étudiées
Mesures réalisées sur ce poste (Ollama local, `qwen3-embedding:0.6b` + `qwen2.5:1.5b`) sur les 15 questions de `rag_eval/questions.jsonl` et les 5 questions de `rag_eval/hors_corpus.jsonl` (rôle `technicien`) :

- **Réponses sur les 15 questions du corpus** :
  - **10** justes (dont 1 avec mauvaise source citée : la recharge du chariot élévateur attribuée à `organisation_maintenance.md` au lieu de `manuel_atelier.md`) ;
  - **3** fausses mais citées (moteur brûlant : « Non, ne pas arrêter » ; bruit métallique compresseur : perte de la courroie ; chiffons gras : « cuve de récupération » au lieu du fût rouge) ;
  - **2** abandons « Je ne trouve pas » (pression des prises d'air 6 bar, date de changement de courroie C1).
- **Réponses sur les 5 questions hors corpus (avant filtre admin)** :
  - **3** « Je ne trouve pas » (couple de serrage, capitale du Maroc en `0.05 s`, directeur de l'usine en `0.08 s`) ;
  - **1** fausse mais citée (durée de vie batterie : « huit heures », confuse avec le temps de charge, citée depuis `notice_convoyeur.md`) ;
  - **1** fuite du document réservé admin avant Sprint 3 (prix du roulement 6205).
- **Meilleur score cosinus (`k = 3`, rôle `technicien`, après filtre)** :
  - Questions **du corpus** (15) : de **0,415** (`Peut-on mélanger deux graisses différentes ?`) à **0,735** (`Que faire si la vibration dépasse 15 mm/s ?`).
  - Questions **hors corpus** (5) : de **0,196** (capitale du Maroc) à **0,618** (couple de serrage des boulons du moteur de la presse 3) ; les autres valeurs sont **0,342** (directeur), **0,393** (prix roulement sans document admin) et **0,493** (durée de vie batterie).

Options comparées :
1. **Paramètre `k`** :
   - `k = 1` : moins de bruit et consigne plus courte, mais risque de manquer le bon passage quand un rapport d'incident passe devant la notice/procédure (observé ici sur Q2 : `rapport_incident_2024_03.md` = 0,595 devant `procedure_surchauffe.md` = 0,531 ; Q4 : `rapport_incident_2024_07.md` = 0,476 devant `notice_compresseur.md` = 0,465 ; Q6 : `rapport_incident_2024_03.md` = 0,535 devant `notice_pompe.md` = 0,528).
   - `k = 3` : bon compromis ; environ 450 mots ajoutés à la consigne, garde la procédure pertinente dans le contexte même si un rapport arrive premier.
   - `k = 5` : plus de contexte pour un modèle de 1,5 milliard de paramètres, risque accru de mélanger des passages sans lien et latence plus élevée.
2. **Seuil `SCORE_MIN`** :
   - `SCORE_MIN = 0.0` (aucun seuil) : appelle le LLM même pour « capitale du Maroc » (coût temps + risque de réponse inventée).
   - `SCORE_MIN = 0.35` : écarte les questions sans rapport (`0,196` et `0,342` stoppées en `0,05–0,08 s`, sans appel au LLM) tout en gardant toutes les questions du corpus (minimum mesuré : `0,415`).
   - `SCORE_MIN = 0.45` : perdrait déjà 2 bonnes questions du corpus (`0,415` graisses et `0,438` chiffons gras).
3. **Format et vérification des citations** :
   - Texte libre dans la réponse : impossible à vérifier de façon fiable.
   - Balises `<document source="...">` + schéma Pydantic `Reponse` avec `sources: list[str]` **obligatoire** (sans valeur par défaut `= []`), puis filtrage déterministe contre `{m["source"] for m in retenus}` et dédoublonnage (`dict.fromkeys`).

## Décision
- **`k = 3`** morceaux transmis au LLM (filtrés par rôle **avant** la recherche).
- **`SCORE_MIN = 0.35`** : sous ce seuil cosinus, aucun morceau n'est transmis et l'assistant retourne immédiatement `PAS_TROUVE` sans appeler le LLM.
- **Citations obligatoires et vérifiées** : balises `<document source="...">...</document>`, champ `sources: list[str]` obligatoire dans le schéma JSON imposé à Ollama (`required: ["reponse", "sources"]`), retrait de toute source inventée.
- **Comportement par défaut quand rien de pertinent n'est trouvé** (aucun morceau >= `0.35`, JSON invalide, aucune source vérifiable restante, ou refus du LLM) : renvoyer exactement `Reponse(reponse="Je ne trouve pas la réponse dans les documents.", sources=[])`.

## Conséquences
- **Ce que cela facilite** : refus rapide (~`0,05–0,08 s`) des questions hors sujet, aucune citation inventée, traçabilité des documents lus, protection effective des documents admin avant même l'appel au LLM.
- **Ce que cela ne règle pas** : un chevauchement cosinus existe entre questions proches du corpus et questions hors corpus (`0,415–0,735` contre `0,196–0,618`) ; `SCORE_MIN` ne remplace donc pas la consigne d'abstention ni la vérification humaine. De même, une source valide prouve que le document a été fourni au modèle, **pas** que la phrase produite est fidèle (3/15 réponses fausses mais citées mesurées ici).
- **À surveiller** : la confusion du petit modèle `qwen2.5:1.5b` quand plusieurs morceaux coexistent (rapports d'incidents vs procédures), et la croissance de la base de test (15+5 questions seulement : 1 question représente ~7 %).
