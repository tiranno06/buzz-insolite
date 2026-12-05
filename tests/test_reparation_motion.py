"""(05/12) Réparation AUTOMATIQUE des défauts graves (l'auteur : « s'il y a un problème grave, ça aurait dû être réparé sans
que je vienne te le dire ») et MOTION DESIGN dans toutes les vidéos (puce Nvidia, chiffres, flux, bourse…).
Tests sans réseau ni IA (l'IA est remplacée par une réponse fixe)."""
import importlib
import unittest
from unittest import mock


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


ARTICLES = [dict(titre="Nvidia devant le Sénat", texte=(
    "Jensen Huang, directeur général de Nvidia, a été interrogé pendant 11 heures par la commission bancaire du Sénat. "
    "Des puces Nvidia ont été introduites en contrebande en Chine malgré l'interdiction d'exporter. "
    "Après l'audition, l'action Nvidia a gagné 2,7 % à Wall Street. Le sénateur Tim Scott a menacé de poursuites."))]

TEXTES = [
    "Des puces Nvidia passées en contrebande en Chine.",
    "Jensen Huang a été interrogé pendant 11 heures par le Sénat.",
    "En 2025, on va avoir une éclipse totale du soleil visible en Amérique du Nord.",
    "Ces puces d'intelligence artificielle sont interdites à l'export vers la Chine.",
    "Le sénateur Tim Scott a menacé de poursuites.",
    "Après l'audition, l'action Nvidia a gagné 2,7 % en bourse.",
    "Les sénateurs veulent des sanctions rapides.",
    "Et toi, penses-tu que Nvidia savait ? Dis-le en commentaire !",
]


def script_de(textes=TEXTES, scenes=None):
    s = dict(titre="Nvidia devant le Sénat", phrases=[dict(ecrit=t, voix=t, uid=f"u{i}") for i, t in enumerate(textes)])
    n = len(textes)
    s["animation"] = dict(scenes=scenes or [dict(type="carte", phrases=[0]),
                                            dict(type="3d", phrases=list(range(1, n - 1)), objets=[], actions=[]),
                                            dict(type="question", phrases=[n - 1])])
    return s


