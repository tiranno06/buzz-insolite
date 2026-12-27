"""(22/12, demandes n° 8 et 10 de l'auteur) moins d'appels aux IA, et tout vérifié AVANT le dessin."""
import copy
import os
import tempfile
import unittest
from unittest import mock

from robot import brouillon, controle, credits, ia, montage, principal, recit, voix


def _texte(n=8):
    return {"format": "histoire", "_recit": {"auteur": "groq:openai/gpt-oss-120b"}, "phrases": [
        {"ecrit": f"En {1200 + i}, le chef prend la ville numéro {i}.", "voix": "x", "annee": 1200 + i, "temps": 1} for i in range(n)]}


class TestUneSeuleQuestion(unittest.TestCase):
    def test_verificateur_et_lecteur_ensemble(self):
        appels = []

        def rep(consigne, texte, **k):
            appels.append(k.get("exclure"))
            return {"problemes": [{"phrase": 2, "type": "faux", "explication": "mauvaise date"}], "note": 8.5,
                    "a_ameliorer": [], "promesse_tenue": True}, "gemini:gemini-3.8-flash"
        with mock.patch.object(ia, "demander_json", rep):
            qui, faits, lecture = recit.examiner(_texte(), [], lambda *a: None)
        self.assertEqual([x[0] for x in appels], ["groq"])                      # une question, posée à un AUTRE que l'auteur
        self.assertEqual((qui, len(faits), lecture["note"]), ("gemini:gemini-3.8-flash", 1, 8.5))

    def test_reponse_incomplete_deux_questions(self):
        with mock.patch.object(ia, "demander_json", lambda *a, **k: ({"problemes": []}, "g:m")), \
                mock.patch.object(recit, "relire", return_value=("a", [])) as r, \
                mock.patch.object(recit, "lire", return_value={"note": 9}) as l:
            self.assertEqual(recit.examiner(_texte(), [], lambda *a: None), ("a", [], {"note": 9}))
        self.assertTrue(r.called and l.called)

    def test_marque_de_reecriture_manquee_effacee(self):
        """Rome empire, 20-21/12 : après UNE réécriture manquée, le nouvel essai ne pouvait jamais réussir."""
        s = _texte()
        s["_recit"]["reecriture_manquee"] = True
        with mock.patch.object(recit, "_dates"), mock.patch("robot.chronologie.problemes", return_value=[]), \
                mock.patch.object(recit, "examiner", return_value=("gemini:x", [], {"note": 9})):
            s = recit.ameliorer(s, {}, [], "histoire", lambda *a: None, tours=1)
        self.assertTrue(recit.complet(s))

    def test_dernier_tour_sans_faute_plus_de_reecriture(self):
        with mock.patch.object(recit, "_dates"), mock.patch("robot.chronologie.problemes", return_value=[]), \
                mock.patch.object(recit, "examiner", return_value=("gemini:x", [], {"note": 7})), \
                mock.patch.object(recit, "reecrire", side_effect=lambda s, *a, **k: copy.deepcopy(s)) as r:
            s = recit.ameliorer(_texte(), {}, [], "histoire", lambda *a: None, tours=2)
        self.assertEqual(r.call_count, 1)
        self.assertTrue(s["verifie"])


class TestGrandesIAGardees(unittest.TestCase):
    def test_petites_questions_aux_petits_modeles(self):
        with mock.patch.object(ia, "disponibles", lambda: ["groq"]), \
                mock.patch.object(ia, "modeles", lambda f, vision=False: ia.FOURNISSEURS[f]["modeles"]):
            self.assertEqual(ia.ordre_des_essais()[-1], ("groq", "openai/gpt-oss-120b"))
            self.assertEqual(ia.ordre_des_essais(grand=True)[0], ("groq", "openai/gpt-oss-120b"))

    def test_tres_petit_modele_refuse(self):
        self.assertTrue(ia.PETIT_TEXTE.search("liquid/lfm-3-1.7b:free"))
        for grand in ("openai/gpt-oss-120b", "Qwen3.5-397B-A17B", "z-ai/glm-5.3:free", "gemini-3.8-flash"):
            self.assertFalse(ia.PETIT_TEXTE.search(grand), grand)

    def _verifier(self, repond):
        essais = []

        def texte(f):
            essais.append(f)
            return repond.get(f, (False, "limite du jour atteinte"))
        with mock.patch.object(ia, "a_cle", lambda f: not ia.secours_seulement(f)), \
                mock.patch.object(credits, "_essai_texte", texte), mock.patch.object(credits, "_essai_image", lambda f: (True, "m")):
            return credits.verifier(1, 0, lambda *a: None), essais

    def test_verification_s_arrete_a_trois(self):
        (ok, _, _), essais = self._verifier({f: (True, "openai/gpt-oss-120b") for f in ia.ORDRE})
        self.assertTrue(ok)
        self.assertEqual(len(essais), 3)

    def test_sans_grande_ia_la_creation_attend(self):
        (ok, resume, _), _ = self._verifier({"groq": (True, "openai/gpt-oss-20b"), "gemini": (True, "gemini-flash-lite-latest")})
        self.assertFalse(ok)
        self.assertIn("GRANDE", resume)


