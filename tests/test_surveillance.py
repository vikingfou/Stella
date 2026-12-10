"""Tests de la surveillance visuelle automatique de STELLA."""

import threading
import unittest

import surveillance


class CoeurFaux:
    def __init__(self, reponse="Tendance stable.\nRIEN", erreur=None):
        self.reponse = reponse
        self.erreur = erreur
        self.appels = []

    def observer(self, **kwargs):
        self.appels.append(kwargs)
        if self.erreur:
            raise self.erreur
        return self.reponse, {"chemin": "capture.png"}


class TestSurveillance(unittest.TestCase):
    def test_region_manquante_leve_erreur(self):
        rappels = []
        s = surveillance.Surveillance(CoeurFaux(), lambda *a: rappels.append(a))
        with self.assertRaises(RuntimeError):
            s.demarrer()

    def test_intervalle_minimum_30s(self):
        s = surveillance.Surveillance(CoeurFaux(), lambda *a: None,
                                      intervalle=5)
        self.assertEqual(s.intervalle, 30)
        s.configurer(intervalle=10)
        self.assertEqual(s.intervalle, 30)

    def test_configurer_region_et_intervalle(self):
        s = surveillance.Surveillance(CoeurFaux(), lambda *a: None)
        s.configurer(region=(0, 0, 100, 200), intervalle=60)
        self.assertEqual(s.region, (0, 0, 100, 200))
        self.assertEqual(s.intervalle, 60)

    def test_cycle_avec_rappel_ok(self):
        coeur = CoeurFaux(reponse="Observation.\nALERTE : cassure")
        rappels = []
        fini = threading.Event()

        def rappel(etat, texte, chemin):
            rappels.append((etat, texte, chemin))
            fini.set()

        s = surveillance.Surveillance(coeur, rappel, intervalle=30)
        s.configurer(region=(0, 0, 100, 100))
        s.demarrer()
        self.assertTrue(s.actif)
        self.assertTrue(fini.wait(5))
        s.arreter()
        etat, texte, chemin = rappels[0]
        self.assertEqual(etat, "ok")
        self.assertIn("ALERTE", texte)
        self.assertEqual(chemin, "capture.png")
        self.assertEqual(coeur.appels[0]["mode_surveillance"], True)
        self.assertEqual(coeur.appels[0]["region"], (0, 0, 100, 100))
        s.thread.join(5)
        self.assertFalse(s.thread.is_alive())

    def test_cycle_avec_erreur_rappele_erreur(self):
        coeur = CoeurFaux(erreur=RuntimeError("capture impossible"))
        rappels = []
        fini = threading.Event()

        def rappel(etat, texte, chemin):
            rappels.append((etat, texte, chemin))
            fini.set()

        s = surveillance.Surveillance(coeur, rappel, intervalle=30)
        s.configurer(region=(0, 0, 100, 100))
        s.demarrer()
        self.assertTrue(fini.wait(5))
        s.arreter()
        self.assertEqual(rappels[0][0], "erreur")
        s.thread.join(5)
        self.assertFalse(s.thread.is_alive())

    def test_double_demarrage_refuse(self):
        fini = threading.Event()
        s = surveillance.Surveillance(CoeurFaux(), lambda *a: fini.set(),
                                      intervalle=30)
        s.configurer(region=(0, 0, 100, 100))
        self.assertTrue(s.demarrer())
        self.assertFalse(s.demarrer())
        s.arreter()
        self.assertTrue(fini.wait(5))
        s.thread.join(5)


if __name__ == "__main__":
    unittest.main()