class TestReparationAutomatique(unittest.TestCase):
    def bulletin_chef(self, phrase, nature="texte"):
        B = _r("controle").Bulletin()
        l = B.ouvrir("redacteur_en_chef", "phrase sur une éclipse, hors sujet", ecran="redacteur_en_chef", gravite="grave")
        l["details"] = [dict(phrase=phrase, nature=nature, explication="hors sujet : une éclipse dans un sujet sur Nvidia")]
        return B

    def test_a_reparer_lit_la_phrase_du_redacteur_en_chef(self):
        s = script_de()
        a = _r("reparation").a_reparer(s, self.bulletin_chef(2))
        self.assertEqual(a, [("texte", 2, "hors sujet : une éclipse dans un sujet sur Nvidia")])

    def test_a_reparer_par_uid_et_par_ecran(self):
        s = script_de()
        B = _r("controle").Bulletin()
        B.ouvrir("regles", "phrase hors sujet", ecran="u2", gravite="grave")
        B.ouvrir("video", "écran 4 : 3D : flotte — camion en l'air", ecran=None, gravite="grave")
        a = _r("reparation").a_reparer(s, B)
        self.assertIn(("texte", 2, "phrase hors sujet"), a)
        self.assertTrue(any(x[0] == "image" and x[1] == 3 for x in a))

    def test_phrase_hors_sujet_reecrite_avec_les_articles(self):
        s = script_de()
        # (Nvidia r4 du 05/12) un fait NOUVEAU des articles : « des puces passées en contrebande » serait une redite
        rep = ({"ecrit": "La commission bancaire du Sénat a mené cette audition.", "nouveau": True}, "essai")
        with mock.patch.object(_r("ia"), "demander_json", return_value=rep):
            textes, scene, retiree = _r("reparation").appliquer(s, [("texte", 2, "hors sujet")], ARTICLES, 0, lambda *_: None)
        self.assertEqual(textes, {2})
        self.assertNotIn("éclipse", s["phrases"][2]["ecrit"])
        self.assertFalse(retiree)

    def test_reecriture_avec_un_chiffre_invente_refusee_puis_phrase_retiree(self):
        s = script_de()
        rep = ({"ecrit": "Nvidia a vendu 900 000 puces en Chine."}, "essai")
        with mock.patch.object(_r("ia"), "demander_json", return_value=rep):
            textes, scene, retiree = _r("reparation").appliquer(s, [("texte", 2, "hors sujet")], ARTICLES, 0, lambda *_: None)
        self.assertTrue(retiree)
        self.assertFalse(any("éclipse" in p["ecrit"] or "900" in p["ecrit"] for p in s["phrases"]))
        self.assertEqual(len(s["phrases"]), len(TEXTES) - 1)

    def test_jamais_l_accroche_ni_la_question(self):
        s = script_de()
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            _r("reparation").appliquer(s, [("texte", 0, "x"), ("texte", len(TEXTES) - 1, "y")], ARTICLES, 2, lambda *_: None)
        self.assertEqual(len(s["phrases"]), len(TEXTES))

    def test_phrase_sure(self):
        ps = _r("reparation").phrase_sure
        self.assertTrue(ps("Jensen Huang a été interrogé pendant 11 heures.", ARTICLES))
        self.assertFalse(ps("Jensen Huang a été interrogé pendant 14 heures.", ARTICLES))
        self.assertFalse(ps("Huang répond. Puis il part.", ARTICLES))
        self.assertFalse(ps("", ARTICLES))

    def test_fermer_pour_reverifier(self):
        B = self.bulletin_chef(2)
        B.ouvrir("voix", "phrase mal dite", ecran="u3", gravite="moyen")
        _r("reparation").fermer_pour_reverifier(B)
        self.assertEqual([l["niveau"] for l in B.ouverts()], ["voix"])

    def test_refaire_auto_choisit_le_texte(self):
        v = dict(controles=dict(lignes=[dict(niveau="chef", corrige=False, details=[dict(nature="texte")])]))
        self.assertEqual(_r("refaire").etape_auto(v), "texte")

    def test_relance_limitee_et_jamais_un_essai(self):
        rep = _r("reparation")
        self.assertEqual(rep.version("20261205-1-r2"), 2)
        self.assertEqual(rep.version("20261205-1"), 0)
        v = dict(id="x", titre="t", essai=True, controles=dict(lignes=[dict(gravite="grave", corrige=False, probleme="p")]))
        with mock.patch("subprocess.run") as run:
            self.assertFalse(rep.relancer(v, lambda *_: None))
            run.assert_not_called()

    def test_etape_reparation_branchee(self):
        import inspect
        src = inspect.getsource(_r("principal"))
        self.assertIn('etape("reparation"', src)
        self.assertIn("reparation.relancer", src)
        self.assertIn("reparation", _r("principal").ETAPES)


