"""
Client pour l'API Légifrance (PISTE/DILA).
Gère l'authentification OAuth2 client_credentials et la récupération d'articles.
"""

import os
import time
import re
import requests
from src.config import LEGIFRANCE_CLIENT_ID, LEGIFRANCE_CLIENT_SECRET


TOKEN_URL = "https://oauth.piste.gouv.fr/api/oauth/token"
API_BASE = "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app"

CODE_TRAVAIL_ID = "LEGITEXT000006072050"


class LegifranceClient:
    def __init__(self):
        self.client_id = LEGIFRANCE_CLIENT_ID
        self.client_secret = LEGIFRANCE_CLIENT_SECRET
        self.token = None
        self.token_expiry = 0

        if not self.client_id or not self.client_secret:
            raise ValueError(
                "Identifiants API Légifrance manquants. "
                "Configurez LEGIFRANCE_CLIENT_ID et LEGIFRANCE_CLIENT_SECRET dans .env"
            )

    def _get_token(self):
        """Obtient ou renouvelle le token OAuth2 via client_credentials."""
        if self.token and time.time() < self.token_expiry:
            return self.token

        data = {
            "grant_type": "client_credentials",
            "scope": "openid",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }

        response = requests.post(TOKEN_URL, data=data)
        response.raise_for_status()

        token_data = response.json()
        self.token = token_data["access_token"]
        # Renouveler 60s avant expiration pour éviter les erreurs
        self.token_expiry = time.time() + token_data.get("expires_in", 3600) - 60

        return self.token

    def _headers(self):
        """Headers d'authentification pour les requêtes API."""
        token = self._get_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def get_article_by_id(self, article_id):
        """
        Récupère un article par son identifiant LEGIARTI.
        Retourne le dict de l'article ou None.
        """
        url = f"{API_BASE}/consult/getArticle"
        payload = {"id": article_id}

        response = requests.post(url, json=payload, headers=self._headers())
        if response.status_code == 200:
            return response.json().get("article")
        return None

    def search_articles_in_code(self, section_cid, date="2025-01-01T00:00:00Z"):
        """
        Récupère les articles d'une section du Code du travail.
        """
        url = f"{API_BASE}/consult/code"
        payload = {
            "textId": CODE_TRAVAIL_ID,
            "sctCid": section_cid,
            "date": date,
        }

        response = requests.post(url, json=payload, headers=self._headers())
        if response.status_code == 200:
            return response.json()
        return None

    def get_table_matieres(self, date="2025-01-01T00:00:00Z"):
        """
        Récupère la table des matières du Code du travail.
        Permet de trouver les sctCid des sections thématiques.
        """
        url = f"{API_BASE}/consult/code/tableMatieres"
        payload = {
            "textId": CODE_TRAVAIL_ID,
            "date": date,
        }

        response = requests.post(url, json=payload, headers=self._headers())
        if response.status_code == 200:
            return response.json()
        return None

    def search_article_by_num(self, article_num):
        """
        Recherche un article par son numéro (ex: L3121-27) dans le Code du travail.
        Utilise l'endpoint de recherche.
        """
        url = f"{API_BASE}/search"
        payload = {
            "fond": "CODE_DATE",
            "recherche": {
                "champs": [
                    {
                        "typeChamp": "NUM_ARTICLE",
                        "criteres": [
                            {
                                "typeRecherche": "EXACTE",
                                "valeur": article_num,
                                "operateur": "ET",
                            }
                        ],
                        "operateur": "ET",
                    }
                ],
                "filtres": [
                    {
                        "facette": "DATE_VERSION",
                        "singleDate": "2025-01-01",
                        "dates": None,
                        "valeurs": None,
                    },
                ],
                "operateur": "ET",
                "pageNumber": 1,
                "pageSize": 10,
                "sort": "PERTINENCE",
                "typePagination": "DEFAUT",
            },
        }

        response = requests.post(url, json=payload, headers=self._headers())
        if response.status_code == 200:
            data = response.json()
            results = data.get("results", [])
            if results:
                return results
        return []


def extraire_texte_article(article_data):
    """
    Extrait le texte propre d'un article à partir de la réponse API.
    Supprime les balises HTML si présentes.
    """
    texte = article_data.get("texte", "") or ""
    texte_html = article_data.get("texteHtml", "") or ""

    # Préférer le texte brut, sinon nettoyer le HTML
    if texte and texte.strip():
        contenu = texte
    elif texte_html:
        contenu = re.sub(r'<[^>]+>', ' ', texte_html)
    else:
        contenu = ""

    # Nettoyage
    contenu = re.sub(r'\s+', ' ', contenu).strip()
    return contenu
