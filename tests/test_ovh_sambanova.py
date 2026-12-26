"""(18/12) OVHcloud AI Endpoints (sans clé) et SambaNova : petits secours gratuits."""
import os
import unittest
from unittest import mock

from robot import ia, credits


class TestOvhSambanova(unittest.TestCase):
    def test_ovh_jamais_de_cle(self):
        with mock.patch.dict(os.environ, {"OVH_IA": "1", "OVH_API_KEY": "x" * 40}):
            self.assertNotIn("Authorization", ia.entetes("ovh"))       # avec une clé, OVH facture : jamais envoyée

    def test_ovh_seulement_sur_github(self):
        env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "OVH_IA", "SIMULATION")}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(ia.a_cle("ovh"))                          # tests : aucun appel réseau
        with mock.patch.dict(os.environ, dict(env, GITHUB_ACTIONS="true")):
            self.assertTrue(ia.a_cle("ovh"))
        with mock.patch.dict(os.environ, dict(env, GITHUB_ACTIONS="true", OVH_IA="0")):
            self.assertFalse(ia.a_cle("ovh"))

    def test_sambanova_avec_sa_cle(self):
        with mock.patch.dict(os.environ, {"SAMBANOVA_API_KEY": "cle-essai"}):
            self.assertTrue(ia.a_cle("sambanova"))
            self.assertEqual(ia.entetes("sambanova")["Authorization"], "Bearer cle-essai")

    def test_petits_secours_jamais_comptes(self):
        self.assertTrue(ia.secours_seulement("ovh") and ia.secours_seulement("sambanova"))
        essayes = []
        with mock.patch.object(ia, "a_cle", lambda f: f in ("ovh", "sambanova")), \
             mock.patch.object(credits, "_essai_texte", lambda f: essayes.append(f) or (True, "ok")), \
             mock.patch.object(credits, "_essai_image", lambda f: essayes.append(f) or (True, "ok")), \
             mock.patch.object(credits, "en_fabrication", lambda: 0):
            ok = credits.verifier(journal=lambda *a: None)[0]
        self.assertEqual(essayes, [])                                  # SambaNova (20 par jour) jamais vidé par la garde
        self.assertFalse(ok)
        with mock.patch.object(ia, "a_cle", lambda f: f in ("ovh", "sambanova")):
            self.assertTrue(ia.epuisees_pour_la_journee())             # OVH seul ne suffit pas à faire une vidéo

    def test_limite_du_jour_sambanova_par_modele(self):
        ia._MORTS.discard(("sambanova", "gpt-oss-120b")); ia._SAUTES.discard("sambanova")
        ia._mort("sambanova", "gpt-oss-120b", 429, "Rate limit exceeded: requests per day")
        self.assertIn(("sambanova", "gpt-oss-120b"), ia._MORTS)
        self.assertNotIn("sambanova", ia._SAUTES)                      # gemma-4-31B-it reste essayable
        ia._MORTS.discard(("sambanova", "gpt-oss-120b")); ia.JOUR_VU.discard("sambanova")

    def _qui_repond(self, demande, consigne, texte, *plus):
        """Les fournisseurs appelés pour une demande : Groq est saturé, OVH répond."""
        appels = []

        def appel(fourn, *a, **k):
            appels.append(fourn)
            if fourn == "ovh":
                return '{"ok": true}'
            raise ValueError("réponse sans JSON")
        with mock.patch.object(ia, "a_cle", lambda f: f in ("groq", "ovh")), \
             mock.patch.object(ia, "_SAUTES", set()), mock.patch.object(ia, "_MORTS", set()), \
             mock.patch.object(ia, "modeles", lambda f, vision=False: ("m",)), \
             mock.patch.object(ia, "_image_b64", lambda c: "x" * 5000), \
             mock.patch.object(ia, "_appel", appel):
            try:
                demande(consigne, texte, *plus, journal=lambda *a: None)
            except ia.AucuneIA:
                pass
        return appels

    def test_ovh_seulement_les_demandes_tres_courtes(self):
        """(26/12) sans clé, OVH refuse plus de 1 000 signes, consigne comprise (vu : 1 320 refusés, 820 acceptés)."""
        self.assertIn("ovh", self._qui_repond(ia.demander_json, "Réponds en JSON.", "Une question courte."))
        self.assertIn("groq", self._qui_repond(ia.demander_json, "Réponds en JSON.", "mot " * 300))
        self.assertNotIn("ovh", self._qui_repond(ia.demander_json, "Réponds en JSON.", "mot " * 300))
        self.assertNotIn("ovh", self._qui_repond(ia.demander_json, "c" * 600, "t" * 600))     # la consigne compte
        self.assertIn("ovh", self._qui_repond(ia.regarder_json, "Réponds en JSON.", "Que vois-tu ?", ["a.jpg"]))
        self.assertNotIn("ovh", self._qui_repond(ia.regarder_json, "c" * 1100, "Que vois-tu ?", ["a.jpg"]))

    def test_grand_modele_moe(self):
        self.assertIsNone(ia.PETIT_TEXTE.search("Qwen3.5-397B-A17B"))
        self.assertIsNotNone(ia.PETIT_TEXTE.search("qwen3-vl-30b-a3b"))
        self.assertIsNotNone(ia.PETIT_TEXTE.search("llama-3.1-8b-instant"))
        self.assertIn(("ovh", "Qwen3.5-397B-A17B"), ia.GRANDS)


if __name__ == "__main__":
    unittest.main()
