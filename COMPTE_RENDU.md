# Compte rendu — Assistant Code du travail

## Difficultés rencontrées

### Constitution du corpus (API Légifrance)
On a choisi l'option A (API Légifrance via PISTE). L'inscription sur developer.aife.economie.gouv.fr a pris quelques jours pour l'approbation. L'authentification OAuth2 client_credentials est standard mais il faut penser à renouveler le token (expire après 1h). La difficulté principale a été de mapper les numéros d'articles (L3121-27) vers les identifiants internes LEGIARTI — on utilise l'endpoint `/search` avec le filtre NUM_ARTICLE pour ça. On a aussi gardé un corpus manuel en fallback au cas où l'API serait indisponible.

### Choix du modèle d'embedding
On a testé `all-MiniLM-L6-v2` en premier mais les résultats étaient médiocres en français (le modèle est anglophone). Le passage à `paraphrase-multilingual-MiniLM-L12-v2` a immédiatement amélioré la qualité du retrieval. La leçon : toujours vérifier que le modèle supporte la langue du corpus.

### Calibrage du seuil de pertinence
Le seuil de similarité (0.35) a été déterminé empiriquement en testant plusieurs questions dont on connaît la réponse, et en observant les scores des bons résultats vs. les résultats non pertinents. C'est un compromis : trop haut, on refuse de répondre à des questions légitimes ; trop bas, on génère des réponses à partir de chunks non pertinents.

### Gestion de l'avertissement juridique
On a décidé de l'ajouter côté code (dans `generator.py`, après la réponse du LLM) plutôt que de compter sur le prompt. C'est plus fiable : même si le LLM ignore l'instruction dans le prompt (ce qui arrive), l'avertissement est toujours présent.

## Décisions de conception

- **Un article = un chunk** : naturel pour le corpus juridique, facilite la citation
- **Texte embeddé enrichi** : on préfixe le texte de l'article avec son numéro et sa section pour améliorer la recherche sémantique
- **Persistance ChromaDB** : la base est créée une fois et rechargée directement au lancement
- **Architecture modulaire** : chaque brique (loader, indexer, retriever, generator) est indépendante et testable séparément
- **Prompt strict** : température basse (0.1) + interdiction d'inventer + contexte numéroté = réponses fiables

## Ce qu'on ferait avec plus de temps

- **Couverture complète du Code** : récupérer l'intégralité des articles (plusieurs milliers) via l'API Légifrance, pas juste les thèmes prioritaires
- **Historique de conversation** : permettre les questions de suivi ("et pour un CDD ?") en passant l'historique au LLM
- **Reformulation de question** : un premier appel LLM pour transformer le langage courant en termes juridiques
- **Interface web** : une interface Streamlit ou Flask serait plus accessible qu'un CLI
- **Évaluation automatique** : un jeu de test avec les réponses attendues pour mesurer la qualité objectivement (recall@k, précision des citations)
- **Mise à jour incrémentale** : détecter les articles modifiés via l'API et mettre à jour uniquement ceux-là
