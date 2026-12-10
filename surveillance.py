"""Surveillance visuelle automatique d'eToro.

STELLA observe périodiquement la zone choisie par l'utilisateur et signale
les changements pertinents. Elle ne fait QU'OBSERVER : aucun contrôle de
l'ordinateur n'existe. La boucle tourne dans un thread séparé et s'arrête
proprement via un événement.
"""

import threading

import analyse


class Surveillance:
    def __init__(self, coeur, rappel, intervalle: int = 120):
        """rappel(etat, texte, chemin_capture) est appelé après chaque cycle.

        etat : "ok" (analyse disponible) ou "erreur".
        """
        self.coeur = coeur
        self.rappel = rappel
        self.intervalle = max(30, int(intervalle))
        self.region = None
        self.actif = False
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None

    def configurer(self, region=None, intervalle: int | None = None):
        if region is not None:
            self.region = region
        if intervalle is not None:
            self.intervalle = max(30, int(intervalle))

    def demarrer(self) -> bool:
        if self.thread and self.thread.is_alive():
            return False
        if self.region is None:
            raise RuntimeError("Aucune zone à surveiller n'a été choisie.")
        self.stop_event.clear()
        self.actif = True
        self.thread = threading.Thread(target=self._boucle, daemon=True)
        self.thread.start()
        return True

    def arreter(self):
        self.actif = False
        self.stop_event.set()

    def _boucle(self):
        while self.actif:
            try:
                reponse, capture = self.coeur.observer(
                    region=self.region, mode_surveillance=True)
                self.rappel("ok", reponse, capture["chemin"])
            except Exception as e:
                if not self.actif:
                    return
                self.rappel("erreur", str(e), None)
            if self.stop_event.wait(self.intervalle):
                return
