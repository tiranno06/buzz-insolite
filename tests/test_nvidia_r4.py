"""(05/12) Analyse de la vidéo Nvidia r4 (49/100) : rédacteur en chef (petit modèle) qui se trompait sur un fait, réparation
qui remplaçait une phrase par une REDITE et laissait l'ancienne planche (« 🏛️ DONALD ») à l'écran, planches de secours
vides, IA des planches qui couvrait trop peu de phrases. Sans réseau ni IA."""
import importlib
import unittest
from unittest import mock


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


T = ["Le patron de Nvidia est interrogé à huis clos par les parlementaires.",
     "Le dirigeant admet sous serment que des puces de son entreprise ont fini en contrebande en Chine.",
     "Elizabeth Warren, sénatrice, accuse le dirigeant de mensonge et réclame des poursuites.",
     "Le président Donald Trump a publiquement soutenu Jensen Huang.",
     "« Si la sécurité nationale a été compromise, il faudra des comptes », prévient le sénateur.",
     "Malgré ces révélations, les actions de Nvidia ont augmenté de 2,7 % après l'audition.",
     "Et toi, penses-tu que Jensen Huang savait ?"]


def script_de(textes=T):
    return dict(titre="Nvidia : le patron avoue la contrebande", famille="proces",
                phrases=[dict(ecrit=t, uid=f"u{i}") for i, t in enumerate(textes)])


class TestPlanchesDeSecours(unittest.TestCase):
    def test_role_avant_le_nom_donne_une_personne(self):
        pl = {p["phrases"][0]: p for p in _r("explication").secours(script_de())}
        self.assertEqual(pl[3]["forme"], "personne")
        self.assertEqual(pl[3]["nom"], "Donald Trump")
        self.assertIn("président", pl[3]["role"])

    def test_jamais_un_prenom_ou_un_mot_outil_seul(self):
        ex = _r("explication")
        self.assertFalse(ex.nom_valable("Donald", T[3]))
        self.assertFalse(ex.nom_valable("Si", T[4]))
        self.assertFalse(ex.nom_valable("Malgré", T[5]))
        for p in ex.couvrir([], script_de()):
            self.assertNotIn(p.get("nom"), ("Si", "Donald", "Malgré", "Le"))

    def test_planche_vide_rejoint_sa_voisine(self):
        ex = _r("explication")
        pl = [dict(forme="personne", nom="Elizabeth Warren", role="", phrases=[2]),
              dict(forme="objet", emoji="📰", nom="", infos=[], titre="", phrases=[3]),
              dict(forme="bourse", nom="Nvidia", variation="+2,7 %", phrases=[4, 5])]
        out = ex.sans_vide(pl)
        self.assertEqual([p["phrases"] for p in out], [[2, 3], [4, 5]])

    def test_ia_recommence_si_trop_peu_de_phrases(self):
        appels = []

        def ia_(consigne, texte, **k):
            appels.append(texte)
            if len(appels) == 1:                           # 1re réponse : une seule planche valable
                return dict(planches=[dict(forme="personne", nom="Elizabeth Warren", role="sénatrice", phrases=[2])]), "x"
            return dict(planches=[dict(forme="bourse", nom="Nvidia", variation="+2,7 %", phrases=[5]),
                                  dict(forme="personne", nom="Donald Trump", role="président", phrases=[3]),
                                  dict(forme="flux", depuis=dict(nom="Nvidia"), vers=dict(nom="Chine"), phrases=[1]),
                                  dict(forme="personne", nom="Jensen Huang", phrases=[0])]), "x"
        with mock.patch.object(_r("ia"), "demander_json", side_effect=ia_):
            a = _r("explication").realiser(script_de(), [], lambda *_: None)
        self.assertGreaterEqual(len(appels), 2)
        self.assertIn("encore sans planche", appels[1])
        formes = {p["phrases"][0]: p["forme"] for p in a["scenes"][0]["planches"]}
        self.assertEqual(formes[2], "personne")             # la bonne planche du 1er essai est gardée
        self.assertEqual(formes[5], "bourse")

    def test_action_non_dite_retiree_sans_refuser_la_planche(self):
        ex = _r("explication")
        pl = ex._nettoyer(dict(forme="personne", nom="Elizabeth Warren", role="sénatrice",
                               points=["Accuse de mensonge", "Avertit le président"]), "personne")
        pl["phrases"] = [2]
        self.assertIsNone(ex.raison_refus(pl, script_de()))
        self.assertEqual(pl["points"], ["Accuse de mensonge"])


