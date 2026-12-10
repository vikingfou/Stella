"""Tests des préférences d'apparence de STELLA."""

import os
import tempfile
import unittest

import preferences


class TestPreferences(unittest.TestCase):
    def setUp(self):
        self.chemin = os.path.join(tempfile.mkdtemp(), "prefs_test.json")
        self.prefs = preferences.Preferences(chemin=self.chemin)

    def test_defauts(self):
        prefs = preferences.Preferences(chemin=os.path.join(
            tempfile.mkdtemp(), "inexistant.json"))
        for cle, valeur in preferences.DEFAUT.items():
            self.assertEqual(prefs.get(cle), valeur)

    def test_definir_et_recharger(self):
        self.prefs.definir("couleur_fond", "#123456")
        autre = preferences.Preferences(chemin=self.chemin)
        self.assertEqual(autre.get("couleur_fond"), "#123456")

    def test_reinitialiser(self):
        self.prefs.definir("couleur_fond", "#123456")
        self.prefs.definir("police", "Arial")
        self.prefs.reinitialiser()
        self.assertEqual(self.prefs.get("couleur_fond"),
                         preferences.DEFAUT["couleur_fond"])
        self.assertEqual(self.prefs.get("police"), preferences.DEFAUT["police"])
        autre = preferences.Preferences(chemin=self.chemin)
        self.assertEqual(autre.get("police"), preferences.DEFAUT["police"])

    def test_fichier_corrompu_ne_plante_pas(self):
        with open(self.chemin, "w", encoding="utf-8") as f:
            f.write("{pas du json")
        prefs = preferences.Preferences(chemin=self.chemin)
        self.assertEqual(prefs.get("couleur_fond"),
                         preferences.DEFAUT["couleur_fond"])

    def test_listes_proposees(self):
        self.assertEqual(len(preferences.COULEURS_PROPOSEES), 8)
        self.assertTrue(all(c.startswith("#") for c in
                            preferences.COULEURS_PROPOSEES.values()))
        self.assertTrue(len(preferences.POLICES_PROPOSEES) >= 5)


if __name__ == "__main__":
    unittest.main()
