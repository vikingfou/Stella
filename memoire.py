"""Mémoire de STELLA, en deux niveaux.

- Mémoire de session : l'historique récent de la conversation, transmis à
  Mistral à chaque échange. Quand il devient trop long, un résumé automatique
  est généré (par le modèle) et l'historique est élagué.
- Mémoire durable : les règles définies avec l'utilisateur, ses préférences,
  ses souvenirs importants et les résumés d'analyses précédentes. Survit au
  redémarrage.
- Session sauvegardée : le résumé et la fin de la conversation en cours sont
  aussi écrits sur disque, pour reprendre une discussion sans repartir de zéro
  après fermeture de l'application.

La mémoire est gérée ICI, par l'application. L'API Mistral n'est jamais
utilisée comme stockage : on ne lui transmet que le contexte pertinent.
"""

import datetime
import json
import os

import config

CONTENU_RESUME = (
    "Résume en quelques phrases, en français, la conversation suivante avec ton "
    "utilisateur : garde les informations importantes (sujets discutés, analyses "
    "faites, décisions, préférences exprimées), perds les détails sans intérêt. "
    "Réponds uniquement par le résumé.\n\nConversation :\n"
)


class Memoire:
    def __init__(self, chemin_durable: str | None = None,
                 summariseur=None, chemin_session: str | None = None):
        """summariseur : fonction (texte_conversation) -> resume (appel API)."""
        self.chemin_durable = chemin_durable or config.CHEMIN_MEMOIRE_DURABLE
        self.chemin_session = (chemin_session
                               or self.chemin_durable + ".session.json")
        self.summariseur = summariseur
        self.historique: list[dict] = []
        self.resume_conversation = ""
        self.durable = self._charger_durable()
        self.charger_session()

    # ------------------------------------------------------------------
    # Mémoire durable
    # ------------------------------------------------------------------
    def _charger_durable(self) -> dict:
        try:
            with open(self.chemin_durable, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        data.setdefault("preferences", {})
        data.setdefault("regles", [])
        data.setdefault("souvenirs", [])
        data.setdefault("analyses", [])
        return data

    def _sauver_durable(self):
        try:
            with open(self.chemin_durable, "w", encoding="utf-8") as f:
                json.dump(self.durable, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def definir_preference(self, cle: str, valeur: str):
        self.durable["preferences"][cle] = valeur
        self._sauver_durable()

    def enregistrer_souvenir(self, texte: str):
        """Retient une information importante à long terme (projet, goût,
        contexte personnel), distincte du contexte temporaire."""
        texte = texte.strip()
        if not texte:
            return
        self.durable["souvenirs"].append({
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "texte": texte[:500],
        })
        self.durable["souvenirs"] = self.durable["souvenirs"][-50:]
        self._sauver_durable()

    def enregistrer_analyse(self, resume: str):
        self.durable["analyses"].append({
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "resume": resume.strip()[:800],
        })
        self.durable["analyses"] = self.durable["analyses"][-30:]
        self._sauver_durable()

    def contexte_durable(self) -> str:
        morceaux = []
        regles = [r for r in self.durable["regles"] if r.strip()]
        if regles:
            morceaux.append("Règles définies avec ton utilisateur :\n- " + "\n- ".join(regles))
        if self.durable["preferences"]:
            prefs = "; ".join(f"{k} : {v}" for k, v in self.durable["preferences"].items())
            morceaux.append(f"Préférences de ton utilisateur : {prefs}")
        if self.resume_conversation:
            morceaux.append("Résumé de la conversation en cours : " + self.resume_conversation)
        souvenirs = self.durable["souvenirs"]
        if souvenirs:
            texte = "\n".join(f"[{s['date']}] {s['texte']}" for s in souvenirs[-10:])
            morceaux.append("Souvenirs importants à long terme :\n" + texte)
        analyses = self.durable["analyses"]
        if analyses:
            derniers = analyses[-3:]
            texte = "\n".join(f"[{a['date']}] {a['resume']}" for a in derniers)
            morceaux.append("Tes dernières analyses :\n" + texte)
        return "\n\n".join(morceaux)

    # ------------------------------------------------------------------
    # Historique de session
    # ------------------------------------------------------------------
    def ajouter(self, role: str, contenu: str):
        self.historique.append({"role": role, "content": contenu})

    def messages_pour_api(self) -> list[dict]:
        """Historique fenêtré : résumé en tête + les derniers messages."""
        messages = []
        if self.resume_conversation:
            messages.append({"role": "system",
                             "content": "Résumé de ce qui s'est dit avant : "
                                        + self.resume_conversation})
        fenetre = self.historique[-config.MAX_MESSAGES_HISTORIQUE:]
        return messages + [dict(m) for m in fenetre]

    def resumer_si_necessaire(self):
        """Condense l'historique quand il dépasse le seuil défini."""
        if len(self.historique) < config.SEUIL_RESUME or not self.summariseur:
            return
        a_resumer = self.historique[:-config.MAX_MESSAGES_HISTORIQUE]
        if not a_resumer:
            return
        texte = "\n".join(
            (f"Utilisateur : {m['content']}" if m["role"] == "user"
             else f"STELLA : {m['content']}") for m in a_resumer)
        base = (self.resume_conversation + "\n\n" if self.resume_conversation else "")
        try:
            self.resume_conversation = self.summariseur(base + CONTENU_RESUME + texte)
        except Exception:
            return
        self.historique = self.historique[-config.MAX_MESSAGES_HISTORIQUE:]

    # ------------------------------------------------------------------
    # Session sauvegardée (survit au redémarrage)
    # ------------------------------------------------------------------
    def sauver_session(self):
        """Écrit le résumé et la fin de la conversation sur disque."""
        try:
            with open(self.chemin_session, "w", encoding="utf-8") as f:
                json.dump({
                    "resume": self.resume_conversation,
                    "historique": self.historique[
                        -config.MAX_MESSAGES_HISTORIQUE * 2:],
                }, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def charger_session(self):
        """Reprend la dernière conversation là où elle s'est arrêtée."""
        try:
            with open(self.chemin_session, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.resume_conversation = str(data.get("resume", ""))
            historique = data.get("historique", [])
            self.historique = [
                {"role": str(m.get("role", "user")),
                 "content": str(m.get("content", ""))}
                for m in historique
                if isinstance(m, dict)]
        except (OSError, ValueError):
            pass

    def reinitialiser_session(self):
        self.historique = []
        self.resume_conversation = ""
        try:
            os.unlink(self.chemin_session)
        except OSError:
            pass
