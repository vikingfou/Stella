"""Tests du module config : gestion sécurisée de la clé API."""

import os
import tempfile
import unittest

import config


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.ancienne_cle = os.environ.pop("MISTRAL_API_KEY", None)
        self.tmp = tempfile.NamedTemporaryFile(
            suffix=".txt", delete=False, mode="w", encoding="utf-8")
        self.tmp.close()

    def tearDown(self):
        if self.ancienne_cle is not None:
            os.environ["MISTRAL_API_KEY"] = self.ancienne_cle
        else:
            os.environ.pop("MISTRAL_API_KEY", None)
        os.unlink(self.tmp.name)

    def test_sans_cle(self):
        self.assertIsNone(config.obtenir_cle_api(self.tmp.name))

    def test_cle_depuis_fichier(self):
        config.enregistrer_cle_api("  cle-fichier-test  ", self.tmp.name)
        self.assertEqual(config.obtenir_cle_api(self.tmp.name), "cle-fichier-test")

    def test_cle_generique_gemini(self):
        os.environ["GEMINI_API_KEY"] = "cle-gemini-env"
        self.assertEqual(config.obtenir_cle("gemini"), "cle-gemini-env")
        self.assertTrue(config.cle_configuree("gemini"))

    def test_fournisseur_defaut_local(self):
        self.assertEqual(config.FOURNISSEUR, "local")

    def test_cle_non_requise_pour_le_moteur_local(self):
        self.assertFalse(config.fournisseur_requiert_cle("local"))
        self.assertTrue(config.fournisseur_requiert_cle("gemini"))
        self.assertTrue(config.fournisseur_requiert_cle("mistral"))

    def test_environnement_prioritaire(self):
        config.enregistrer_cle_api("cle-fichier", self.tmp.name)
        os.environ["MISTRAL_API_KEY"] = "cle-env"
        self.assertEqual(config.obtenir_cle_api(self.tmp.name), "cle-env")

    def test_cle_blanche_ignoree(self):
        os.environ["MISTRAL_API_KEY"] = "   "
        self.assertIsNone(config.obtenir_cle_api(self.tmp.name))


if __name__ == "__main__":
    unittest.main()
