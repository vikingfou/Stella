"""Connecteur de données cTrader pour STELLA — STRICTEMENT en lecture seule.

Ce module charge des fichiers CSV de bougies OHLC exportés de cTrader
(ou de tout autre fournisseur au même format) depuis le dossier
`donnees_ctrader/` (ou STELLA_DONNEES_CTRADER).

Règle spectatrice garantie par construction : ce module ne sait PAS passer
d'ordre, ne se connecte à aucune API de trading et ne fait qu'IMPORTER des
fichiers locaux pour analyse.

Format attendu (une ligne par bougie, en-tête reconnu souplement) :
    time,open,high,low,close[,volume]
2025-01-06 09:00,19582.5,19590.0,19570.1,19584.2,1234
"""

import csv
import os
from datetime import datetime

import config

CHAMPS = {"time": ("time", "date", "timestamp", "heure"),
          "open": ("open", "ouverture", "o"),
          "high": ("high", "haut", "h"),
          "low": ("low", "bas", "l"),
          "close": ("close", "cloture", "c"),
          "volume": ("volume", "vol", "tickvolume", "v")}


def lire_csv(chemin: str) -> list[dict]:
    """Lit un CSV OHLC (séparateur , ou ;) → liste de bougies triées par date."""
    try:
        with open(chemin, "r", encoding="utf-8-sig", newline="") as f:
            extrait = f.read(4096)
            f.seek(0)
            separateur = ";" if extrait.count(";") > extrait.count(",") else ","
            lignes = list(csv.DictReader(f, delimiter=separateur))
    except OSError:
        return []
    if not lignes:
        return []
    entetes = {c.strip().lower(): c for c in lignes[0]}
    colonnes: dict[str, str | None] = {}
    for champ, variantes in CHAMPS.items():
        colonnes[champ] = next(
            (entetes[v] for v in variantes if v in entetes), None)
    if not (colonnes["open"] and colonnes["high"] and colonnes["low"]
            and colonnes["close"]):
        return []
    bougies = []
    for ligne in lignes:
        try:
            bougie = {
                "open": float(ligne[colonnes["open"]].replace(",", ".")
                              if ligne[colonnes["open"]] else "nan"),
                "high": float(ligne[colonnes["high"]].replace(",", ".")
                              if ligne[colonnes["high"]] else "nan"),
                "low": float(ligne[colonnes["low"]].replace(",", ".")
                             if ligne[colonnes["low"]] else "nan"),
                "close": float(ligne[colonnes["close"]].replace(",", ".")
                               if ligne[colonnes["close"]] else "nan"),
            }
        except (TypeError, ValueError):
            continue
        if colonnes["time"] and ligne.get(colonnes["time"]):
            bougie["time"] = str(ligne[colonnes["time"]])
        if colonnes["volume"] and ligne.get(colonnes["volume"]):
            try:
                bougie["volume"] = float(ligne[colonnes["volume"]])
            except ValueError:
                pass
        bougies.append(bougie)
    bougies.sort(key=lambda b: b.get("time", ""))
    return bougies


class ConnecteurCtrader:
    """Catalogue des données OHLC locales, par instrument et unité de temps.

    Convention de nommage : `<instrument>_<unite>.csv`
    (ex. `nasdaq_m15.csv`, `btcusd_m1.csv`, `or_m30.csv`).
    """

    def __init__(self, dossier: str | None = None):
        self.dossier = dossier or config.CHEMIN_DONNEES_CTRADER

    def lister_instruments(self) -> dict[str, list[str]]:
        """{instrument: [unités de temps disponibles]} depuis les noms de fichiers."""
        instruments: dict[str, list[str]] = {}
        try:
            noms = sorted(os.listdir(self.dossier))
        except OSError:
            return instruments
        for nom in noms:
            if not nom.lower().endswith(".csv"):
                continue
            base = nom[:-4]
            if "_" not in base:
                continue
            instrument, unite = base.rsplit("_", 1)
            instruments.setdefault(instrument.lower(), []).append(unite.lower())
        return instruments

    def chemin(self, instrument: str, unite_temps: str) -> str:
        nom = f"{instrument}_{unite_temps}".lower()
        return os.path.join(self.dossier, nom + ".csv")

    def charger_ohlc(self, instrument: str, unite_temps: str,
                     limite: int | None = None) -> list[dict]:
        """Bougies OHLC (les plus récentes en dernier), éventuellement fenêtrées."""
        bougies = lire_csv(self.chemin(instrument, unite_temps))
        return bougies[-limite:] if limite else bougies

    def resume(self, instrument: str, unite_temps: str,
               limite: int = 120) -> str | None:
        """Résumé texte des données disponibles, à injecter dans un prompt.

        Renvoie None si aucune donnée n'est disponible pour ce couple
        instrument / unité de temps.
        """
        bougies = self.charger_ohlc(instrument, unite_temps, limite=limite)
        if not bougies:
            return None
        dernieres = bougies[-min(len(bougies), limite):]
        fermetures = [b["close"] for b in dernieres]
        premier, dernier = fermetures[0], fermetures[-1]
        variation = (dernier - premier) / premier * 100 if premier else 0.0
        plus_haut = max(b["high"] for b in dernieres)
        plus_bas = min(b["low"] for b in dernieres)
        date = dernieres[-1].get("time", "?")
        tendance = "haussière" if variation > 0.2 else (
            "baissière" if variation < -0.2 else "indécise / latérale")
        return (
            f"Données OHLC {instrument.upper()} en {unite_temps.upper()} "
            f"({len(dernieres)} dernières bougies, jusqu'au {date}) :\n"
            f"- Dernière clôture : {dernier}\n"
            f"- Variation sur la période : {variation:+.2f} % → tendance {tendance}\n"
            f"- Plus haut : {plus_haut} ; plus bas : {plus_bas}\n"
            f"- 10 dernières clôtures : "
            + ", ".join(f"{c}" for c in fermetures[-10:]))


def maintenant() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")
