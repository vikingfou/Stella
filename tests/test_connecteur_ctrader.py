"""Tests du connecteur de données cTrader : lecture CSV OHLC, lecture seule."""

import os
import tempfile
import unittest

import connecteur_ctrader


CSV_NASDAQ = """time,open,high,low,close,volume
2025-01-06 09:00,19500.0,19520.0,19480.0,19510.0,1200
2025-01-06 09:15,19510.0,19560.0,19505.0,19550.0,1500
2025-01-06 09:30,19550.0,19570.0,19530.0,19540.0,900
"""


class TestLireCsv(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()

    def _ecrire(self, contenu: str, nom: str = "nasdaq_m15.csv") -> str:
        chemin = os.path.join(self.dossier, nom)
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(contenu)
        return chemin

    def test_lecture_standard(self):
        bougies = connecteur_ctrader.lire_csv(self._ecrire(CSV_NASDAQ))
        self.assertEqual(len(bougies), 3)
        self.assertEqual(bougies[0]["close"], 19510.0)
        self.assertEqual(bougies[2]["high"], 19570.0)
        self.assertEqual(bougies[-1]["volume"], 900.0)

    def test_lecture_point_virgule_et_virgule_decimale(self):
        contenu = CSV_NASDAQ.replace(",", ";").replace(".", ",")
        bougies = connecteur_ctrader.lire_csv(self._ecrire(contenu))
        self.assertEqual(len(bougies), 3)
        self.assertEqual(bougies[0]["close"], 19510.0)

    def test_lignes_invalides_ignorees(self):
        contenu = CSV_NASDAQ + "2025-01-06 09:45,n/a,reste,invalide,ligne,0\n"
        bougies = connecteur_ctrader.lire_csv(self._ecrire(contenu))
        self.assertEqual(len(bougies), 3)

    def test_fichier_absent(self):
        self.assertEqual(connecteur_ctrader.lire_csv(
            os.path.join(self.dossier, "rien.csv")), [])

    def test_tri_par_date(self):
        lignes = [l for l in CSV_NASDAQ.splitlines()[1:]
                  if l.strip()][:2][::-1]
        desordre = "time,open,high,low,close\n" + "\n".join(
            ",".join(l.split(",")[:-1]) for l in lignes)
        bougies = connecteur_ctrader.lire_csv(self._ecrire(desordre))
        self.assertEqual(bougies[0]["time"], "2025-01-06 09:00")
        self.assertEqual(bougies[-1]["time"], "2025-01-06 09:15")


class TestConnecteur(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.donnees = connecteur_ctrader.ConnecteurCtrader(self.dossier)
        with open(os.path.join(self.dossier, "nasdaq_m15.csv"), "w",
                  encoding="utf-8") as f:
            f.write(CSV_NASDAQ)
        with open(os.path.join(self.dossier, "or_m30.csv"), "w",
                  encoding="utf-8") as f:
            f.write(CSV_NASDAQ)

    def test_lister_instruments(self):
        instruments = self.donnees.lister_instruments()
        self.assertEqual(sorted(instruments), ["nasdaq", "or"])
        self.assertEqual(instruments["nasdaq"], ["m15"])

    def test_resume_renvoie_les_chiffres(self):
        resume = self.donnees.resume("nasdaq", "m15")
        self.assertIsNotNone(resume)
        self.assertIn("19540", resume)
        self.assertIn("+0.15 %", resume.replace(",", "."))

    def test_resume_donnees_absentes(self):
        self.assertIsNone(self.donnees.resume("btcusd", "m1"))

    def test_charger_ohlc_limite(self):
        bougies = self.donnees.charger_ohlc("nasdaq", "m15", limite=2)
        self.assertEqual(len(bougies), 2)
        self.assertEqual(bougies[-1]["close"], 19540.0)


if __name__ == "__main__":
    unittest.main()
