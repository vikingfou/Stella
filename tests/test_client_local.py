"""Tests du moteur IA local (client Ollama). Aucun appel réseau : tout est simulé."""

import io
import json
import unittest
import urllib.error
from unittest import mock

import client_local
import config


def _fausse_reponse(corps: dict, code: int | None = None):
    contexte = mock.MagicMock()
    contexte.__enter__ = lambda s: mock.MagicMock(
        read=lambda: json.dumps(corps).encode("utf-8"))
    contexte.__exit__ = lambda s, *a: None
    return contexte


class TestPayload(unittest.TestCase):
    def test_conversion_des_messages(self):
        messages = [{"role": "system", "content": "tu es STELLA"},
                    {"role": "user", "content": "bonjour"}]
        payload = client_local.construire_payload_local(messages)
        self.assertEqual(payload["model"], config.MODELE_LOCAL)
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(payload["messages"][1]["content"], "bonjour")
        self.assertNotIn("images", payload["messages"][1])

    def test_image_jointe_au_dernier_message_utilisateur(self):
        messages = [{"role": "user", "content": "que vois-tu ?"}]
        payload = client_local.construire_payload_local(messages, "QUJD")
        self.assertEqual(payload["messages"][0]["images"], ["QUJD"])

    def test_image_sans_message_utilisateur_refusee(self):
        with self.assertRaises(client_local.ErreurLocal):
            client_local.construire_payload_local(
                [{"role": "assistant", "content": "x"}], "QUJD")


class TestEnvoi(unittest.TestCase):
    def test_reponse_extraite(self):
        corps = {"message": {"role": "assistant", "content": "  coucou  "}}
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               return_value=_fausse_reponse(corps)):
            texte = client_local.envoyer_message(
                [{"role": "user", "content": "salut"}])
        self.assertEqual(texte, "coucou")

    def test_modele_remplace_a_la_volee(self):
        corps = {"message": {"content": "ok"}}
        avec_url = {}
        def faux_urlopen(requete, timeout=None):
            avec_url["data"] = json.loads(requete.data.decode("utf-8"))
            return _fausse_reponse(corps)
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               side_effect=faux_urlopen):
            client_local.envoyer_message(
                [{"role": "user", "content": "x"}], modele="autre:8b")
        self.assertEqual(avec_url["data"]["model"], "autre:8b")

    def test_reponse_vide_erreur(self):
        corps = {"message": {"content": ""}}
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               return_value=_fausse_reponse(corps)):
            with self.assertRaises(client_local.ErreurLocal):
                client_local.envoyer_message([{"role": "user", "content": "x"}])

    def test_moteur_absent_message_clair(self):
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               side_effect=OSError("refusé")):
            with self.assertRaises(client_local.ErreurLocal) as contexte:
                client_local.envoyer_message([{"role": "user", "content": "x"}])
            self.assertIn("Ollama", str(contexte.exception))

    def test_modele_manquant_suggere_le_pull(self):
        erreur = urllib.error.HTTPError(
            "http://127.0.0.1:11434/api/chat", 404, "not found", None,
            io.BytesIO(b"model 'qwen2.5:7b' not found"))
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               side_effect=erreur):
            with self.assertRaises(client_local.ErreurLocal) as contexte:
                client_local.envoyer_message([{"role": "user", "content": "x"}])
            self.assertIn("ollama pull", str(contexte.exception))

    def test_disponible(self):
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               return_value=_fausse_reponse({})):
            self.assertTrue(client_local.disponible())
        with mock.patch.object(client_local.urllib.request, "urlopen",
                               side_effect=OSError("non")):
            self.assertFalse(client_local.disponible())


if __name__ == "__main__":
    unittest.main()
