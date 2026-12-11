"""Tests du gestionnaire de modèles locaux (API Ollama simulée)."""

import json
import unittest
from unittest import mock

import gestionnaire_modeles


def _reponse(corps):
    contexte = mock.MagicMock()
    contexte.__enter__ = lambda s: mock.MagicMock(
        read=lambda: json.dumps(corps).encode("utf-8"))
    contexte.__exit__ = lambda s, *a: None
    return contexte


class TestListe(unittest.TestCase):
    def test_liste_triée(self):
        with mock.patch.object(gestionnaire_modeles.urllib.request, "urlopen",
                               return_value=_reponse(
                                   {"models": [{"name": "qwen2.5:7b"},
                                               {"name": "llama3.1:8b"}]})):
            self.assertEqual(gestionnaire_modeles.liste_modeles(),
                             ["llama3.1:8b", "qwen2.5:7b"])

    def test_liste_erreur_moteur_absent(self):
        with mock.patch.object(gestionnaire_modeles.urllib.request, "urlopen",
                               side_effect=OSError("refusé")):
            with self.assertRaises(gestionnaire_modeles.ErreurModele):
                gestionnaire_modeles.liste_modeles()

    def test_modele_present(self):
        avec_liste = mock.patch.object(
            gestionnaire_modeles, "liste_modeles", return_value=["qwen2.5:7b"])
        with avec_liste:
            self.assertTrue(gestionnaire_modeles.modele_present("qwen2.5:7b"))
            self.assertFalse(gestionnaire_modeles.modele_present("x"))

    def test_verifier_moteur(self):
        with mock.patch.object(gestionnaire_modeles.urllib.request, "urlopen",
                               return_value=_reponse({})):
            self.assertTrue(gestionnaire_modeles.verifier_moteur())
        with mock.patch.object(gestionnaire_modeles.urllib.request, "urlopen",
                               side_effect=OSError("non")):
            self.assertFalse(gestionnaire_modeles.verifier_moteur())


class TestTelechargement(unittest.TestCase):
    def test_telechargement_suivi_de_la_progression(self):
        lignes = [b'{"status": "pulling"}', b'{"status": "success"}']
        contexte = mock.MagicMock()
        contexte.__enter__ = lambda s: mock.MagicMock(
            __iter__=lambda s: iter(lignes))
        contexte.__exit__ = lambda s, *a: None
        etapes = []
        with mock.patch.object(
                gestionnaire_modeles.urllib.request, "urlopen",
                return_value=contexte), \
                mock.patch.object(gestionnaire_modeles, "modele_present",
                                  return_value=True):
            ok = gestionnaire_modeles.telecharger(
                "qwen2.5:7b", progression=etapes.append)
        self.assertTrue(ok)
        self.assertEqual(etapes, ["pulling", "success"])

    def test_telechargement_erreur_signalee(self):
        lignes = [b'{"error": "manifest unknown"}']
        contexte = mock.MagicMock()
        contexte.__enter__ = lambda s: mock.MagicMock(
            __iter__=lambda s: iter(lignes))
        contexte.__exit__ = lambda s, *a: None
        with mock.patch.object(gestionnaire_modeles.urllib.request, "urlopen",
                               return_value=contexte):
            with self.assertRaises(gestionnaire_modeles.ErreurModele):
                gestionnaire_modeles.telecharger("inconnu")

    def test_suppression(self):
        with mock.patch.object(gestionnaire_modeles.urllib.request, "urlopen",
                               return_value=_reponse({})):
            self.assertTrue(gestionnaire_modeles.supprimer("x"))


if __name__ == "__main__":
    unittest.main()
