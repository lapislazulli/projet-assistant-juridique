"""
Interface en ligne de commande pour l'assistant Code du travail.
Lance la boucle interactive de questions-réponses.
"""

from src.rag import RAGPipeline
from src.config import CORPUS_DATE


def afficher_banniere():
    print("\n" + "=" * 65)
    print("   ASSISTANT CODE DU TRAVAIL")
    print("   Système de questions-réponses avec citations d'articles")
    print("=" * 65)
    print(f"   Corpus : Code du travail (partie législative)")
    print(f"   Date du corpus : {CORPUS_DATE}")
    print(f"   Tapez 'quit' ou 'exit' pour quitter")
    print("=" * 65 + "\n")


def afficher_sources(sources):
    print("\n📚 Sources consultées :")
    for s in sources:
        indicateur = "●" if s["score"] > 0.5 else "○"
        print(f"   {indicateur} Art. {s['article']} — {s['titre']} "
              f"[{s['section']}] (score: {s['score']:.2f})")


def main():
    afficher_banniere()

    try:
        pipeline = RAGPipeline()
    except FileNotFoundError as e:
        print(f"Erreur : {e}")
        print("Lancez d'abord l'indexation : python -m src.indexer")
        return

    print("\nPrêt ! Posez vos questions sur le droit du travail.\n")

    while True:
        try:
            question = input("🔎 Votre question : ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nAu revoir !")
            break

        if not question:
            continue

        if question.lower() in ("quit", "exit", "q", "quitter"):
            print("\nAu revoir !")
            break

        print("\nRecherche en cours...\n")
        resultat = pipeline.poser_question(question)

        print("📝 Réponse :")
        print("-" * 50)
        print(resultat["reponse"])
        print("-" * 50)

        afficher_sources(resultat["sources"])
        print()


if __name__ == "__main__":
    main()
