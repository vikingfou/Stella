"""Tests de la base de connaissances boursières et du RAG lexical (hors ligne)."""

import os
import tempfile
import unittest

import base_connaissances


class TestDecoupage(unittest.TestCase):
    def test_decoupe_sur_les_paragraphes(self):
        texte = "\n\n".join("paragraphe " + "x " * 50 for _ in range(10))
        extraits = base_connaissances.decouper(texte, taille=300,
                                               chevauchement=60)
        self.assertGreater(len(extraits), 1)
        for extrait in extraits:
            self.assertLessEqual(len(extrait), 500)

    def test_texte_court_une_seule_piece(self):
        extraits = base_connaissances.decouper("petit texte")
        self.assertEqual(len(extraits), 1)

    def test_tokeniser_enleve_les_accents(self):
        mots = base_connaissances.tokeniser("Résistances haussières")
        self.assertEqual(mots, ["resistances", "haussieres"])


class TestRecherche(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        with open(os.path.join(self.dossier, "chandeliers.md"), "w",
                  encoding="utf-8") as f:
            f.write("# Chandeliers\n\n## Marteau\nLe marteau est une bougie "
                    "avec une longue mèche basse et un petit corps en haut. "
                    "Il signale un possible retournement haussier après une "
                    "baisse, surtout près d'un support.\n\n## Doji\nLe doji "
                    "montre une indécision entre acheteurs et vendeurs.\n")
        with open(os.path.join(self.dossier, "risque.md"), "w",
                  encoding="utf-8") as f:
            f.write("# Gestion du risque\n\n## Stop Loss\nLe stop loss définit "
                    "la sortie en perte. Ne jamais risquer plus de 1 à 2 % du "
                    "capital par trade. Le levier amplifie les pertes.\n")
        self.base = base_connaissances.BaseConnaissances(self.dossier)

    def test_chargement_des_fichiers(self):
        titres = {e["titre"] for e in self.base.extraits}
        self.assertTrue(any("Chandeliers" in t for t in titres))
        self.assertTrue(any("risque" in t.lower() for t in titres))

    def test_retrouve_le_bon_theme(self):
        resultats = self.base.rechercher("bougie marteau retournement")
        self.assertTrue(resultats)
        self.assertIn("marteau", resultats[0]["texte"].lower())

    def test_retrouve_le_stop_loss(self):
        resultats = self.base.rechercher("stop loss risque levier")
        self.assertTrue(resultats)
        self.assertIn("capital", resultats[0]["texte"].lower())

    def test_aucune_correspondance(self):
        self.assertEqual(self.base.rechercher("zzzz qwerty inconnu"), [])

    def test_contexte_vide_si_pas_de_correspondance(self):
        self.assertEqual(self.base.contexte_pour("zzzz qwerty"), "")

    def test_contexte_formate_avec_titres(self):
        contexte = self.base.contexte_pour("marteau bougie", n=2)
        self.assertIn("[1]", contexte)
        self.assertIn("Chandeliers", contexte)

    def test_base_vide(self):
        base = base_connaissances.BaseConnaissances(tempfile.mkdtemp())
        self.assertEqual(base.rechercher("marteau"), [])
        self.assertEqual(base.contexte_pour("marteau"), "")


if __name__ == "__main__":
    unittest.main()
