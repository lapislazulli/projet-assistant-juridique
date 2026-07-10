# Assistant Code du travail

### Système RAG de questions-réponses sur le droit du travail français

Répond en langage naturel aux questions sur le Code du travail, cite systématiquement les articles sur lesquels il s'appuie, et refuse honnêtement de répondre quand l'information n'est pas dans sa base.


---

## Overview

| | |
|---|---|
| Corpus | 64 articles en vigueur, récupérés via l'API officielle Légifrance (Option A) |
| Thèmes couverts | 8 (durée du travail, congés, CDI/CDD, licenciement, rupture conventionnelle, SMIC, harcèlement, CSE) |
| Chunking | 1 article = 1 chunk, texte enrichi avec numéro + section |
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` (multilingue, 384 dimensions) |
| Base vectorielle | ChromaDB, persistée sur disque |
| LLM | Groq — Llama 3.1 8B Instant (température 0.1) |
| Améliorations Jalon 6 | Recherche hybride (vectorielle + lookup par n° article), score de confiance calibré |
| Avertissement juridique | Garanti côté code dans 100% des réponses |

---

## Architecture générale

Le pipeline suit le schéma classique RAG en deux phases distinctes :

```
┌───────────────── INDEXATION (exécutée une seule fois) ─────────────────┐
│                                                                         │
│   API Légifrance         Loader              Indexer                    │
│   (OAuth2 PISTE)  ──▶  (nettoyage HTML,  ──▶  (embedding          ──▶ │ ChromaDB
│   fetch_corpus.py        normalisation,        multilingue,            │ (disque)
│                          enrichissement)       métadonnées)            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘

┌───────────────── INTERROGATION (à chaque question) ────────────────────┐
│                                                                         │
│   Question       Retriever            Generator           Réponse      │
│   utilisateur ──▶ (embedding      ──▶  (prompt strict ──▶  + citations │
│                    + cosine search      + contexte          + sources   │
│                    + hybride si n°      numéroté            + scores    │
│                    article détecté)     + Groq LLM)         + avertis.) │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

Le retrieval vectoriel renvoie toujours un top-k : le **seuil de confiance** (calibré à 0.04) filtre les cas où aucun chunk n'est pertinent, évitant de générer des réponses à partir d'articles sans rapport avec la question.

---

## Constitution du corpus — Option A (API Légifrance)

