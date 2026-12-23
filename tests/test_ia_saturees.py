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


class TestSimulationZero(unittest.TestCase):
    """(20/12, 5e arrêt de Rome empire) creer.yml pose SIMULATION=0 : ce n'est PAS une simulation (OVH jamais appelé avant)."""

    def test_ovh_actif_sur_github_avec_simulation_0(self):
        with mock.patch.dict(ia.os.environ, {"SIMULATION": "0", "GITHUB_ACTIONS": "true"}, clear=False):
            ia.os.environ.pop("OVH_IA", None)
            self.assertFalse(ia.simulation())
            self.assertTrue(ia.a_cle("ovh"))
        with mock.patch.dict(ia.os.environ, {"SIMULATION": "1", "GITHUB_ACTIONS": "true"}, clear=False):
            self.assertTrue(ia.simulation())
            self.assertFalse(ia.a_cle("ovh"))


class TestJsonMalFormeGroq(unittest.TestCase):
    def setUp(self):
        ia._SAUTES.clear(); ia._MORTS.clear(); ia.JOUR_VU.clear()

    def test_deuxieme_essai_apres_failed_generation(self):
        n = []

        def appel(fourn, modele, *a, **k):
            n.append(k.get("json_libre"))
            if len(n) == 1:
                raise _refus(400, '{"error":{"message":"Failed to validate JSON. Please adjust your prompt. See '
                                  "'failed_generation' for more details.\"}}")
            return '{"ok": true}'

        with mock.patch.object(ia, "ordre_des_essais", return_value=[("groq", "openai/gpt-oss-120b")]), \
                mock.patch.object(ia, "_appel", side_effect=appel):
            d, qui = ia.demander_json("c", "t", journal=lambda *a: None)
        self.assertEqual(n, [False, True])                 # 2e essai sans le mode JSON du fournisseur
        self.assertEqual(d, {"ok": True})


class TestReflexionCourteGroq(unittest.TestCase):
    """23/12 (Pompéi) : réponse vide de Groq, toute la place était prise par la réflexion du modèle."""

    def _corps(self, fourn, modele, max_tokens):
        import json
        vus = []

        class Rep:
            headers = {}
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b'{"choices": [{"message": {"content": "{}"}}]}'

        def ouvrir(req, timeout=0):
            vus.append(json.loads(req.data)); return Rep()
        with mock.patch("urllib.request.urlopen", side_effect=ouvrir), \
                mock.patch.dict(ia.os.environ, {"GROQ_API_KEY": "essai", "GEMINI_API_KEY": "essai"}):
            ia._appel(fourn, modele, [], 0.5, max_tokens)
        return vus[0]

    def test_reflexion_courte_quand_la_place_est_comptee(self):
        self.assertEqual(self._corps("groq", "openai/gpt-oss-120b", 3600).get("reasoning_effort"), "low")
        self.assertNotIn("reasoning_effort", self._corps("groq", "openai/gpt-oss-120b", 5000))
        self.assertNotIn("reasoning_effort", self._corps("groq", "qwen/qwen3.8-27b", 3600))
        self.assertNotIn("reasoning_effort", self._corps("gemini", "gemini-3.8-flash", 3600))


class TestRefaireSansIA(unittest.TestCase):
    def test_refaire_remis_en_file_au_lieu_de_planter(self):
        import inspect
        from robot import principal
        src = inspect.getsource(principal.refaire_video)
        self.assertIn("avec_ia(lambda: refaire.preparer", src)


class TestReecritureEcarteUnModele(unittest.TestCase):
    """(20/12, Rome empire) un modèle raté à la réécriture n'écarte que CE modèle, pas tout son fournisseur."""

    def test_exclure_un_modele(self):
        from robot import ia
        from unittest import mock
        with mock.patch.object(ia, "disponibles", return_value=["ovh"]), \
                mock.patch.object(ia, "modeles", return_value=["Meta-Llama-3_3-70B-Instruct", "gpt-oss-120b"]):
            essais = ia.ordre_des_essais(("ovh:Meta-Llama-3_3-70B-Instruct",), True, True)
            self.assertIn(("ovh", "gpt-oss-120b"), essais)
            self.assertNotIn(("ovh", "Meta-Llama-3_3-70B-Instruct"), essais)
            self.assertEqual(ia.ordre_des_essais(("ovh",), True, True), [])

    def test_reecrire(self):
        from robot import ia, recit
        from unittest import mock
        vus, lignes = [], []

        def faux(*a, exclure=(), **k):
            vus.append(tuple(exclure))
            raise ia.AucuneIA("ovh Meta-Llama-3_3-70B-Instruct : réponse sans JSON")
        script = {"titre": "t", "phrases": [{"ecrit": "Une phrase."}]}
        with mock.patch.object(ia, "demander_json", side_effect=faux):
            self.assertIsNone(recit.reecrire(script, {"titre": "t"}, [], [], "histoire", lignes.append))
        self.assertEqual(vus[1], ("ovh:Meta-Llama-3_3-70B-Instruct",))
        self.assertTrue(any("essai de réécriture raté" in l for l in lignes))

    def test_etat_sur_une_ligne(self):
        from robot import ia
        ia.RAISONS["gemini:x"] = '404 [{\n  "error": {\n    "code": 404'
        ia._MORTS.add(("gemini", "x"))
        try:
            self.assertNotIn("\n", ia.etat())
        finally:
            ia._MORTS.discard(("gemini", "x")); ia.RAISONS.pop("gemini:x", None)


