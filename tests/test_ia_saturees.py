"""(20/12) Rome empire arrêtée 3 fois « faute d'IA » : un fournisseur saturé à la minute faisait attendre et réessayer tous ses
modèles jusqu'à la fin du temps permis ; OVH, libre, n'était jamais appelé. Un fournisseur saturé passe maintenant APRÈS les autres."""
import io
import unittest
import urllib.error
from unittest import mock

from robot import ia


def _refus(code, texte):
    return urllib.error.HTTPError("http://x", code, "refus", {}, io.BytesIO(texte.encode()))


class TestSatureesALaFin(unittest.TestCase):
    def setUp(self):
        ia._SAUTES.clear(); ia._MORTS.clear(); ia.JOUR_VU.clear()

    def test_saturee_puis_libre_sans_attendre(self):
        appels = []

        def appel(fourn, modele, *a, **k):
            appels.append(fourn)
            if fourn != "ovh":
                raise _refus(429, "Rate limit reached: tokens per minute (TPM). Please try again in 41s")
            return '{"ok": true}'

        essais = [("gemini", "g1"), ("gemini", "g2"), ("groq", "q1"), ("ovh", "o1")]
        with mock.patch.object(ia, "ordre_des_essais", return_value=essais), \
                mock.patch.object(ia, "_appel", side_effect=appel), \
                mock.patch.object(ia.time, "sleep") as dort:
            d, qui = ia.demander_json("c", "t", journal=lambda *a: None)
        self.assertEqual(qui, "ovh:o1")
        self.assertEqual(appels, ["gemini", "groq", "ovh"])      # un seul essai par fournisseur saturé
        dort.assert_not_called()

    def test_deuxieme_tour_sur_les_satures(self):
        n = {"groq": 0}

        def appel(fourn, modele, *a, **k):
            n["groq"] += 1
            if n["groq"] == 1:
                raise _refus(429, "Rate limit reached: requests per minute")
            return '{"ok": 1}'

        with mock.patch.object(ia, "ordre_des_essais", return_value=[("groq", "q1")]), \
                mock.patch.object(ia, "_appel", side_effect=appel), mock.patch.object(ia.time, "sleep"):
            d, qui = ia.demander_json("c", "t", journal=lambda *a: None)
        self.assertEqual(qui, "groq:q1")
        self.assertEqual(n["groq"], 2)


class TestGroqTropLong(unittest.TestCase):
    """(20/12) le 413 de Groq dit « …/settings/billing » : Groq était mis de côté pour toute la fabrication."""
    def setUp(self):
        ia._SAUTES.clear(); ia._MORTS.clear(); ia.JOUR_VU.clear()

    def test_413_ne_met_pas_groq_de_cote(self):
        corps = ("Request too large for model `openai/gpt-oss-120b` on tokens per minute (TPM): Limit 8000, Requested 21000, "
                 "please reduce your message size and try again. Need more tokens? Upgrade to Dev Tier today at "
                 "https://console.groq.com/settings/billing")
        ia._mort("groq", "openai/gpt-oss-120b", 413, corps)
        self.assertNotIn("groq", ia._SAUTES)
        self.assertNotIn(("groq", "openai/gpt-oss-120b"), ia._MORTS)

    def test_reponse_plafonnee_puis_acceptee(self):
        vus = []

        def appel(fourn, modele, msgs, temperature, max_tokens, **k):
            vus.append(max_tokens)
            if max_tokens > 4000:
                raise _refus(413, "Request too large on tokens per minute (TPM): Limit 8000, Requested 21000. billing")
            return '{"ok": 1}'

        with mock.patch.object(ia, "ordre_des_essais", return_value=[("groq", "q1")]), \
                mock.patch.object(ia, "_appel", side_effect=appel), mock.patch.object(ia.time, "sleep"):
            d, qui = ia.demander_json("c", "t" * 20000, max_tokens=12000, journal=lambda *a: None)
        self.assertEqual(qui, "groq:q1")
        self.assertEqual(vus[0], 12000)
        self.assertLessEqual(vus[-1], 4000)

    def test_raison_dans_le_message(self):
        ia._SAUTES.add("mistral"); ia.RAISONS["mistral"] = "402 You need a subscription"
        with mock.patch.object(ia, "ordre_des_essais", return_value=[("mistral", "m")]):
            with self.assertRaises(ia.AucuneIA) as e:
                ia.demander_json("c", "t", journal=lambda *a: None)
        self.assertIn("subscription", str(e.exception))


if __name__ == "__main__":
    unittest.main()