class TestBrouillon(unittest.TestCase):
    def test_garde_repris_oublie(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(brouillon, "DOSSIER", d), \
                mock.patch("robot.depot.en_ligne", return_value=False):
            s = {"id": "histoire-rome"}
            self.assertTrue(brouillon.garder(s, "histoire", _texte(), {"essentiel": "x"}, lambda *a: None))
            r = brouillon.reprendre(s, "histoire", lambda *a: None)
            self.assertEqual((len(r["script"]["phrases"]), r["dossier"]), (8, {"essentiel": "x"}))
            self.assertIsNone(brouillon.reprendre(s, "et_si", lambda *a: None))
            brouillon.oublier(s)
            self.assertIsNone(brouillon.reprendre(s, "histoire", lambda *a: None))

    def test_message_juste_quand_plus_de_reprise(self):
        with mock.patch.dict(os.environ, {"ORIGINE": "ia_epuisees 14"}):
            self.assertIn("PLUS", principal.message_ia())
        with mock.patch.dict(os.environ, {"ORIGINE": "site"}):
            self.assertIn("repartira", principal.message_ia())


class TestAvantLeDessin(unittest.TestCase):
    def test_etape_avant_le_montage(self):
        e = list(principal.ETAPES)
        self.assertLess(e.index("avant_dessin"), e.index("montage"))

    def test_sans_dessin(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("robot.realisateur.pour_rendu", return_value={"scenes": []}), \
                mock.patch("robot.realisateur.rendre") as rendre:
            import subprocess
            son = os.path.join(d, "a.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1", son], check=True)
            s = {"format": "et_si", "musique": False, "animation": {"scenes": []},
                 "phrases": [{"ecrit": "Bonjour.", "duree": 61.0, "mots": [("Bonjour", 0, 1)], "son": son}]}
            self.assertGreater(montage.monter_anime(s, d, "", dessiner=False), 60)
            rendre.assert_not_called()
            self.assertEqual(s["_storyboard"], {"scenes": []})

    def test_niche_jamais_redite_apres_le_dessin(self):
        s = _texte(3)
        s.update(animation={"style": "histoire"})
        for p in s["phrases"]:
            p.update(duree=21.0, mots=[("rien", 0, 1)], _voix_defaut="mots mal prononcés")
        B = controle.Bulletin()
        with mock.patch.object(controle, "_probe", return_value=(63, 1080, 1920, True)), \
                mock.patch.object(controle, "sous_titres_ecoutes", return_value={0: 0.4}), \
                mock.patch("subprocess.run"):
            self.assertEqual(controle.controle_video("x.mp4", s, "/tmp", B, lambda *a: None), {})
        self.assertEqual([l["niveau"] for l in B.ouverts("voix")], ["voix"])   # signalée à l'auteur
        self.assertEqual(B.restants("grave"), [])

    def test_la_meilleure_prise(self):
        with tempfile.TemporaryDirectory() as d:
            son = os.path.join(d, "v.wav")
            p = {"son": son}
            for essai, (compris, octets) in enumerate(((0.8, b"bien"), (0.4, b"rate"))):
                open(son, "wb").write(octets)
                p.update(duree=essai + 1, mots=[essai], _voix_defaut="mots mal prononcés")
                voix._meilleure_prise(p, compris, essai)
            self.assertEqual((open(son, "rb").read(), p["duree"], p["mots"]), (b"bien", 1, [0]))


if __name__ == "__main__":
    unittest.main()
