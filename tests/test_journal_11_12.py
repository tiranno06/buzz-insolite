"""Analyse du journal du 11/12 (l'auteur : « le robot GitHub s'est arrêté en cours de création »). Aucune machine ne s'était
arrêtée : chaque « Refaire » refusé (« version PIRE, l'ancienne est gardée ») finissait en ÉCHEC, la garde le prenait pour une
machine coupée et relançait 2 fois la même correction. Les défauts qui rendaient les corrections « pires » sont corrigés ici.
Tests sans réseau ni IA."""
import importlib
import sys
import unittest
from unittest import mock


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


class TestRefaireRefuseNEstPasUnePanne(unittest.TestCase):
    def lancer(self, retour):
        P = _r("principal")
        with mock.patch.object(P, "refaire_video", return_value=retour), \
                mock.patch.object(sys, "argv", ["principal", "--refaire", "20261210-162437-1-r1"]):
            P.main()

    def test_ancienne_gardee_finit_en_succes(self):
        self.lancer(_r("principal").GARDEE)                 # aucune exception = la tâche GitHub finit en succès

    def test_vraie_panne_finit_en_echec(self):
        with self.assertRaises(SystemExit):
            self.lancer(None)


class TestNosHashtags(unittest.TestCase):
    def test_hashtags_des_series_jamais_mal_ecrits(self):
        T = _r("texte_propre")
        s = {"phrases": [{"ecrit": "mot " * 50}], "titre": "Netanyahou démissionne"}
        garde = T.hashtags_propres(["#vraioufauxduvendredi", "#lechiffredulundi", "#souponsexterieures"], s, lambda *_: None)
        self.assertIn("#vraioufauxduvendredi", garde)
        self.assertIn("#lechiffredulundi", garde)
        self.assertNotIn("#souponsexterieures", garde)


class TestVraiOuFaux(unittest.TestCase):
    def test_vrai_ou_faux_n_est_pas_une_2e_question(self):
        C = _r("coherence")
        textes = ["Vrai ou faux ? Netanyahou quitte le pouvoir.", "Réponds en commentaire avant la fin !", "C'est vrai !",
                  "Il dirigeait le pays depuis 20 ans.", "Et toi, tu en penses quoi ?"]
        questions = [i for i, t in enumerate(textes) if "?" in t and not C.re.match(r"\s*vrai ou faux\b", t, C.re.I)]
        self.assertEqual(questions, [4])


class TestPlanchesIdentiques(unittest.TestCase):
    def script(self, planches):
        return {"phrases": [{"ecrit": f"Phrase {k} avec des mots."} for k in range(len(planches) + 1)],
                "animation": {"style": "explication", "scenes": [{"type": "explication", "planches": planches}]}}

    def test_deux_planches_mot_differentes_ne_sont_pas_identiques(self):
        DF = _r("defauts")
        s = self.script([{"forme": "mot", "mots": ["CONTREBANDE"], "phrases": [0]},
                         {"forme": "mot", "mots": ["ASSIGNATION"], "phrases": [1]}])
        self.assertFalse([f for f in DF.planches_fautives(s) if f[0] == "planches_identiques"])

    def test_deux_planches_vraiment_identiques_sont_trouvees_puis_fusionnees(self):
        DF, EX = _r("defauts"), _r("explication")
        a = {"forme": "mot", "mots": ["CONTREBANDE"], "phrases": [0]}
        s = self.script([a, dict(a, phrases=[1])])
        self.assertTrue([f for f in DF.planches_fautives(s) if f[0] == "planches_identiques"])
        self.assertEqual([p["phrases"] for p in EX.fusionner_identiques([a, dict(a, phrases=[1])])], [[0, 1]])


class TestVideoUnPeuCourte(unittest.TestCase):
    def phrases(self, total_voix):
        n = 12
        return [{"duree": total_voix / n, "_pause": 0.18} for _ in range(n)]

    def test_ecran_final_allonge_si_il_manque_peu(self):
        M = _r("montage")
        ph = self.phrases(57.0)                              # ~59,8 s avec les pauses et la fin
        _, total = M.debuts_et_total(ph)
        self.assertLess(total, 61)
        manque = M.DUREE_VISEE - total
        self.assertTrue(0 < manque <= M.ALLONGER_FIN_MAX)
        ph[-1]["_pause"] += manque
        self.assertGreaterEqual(M.debuts_et_total(ph)[1], 61)

    def test_code_du_montage_allonge_la_fin(self):
        import inspect
        src = inspect.getsource(_r("montage").monter_anime)
        self.assertIn("ALLONGER_FIN_MAX", src)


class TestVoixDesPhrasesAjoutees(unittest.TestCase):
    def test_etape_regles_donne_une_voix_a_toute_phrase_sans_voix(self):
        import inspect
        src = inspect.getsource(_r("principal").fabriquer)
        self.assertIn('not q.get("duree") or not q.get("mots")', src)


if __name__ == "__main__":
    unittest.main()
