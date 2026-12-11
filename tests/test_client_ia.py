"""Tests du client IA multi-fournisseurs (Gemini + dispatch Mistral).

Aucun appel réseau : tout est simulé.
"""

import io
import json
import unittest
from unittest import mock
from urllib.error import HTTPError

import client_ia
import config


class TestReessais(unittest.TestCase):
    """Les erreurs réseau déclenchent des réessais automatiques."""

    def setUp(self):
        self.reveil = mock.patch("time.sleep", lambda s: None)
        self.reveil.start()
        self.addCleanup(self.reveil.stop)

    def test_reussite_apres_deux_echecs_reseau(self):
        reponses = [client_ia.ErreurIA("délai dépassé"),
                    client_ia.ErreurIA("délai dépassé"),
                    "réponse enfin obtenue"]
        def faux_envoi(*args, **kwargs):
            resultat = reponses.pop(0)
            if isinstance(resultat, Exception):
                raise resultat
            return resultat
        with mock.patch.object(client_ia, "_envoyer_une_fois",
                               side_effect=faux_envoi):
            texte = client_ia.envoyer_message([{"role": "user", "content": "x"}])
        self.assertEqual(texte, "réponse enfin obtenue")

    def test_abandon_apres_toutes_les_tentatives(self):
        with mock.patch.object(client_ia, "_envoyer_une_fois",
                               side_effect=client_ia.ErreurIA("délai dépassé")):
            with self.assertRaises(client_ia.ErreurIA):
                client_ia.envoyer_message([{"role": "user", "content": "x"}])

    def test_pas_de_reessai_sur_erreur_definitive(self):
        appels = []
        def faux_envoi(*args, **kwargs):
            appels.append(1)
            raise client_ia.ErreurIA("clé invalide", 400)
        with mock.patch.object(client_ia, "_envoyer_une_fois",
                               side_effect=faux_envoi):
            with self.assertRaises(client_ia.ErreurIA):
                client_ia.envoyer_message([{"role": "user", "content": "x"}])
        self.assertEqual(len(appels), 1)

    def test_reessai_sur_erreur_serveur_500(self):
        appels = []
        def faux_envoi(*args, **kwargs):
            appels.append(1)
            if len(appels) < 2:
                raise client_ia.ErreurIA("serveur surchargé", 503)
            return "ok"
        with mock.patch.object(client_ia, "_envoyer_une_fois",
                               side_effect=faux_envoi):
            self.assertEqual(client_ia.envoyer_message(
                [{"role": "user", "content": "x"}]), "ok")
        self.assertEqual(len(appels), 2)


def _reponse_gemini(texte: str) -> dict:
    return {"candidates": [{"content": {"role": "model",
                                        "parts": [{"text": texte}]}}]}


class FauxReponse:
    def __init__(self, corps: bytes):
        self._corps = corps

    def read(self) -> bytes:
        return self._corps

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestPayloadGemini(unittest.TestCase):
    def test_system_separe_et_roles_convertis(self):
        messages = [
            {"role": "system", "content": "tu es STELLA"},
            {"role": "user", "content": "salut"},
            {"role": "assistant", "content": "coucou"},
            {"role": "user", "content": "que vois-tu ?"},
        ]
        payload = client_ia.construire_payload_gemini(messages)
        self.assertEqual(payload["systemInstruction"]["parts"][0]["text"],
                         "tu es STELLA")
        roles = [c["role"] for c in payload["contents"]]
        self.assertEqual(roles, ["user", "model", "user"])
        self.assertNotIn("system", json.dumps(payload["contents"]))

    def test_image_sur_dernier_message_user(self):
        messages = [{"role": "user", "content": "regarde"}]
        payload = client_ia.construire_payload_gemini(messages, image_base64="QUJD")
        parties = payload["contents"][0]["parts"]
        self.assertEqual(parties[0], {"text": "regarde"})
        self.assertEqual(parties[1]["inline_data"]["mime_type"], "image/png")
        self.assertEqual(parties[1]["inline_data"]["data"], "QUJD")

    def test_image_sans_user_refusee(self):
        with self.assertRaises(client_ia.ErreurIA):
            client_ia.construire_payload_gemini(
                [{"role": "system", "content": "sys"}], image_base64="QUJD")

    def test_messages_non_mutes(self):
        messages = [{"role": "user", "content": "regarde"}]
        client_ia.construire_payload_gemini(messages, image_base64="QUJD")
        self.assertEqual(messages[0]["content"], "regarde")