Nous avons choisi l'**Option A** du sujet : récupération directe des articles via l'API officielle Légifrance, hébergée sur la plateforme PISTE (https://piste.gouv.fr).

### Fonctionnement du client API (`src/legifrance_client.py`)

1. **Authentification OAuth2** (flow `client_credentials`) : le `client_id` et le `client_secret` sont échangés contre un token Bearer valable 1 heure auprès du serveur `oauth.piste.gouv.fr`.

2. **Recherche par numéro d'article** : l'endpoint `POST /search` avec le fond `CODE_DATE` et le filtre `NUM_ARTICLE` en recherche exacte retourne l'identifiant interne LEGIARTI de l'article.

3. **Récupération du texte complet** : `POST /consult/getArticle` retourne le texte intégral, le numéro, la section parente et les dates de validité.

4. **Renouvellement automatique du token** : le client vérifie l'expiration avant chaque requête et redemande un token si nécessaire (marge de 60 secondes avant expiration).

### Corpus obtenu

| Thème | Nb articles | Exemples d'articles |
|-------|:-----------:|---------------------|
| Durée du travail et heures supplémentaires | 9 | L3121-1, L3121-27, L3121-30, L3121-33 |
| Congés payés | 9 | L3141-1, L3141-3, L3141-22, L3141-26 |
| Contrat de travail (CDI, CDD) | 11 | L1221-1, L1221-2, L1242-2, L1243-8 |
| Licenciement | 10 | L1232-1, L1232-2, L1233-3, L1234-9 |
| Rupture conventionnelle | 7 | L1237-11, L1237-13, L1237-14, L1237-16 |
| Salaire minimum (SMIC) | 6 | L3231-2, L3231-5, L3231-6, L3232-1 |
| Harcèlement et discrimination | 7 | L1152-1, L1153-1, L1132-1, L1155-2 |
| Représentation du personnel | 5 | L2311-1, L2312-5, L2312-8, L2314-1 |
| **Total** | **64** | **8 thèmes, bien au-delà du minimum de 5** |

Chaque entrée du corpus porte les champs :

| Champ | Description |
|-------|-------------|
| `article` | Numéro officiel (ex: L3121-27) |
| `titre` | Section parente dans le Code (ex: "Sous-section 1 : Ordre public.") |
| `section` | Thème de regroupement (ex: "Durée du travail et heures supplémentaires") |
| `texte` | Texte intégral nettoyé de l'article |

---

## Choix techniques justifiés

| Composant | Choix | Pourquoi |
|-----------|-------|----------|
| Source corpus | API Légifrance (PISTE) | Option A du sujet — la plus valorisée. Données officielles, à jour, texte brut propre. |
| Auth API | OAuth2 `client_credentials` | Protocole standard pour les API machine-to-machine. Token renouvelé automatiquement. |
| Modèle d'embedding | `paraphrase-multilingual-MiniLM-L12-v2` | Multilingue, performant en français, léger (471 Mo), rapide sur CPU. Testé vs `all-MiniLM-L6-v2` (anglophone, mauvais en français). |
| Base vectorielle | ChromaDB `PersistentClient` | Persistance native, API simple, métadonnées intégrées aux chunks. Pas de serveur à lancer. |
| LLM | Groq — Llama 3.1 8B Instant | API gratuite, latence très faible (~500ms), bonne qualité en français pour des réponses factuelles. |
| Température | 0.1 | Minimise la variabilité et les hallucinations. On veut des réponses factuelles, pas créatives. |
| Chunking | 1 article = 1 chunk | L'article est l'unité naturelle de citation du droit. Court, dense, sémantiquement autonome. |
| Frameworks RAG | Aucun | Ni LangChain ni LlamaIndex. Chaque brique implémentée à la main (exigence du sujet). |

---

## Questions de réflexion

### Q1 — Granularité du chunking

**Approche retenue : 1 article = 1 chunk**, avec enrichissement du texte embeddé.

| Approche | Avantages | Inconvénients |
|----------|-----------|---------------|
| Par article (retenue) | Traçabilité parfaite (1 chunk = 1 article citable), pas de coupure en plein raisonnement, taille naturellement adaptée à l'embedding | Certains articles très courts manquent de contexte seuls, renvois inter-articles non capturés |
| Par section | Plus de contexte thématique, articles liés regroupés | Chunks trop longs (perte de précision embedding), impossible de citer un article précis, taille hétérogène |
| Hybride (retenue partiellement) | Combine les deux | Complexité accrue |

**Notre compromis** : granularité par article, mais le texte envoyé à l'embedding est enrichi avec le numéro d'article et la section thématique en préfixe :
```
"Article L3121-27 - Durée du travail et heures supplémentaires : La durée légale de travail effectif..."
```
Cela donne au modèle d'embedding le contexte sémantique de la section sans fusionner les articles. La précision de citation est préservée, le contexte thématique est injecté.

### Q2 — Traçabilité

Le numéro d'article est stocké à **trois niveaux** pour une traçabilité maximale :

| Niveau | Où | Pourquoi |
|--------|-----|----------|
| Texte embeddé | Préfixe `"Article L3121-27 - ..."` | La recherche sémantique retrouve l'article si l'utilisateur cite un numéro |
| Métadonnées ChromaDB | Champ `article` | Affichage des sources côté interface, indépendamment de ce que le LLM génère |
| Contexte LLM | Format numéroté `[1] Article L3121-27 (Section) : texte...` | Le LLM voit explicitement le numéro et peut le recopier dans sa réponse |

**Garantie contre l'invention** : le prompt interdit au LLM de citer un article qui n'est pas dans le contexte fourni. En complément, les sources affichées à l'utilisateur viennent des métadonnées ChromaDB (pas du texte généré par le LLM) — c'est une double vérification technique.

### Q3 — Fraîcheur

Le système gère l'obsolescence à trois niveaux :

1. **Date du corpus affichée** : la variable `CORPUS_DATE` est montrée dès le lancement et rappelée dans le prompt système ("Le droit évolue : les informations peuvent ne plus être à jour").

2. **Avertissement juridique** : présent dans chaque réponse, il oriente systématiquement vers un professionnel.

3. **Piste d'amélioration** : l'API Légifrance expose un champ `dateDebut` par article. On pourrait stocker cette date en métadonnée et afficher "en vigueur depuis le..." pour chaque source, ou alerter sur les articles anciens.

**Limite assumée** : le corpus est un instantané figé. Pas de mécanisme de mise à jour incrémentale automatique (relancer `fetch_corpus.py` + `indexer.py` si besoin).

### Q4 — Réponses conditionnelles

Beaucoup de règles dépendent de facteurs non présents dans la question :
- Taille de l'entreprise (seuils à 11, 50 salariés)
- Convention collective applicable
- Ancienneté du salarié
- Type de contrat

**Stratégie retenue** : le prompt instruit le LLM à donner la **règle générale du Code** avec les conditions explicites, puis à signaler clairement quand la réponse varie selon la situation. Pas de question de clarification interactive (trop complexe pour un v1), mais le LLM est instruit à orienter vers un professionnel dans les cas ambigus.

Exemple de comportement attendu :
> « La durée du préavis est d'un mois pour une ancienneté de 6 mois à 2 ans, et de deux mois au-delà (article L1234-1). Attention : votre convention collective peut prévoir des durées différentes. »

### Q5 — La frontière du conseil juridique

| Type de question | Exemple | Traitement |
|------------------|---------|------------|
| Factuelle | « Combien de jours de congés par an ? » | Réponse directe, article cité |
| Interprétation personnelle | « Mon licenciement est-il abusif ? » | Rappel que seul un professionnel peut qualifier la situation, exposition des règles générales (L1232-1), orientation vers un avocat |

L'avertissement est **doublement garanti** :
- Demandé dans le prompt système
- Ajouté par le code (`generator.py`) après chaque réponse du LLM, même si le modèle l'omet

C'est la réponse à la question du sujet : "où cette garantie est-elle la plus fiable ?" — **dans le code**, car un LLM peut toujours dévier d'une instruction, mais le code est déterministe.

---

## Améliorations implémentées (Jalon 6)

### 1. Recherche hybride (vectorielle + lookup par numéro d'article)

Les questions comme « que dit L3121-1 ? » sont courantes en droit mais posent problème au retrieval purement vectoriel : l'embedding d'un numéro d'article seul a peu de sens sémantique.

**Solution implémentée** (`src/retriever.py`) :
1. Détection par regex du motif `[LRD]\d{4}-\d+` dans la question
2. Recherche vectorielle classique (top-k)
3. Si l'article mentionné n'est pas dans les résultats, lookup direct par ID dans ChromaDB
4. Insertion en tête des résultats avec un score de 1.0

Résultat : « que dit L3121-1 ? » retourne systématiquement l'article L3121-1, même si l'embedding seul ne le trouvait pas.

### 2. Score de confiance avec seuil calibré

Le retrieval vectoriel renvoie toujours un top-k, même pour des questions hors corpus. Sans garde-fou, une question sur la TVA déclencherait une génération à partir d'articles non pertinents.

**Solution** : les distances L2 retournées par ChromaDB sont normalisées en score de similarité via `1/(1+distance)`. Si le meilleur score du top-k est inférieur au seuil **0.04**, le système refuse de répondre :

> « Je ne trouve pas d'information suffisamment pertinente dans ma base pour répondre à cette question. »

**Calibration empirique** :
- Questions pertinentes (durée du travail, congés, licenciement...) : scores entre 0.07 et 0.12
- Questions hors corpus (TVA, droit pénal, géographie...) : scores sous 0.04

---

## Installation

### Prérequis
- Python 3.9+
- Compte PISTE avec accès API Légifrance (https://piste.gouv.fr)
- Clé API Groq gratuite (https://console.groq.com)

### Mise en place

```bash
git clone <url-du-depot>
cd assistant-code-travail

python3 -m venv venv
source venv/bin/activate        # Linux/Mac

pip install -r requirements.txt

cp .env.example .env
# Renseigner GROQ_API_KEY, LEGIFRANCE_CLIENT_ID, LEGIFRANCE_CLIENT_SECRET
```

### Lancement

```bash
# 1. Récupérer le corpus (Option A — API Légifrance)
python3 fetch_corpus.py

# 2. Indexer (une seule fois)
python3 indexer.py

# 3. Lancer l'assistant
python3 main.py
```

Au prochain lancement, seule l'étape 3 est nécessaire — la base est rechargée depuis le disque sans réindexation.

---

## Workflow Git

Le projet suit le workflow Scribe (main / dev / feature branches, pull requests) :

```
main ◄── dev ◄── feature/jalon1-corpus
                  feature/jalon2-indexation
                  feature/jalon3-retrieval
                  feature/jalon4-generation
                  feature/jalon5-interface
                  feature/jalon6-ameliorations
                  feature/option-a-legifrance-api
```

| Pratique | Détail |
|----------|--------|
| Branches | Une branche feature par jalon, merge `--no-ff` dans dev puis main |
| Tags | `v1.0.0` (pipeline complet), `v1.1.0` (améliorations), `v1.2.0` (API Légifrance) |
| Secrets | Aucun dans l'historique Git. `.env` dans `.gitignore`, `.env.example` fourni |
| Commits | Messages conventionnels (`feat`, `fix`, `docs`) |

---

## Structure du projet

```
assistant-code-travail/
├── corpus/
│   └── code_travail.json        # 64 articles (source : API Légifrance)
├── data/
│   └── chroma_db/               # Base vectorielle persistée (généré)
├── src/
│   ├── config.py                # Configuration centralisée
│   ├── legifrance_client.py     # Client OAuth2 + endpoints API Légifrance
│   ├── loader.py                # Chargement et nettoyage du corpus JSON
│   ├── indexer.py               # Embedding + persistance ChromaDB
│   ├── retriever.py             # Recherche vectorielle + hybride
│   ├── generator.py             # Prompt système + appel LLM Groq
│   └── rag.py                   # Pipeline RAG (assemble retriever + generator)
├── fetch_corpus.py              # Récupération corpus via API Légifrance
├── indexer.py                   # Point d'entrée indexation
├── main.py                      # Interface CLI interactive
├── requirements.txt
├── .env.example
├── .gitignore
├── COMPTE_RENDU.md
└── README.md
```

---

## Dépendances

| Package | Rôle |
|---------|------|
| `sentence-transformers` | Modèle d'embedding multilingue |
| `chromadb` | Base vectorielle persistante |
| `groq` | Client API pour le LLM |
| `python-dotenv` | Variables d'environnement depuis `.env` |
| `numpy` | Opérations numériques (embeddings) |
| `requests` | Appels HTTP vers l'API Légifrance |

**Aucun framework RAG** (LangChain, LlamaIndex) n'est utilisé. Chaque brique est implémentée manuellement.

---

## Limites connues

- **Taille du corpus** : 64 articles couvrent les thèmes prioritaires mais pas l'intégralité du Code du travail (~4000 articles en partie législative). Le script `fetch_corpus.py` est extensible à plus d'articles.
- **Pas de mise à jour incrémentale** : modifier le corpus nécessite de relancer `fetch_corpus.py` + `indexer.py`.
- **Pas d'historique de conversation** : chaque question est traitée indépendamment (pas de suivi du type "et pour un CDD ?").
- **Embedding seul** : le retrieval purement vectoriel peut rater des articles si la formulation est très éloignée du texte de loi. La recherche hybride atténue ce problème pour les cas où un numéro d'article est mentionné.

---

## Avertissement juridique

> Cet assistant ne fournit pas de conseil juridique. Consultez un avocat ou l'inspection du travail pour votre situation personnelle.