class TestMotionDesign(unittest.TestCase):
    def test_secours_nvidia_puce_flux_bourse(self):
        m = _r("motion").secours(script_de())
        formes = {x["forme"]: x for x in m}
        self.assertIn("puce", formes)
        self.assertIn("bourse", formes)
        self.assertEqual(formes["bourse"]["variation"], "+2,7 %")
        self.assertEqual(m[0]["forme"], "puce")          # le plus parlant d'abord

    def test_valider_refuse_chiffre_non_dit_et_nom_invente(self):
        s = script_de()
        mo = _r("motion")
        journal = []
        g = mo.valider([dict(phrase=5, forme="bourse", nom="Nvidia", variation="+9 %"),
                        dict(phrase=1, forme="puce", nom="Intel", titre="LA PUCE"),
                        dict(phrase=0, forme="chiffres", infos=[dict(valeur="11 heures")]),
                        dict(phrase=7, forme="liste", points=[dict(texte="a"), dict(texte="b")]),
                        dict(phrase=3, forme="soucoupe")], s, journal.append)
        self.assertEqual(g, [])
        self.assertEqual(len(journal), 5)

    def test_valider_garde_une_animation_juste_et_jamais_deux_de_suite(self):
        s = script_de()
        g = _r("motion").valider([dict(phrase=1, forme="chiffres", titre="L'audition", infos=[dict(valeur="11 heures", texte="d'audition")]),
                                  dict(phrase=2, forme="chiffres", infos=[dict(valeur="2025")]),
                                  dict(phrase=3, forme="flux", titre="Interdit", depuis=dict(nom="Nvidia"), vers=dict(nom="Chine"),
                                       quoi="puces", bloque=True)], s, lambda *_: None)
        self.assertEqual([x["phrase"] for x in g], [1, 3])
        self.assertEqual(g[0]["titre"], "L'AUDITION")
        self.assertTrue(g[1]["bloque"])

    def test_pose_par_dessus_la_3d_et_jamais_sur_un_moment_fort(self):
        n = len(TEXTES)
        scenes = [dict(type="carte", phrases=[0]),
                  dict(type="3d", phrases=list(range(1, n - 1)), objets=[], actions=[dict(faire="exploser", phrase=3)]),
                  dict(type="question", phrases=[n - 1])]
        s = script_de(scenes=scenes)
        mo = _r("motion")
        k = mo.poser(s, [dict(phrase=3, forme="puce", nom="Nvidia"), dict(phrase=5, forme="bourse", nom="Nvidia", variation="+2,7 %")],
                     lambda *_: None)
        self.assertEqual(k, 1)
        motions = [sc for sc in s["animation"]["scenes"] if sc["type"] == "motion"]
        self.assertEqual(motions[0]["phrases"], [5])
        self.assertEqual(s["animation"]["scenes"][1]["type"], "3d")   # la 3D reste dessous

    def test_remplace_un_simple_pictogramme(self):
        n = len(TEXTES)
        scenes = [dict(type="carte", phrases=[0]), dict(type="3d", phrases=[1, 2, 3, 4]), dict(type="icone", phrases=[5], emoji="📈"),
                  dict(type="suite", phrases=[6]), dict(type="question", phrases=[n - 1])]
        s = script_de(scenes=scenes)
        _r("motion").poser(s, [dict(phrase=5, forme="bourse", nom="Nvidia", variation="+2,7 %")], lambda *_: None)
        self.assertEqual(s["animation"]["scenes"][2]["type"], "motion")

    def test_appliquer_sans_ia_et_sous_garde(self):
        s = script_de()
        co = _r("coherence")
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            n = co.garde(s, "motion design", lambda: _r("motion").appliquer(s, lambda *_: None), lambda *_: None)
        self.assertGreaterEqual(n, 2)
        self.assertNotIn("_conflits", s)

    def test_moteur_connait_le_motion_design(self):
        import os
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(racine, "robot", "rendu", "moteur.js"), encoding="utf-8") as f:
            moteur = f.read()
        self.assertIn('from "./motion.js"', moteur)
        self.assertIn("motion", _r("realisateur").TYPES)
        with open(os.path.join(racine, "outils", "copier_moteur.sh"), encoding="utf-8") as f:
            copie = f.read()
        self.assertIn("motion.js", copie)
        with open(os.path.join(racine, "robot", "principal.py"), encoding="utf-8") as f:
            self.assertIn("motion.appliquer", f.read())


class TestPasDeDoubleFabrication(unittest.TestCase):
    def test_annulee_puis_relancee_jamais_reprise(self):
        pa = _r("publication_auto")
        t = "Refaire 20261205-093440-1-r1 (texte)"
        annulee = dict(id=1, display_title=t, created_at="2026-12-05T14:44:54Z", status="completed", conclusion="cancelled")
        nouvelle = dict(id=2, display_title=t, created_at="2026-12-05T14:57:41Z", status="in_progress")
        autre = dict(id=3, display_title="Refaire autre (texte)", created_at="2026-12-05T15:00:00Z")
        self.assertTrue(pa.deja_relancee(annulee, [annulee, nouvelle]))
        self.assertFalse(pa.deja_relancee(annulee, [annulee, autre]))
        self.assertFalse(pa.deja_relancee(nouvelle, [annulee, nouvelle]))


if __name__ == "__main__":
    unittest.main()
