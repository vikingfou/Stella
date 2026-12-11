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

# Fournisseur d'intelligence : "local" (STELLA AI, via Ollama — défaut),
# "gemini" (palier gratuit) ou "mistral" (secours).
# Modifiable via la variable d'environnement STELLA_FOURNISSEUR.
FOURNISSEUR = os.environ.get("STELLA_FOURNISSEUR", "local").lower()

# Moteur IA local (Ollama) — fonctionne sur le PC, sans clé API ni internet.
URL_OLLAMA = os.environ.get("STELLA_URL_OLLAMA", "http://127.0.0.1:11434")
MODELE_LOCAL = os.environ.get("STELLA_MODELE_LOCAL", "qwen2.5:7b")
MODELE_LOCAL_VISION = os.environ.get("STELLA_MODELE_LOCAL_VISION", "qwen2.5vl:7b")

# Fournisseurs externes (secours uniquement).
URL_GEMINI = "https://generativelanguage.googleapis.com/v1beta/models"
MODELE_GEMINI = "gemini-3.8-flash"

TEMPERATURE = 0.7
TIMEOUT_API = 120
TENTATIVES_RESEAU = 3

MAX_MESSAGES_HISTORIQUE = 12
SEUIL_RESUME = 24

VARIABLES_CLE = {"mistral": "MISTRAL_API_KEY", "gemini": "GEMINI_API_KEY"}

# Base de connaissances boursières (consultée par STELLA AI via le RAG).
CHEMIN_CONNAISSANCES = os.path.join(CHEMIN_BASE, "connaissances")

# Données de marché locales (CSV OHLC exportés de cTrader, lecture seule).
CHEMIN_DONNEES_CTRADER = os.environ.get(
    "STELLA_DONNEES_CTRADER", os.path.join(CHEMIN_BASE, "donnees_ctrader"))


def fournisseur_local() -> bool:
    return FOURNISSEUR == "local"


def fournisseur_requiert_cle(fournisseur: str | None = None) -> bool:
    return (fournisseur or FOURNISSEUR).lower() != "local"
CHEMIN_CLE_GEMINI = os.path.join(CHEMIN_BASE, "cle_gemini.local")


def _chemin_cle(fournisseur: str) -> str:
    return CHEMIN_CLE_GEMINI if fournisseur == "gemini" else CHEMIN_CLE


def obtenir_cle(fournisseur: str | None = None) -> str | None:
    """Clé du fournisseur actif : variable d'environnement d'abord, fichier ensuite."""
    fournisseur = (fournisseur or FOURNISSEUR).lower()
    cle = os.environ.get(VARIABLES_CLE.get(fournisseur, ""), "")
    if cle and cle.strip():
        return cle.strip()
    chemin = _chemin_cle(fournisseur)
    try:
        with open(chemin, "r", encoding="utf-8") as f:
            cle = f.read().strip()
        return cle or None
    except OSError:
        return None


def enregistrer_cle(cle: str, fournisseur: str | None = None):
    chemin = _chemin_cle((fournisseur or FOURNISSEUR).lower())
    try:
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(cle.strip())
    except OSError:
        pass


def cle_configuree(fournisseur: str | None = None) -> bool:
    return obtenir_cle(fournisseur) is not None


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
