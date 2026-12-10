"""Tests de la personnalité et des prompts d'analyse de STELLA."""

import unittest

import analyse
import personnalite


class TestPersonnalite(unittest.TestCase):
    def test_prompt_contient_les_regles_fondamentales(self):
        prompt = personnalite.prompt_systeme()
        for mot in ("SPECTATRICE", "ne contrôles RIEN", "L'utilisateur",
                    "JAMAIS", "OBSERVATION"):
            self.assertIn(mot, prompt)

    def test_contexte_memoire_inclus(self):
        prompt = personnalite.prompt_systeme("Règle : ne jamais parler du foot.")
        self.assertIn("Règle : ne jamais parler du foot", prompt)

    def test_contexte_vide(self):
        prompt = personnalite.prompt_systeme("")
        self.assertIn("rien de notable", prompt)


class TestAnalyse(unittest.TestCase):
    def test_prompt_analyse_de_base(self):
        prompt = analyse.prompt_analyse(None)
        self.assertIn("OBSERVATION", prompt)
        self.assertIn("N'invente jamais", prompt)

    def test_prompt_avec_question_et_unite(self):
        prompt = analyse.prompt_analyse(
            "Que penses-tu de la tendance ?", unite_temps="M30",
            instrument="NASDAQ")
        self.assertIn("Que penses-tu de la tendance ?", prompt)
        self.assertIn("M30", prompt)
        self.assertIn("NASDAQ", prompt)

    def test_prompt_resume(self):
        prompt = analyse.prompt_resume_conversation("Utilisateur : bonjour")
        self.assertIn("bonjour", prompt)
        self.assertIn("Résume", prompt)


class TestSurveillancePrompts(unittest.TestCase):
    def test_prompt_surveillance_contient_format_et_alerte(self):
        prompt = analyse.prompt_surveillance()
        for mot in ("Tendance", "ALERTE", "RIEN", "N'invente jamais",
                    "humour"):
            self.assertIn(mot, prompt)

    def test_prompt_surveillance_avec_consigne(self):
        prompt = analyse.prompt_surveillance("Surveille le NASDAQ")
        self.assertIn("Surveille le NASDAQ", prompt)

    def test_separer_alerte_presente(self):
        corps, alerte = analyse.separer_alerte(
            "Tendance haussière.\nObservations.\nALERTE : cassure du support")
        self.assertEqual(alerte, "cassure du support")
        self.assertIn("Tendance", corps)
        self.assertNotIn("ALERTE", corps)

    def test_separer_rien(self):
        corps, alerte = analyse.separer_alerte(
            "Tendance stable.\nRIEN")
        self.assertIsNone(alerte)
        self.assertNotIn("RIEN", corps)

    def test_sans_ligne_alerte(self):
        corps, alerte = analyse.separer_alerte("Simple analyse.")
        self.assertIsNone(alerte)
        self.assertEqual(corps, "Simple analyse.")

    def test_separer_alerte_minuscule(self):
        corps, alerte = analyse.separer_alerte("Analyse.\nalerte : mouvement")
        self.assertEqual(alerte, "mouvement")


class TestConcision(unittest.TestCase):
    def test_personnalite_contient_concision(self):
        prompt = personnalite.prompt_systeme()
        for mot in ("CONCISE", "analyste professionnelle",
                    "attendre ou surveiller un signal"):
            self.assertIn(mot, prompt)


if __name__ == "__main__":
    unittest.main()