class TestEnvoiGemini(unittest.TestCase):
    def test_envoi_et_parsing(self):
        with mock.patch.object(config, "FOURNISSEUR", "gemini"), \
             mock.patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), \
             mock.patch("urllib.request.urlopen",
                        return_value=FauxReponse(
                            json.dumps(_reponse_gemini("Bonjour !")).encode())):
            texte = client_ia.envoyer_message([{"role": "user", "content": "salut"}])
        self.assertEqual(texte, "Bonjour !")

    def test_cle_absente(self):
        with mock.patch.object(config, "FOURNISSEUR", "gemini"), \
             mock.patch.dict("os.environ", {}, clear=True), \
             mock.patch.object(config, "CHEMIN_CLE_GEMINI",
                               "/inexistant/cle.local"):
            with self.assertRaises(client_ia.ErreurIA):
                client_ia.envoyer_message([{"role": "user", "content": "x"}])

    def test_erreur_429_quota(self):
        erreur = HTTPError("url", 429, "Too Many Requests", None, io.BytesIO(b""))
        with mock.patch.object(config, "FOURNISSEUR", "gemini"), \
             mock.patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), \
             mock.patch("urllib.request.urlopen", side_effect=erreur):
            with self.assertRaises(client_ia.ErreurIA) as ctx:
                client_ia.envoyer_message([{"role": "user", "content": "x"}])
            self.assertIn("Quota gratuit", str(ctx.exception))

    def test_erreur_cle_invalide(self):
        corps = json.dumps({"error": {"message": "API key not valid"}})
        erreur = HTTPError("url", 400, "Bad Request", None,
                           io.BytesIO(corps.encode()))
        with mock.patch.object(config, "FOURNISSEUR", "gemini"), \
             mock.patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), \
             mock.patch("urllib.request.urlopen", side_effect=erreur):
            with self.assertRaises(client_ia.ErreurIA) as ctx:
                client_ia.envoyer_message([{"role": "user", "content": "x"}])
            self.assertIn("aistudio.google.com/apikey", str(ctx.exception))


class TestDispatch(unittest.TestCase):
    def test_dispatch_vers_local_par_defaut(self):
        self.assertEqual(config.FOURNISSEUR, "local")

    def test_dispatch_vers_local(self):
        import client_local
        with mock.patch.object(config, "FOURNISSEUR", "local"), \
             mock.patch("client_local.envoyer_message",
                        return_value="réponse locale") as faux:
            texte = client_ia.envoyer_message([{"role": "user", "content": "x"}])
        self.assertEqual(texte, "réponse locale")
        faux.assert_called_once()

    def test_erreur_locale_convertie(self):
        import client_local
        with mock.patch.object(config, "FOURNISSEUR", "local"), \
             mock.patch("client_local.envoyer_message",
                        side_effect=client_local.ErreurLocal("moteur absent")):
            with self.assertRaises(client_ia.ErreurIA) as ctx:
                client_ia.envoyer_message([{"role": "user", "content": "x"}])
            self.assertIn("moteur absent", str(ctx.exception))

    def test_dispatch_vers_mistral(self):
        with mock.patch.object(config, "FOURNISSEUR", "mistral"), \
             mock.patch("client_mistral.envoyer_message",
                        return_value="réponse mistral") as faux:
            texte = client_ia.envoyer_message([{"role": "user", "content": "x"}])
        self.assertEqual(texte, "réponse mistral")
        faux.assert_called_once()

    def test_erreur_mistral_convertie(self):
        import client_mistral
        with mock.patch.object(config, "FOURNISSEUR", "mistral"), \
             mock.patch("client_mistral.envoyer_message",
                        side_effect=client_mistral.ErreurMistral("402", 402)):
            with self.assertRaises(client_ia.ErreurIA) as ctx:
                client_ia.envoyer_message([{"role": "user", "content": "x"}])
            self.assertEqual(ctx.exception.code, 402)


if __name__ == "__main__":
    unittest.main()
