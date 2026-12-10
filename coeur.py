"""Cœur de STELLA — orchestration : relie la personnalité, la vision,
la mémoire et le client IA.

Philosophie du projet : STELLA observe, analyse, réfléchit, mémorise et
échange. L'utilisateur garde toujours le contrôle.
"""

import threading

import analyse
import client_ia
import memoire as module_memoire
import personnalite
import vision


class Stella:
    def __init__(self, memoire: module_memoire.Memoire | None = None,
                 client=None):
        self.memoire = memoire or module_memoire.Memoire(
            summariseur=self._resumer)
        self.client = client or client_ia
        self.derniere_capture: dict | None = None
        self._verrou = threading.Lock()

    # ------------------------------------------------------------------
    def _resumer(self, prompt_resume: str) -> str:
        return self.client.envoyer_message([{"role": "user",
                                             "content": prompt_resume}])

    def _messages(self, message: str) -> list:
        messages = [{"role": "system",
                     "content": personnalite.prompt_systeme(
                         self.memoire.contexte_durable())}]
        messages.extend(self.memoire.messages_pour_api())
        messages.append({"role": "user", "content": message})
        return messages

    # ------------------------------------------------------------------
    def discuter(self, message: str) -> str:
        """Conversation simple avec l'utilisateur."""
        with self._verrou:
            messages = self._messages(message)
            reponse = self.client.envoyer_message(messages)
            self.memoire.ajouter("user", message)
            self.memoire.ajouter("assistant", reponse)
            self.memoire.resumer_si_necessaire()
            return reponse

    def observer(self, question: str | None = None,
                 unite_temps: str | None = None,
                 instrument: str | None = None,
                 region: tuple | None = None,
                 mode_surveillance: bool = False) -> tuple[str, dict]:
        """Capture l'écran et analyse le graphique visible.

        Renvoie (analyse_texte, infos_capture). L'utilisateur garde la main :
        STELLA ne fait que regarder et commenter. En mode surveillance, la
        réponse suit le format court et se termine par ALERTE/RIEN.
        """
        if not vision.disponible():
            raise RuntimeError(
                "Le module de capture (mss) n'est pas installé : pip install mss")
        with self._verrou:
            capture = vision.capturer(region)
            self.derniere_capture = capture
            image_b64 = capture["base64"]
            message = (question or "").strip() or \
                "Regarde ce graphique et dis-moi ce que tu vois."
            if mode_surveillance:
                prompt = analyse.prompt_surveillance(message)
            else:
                prompt = analyse.prompt_analyse(message, unite_temps, instrument)
            messages = self._messages(prompt)
            reponse = self.client.envoyer_message(messages, image_base64=image_b64)
            etiquette = ("[surveillance] " if mode_surveillance
                         else "[capture d'écran] ")
            self.memoire.ajouter("user", etiquette + message)
            self.memoire.ajouter("assistant", reponse)
            self.memoire.resumer_si_necessaire()
            self.memoire.enregistrer_analyse(reponse)
            return reponse, capture
