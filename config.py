"""Configuration de STELLA : clé API sécurisée et réglages.

La clé API n'est JAMAIS stockée dans le code ni dans le dépôt :
- soit via la variable d'environnement MISTRAL_API_KEY,
- soit dans le fichier cle_api.local (ignoré par .gitignore).
"""

import os

NOM_PROJET = "STELLA"
CHEMIN_BASE = os.path.dirname(os.path.abspath(__file__))
CHEMIN_CLE = os.path.join(CHEMIN_BASE, "cle_api.local")
CHEMIN_MEMOIRE_DURABLE = os.path.join(CHEMIN_BASE, "memoire_durable.local.json")
DOSSIER_CAPTURES = os.path.join(CHEMIN_BASE, "captures")

URL_API = "https://api.mistral.ai/v1/chat/completions"
MODELE_TEXTE = "mistral-small-latest"
MODELE_VISION = "pixtral-12b-2409"
TEMPERATURE = 0.7
TIMEOUT_API = 60

MAX_MESSAGES_HISTORIQUE = 12
SEUIL_RESUME = 24


def obtenir_cle_api(chemin: str | None = None) -> str | None:
    cle = os.environ.get("MISTRAL_API_KEY")
    if cle and cle.strip():
        return cle.strip()
    chemin = chemin or CHEMIN_CLE
    try:
        with open(chemin, "r", encoding="utf-8") as f:
            cle = f.read().strip()
        return cle or None
    except OSError:
        return None


def enregistrer_cle_api(cle: str, chemin: str | None = None):
    chemin = chemin or CHEMIN_CLE
    try:
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(cle.strip())
    except OSError:
        pass


def cle_configuree(chemin: str | None = None) -> bool:
    return obtenir_cle_api(chemin) is not None
