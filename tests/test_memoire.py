"""Tests de la mémoire : historique fenêtré, résumés, mémoire durable."""

import os
import tempfile
import unittest

import memoire


class TestMemoire(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(
            suffix=".json", delete=False, mode="w", encoding="utf-8")
        self.tmp.write("{}")
        self.tmp.close()
        self.fausses_appels = []

        def faux_summariseur(texte):
            self.fausses_appels.append(texte)
            return "RÉSUMÉ DE TEST"

        self.m = memoire.Memoire(chemin_durable=self.tmp.name,
                                 summariseur=faux_summariseur)

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_historique_fenetree(self):
        for i in range(50):
            self.m.ajouter("user" if i % 2 == 0 else "assistant", f"msg {i}")
        messages = self.m.messages_pour_api()
        contenus = " ".join(m["content"] for m in messages)
        self.assertNotIn("msg 10", contenus)
        self.assertIn("msg 49", contenus)
        self.assertLessEqual(len(messages),
                             memoire.config.MAX_MESSAGES_HISTORIQUE + 1)

    def test_resume_automatique(self):
        for i in range(memoire.config.SEUIL_RESUME + 4):
            self.m.ajouter("user", f"message numéro {i}")
        self.m.resumer_si_necessaire()
        self.assertEqual(self.m.resume_conversation, "RÉSUMÉ DE TEST")
        self.assertEqual(len(self.fausses_appels), 1)
        self.assertLessEqual(
            len(self.m.historique), memoire.config.MAX_MESSAGES_HISTORIQUE)

    def test_pas_de_resume_en_dessous_du_seuil(self):
        for i in range(5):
            self.m.ajouter("user", f"coucou {i}")
        self.m.resumer_si_necessaire()
        self.assertEqual(self.fausses_appels, [])

    def test_memoire_durable_persiste(self):
        self.m.definir_preference("instrument", "NASDAQ")
        self.m.enregistrer_analyse("Tendance haussière observée sur M30.")
        m2 = memoire.Memoire(chemin_durable=self.tmp.name)
        self.assertEqual(m2.durable["preferences"]["instrument"], "NASDAQ")
        self.assertEqual(len(m2.durable["analyses"]), 1)

    def test_contexte_durable_contient_les_elements(self):
        self.m.definir_preference("style", "concis")
        self.m.enregistrer_analyse("Analyse du NASDAQ M1.")
        self.m.resume_conversation = "On a parlé du NASDAQ."
        contexte = self.m.contexte_durable()
        self.assertIn("NASDAQ", contexte)
        self.assertIn("concis", contexte)
        self.assertIn("On a parlé du NASDAQ", contexte)

    def test_reinitialisation(self):
        self.m.ajouter("user", "salut")
        self.m.resume_conversation = "résumé"
        self.m.reinitialiser_session()
        self.assertEqual(self.m.historique, [])
        self.assertEqual(self.m.resume_conversation, "")


if __name__ == "__main__":
    unittest.main()
