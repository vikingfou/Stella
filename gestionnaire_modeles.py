"""Gestionnaire de modèles locaux de STELLA AI.

S'appuie sur l'API Ollama (127.0.0.1:11434) pour :
- lister les modèles installés sur le PC ;
- vérifier qu'un modèle est disponible ;
- télécharger un nouveau modèle (ollama pull) ;
- supprimer un modèle.

Aucun appel internet direct depuis STELLA : les téléchargements sont
délégués au moteur local, l'utilisateur garde la main.
"""

import json
import urllib.error
import urllib.request

import config


class ErreurModele(Exception):
    """Erreur du gestionnaire de modèles."""


def _requete(url: str, data: dict | None = None, timeout: int = 30):
    requete = urllib.request.Request(
        config.URL_OLLAMA.rstrip("/") + url,
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(requete, timeout=timeout)


def liste_modeles() -> list[str]:
    """Noms des modèles installés sur le PC (ex. ['qwen2.5:7b'])."""
    try:
        with _requete("/api/tags") as rep:
            corps = json.loads(rep.read().decode("utf-8"))
    except (urllib.error.URLError, OSError) as e:
        raise ErreurModele(
            f"Impossible de joindre le moteur local ({e}). "
            "Vérifie qu'Ollama est lancé.")
    return sorted(m.get("name", "") for m in corps.get("models", []))


def modele_present(nom: str) -> bool:
    return nom in liste_modeles()


def verifier_moteur() -> bool:
    """True si Ollama répond (page d'accueil de son API)."""
    try:
        with _requete("/") as rep:
            rep.read()
        return True
    except (urllib.error.URLError, OSError):
        return False


def telecharger(nom: str, progression=None) -> bool:
    """Télécharge un modèle (équivalent de `ollama pull <nom>`).

    progression : fonction optionnelle (texte) appelée à chaque étape.
    Renvoie True si le modèle est disponible à la fin.
    """
    try:
        with _requete("/api/pull", {"name": nom}, timeout=None) as rep:
            for ligne in rep:
                etape = json.loads(ligne.decode("utf-8"))
                if progression:
                    progression(etape.get("status", "…"))
                if etape.get("error"):
                    raise ErreurModele(etape["error"])
    except (urllib.error.URLError, OSError) as e:
        raise ErreurModele(
            f"Téléchargement impossible ({e}). Vérifie qu'Ollama est lancé.")
    return modele_present(nom)


def supprimer(nom: str) -> bool:
    try:
        with _requete("/api/delete", {"name": nom}, timeout=30) as rep:
            rep.read()
        return True
    except urllib.error.HTTPError as e:
        raise ErreurModele(f"Suppression impossible ({e.code}).")
    except (urllib.error.URLError, OSError) as e:
        raise ErreurModele(
            f"Impossible de joindre le moteur local ({e}). "
            "Vérifie qu'Ollama est lancé.")
