"""
Module de recherche vectorielle.
Charge la base ChromaDB existante et effectue la recherche sémantique.
"""

import re
import chromadb
from sentence_transformers import SentenceTransformer

from src.config import CHROMA_DIR, EMBEDDING_MODEL, COLLECTION_NAME, TOP_K, SIMILARITY_THRESHOLD


class Retriever:
    def __init__(self):
        if not CHROMA_DIR.exists():
            raise FileNotFoundError(
                f"Base vectorielle introuvable dans {CHROMA_DIR}. "
                "Lancez d'abord l'indexation avec : python -m src.indexer"
            )

        self.client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self.collection = self.client.get_collection(name=COLLECTION_NAME)
        self.model = SentenceTransformer(EMBEDDING_MODEL)

    def rechercher(self, question, top_k=TOP_K):
        """
        Recherche les chunks les plus pertinents pour une question donnée.
        Retourne une liste de résultats avec score, article, texte et métadonnées.
        """
        # Recherche hybride : si la question mentionne un numéro d'article,
        # on cherche aussi par métadonnée
        article_ref = self._extraire_ref_article(question)

        query_embedding = self.model.encode([question])[0].tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        # Si un article est mentionné explicitement, vérifier qu'il est dans les résultats
        if article_ref:
            ids_trouves = results["ids"][0] if results["ids"] else []
            if article_ref not in ids_trouves:
                result_article = self.collection.get(
                    ids=[article_ref],
                    include=["documents", "metadatas"],
                )
                if result_article["ids"]:
                    results["ids"][0].insert(0, result_article["ids"][0])
                    results["documents"][0].insert(0, result_article["documents"][0])
                    results["metadatas"][0].insert(0, result_article["metadatas"][0])
                    results["distances"][0].insert(0, 0.0)

        # Formater les résultats
        chunks = []
        for i in range(len(results["ids"][0])):
            distance = results["distances"][0][i]
            # ChromaDB retourne des distances L2 au carré par défaut
            # On normalise en score entre 0 et 1 (plus haut = plus pertinent)
            score = 1 / (1 + distance) if distance >= 0 else 1.0

            chunks.append({
                "article": results["metadatas"][0][i]["article"],
                "titre": results["metadatas"][0][i]["titre"],
                "section": results["metadatas"][0][i]["section"],
                "texte": results["metadatas"][0][i]["texte_original"],
                "score": score,
            })

        return chunks

    def _extraire_ref_article(self, question):
        """Extrait un numéro d'article mentionné dans la question (ex: L3121-1)."""
        match = re.search(r'[LRD]\d{4}-\d+', question, re.IGNORECASE)
        if match:
            return match.group(0).upper()
        return None


if __name__ == "__main__":
    retriever = Retriever()

    questions_test = [
        "Quelle est la durée légale du travail par semaine ?",
        "Combien de jours de congés payés par an ?",
        "Qu'est-ce que le harcèlement moral au travail ?",
        "Comment fonctionne la rupture conventionnelle ?",
        "Que dit L3121-1 ?",
    ]

    for q in questions_test:
        print(f"\n{'='*60}")
        print(f"Question : {q}")
        print(f"{'='*60}")
        results = retriever.rechercher(q, top_k=3)
        for r in results:
            print(f"  [{r['score']:.3f}] Art. {r['article']} - {r['titre']}")
