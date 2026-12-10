"""Client de l'API Mistral : texte + vision, modulaire.

Un seul point d'entrée pour tous les appels au modèle. Pour changer de modèle
un jour, il suffit de modifier MODELE_TEXTE / MODELE_VISION dans config.py.
"""

import base64
import json
import urllib.error
import urllib.request

import config


class ErreurMistral(Exception):
    """Erreur d'appel à l'API Mistral (réseau, clé invalide, etc.)."""

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


def _poster(payload: dict) -> dict:
    cle = config.obtenir_cle_api()
    if not cle:
        raise ErreurMistral("Aucune clé API Mistral configurée.")
    data = json.dumps(payload).encode("utf-8")
    requete = urllib.request.Request(
        config.URL_API,
        data=data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {cle}"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=config.TIMEOUT_API) as reponse:
            return json.loads(reponse.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        if e.code == 401:
            raise ErreurMistral("Clé API invalide ou expirée (erreur 401).", e.code)
        if e.code == 402 and "2314" in detail:
            raise ErreurMistral(
                "Ton compte Mistral n'a pas de budget API activé (erreur 402, "
                "code 2314). Va sur admin.mistral.ai → Billing et active le "
                "pay-as-you-go avec des crédits prépayés, ou choisis un plan "
                "incluant l'usage API.", e.code)
        raise ErreurMistral(f"Erreur API Mistral ({e.code}) {detail}", e.code)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErreurMistral(f"Impossible de joindre l'API Mistral : {e}")


def _extraire_texte(reponse: dict) -> str:
    try:
        return reponse["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as e:
        raise ErreurMistral(f"Réponse inattendue de l'API : {e}")


def construire_payload(messages: list, image_base64: str | None = None,
                       modele: str | None = None) -> dict:
    """Prépare le corps de la requête. Si une image est fournie, elle est
    attachée au dernier message utilisateur (format vision de Mistral)."""
    messages = [dict(m) for m in messages]
    if image_base64:
        dernier_user = None
        for i in range(len(messages) - 1, -1, -1):
            if messages[i].get("role") == "user":
                dernier_user = i
                break
        if dernier_user is None:
            raise ErreurMistral("Une image ne peut être jointe qu'à un message utilisateur.")
        texte = messages[dernier_user].get("content", "")
        messages[dernier_user]["content"] = [
            {"type": "text", "text": texte},
            {"type": "image_url",
             "image_url": f"data:image/png;base64,{image_base64}"},
        ]
    return {
        "model": modele or config.MODELE_TEXTE,
        "messages": messages,
        "temperature": config.TEMPERATURE,
    }


def envoyer_message(messages: list, image_base64: str | None = None,
                    modele: str | None = None) -> str:
    """Envoie une conversation (et éventuellement une capture d'écran) au modèle."""
    payload = construire_payload(messages, image_base64, modele)
    if image_base64 and modele is None:
        payload["model"] = config.MODELE_VISION
    return _extraire_texte(_poster(payload))


def fichier_vers_base64(chemin: str) -> str:
    with open(chemin, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")
