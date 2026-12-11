"""Moteur IA local de STELLA — fonctionne sur le PC via Ollama.

Ollama (https://ollama.com) expose une API HTTP sur 127.0.0.1:11434.
Aucune clé API, aucun appel internet : les réponses sont générées localement.

Ce module ne connaît rien du reste de l'application : il reçoit une liste de
messages (rôles system/user/assistant) et renvoie le texte généré. Changer de
moteur local (llama.cpp, LM Studio…) ne touche que ce module et la config.
"""

import json
import urllib.error
import urllib.request

import config


class ErreurLocal(Exception):
    """Erreur du moteur local (Ollama absent, modèle manquant…)."""

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


def disponible() -> bool:
    """True si le moteur local répond (Ollama lancé sur le PC)."""
    try:
        with urllib.request.urlopen(config.URL_OLLAMA, timeout=3) as rep:
            rep.read()
        return True
    except (urllib.error.URLError, urllib.error.HTTPError, OSError):
        return False


def construire_payload_local(messages: list, image_base64: str | None = None) -> dict:
    """Convertit le format interne (rôles system/user/assistant) vers Ollama."""
    contenu = [{"role": m["role"], "content": m["content"]} for m in messages]
    if image_base64:
        dernier_user = None
        for i in range(len(contenu) - 1, -1, -1):
            if contenu[i]["role"] == "user":
                dernier_user = i
                break
        if dernier_user is None:
            raise ErreurLocal(
                "Une image ne peut être jointe qu'à un message utilisateur.")
        contenu[dernier_user]["images"] = [image_base64]
    return {"model": config.MODELE_LOCAL, "messages": contenu,
            "stream": False,
            "options": {"temperature": config.TEMPERATURE}}


def _extraire_texte_local(reponse: dict) -> str:
    try:
        texte = reponse["message"]["content"].strip()
        if not texte:
            raise KeyError("réponse vide")
        return texte
    except (KeyError, TypeError) as e:
        raise ErreurLocal(f"Réponse inattendue du moteur local : {e}")


def envoyer_message(messages: list, image_base64: str | None = None,
                    modele: str | None = None) -> str:
    """Point d'entrée unique du moteur local (même forme que client_ia)."""
    payload = construire_payload_local(messages, image_base64)
    if modele:
        payload["model"] = modele
    url = config.URL_OLLAMA.rstrip("/") + "/api/chat"
    data = json.dumps(payload).encode("utf-8")
    requete = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=config.TIMEOUT_API) as rep:
            corps = json.loads(rep.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        if e.code == 404:
            raise ErreurLocal(
                f"Modèle local « {payload['model']} » introuvable. Télécharge-le "
                f"avec : ollama pull {payload['model']}", e.code)
        raise ErreurLocal(f"Erreur du moteur local ({e.code}) {detail}", e.code)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErreurLocal(
            "Impossible de joindre le moteur local (Ollama). Lance-le avec "
            f"« ollama serve » ou vérifie qu'il tourne bien sur "
            f"{config.URL_OLLAMA} (détail : {e}).")
    return _extraire_texte_local(corps)
