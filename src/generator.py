"""
Module de génération : construit le prompt et appelle le LLM Groq.
"""

import os
from groq import Groq

from src.config import (
    GROQ_API_KEY, LLM_MODEL, LLM_TEMPERATURE,
    CORPUS_DATE, SIMILARITY_THRESHOLD, AVERTISSEMENT_JURIDIQUE
)


SYSTEM_PROMPT = f"""Tu es un assistant juridique spécialisé dans le Code du travail français.

RÈGLES STRICTES :
1. Tu réponds UNIQUEMENT à partir des articles fournis dans le contexte ci-dessous.
2. Chaque affirmation doit citer le numéro d'article correspondant (ex: article L3121-27).
3. Si l'information n'est pas dans le contexte fourni, réponds : "Je ne trouve pas cette information dans ma base de données du Code du travail."
4. Ne jamais inventer de numéros d'articles ou d'informations.
5. Si la réponse dépend de la situation (taille entreprise, convention collective, ancienneté), indique-le clairement et donne la règle générale du Code.
6. Si la question demande une interprétation juridique personnalisée (ex: "mon licenciement est-il abusif ?"), rappelle que tu ne peux pas donner de conseil personnalisé et oriente vers un professionnel.

INFORMATIONS SUR LE CORPUS :
- Date du corpus : {CORPUS_DATE}
- Source : Code du travail (partie législative)
- Le droit évolue : les informations peuvent ne plus être à jour.

FORMAT DE RÉPONSE :
- Réponds en français, de manière claire et structurée.
- Cite systématiquement les articles entre parenthèses.
- Si plusieurs articles sont pertinents, mentionne-les tous.
"""


def construire_contexte(chunks):
    """Construit le bloc de contexte à injecter dans le prompt."""
    contexte = "ARTICLES DU CODE DU TRAVAIL :\n\n"
    for i, chunk in enumerate(chunks, 1):
        contexte += f"[{i}] Article {chunk['article']} ({chunk['section']})\n"
        contexte += f"    {chunk['texte']}\n\n"
    return contexte


def generer_reponse(question, chunks):
    """
    Génère une réponse à partir de la question et des chunks récupérés.
    Ajoute toujours l'avertissement juridique à la fin.
    """
    if not GROQ_API_KEY:
        return "Erreur : clé API Groq non configurée. Créez un fichier .env avec GROQ_API_KEY."

    # Vérifier si les chunks sont pertinents
    scores = [c["score"] for c in chunks]
    meilleur_score = max(scores) if scores else 0

    if meilleur_score < SIMILARITY_THRESHOLD:
        reponse = (
            "Je ne trouve pas d'information suffisamment pertinente dans ma base "
            "pour répondre à cette question. Le sujet n'est peut-être pas couvert "
            "par les articles que j'ai indexés, ou la question sort du champ du Code du travail."
        )
        return reponse + AVERTISSEMENT_JURIDIQUE

    contexte = construire_contexte(chunks)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{contexte}\n\nQUESTION : {question}"},
    ]

    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=LLM_TEMPERATURE,
        max_tokens=1024,
    )

    reponse_llm = response.choices[0].message.content

    # Toujours ajouter l'avertissement (garantie côté code, pas juste prompt)
    reponse_finale = reponse_llm + AVERTISSEMENT_JURIDIQUE

    return reponse_finale
