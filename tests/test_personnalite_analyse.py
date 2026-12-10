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


if __name__ == "__main__":
    unittest.main()
