"""
Module de chargement et nettoyage du corpus juridique.
Charge le JSON du Code du travail et produit une liste de documents normalisés.
"""

import json
import re
from src.config import CORPUS_PATH


def nettoyer_texte(texte):
    """Nettoie le texte brut : supprime les doubles espaces, caractères parasites."""
    texte = re.sub(r'\s+', ' ', texte)
    texte = texte.replace('\xa0', ' ')
    texte = texte.strip()
    return texte


def charger_corpus():
    """
    Charge le corpus depuis le fichier JSON.
    Retourne une liste de dicts avec : id, article, titre, section, texte, texte_embed
    """
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        articles = json.load(f)

    documents = []
    for art in articles:
        texte_propre = nettoyer_texte(art["texte"])

        # Le texte à embedder inclut le numéro d'article et la section pour
        # améliorer la pertinence sémantique lors de la recherche
        texte_embed = f"Article {art['article']} - {art['section']} : {texte_propre}"

        doc = {
            "id": art["article"],
            "article": art["article"],
            "titre": art["titre"],
            "section": art["section"],
            "texte": texte_propre,
            "texte_embed": texte_embed,
        }
        documents.append(doc)

    return documents


if __name__ == "__main__":
    docs = charger_corpus()
    print(f"Corpus chargé : {len(docs)} articles")
    print(f"Sections couvertes : {set(d['section'] for d in docs)}")
    print("\n--- Exemple de document ---")
    print(json.dumps(docs[0], indent=2, ensure_ascii=False))
