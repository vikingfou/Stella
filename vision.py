"""Vision de STELLA : capture d'écran de la plateforme eToro (Windows).

STELLA ne fait QU'UN SEUL CHOSE avec l'écran : la regarder. Aucun contrôle
souris/clavier n'existe dans ce module — c'est une contrainte fondamentale
du projet, garantie par construction.
"""

import base64
import os
import time

import config

try:
    import mss
    import mss.tools
    MSS_DISPONIBLE = True
except ImportError:
    MSS_DISPONIBLE = False


def disponible() -> bool:
    return MSS_DISPONIBLE


def _chemin_capture() -> str:
    os.makedirs(config.DOSSIER_CAPTURES, exist_ok=True)
    horodatage = time.strftime("%Y%m%d_%H%M%S")
    return os.path.join(config.DOSSIER_CAPTURES, f"capture_{horodatage}.png")


def capturer(region: tuple | None = None) -> dict:
    """Capture l'écran (ou une zone) et renvoie {chemin, base64, taille, region}.

    region : (gauche, haut, largeur, hauteur) en pixels écran, ou None pour
    tout l'écran principal. Nécessite mss (pip install mss).
    """
    if not MSS_DISPONIBLE:
        raise RuntimeError("Le module mss n'est pas installé (pip install mss).")
    with mss.mss() as sct:
        if region:
            gauche, haut, largeur, hauteur = region
            zone = {"left": int(gauche), "top": int(haut),
                    "width": int(largeur), "height": int(hauteur)}
        else:
            zone = dict(sct.monitors[1])
        image = sct.grab(zone)

    chemin = _chemin_capture()
    mss.tools.to_png(image.rgb, image.size, output=chemin)
    with open(chemin, "rb") as f:
        donnees = f.read()
    return {
        "chemin": chemin,
        "base64": base64.b64encode(donnees).decode("ascii"),
        "taille": image.size,
        "region": (zone["left"], zone["top"], zone["width"], zone["height"]),
    }
