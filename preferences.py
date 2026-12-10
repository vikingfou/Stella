"""Préférences d'apparence de STELLA, sauvegardées entre les sessions.

Stockées dans preferences_ui.local.json (ignoré par git). L'interface lit
ces valeurs au démarrage et les met à jour quand l'utilisateur personnalise.
"""

import json
import os

import config

CHEMIN_PREFERENCES = os.path.join(config.CHEMIN_BASE, "preferences_ui.local.json")

COULEURS_PROPOSEES = {
    "Nuit (défaut)": "#1e1e2e",
    "Noir charbon": "#11111b",
    "Bleu océan": "#0f2540",
    "Vert forêt": "#11321f",
    "Prune": "#2a1b3d",
    "Bordeaux": "#3a1b25",
    "Gris acier": "#2b2f36",
    "Crème": "#f5f0e6",
}

POLICES_PROPOSEES = ["Segoe UI", "Arial", "Calibri", "Verdana", "Tahoma",
                     "Georgia", "Comic Sans MS", "Courier New"]

DEFAUT = {
    "couleur_fond": "#1e1e2e",
    "couleur_texte": "#cdd6f4",
    "couleur_stella": "#f5c2e7",
    "couleur_user": "#a6e3a1",
    "couleur_conversation": "",
    "police": "Segoe UI",
    "taille_police": 11,
    "banniere": "",
}


class Preferences:
    def __init__(self, chemin: str | None = None):
        self.chemin = chemin or CHEMIN_PREFERENCES
        self.valeurs = dict(DEFAUT)
        self.charger()

    def charger(self):
        try:
            with open(self.chemin, "r", encoding="utf-8") as f:
                sauvegarde = json.load(f)
        except (OSError, ValueError):
            return
        for cle in DEFAUT:
            if cle in sauvegarde:
                self.valeurs[cle] = sauvegarde[cle]

    def enregistrer(self):
        try:
            with open(self.chemin, "w", encoding="utf-8") as f:
                json.dump(self.valeurs, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def get(self, cle: str):
        return self.valeurs.get(cle, DEFAUT.get(cle))

    def definir(self, cle: str, valeur):
        self.valeurs[cle] = valeur
        self.enregistrer()

    def reinitialiser(self):
        self.valeurs = dict(DEFAUT)
        self.enregistrer()
