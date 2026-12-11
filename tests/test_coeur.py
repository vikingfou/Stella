"""Tests du cœur de STELLA : orchestration avec client simulé.

Aucun appel réseau : le client est un faux qui enregistre ce que STELLA
lui envoie.
"""

import os
import tempfile
import unittest
from unittest import mock

import base_connaissances
import connecteur_ctrader
import coeur


class FauxClient:
    def __init__(self):
        self.appels = []

    def envoyer_message(self, messages, image_base64=None, modele=None):
        self.appels.append({"messages": messages, "image": image_base64})
        return ("réponse de test " +
                ("avec image" if image_base64 else "sans image"))


class TestCoeur(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(
            suffix=".json", delete=False, mode="w", encoding="utf-8")
        self.tmp.write("{}")
        self.tmp.close()
        self.faux = FauxClient()
        self.st = coeur.Stella(client=self.faux)
        self.st.memoire = __import__("memoire").Memoire(
            chemin_durable=self.tmp.name, summariseur=lambda t: "résumé")
        self.st.memoire.summariseur = None

    def tearDown(self):
        os.unlink(self.tmp.name)
        try:
            os.unlink(self.tmp.name + ".session.json")
        except OSError:
            pass

    def test_discuter_construit_le_contexte(self):
        reponse = self.st.discuter("Salut STELLA !")
        self.assertIn("sans image", reponse)
        appel = self.faux.appels[0]
        roles = [m["role"] for m in appel["messages"]]
        self.assertEqual(roles[0], "system")
        self.assertEqual(roles[-1], "user")
        self.assertIn("Salut STELLA !", appel["messages"][-1]["content"])

    def test_discuter_memoire_mise_a_jour(self):
        self.st.discuter("Salut !")
        roles = [m["role"] for m in self.st.memoire.historique]
        self.assertEqual(roles, ["user", "assistant"])

    @mock.patch("coeur.vision.disponible", return_value=True)
    @mock.patch("coeur.vision.capturer", return_value={
        "chemin": "capture_test.png", "base64": "QUJD",
        "taille": (1, 1), "region": (0, 0, 1, 1)})
    def test_observer_envoie_l_image(self, faux_capturer, faux_dispo):
        reponse, capture = self.st.observer(
            "que vois-tu ?", region=(10, 10, 50, 50))
        self.assertIn("avec image", reponse)
        self.assertEqual(capture["base64"], "QUJD")
        appel = self.faux.appels[0]
        self.assertEqual(appel["image"], "QUJD")
        self.assertIsNotNone(self.st.derniere_capture)
        self.assertEqual(len(self.st.memoire.durable["analyses"]), 1)

    def test_prompt_systeme_dans_chaque_appel(self):
        self.st.discuter("coucou")
        premier = self.faux.appels[0]["messages"][0]["content"]
        self.assertIn("SPECTATRICE", premier)


class TestConnaissancesEtDonnees(unittest.TestCase):
    """Injection du RAG dans les prompts et analyse des données locales."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(
            suffix=".json", delete=False, mode="w", encoding="utf-8")
        self.tmp.write("{}")
        self.tmp.close()
        self.dossier_savoir = tempfile.mkdtemp()
        with open(os.path.join(self.dossier_savoir, "chandeliers.md"), "w",
                  encoding="utf-8") as f:
            f.write("# Chandeliers\n\n## Marteau\nLe marteau est une bougie "
                    "de retournement haussier avec une longue mèche basse, "
                    "surtout près d'un support.")
        self.dossier_donnees = tempfile.mkdtemp()
        with open(os.path.join(self.dossier_donnees, "nasdaq_m15.csv"), "w",
                  encoding="utf-8") as f:
            f.write("time,open,high,low,close\n"
                    "2025-01-06 09:00,19500,19520,19480,19510\n"
                    "2025-01-06 09:15,19510,19560,19505,19550\n")
        self.faux = FauxClient()
        self.st = coeur.Stella(
            client=self.faux,
            connaissances=base_connaissances.BaseConnaissances(
                self.dossier_savoir),
            donnees=connecteur_ctrader.ConnecteurCtrader(self.dossier_donnees))
        self.st.memoire = __import__("memoire").Memoire(
            chemin_durable=self.tmp.name)
        self.st.memoire.summariseur = None

    def tearDown(self):
        os.unlink(self.tmp.name)
        try:
            os.unlink(self.tmp.name + ".session.json")
        except OSError:
            pass

    def test_discuter_injecte_les_connaissances_pertinentes(self):
        self.st.discuter("C'est quoi une bougie marteau ?")
        systeme = self.faux.appels[0]["messages"][0]["content"]
        self.assertIn("marteau", systeme.lower())

    def test_discuter_sans_connaissance_pertinente(self):
        self.st.discuter("qwerty zzzz inconnu")
        systeme = self.faux.appels[0]["messages"][0]["content"]
        self.assertNotIn("marteau", systeme.lower())

    def test_analyser_donnees_ohlc(self):
        reponse = self.st.analyser_donnees("nasdaq", "m15")
        self.assertIn("réponse de test", reponse)
        messages = self.faux.appels[0]["messages"]
        corps = "\n".join(m["content"] for m in messages)
        self.assertIn("19550", corps)
        self.assertIn("OBSERVATION", corps)

    def test_analyser_donnees_absentes_erreur_claire(self):
        with self.assertRaises(RuntimeError) as contexte:
            self.st.analyser_donnees("btcusd", "m1")
        self.assertIn("donnees_ctrader", str(contexte.exception))


if __name__ == "__main__":
    unittest.main()
