"""
Module principal du pipeline RAG.
Assemble retriever + generator pour le cycle question-réponse complet.
"""

from src.retriever import Retriever
from src.generator import generer_reponse
from src.config import TOP_K, CORPUS_DATE


class RAGPipeline:
    def __init__(self):
        print("Chargement de la base vectorielle...")
        self.retriever = Retriever()
        print(f"Base chargée ({self.retriever.collection.count()} articles indexés)")
        print(f"Date du corpus : {CORPUS_DATE}")

    def poser_question(self, question):
        """
        Pipeline complet : retrieval → génération → réponse avec sources.
        Retourne un dict avec la réponse, les sources et les scores.
        """
        chunks = self.retriever.rechercher(question, top_k=TOP_K)
        reponse = generer_reponse(question, chunks)

        sources = [
            {
                "article": c["article"],
                "titre": c["titre"],
                "section": c["section"],
                "score": c["score"],
            }
            for c in chunks
        ]

        return {
            "question": question,
            "reponse": reponse,
            "sources": sources,
        }