class TestReparationDesPlanches(unittest.TestCase):
    def _script(self):
        s = script_de()
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            s["animation"] = _r("explication").realiser(s, [], lambda *_: None)
        return s

    def test_phrase_reecrite_a_une_nouvelle_planche(self):
        s = self._script()
        sc = s["animation"]["scenes"][0]
        avant = next(p for p in sc["planches"] if 3 in p["phrases"])
        self.assertEqual(avant.get("nom"), "Donald Trump")
        s["phrases"][3]["ecrit"] = "Megaspeed, une entreprise partenaire, est aussi sous enquête."
        self.assertTrue(_r("explication").refaire_planches(s, {3}, lambda *_: None))
        apres = next(p for p in sc["planches"] if 3 in p["phrases"])
        self.assertNotIn("Donald", str(apres))
        couvertes = sorted(k for p in sc["planches"] for k in p["phrases"])
        self.assertEqual(couvertes, list(range(len(s["phrases"]) - 1)))

    def test_reparation_image_en_motion_design(self):
        s = self._script()
        rp = _r("reparation")
        with mock.patch.object(_r("explication"), "refaire_planches", return_value=True) as rf:
            textes, scene, retiree = rp.appliquer(s, [("image", 3, "planche absurde")], [], 0, lambda *_: None)
        rf.assert_called_once()
        self.assertTrue(scene)

    def test_redite_refusee(self):
        s = script_de()
        rp = _r("reparation")
        with mock.patch.object(_r("ia"), "demander_json", return_value=(dict(nouveau=False), "x")):
            self.assertTrue(rp.redite("Jensen Huang a reconnu que des puces ont été introduites en contrebande en Chine.", s, 3))
        with mock.patch.object(_r("ia"), "demander_json", return_value=(dict(nouveau=True), "x")):
            self.assertFalse(rp.redite("Megaspeed, une entreprise partenaire, est aussi sous enquête.", s, 3))
        # mots déjà dits presque tous (sans IA)
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            self.assertTrue(rp.redite("Le dirigeant admet sous serment que des puces de son entreprise ont fini en Chine.", s, 3))


class TestRedacteurEnChef(unittest.TestCase):
    def test_petits_modeles(self):
        ia = _r("ia")
        self.assertTrue(ia.petit_modele("mistral:pixtral-12b-latest"))
        self.assertFalse(ia.petit_modele("gemini:gemini-flash-latest"))
        self.assertFalse(ia.petit_modele("github:openai/gpt-4.1-mini"))

    def test_image_citee(self):
        eq = _r("equipe")
        self.assertEqual(eq._image_citee("La cinquième image montre un symbole"), 5)
        self.assertEqual(eq._image_citee("image 2 : texte illisible"), 2)
        self.assertIsNone(eq._image_citee("le texte est faux"))

    def test_fait_contredit_par_les_articles_seulement(self):
        eq = _r("equipe")
        s = script_de()
        art = [dict(titre="Huang", texte="Le président Donald Trump a soutenu Jensen Huang lors de l'audition.")]
        with mock.patch.object(_r("ia"), "demander_json", return_value=(dict(reel=False, pourquoi="les articles le disent"), "g")):
            self.assertIs(eq.confirmer(s, dict(phrase=3, explication="Trump n'est plus président"), art, lambda *_: None), False)
        self.assertIsNone(eq.confirmer(s, dict(phrase=3, explication="x"), [], lambda *_: None))
