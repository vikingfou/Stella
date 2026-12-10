"""Tests du client Mistral : payload texte/vision, parsing, erreurs.

Les appels réseau sont simulés (mock de urlopen) : aucun test ne dépend
d'internet ni d'une vraie clé.
"""

import io
import json
import unittest
from unittest import mock
from urllib.error import HTTPError

import client_mistral


def _fausse_reponse(texte: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": texte}}]}


class FauxReponse:
    def __init__(self, texte: str):
        self._donnees = json.dumps(_fausse_reponse(texte)).encode("utf-8")

    def read(self) -> bytes:
        return self._donnees

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestPayload(unittest.TestCase):
    def test_payload_texte(self):
        payload = client_mistral.construire_payload(
            [{"role": "user", "content": "salut"}])
        self.assertEqual(payload["messages"][0]["content"], "salut")
        self.assertNotIn("image_url", json.dumps(payload))

    def test_image_attachee_au_dernier_message_user(self):
        messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "regarde ça"},
        ]
        payload = client_mistral.construire_payload(messages, image_base64="QUJD")
        contenu = payload["messages"][-1]["content"]
        self.assertIsInstance(contenu, list)
        self.assertEqual(contenu[0]["type"], "text")
        self.assertEqual(contenu[1]["type"], "image_url")
        self.assertIn("base64,QUJD", contenu[1]["image_url"])
        self.assertNotIn("image_url", json.dumps(payload["messages"][0]))

    def test_image_sans_message_user_refusee(self):
        with self.assertRaises(client_mistral.ErreurMistral):
            client_mistral.construire_payload(
                [{"role": "system", "content": "sys"}], image_base64="QUJD")

    def test_messages_non_mutes(self):
        messages = [{"role": "user", "content": "regarde ça"}]
        client_mistral.construire_payload(messages, image_base64="QUJD")
        self.assertEqual(messages[0]["content"], "regarde ça")


class TestEnvoi(unittest.TestCase):
    def test_reponse_parsee(self):
        with mock.patch.dict("os.environ", {"MISTRAL_API_KEY": "test"}), \
             mock.patch("urllib.request.urlopen",
                        return_value=FauxReponse("Bonjour !")):
            texte = client_mistral.envoyer_message(
                [{"role": "user", "content": "salut"}])
        self.assertEqual(texte, "Bonjour !")

    def test_cle_absente_leve_erreur(self):
        with mock.patch.dict("os.environ", {}, clear=True), \
             mock.patch.object(client_mistral.config, "CHEMIN_CLE",
                               "/inexistant/cle.local"):
            with self.assertRaises(client_mistral.ErreurMistral):
                client_mistral.envoyer_message([{"role": "user", "content": "x"}])

    def test_erreur_401(self):
        erreur = HTTPError("url", 401, "Unauthorized", None, io.BytesIO(b""))
        with mock.patch.dict("os.environ", {"MISTRAL_API_KEY": "test"}), \
             mock.patch("urllib.request.urlopen", side_effect=erreur):
            with self.assertRaises(client_mistral.ErreurMistral) as ctx:
                client_mistral.envoyer_message([{"role": "user", "content": "x"}])
            self.assertEqual(ctx.exception.code, 401)

    def test_erreur_402_budget_api_explicite(self):
        corps = json.dumps({"message": "You need a subscription to access this API.",
                            "code": "2314", "type": "billing_no_api_budget_configured"})
        erreur = HTTPError("url", 402, "Payment Required", None,
                           io.BytesIO(corps.encode("utf-8")))
        with mock.patch.dict("os.environ", {"MISTRAL_API_KEY": "test"}), \
             mock.patch("urllib.request.urlopen", side_effect=erreur):
            with self.assertRaises(client_mistral.ErreurMistral) as ctx:
                client_mistral.envoyer_message([{"role": "user", "content": "x"}])
            self.assertEqual(ctx.exception.code, 402)
            self.assertIn("pay-as-you-go", str(ctx.exception))

    def test_modele_vision_avec_image(self):
        with mock.patch("urllib.request.urlopen",
                        return_value=FauxReponse("je vois")) as faux, \
             mock.patch.dict("os.environ", {"MISTRAL_API_KEY": "test"}):
            client_mistral.envoyer_message(
                [{"role": "user", "content": "regarde"}], image_base64="QUJD")
            payload = json.loads(faux.call_args.args[0].data)
            self.assertEqual(payload["model"], client_mistral.config.MODELE_VISION)
            contenu = payload["messages"][-1]["content"]
            self.assertEqual(contenu[1]["type"], "image_url")


if __name__ == "__main__":
    unittest.main()
