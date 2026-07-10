"""
Script de récupération du corpus via l'API Légifrance (Option A).
Récupère les articles du Code du travail par thème et les sauvegarde en JSON.

Usage : python3 fetch_corpus.py

Prérequis : avoir configuré LEGIFRANCE_CLIENT_ID et LEGIFRANCE_CLIENT_SECRET dans .env
"""

import json
import time
import sys
from src.legifrance_client import LegifranceClient, extraire_texte_article
from src.config import CORPUS_PATH


# Articles à récupérer, organisés par thème
# On utilise l'endpoint search pour retrouver les articles par numéro
THEMES = {
    "Durée du travail et heures supplémentaires": [
        "L3121-1", "L3121-18", "L3121-20", "L3121-22",
        "L3121-27", "L3121-28", "L3121-30", "L3121-33", "L3121-36",
    ],
    "Congés payés": [
        "L3141-1", "L3141-3", "L3141-5", "L3141-12",
        "L3141-17", "L3141-22", "L3141-26", "L3141-28", "L3141-32",
    ],
    "Contrat de travail (CDI, CDD)": [
        "L1221-1", "L1221-2", "L1221-19", "L1221-20",
        "L1242-1", "L1242-2", "L1242-7", "L1242-8",
        "L1243-8", "L1244-1", "L1245-1",
    ],
    "Licenciement": [
        "L1231-1", "L1232-1", "L1232-2", "L1232-6",
        "L1233-3", "L1233-4", "L1234-1", "L1234-5",
        "L1234-9", "L1235-3",
    ],
    "Rupture conventionnelle": [
        "L1237-11", "L1237-12", "L1237-13", "L1237-14",
        "L1237-15", "L1237-16", "L1237-19",
    ],
    "Salaire minimum (SMIC)": [
        "L3231-2", "L3231-4", "L3231-5", "L3231-6",
        "L3232-1", "L3232-3",
    ],
    "Harcèlement et discrimination": [
        "L1152-1", "L1152-2", "L1152-4",
        "L1153-1", "L1153-5",
        "L1132-1", "L1155-2",
    ],
    "Représentation du personnel": [
        "L2311-1", "L2312-5", "L2312-8",
        "L2314-1", "L2315-7",
    ],
}


def fetch_all_articles():
    """Récupère tous les articles via l'API et construit le corpus."""
    print("Connexion à l'API Légifrance...")
    try:
        client = LegifranceClient()
    except ValueError as e:
        print(f"Erreur : {e}")
        sys.exit(1)

    corpus = []
    total = sum(len(arts) for arts in THEMES.values())
    fetched = 0
    errors = 0

    for section, articles in THEMES.items():
        print(f"\n--- {section} ({len(articles)} articles) ---")

        for num_article in articles:
            fetched += 1
            print(f"  [{fetched}/{total}] Récupération de l'article {num_article}...", end=" ")

            try:
                results = client.search_article_by_num(num_article)

                if results:
                    article_found = False
                    for result in results:
                        sections_data = result.get("sections", [])
                        for sec in sections_data:
                            extracts = sec.get("extracts", [])
                            for extract in extracts:
                                if extract.get("num") == num_article:
                                    art_id = extract["id"]
                                    # Récupérer le texte complet
                                    art_data = client.get_article_by_id(art_id)
                                    if art_data:
                                        texte = extraire_texte_article(art_data)
                                        if texte:
                                            titre = art_data.get("num", num_article)
                                            section_parent = art_data.get("sectionParentTitre", "")
                                            corpus.append({
                                                "article": num_article,
                                                "titre": section_parent if section_parent else f"Article {num_article}",
                                                "section": section,
                                                "texte": texte,
                                            })
                                            article_found = True
                                            print("✓")
                                            break
                            if article_found:
                                break
                        if article_found:
                            break

                    if not article_found:
                        print("✗ (article non trouvé dans les résultats)")
                        errors += 1
                else:
                    print("✗ (pas de résultat)")
                    errors += 1

            except Exception as e:
                print(f"✗ ({e})")
                errors += 1

            time.sleep(0.3)

    print(f"\n{'='*50}")
    print(f"Résultat : {len(corpus)} articles récupérés, {errors} erreurs")
    print(f"Sections couvertes : {len(set(a['section'] for a in corpus))}")

    # Sauvegarder le corpus
    CORPUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CORPUS_PATH, "w", encoding="utf-8") as f:
        json.dump(corpus, f, indent=2, ensure_ascii=False)

    print(f"Corpus sauvegardé dans {CORPUS_PATH}")
    return corpus


if __name__ == "__main__":
    print("=== RÉCUPÉRATION DU CORPUS VIA API LÉGIFRANCE ===\n")
    fetch_all_articles()
