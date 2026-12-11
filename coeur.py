"""Cœur de STELLA AI — orchestration : relie la personnalité, la vision,
la mémoire, la base de connaissances (RAG), les données de marché et le
moteur IA (local par défaut, Gemini/Mistral en secours).

Philosophie du projet : STELLA observe, analyse, réfléchit, mémorise et
échange. L'utilisateur garde toujours le contrôle.

Chaque brique est interchangeable : le moteur IA, la base de connaissances
et le connecteur de données sont injectables et fonctionnent de façon
indépendante (le cœur ne dépend pas de leur fonctionnement interne).
"""

import threading

import analyse
import base_connaissances
import client_ia
import connecteur_ctrader
import memoire as module_memoire
import personnalite
import vision


class Stella:
    def __init__(self, memoire: module_memoire.Memoire | None = None,
                 client=None, connaissances: base_connaissances.BaseConnaissances | None = None,
                 donnees: connecteur_ctrader.ConnecteurCtrader | None = None):
        self.memoire = memoire or module_memoire.Memoire(
            summariseur=self._resumer)
        self.client = client or client_ia
        self.connaissances = connaissances or base_connaissances.BaseConnaissances()
        self.donnees = donnees or connecteur_ctrader.ConnecteurCtrader()
        self.derniere_capture: dict | None = None
        self._verrou = threading.Lock()

    # ------------------------------------------------------------------
    def _resumer(self, prompt_resume: str) -> str:
        return self.client.envoyer_message([{"role": "user",
                                             "content": prompt_resume}])

    def _contexte(self, message: str) -> str:
        """Mémoire durable + connaissances pertinentes pour ce message."""
        morceaux = [self.memoire.contexte_durable()]
        savoir = self.connaissances.contexte_pour(message)
        if savoir:
            morceaux.append(savoir)
        return "\n\n".join(m for m in morceaux if m)

    def _messages(self, message: str) -> list:
        messages = [{"role": "system",
                     "content": personnalite.prompt_systeme(
                         self._contexte(message))}]
        messages.extend(self.memoire.messages_pour_api())
        messages.append({"role": "user", "content": message})
        return messages

    # ------------------------------------------------------------------
    def discuter(self, message: str) -> str:
        """Conversation libre avec l'utilisateur (sans graphique obligatoire)."""
        with self._verrou:
            messages = self._messages(message)
            reponse = self.client.envoyer_message(messages)
            self.memoire.ajouter("user", message)
            self.memoire.ajouter("assistant", reponse)
            self.memoire.resumer_si_necessaire()
            self.memoire.sauver_session()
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
            self.memoire.sauver_session()
            return reponse, capture

    def analyser_donnees(self, instrument: str, unite_temps: str,
                         question: str | None = None) -> str:
        """Analyse les données OHLC locales (cTrader) sans capture d'écran.

        Lecture seule : les données viennent de fichiers CSV exportés, aucun
        ordre n'est jamais passé. STELLA discute ensuite des données avec
        l'utilisateur comme dans une conversation normale.
        """
        resume = self.donnees.resume(instrument, unite_temps)
        if not resume:
            raise RuntimeError(
                f"Aucune donnée locale pour {instrument} en {unite_temps}. "
                "Exporte un CSV OHLC de cTrader dans le dossier "
                "donnees_ctrader/ (format : instrument_unite.csv).")
        prompt = analyse.prompt_donnees(instrument, unite_temps, resume,
                                        question)
        with self._verrou:
            messages = self._messages(prompt)
            reponse = self.client.envoyer_message(messages)
            self.memoire.ajouter("user", f"[données {instrument} {unite_temps}] "
                                         f"{(question or '').strip() or 'Analyse les données.'}")
            self.memoire.ajouter("assistant", reponse)
            self.memoire.resumer_si_necessaire()
            self.memoire.enregistrer_analyse(reponse)
            self.memoire.sauver_session()
            return reponse
