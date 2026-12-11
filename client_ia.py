"""Client IA multi-fournisseurs de STELLA.

Un seul point d'entrée `envoyer_message` pour tout le projet. Le fournisseur
actif est défini dans config.py (FOURNISSEUR) :

- "local"   : moteur IA local via Ollama sur le PC — STELLA AI (défaut).
- "gemini"  : palier gratuit de Google AI Studio, vision incluse (secours).
- "mistral" : La Plateforme Mistral (nécessite un budget API activé).

Changer de modèle ou de fournisseur ne touche que ce module et la config.
"""

import json
import time
import urllib.error
import urllib.request

import config


class ErreurIA(Exception):
    """Erreur d'appel au fournisseur IA (réseau, clé invalide, quota…)."""

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


def envoyer_message(messages: list, image_base64: str | None = None,
                    modele: str | None = None) -> str:
    """Point d'entrée unique : envoie la conversation (et une image éventuelle).

    Réessaie automatiquement en cas de souci réseau ou de panne temporaire
    du service ; les erreurs définitives (clé invalide, quota…) s'affichent
    immédiatement sans réessayer.
    """
    derniere_erreur: ErreurIA | None = None
    for tentative in range(config.TENTATIVES_RESEAU):
        if tentative:
            time.sleep(2 * tentative)
        try:
            return _envoyer_une_fois(messages, image_base64, modele)
        except ErreurIA as e:
            if e.code is None or (isinstance(e.code, int) and e.code >= 500):
                derniere_erreur = e
                continue
            raise
    raise derniere_erreur


def _envoyer_une_fois(messages: list, image_base64: str | None,
                      modele: str | None) -> str:
    if config.FOURNISSEUR == "local":
        import client_local
        try:
            return client_local.envoyer_message(messages, image_base64, modele)
        except client_local.ErreurLocal as e:
            raise ErreurIA(str(e), e.code) from e
    if config.FOURNISSEUR == "gemini":
        return _envoyer_gemini(messages, image_base64, modele)
    import client_mistral
    try:
        return client_mistral.envoyer_message(messages, image_base64, modele)
    except client_mistral.ErreurMistral as e:
        raise ErreurIA(str(e), e.code) from e


# ---------------------------------------------------------------------------
# Fournisseur Gemini (Google AI Studio — palier gratuit avec vision)
# ---------------------------------------------------------------------------

def construire_payload_gemini(messages: list, image_base64: str | None = None) -> dict:
    """Convertit le format interne (rôles user/assistant/system) vers Gemini."""
    systeme = "\n".join(m["content"] for m in messages if m["role"] == "system")
    contents = []
    dernier_user = None
    for m in messages:
        if m["role"] == "system":
            continue
        role = "user" if m["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})
        if role == "user":
            dernier_user = len(contents) - 1
    if image_base64:
        if dernier_user is None:
            raise ErreurIA("Une image ne peut être jointe qu'à un message utilisateur.")
        contents[dernier_user]["parts"].append({
            "inline_data": {"mime_type": "image/png", "data": image_base64},
        })
    payload = {"contents": contents,
               "generationConfig": {"temperature": config.TEMPERATURE}}
    if systeme.strip():
        payload["systemInstruction"] = {"parts": [{"text": systeme}]}
    return payload


def _extraire_texte_gemini(reponse: dict) -> str:
    try:
        parties = reponse["candidates"][0]["content"]["parts"]
        texte = "".join(p.get("text", "") for p in parties).strip()
        if not texte:
            raise KeyError("réponse vide")
        return texte
    except (KeyError, IndexError, TypeError) as e:
        raise ErreurIA(f"Réponse inattendue de Gemini : {e}")


def _envoyer_gemini(messages: list, image_base64: str | None,
                    modele: str | None) -> str:
    cle = config.obtenir_cle("gemini")
    if not cle:
        raise ErreurIA("Aucune clé API Gemini configurée.")
    modele = modele or config.MODELE_GEMINI
    url = f"{config.URL_GEMINI}/{modele}:generateContent"
    data = json.dumps(
        construire_payload_gemini(messages, image_base64)).encode("utf-8")
    requete = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "x-goog-api-key": cle})
    try:
        with urllib.request.urlopen(requete, timeout=config.TIMEOUT_API) as rep:
            corps = json.loads(rep.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        if e.code in (400, 403) and ("API_KEY" in detail.upper()
                                     or "API key" in detail):
            raise ErreurIA("Clé API Gemini invalide — vérifie-la sur "
                           "aistudio.google.com/apikey.", e.code)
        if e.code == 429:
            raise ErreurIA("Quota gratuit Gemini atteint pour l'instant — "
                           "attends quelques instants et réessaie.", e.code)
        raise ErreurIA(f"Erreur API Gemini ({e.code}) {detail}", e.code)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErreurIA(f"Impossible de joindre l'API Gemini (délai dépassé ou "
                       f"connexion interrompue : {e}). Vérifie ta connexion "
                       "internet.")
    return _extraire_texte_gemini(corps)
