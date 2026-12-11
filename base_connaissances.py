"""Base de connaissances boursières de STELLA AI + recherche documentaire (RAG).

Les connaissances sont stockées dans des fichiers Markdown du dossier
`connaissances/`. Chaque fichier commence par un titre `# ...` suivi de
sections `## ...`. Le texte est découpé en extraits ; à chaque question,
les extraits les plus pertinents (recherche lexicale, type BM25, sans
aucune dépendance externe) sont injectés dans le contexte de STELLA.

Ce module est purement local : il ne fait aucun appel réseau.
"""

import math
import os
import re
import unicodedata

import config

TAILLE_EXTRAIT = 700
CHEVAUCHEMENT = 150


def _normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return texte


def decouper(texte: str, taille: int = TAILLE_EXTRAIT,
             chevauchement: int = CHEVAUCHEMENT) -> list[str]:
    """Découpe un texte en extraits qui se chevauchent, sur les paragraphes."""
    paragraphes = [p.strip() for p in texte.split("\n\n") if p.strip()]
    extraits, courant = [], ""
    for paragraphe in paragraphes:
        if len(courant) + len(paragraphe) + 2 > taille and courant:
            extraits.append(courant.strip())
            mots = courant.split()
            queue = ""
            while len(queue) < chevauchement and mots:
                queue = mots.pop() + (" " + queue if queue else "")
            courant = queue
        courant += ("\n\n" if courant else "") + paragraphe
    if courant.strip():
        extraits.append(courant.strip())
    return extraits


def tokeniser(texte: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _normaliser(texte))


class BaseConnaissances:
    def __init__(self, dossier: str | None = None):
        self.dossier = dossier or config.CHEMIN_CONNAISSANCES
        self.extraits: list[dict] = []
        self._charger()

    def _charger(self):
        try:
            noms = sorted(
                n for n in os.listdir(self.dossier) if n.endswith(".md"))
        except OSError:
            noms = []
        for nom in noms:
            try:
                with open(os.path.join(self.dossier, nom),
                          "r", encoding="utf-8") as f:
                    texte = f.read()
            except OSError:
                continue
            titre = nom[:-3].replace("_", " ")
            premiere = texte.strip().splitlines()
            if premiere and premiere[0].startswith("# "):
                titre = premiere[0][2:].strip()
                texte = "\n".join(texte.strip().splitlines()[1:])
            for extrait in decouper(texte):
                self.extraits.append({"titre": titre, "texte": extrait})
        self._indexer()

    def _indexer(self):
        """Fréquences inversées pour la recherche lexicale (BM25 simplifié)."""
        self.df: dict[str, int] = {}
        self.tokens: list[list[str]] = []
        for extrait in self.extraits:
            mots = tokeniser(extrait["titre"] + " " + extrait["texte"])
            self.tokens.append(mots)
            for mot in set(mots):
                self.df[mot] = self.df.get(mot, 0) + 1
        self.n = len(self.extraits)
        self.longueurs = [len(m) for m in self.tokens]
        self.longueur_moyenne = (sum(self.longueurs) / self.n) if self.n else 0.0

    def _score(self, requete_mots: list[str], index: int,
               k1: float = 1.5, b: float = 0.75) -> float:
        mots = self.tokens[index]
        frequences: dict[str, int] = {}
        for mot in mots:
            frequences[mot] = frequences.get(mot, 0) + 1
        score = 0.0
        longueur = self.longueurs[index] or 1
        for mot in requete_mots:
            if mot not in frequences:
                continue
            nb_docs = self.df.get(mot, 0)
            idf = math.log(1 + (self.n - nb_docs + 0.5) / (nb_docs + 0.5))
            tf = frequences[mot]
            score += idf * tf * (k1 + 1) / (
                tf + k1 * (1 - b + b * longueur / (self.longueur_moyenne or 1)))
        return score

    def rechercher(self, requete: str, n: int = 3,
                   seuil: float = 1.0) -> list[dict]:
        """Extraits les plus pertinents pour la requête (score BM25)."""
        if not self.n:
            return []
        mots = tokeniser(requete)
        if not mots:
            return []
        resultats = []
        for i in range(self.n):
            score = self._score(mots, i)
            if score >= seuil:
                resultats.append({"titre": self.extraits[i]["titre"],
                                  "texte": self.extraits[i]["texte"],
                                  "score": score})
        resultats.sort(key=lambda r: r["score"], reverse=True)
        return resultats[:n]

    def contexte_pour(self, requete: str, n: int = 3) -> str:
        """Contexte de connaissances à injecter dans le prompt système."""
        resultats = self.rechercher(requete, n=n)
        if not resultats:
            return ""
        morceaux = [
            "Extraits de ta base de connaissances boursières (source de "
            "référence, à citer avec prudence) :"]
        for i, r in enumerate(resultats, 1):
            morceaux.append(f"[{i}] {r['titre']} :\n{r['texte']}")
        return "\n\n".join(morceaux)