class TestAttenteConseillee(unittest.TestCase):
    """(21/12, Rome empire) Groq demande d'attendre ~47 s : le robot attend ce temps-là au lieu de 10 puis 20 s."""

    def test_lecture(self):
        from robot import ia
        bas = ("rate limit reached for model `openai/gpt-oss-120b` on tokens per minute (tpm): limit 8000, used 6379, "
               "requested 7928. please try again in 47.3025s.")
        self.assertAlmostEqual(ia.attente_conseillee(bas), 47.3025)
        self.assertEqual(ia.attente_conseillee("try again in 1m5.5s"), 65.5)
        self.assertEqual(ia.attente_conseillee("x", {"retry-after": "30"}), 30.0)
        self.assertIsNone(ia.attente_conseillee("rate limit exceeded"))

    def test_attend_le_temps_demande(self):
        import io, urllib.error
        from unittest import mock
        from robot import ia
        corps = (b'{"error":{"message":"Rate limit reached for model `openai/gpt-oss-120b` on tokens per minute (TPM): '
                 b'Limit 8000, Used 6379, Requested 7928. Please try again in 47.3s."}}')
        appels, pauses = [], []

        def faux(f, m, *a, **k):
            appels.append(f)
            if len(appels) <= 2:
                raise urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(corps))
            return '{"ok": 1}'
        with mock.patch.object(ia, "ordre_des_essais", return_value=[("groq", "openai/gpt-oss-120b")]), \
                mock.patch.object(ia, "_appel", side_effect=faux), \
                mock.patch.object(ia.time, "sleep", side_effect=pauses.append), \
                mock.patch.object(ia, "_SAUTES", set()), mock.patch.object(ia, "_MORTS", set()):
            d, qui = ia.demander_json("c", "t", journal=lambda *a: None)
        self.assertEqual(d.get("ok"), 1)
        self.assertGreaterEqual(max(pauses), 47)


class TestRecitVide(unittest.TestCase):
    """21/12 (Rome empire) : une IA rend un récit vide → nouvel essai avec un autre modèle, plus de plantage."""

    def test_recit_vide_autre_modele(self):
        from unittest import mock
        from robot import recit
        bon = {"phrases": [{"ecrit": f"En {1000 + i}, il se passe la chose numéro {i} dans l'empire."} for i in range(14)],
               "titre": "Essai", "accroche": "Essai", "question": "Et toi ?"}
        vus = []

        def faux(*a, **k):
            vus.append(tuple(k.get("exclure") or ()))
            return ({"phrases": []}, "groq:vide") if len(vus) == 1 else (dict(bon), "ovh:bon")
        with mock.patch.object(recit.ia, "demander_json", side_effect=faux), \
                mock.patch("robot.squelette.squelette", return_value=[]):
            s = recit.ecrire({"titre": "Rome"}, [], "histoire", journal=lambda *a: None)
        self.assertEqual(vus[1], ("groq:vide",))
        self.assertGreaterEqual(len(s["phrases"]), 5)


class TestReecritureModeleEnveloppe(unittest.TestCase):
    """21/12 (Rome empire) : « temps écoulé (openrouter ~x:free : …) » → ce modèle est bien écarté ; aiguilleurs « ~ » jamais pris."""

    def test_modele_dans_message_enveloppe(self):
        from robot import recit
        self.assertEqual(recit.modele_rate("temps écoulé (openrouter ~recursive/flint-latest:free : pas de JSON)"),
                         "openrouter:~recursive/flint-latest:free")
        self.assertEqual(recit.modele_rate("groq openai/gpt-oss-120b 400 : x"), "groq:openai/gpt-oss-120b")
        self.assertIsNone(recit.modele_rate("temps écoulé (aucun modèle libre en ce moment)"))

    def test_aiguilleur_openrouter_ecarte(self):
        import json
        from unittest import mock
        from robot import ia
        donnees = {"data": [{"id": "~recursive/flint-latest:free", "context_length": 10**7},
                            {"id": "recursive/flint-v1.1:free", "context_length": 10**7},
                            {"id": "openrouter/auto:free", "context_length": 10**7},
                            {"id": "scaledown/toolcall:free", "context_length": 10**7},
                            {"id": "z-ai/glm-5.3:free", "context_length": 1000}]}
        rep = mock.Mock(); rep.read.return_value = json.dumps(donnees).encode()
        with mock.patch("urllib.request.urlopen", return_value=rep):
            self.assertEqual(ia._modeles_openrouter(), ("z-ai/glm-5.3:free",))
