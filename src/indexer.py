"""
Module d'indexation : encode les documents et les persiste dans ChromaDB.
Stratégie de chunking : un chunk = un article (granularité fine).
Les articles du Code du travail sont généralement courts et autonomes,
ce qui rend la granularité par article naturelle.
"""

import json
import chromadb
from sentence_transformers import SentenceTransformer

from src.config import CHROMA_DIR, EMBEDDING_MODEL, COLLECTION_NAME
from src.loader import charger_corpus


def creer_index():
    """Crée ou recrée l'index vectoriel à partir du corpus."""
    print("Chargement du modèle d'embedding...")
    model = SentenceTransformer(EMBEDDING_MODEL)

    print("Chargement du corpus...")
    documents = charger_corpus()
    print(f"  → {len(documents)} documents chargés")

    # Préparer les données pour ChromaDB
    ids = [doc["id"] for doc in documents]
    textes = [doc["texte_embed"] for doc in documents]
    metadatas = [
        {
            "article": doc["article"],
            "titre": doc["titre"],
            "section": doc["section"],
            "texte_original": doc["texte"],
            "embedding_model": EMBEDDING_MODEL,
        }
        for doc in documents
    ]

    print("Calcul des embeddings...")
    embeddings = model.encode(textes, show_progress_bar=True)
    embeddings_list = embeddings.tolist()

    # Persister dans ChromaDB
    print(f"Sauvegarde dans ChromaDB ({CHROMA_DIR})...")
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    # Supprimer la collection si elle existe déjà (réindexation)
    try:
        client.delete_collection(name=COLLECTION_NAME)
    except ValueError:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={
            "embedding_model": EMBEDDING_MODEL,
            "description": "Articles du Code du travail français",
        },
    )

    collection.add(
        ids=ids,
        embeddings=embeddings_list,
        metadatas=metadatas,
        documents=textes,
    )

    print(f"Indexation terminée : {collection.count()} chunks indexés.")

    # Sauvegarder les métadonnées de l'index
    meta_path = CHROMA_DIR / "index_meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({
            "embedding_model": EMBEDDING_MODEL,
            "nb_documents": len(documents),
            "sections": list(set(d["section"] for d in documents)),
        }, f, indent=2, ensure_ascii=False)

    return collection


if __name__ == "__main__":
    creer_index()
