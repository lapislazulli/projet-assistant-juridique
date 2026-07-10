"""
Script d'indexation — construit la base vectorielle depuis le corpus.
À lancer une seule fois (ou après modification du corpus).

Usage : python indexer.py
"""

from src.indexer import creer_index


if __name__ == "__main__":
    print("=== INDEXATION DU CORPUS ===\n")
    creer_index()
    print("\n✓ Base vectorielle prête. Lancez main.py pour interroger.")
