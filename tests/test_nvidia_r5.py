"""(06/12) Analyse de la vidéo Nvidia r5 (100/100 mais pleine de défauts visibles) : faite en 3D à cause de « le RENVERSER »
(sens politique), même aveu dit 3 fois, citation en anglais coupée sur « Sen. », « envisage de assignation », « clé de
sécurité » pour « security clearance », phrases de remplissage, « 1 décembre », « le deux décembre », titre coupé « …de p »,
« voix_off » / « CEO_Nvidia » / « Catherine_Cortez_Masto » à l'écran, hashtag « #souponsexterieures ». Sans réseau ni IA."""
import copy
import importlib
import unittest
from unittest import mock


class _Module:
    """Module du robot chargé au premier usage (jamais à l'import du test : test_robot isole d'abord docs/)."""
    def __init__(self, nom):
        self.nom = nom

    def __getattr__(self, k):
        return getattr(importlib.import_module(f"robot.{self.nom}"), k)


affichage, coherence, explication, ia, regles, TP = (_Module(n) for n in ("affichage", "coherence", "explication", "ia",
                                                                          "regles", "texte_propre"))

R5 = ["Des puces Nvidia ont été détournées vers la Chine.",
      "Mardi 1 décembre, Jensen Huang est interrogé à huis clos.",
      "Le rapport trimestriel 10-Q de Nvidia, retardé, sera scruté pour des risques en Asie.",
      "Un délai suspect après l’audition.",
      "Il admet sous serment que des puces IA ont été détournées vers la Chine.",
      "Huang a reconnu sous serment des détournements de puces IA vers la Chine, contrairement à ses déclarations de 2025.",
      "Alice Huang, une femme d’affaires liée à un client de Nvidia, est soupçonnée d’espionnage pour la Chine.",
      "« Your judgment, your trustworthiness, your truthfulness, is coming into serious doubt today » – Sen.",
      "Catherine Cortez Masto.",
      "Elizabeth Warren accuse Jensen de mensonge et menace de poursuites pénales.",
      "Le comité envisage de assignation le conseil d’administration.",
      "Jensen Huang, interrogé sur sa clé de sécurité, avoue ne plus s’en souvenir.",
      "Il ignore aussi si son adultère a été signalé, comme l’exige la loi.",
      "Megaspeed, client clé de Nvidia, a signé pour 13,3 milliards de dollars de matériel soumis à sanctions.",
      "Un montant colossal sous contrôle américain.",
      "Les sénateurs Ron Wyden et Elizabeth Warren ont exigé, le deux décembre, que Nvidia explique ses ventes à Singapour.",
      "La Maison Blanche et Donald Trump le défendent, mais les démocrates pourraient le renverser dès janvier.",
      "Et toi, tu penses que Jensen savait que les puces étaient détournées ? Dis-le en commentaire !"]

ARTICLES = [dict(media="TechCrunch", titre="Huang hearing", texte="Huang did not recall if he disclosed his extramarital affairs."),
            dict(media="NPR", titre="Senate", texte="reports of multiple extramarital affairs, including one with a woman"),
            dict(media="Ouest-France", titre="Sénat", texte="Jensen Huang a entretenu une liaison avec Alice Huang.")]

def SANS_IA_():
    return mock.patch.object(importlib.import_module("robot.ia"), "demander_json", side_effect=RuntimeError("pas d'IA"))


def script_de(textes=R5):
    return dict(titre="Nvidia : puces volées vers la Chine", famille="proces",
                phrases=[dict(ecrit=t, voix=t) for t in textes])


def textes(s):
    return [p["ecrit"] for p in s["phrases"]]


class TestMotionDesignPasLa3D(unittest.TestCase):
    def test_renverser_au_sens_politique(self):
        self.assertIsNone(explication.physique(" ".join(R5)))
        self.assertTrue(explication.choisir(script_de()))

    def test_sens_figure_et_sens_propre(self):
        for t in ("Les ventes de Nvidia explosent.", "Le cours de l'action s'est effondré.", "Un krach boursier.",
                  "Il a renversé le gouvernement.", "Des propos incendiaires.", "Une tempête politique secoue Washington."):
            self.assertIsNone(explication.physique(t), t)
        for t in ("Un camion-citerne s'est renversé sur le périphérique.", "Un piéton a été renversé par un bus.",
                  "Une explosion a détruit l'usine.", "Un immeuble s'est effondré.", "Un incendie ravage la forêt."):
            self.assertTrue(explication.physique(t), t)


class TestTextePropre(unittest.TestCase):
    def _propre(self):
        s = script_de()
        with SANS_IA_():
            coherence.decouper(s, lambda *_: None)
            TP.appliquer(s, ARTICLES, lambda *_: None, duree_min=0)
        return s

    def test_redite_retiree(self):
        t = textes(self._propre())
        self.assertFalse(any(x.startswith("Il admet sous serment") for x in t))
        self.assertTrue(any(x.startswith("Huang a reconnu sous serment") for x in t))
        self.assertEqual(t[0], R5[0])                     # jamais l'accroche

    def test_citation_recollee_a_son_auteur(self):
        t = textes(self._propre())
        self.assertNotIn("Catherine Cortez Masto.", t)
        self.assertTrue(any(x.endswith("selon Catherine Cortez Masto.") for x in t))
        self.assertFalse(any("Sen." in x for x in t))

    def test_citation_anglaise_traduite_ou_signalee(self):
        s = script_de()
        with mock.patch.object(importlib.import_module("robot.ia"), "demander_json", return_value=(dict(traduction="Votre jugement et votre honnêteté sont mis en doute aujourd'hui"), "x")):
            TP.citations_en_francais(s, lambda *_: None)
        self.assertIn("« Votre jugement", s["phrases"][7]["ecrit"])
        self.assertEqual(TP.citations_anglaises(s), [])
        s = script_de()
        with SANS_IA_():
            TP.citations_en_francais(s, lambda *_: None)
        self.assertEqual(s["_citations_anglaises"], [7])
        pbs = regles.verifier(s, ARTICLES)
        self.assertIn("citation_anglaise", {p["regle"] for p in pbs})

    def test_remplissage_retire(self):
        t = textes(self._propre())
        self.assertNotIn("Un délai suspect après l’audition.", t)
        self.assertNotIn("Un montant colossal sous contrôle américain.", t)
        self.assertFalse(TP.remplissage("Elizabeth Warren accuse Jensen de mensonge."))
        self.assertFalse(TP.remplissage("Il arrive."))

    def test_dates_en_chiffres(self):
        t = " ".join(textes(self._propre()))
        self.assertIn("Mardi 1er décembre", t)
        self.assertIn("le 2 décembre", t)

    def test_faux_amis_et_assignation(self):
        t = " ".join(textes(self._propre()))
        self.assertIn("envisage d'assigner en justice le conseil", t)
        self.assertNotIn("de assignation", t)
        self.assertIn("son habilitation de sécurité", t)
        self.assertNotIn("clé de sécurité", t)

    def test_vie_privee_seulement_si_deux_articles(self):
        s = script_de()
        self.assertEqual(TP.vie_privee(s, ARTICLES), [])          # 3 médias en parlent : gardée
        self.assertEqual(TP.vie_privee(s, ARTICLES[2:]), [(12, "liaison")])   # un seul : retirée
        self.assertFalse(TP.vie_privee(script_de(["Une liaison ferroviaire rouvre.", "Et toi ?"]), []))

    def test_regles_trouvent_les_defauts_de_r5(self):
        s = script_de()
        with SANS_IA_():
            r = {p["regle"] for p in regles.verifier(s, ARTICLES[2:])}
        self.assertTrue({"redite", "remplissage", "vie_privee", "citation_anglaise"} <= r, r)


class TestAffichagePropre(unittest.TestCase):
    SB = dict(titre="**Scandale** : Nvidia sous pression après détournements de p", scenes=[
        dict(type="3d", debut=5.0, fin=90.0,
             objets=[dict(id="narrateur", type="personne", role="voix_off"), dict(id="jensen_huang", type="personne", role="CEO_Nvidia")],
             actions=[dict(objet="narrateur", faire="parler"), dict(objet="jensen_huang", faire="parler")],
             reperes=[dict(objet="narrateur", texte="voix_off"), dict(objet="jensen_huang", texte="CEO_Nvidia")]),
        dict(type="citation", texte="Votre jugement est mis en doute", auteur="Catherine_Cortez_Masto", debut=20, fin=25),
        dict(type="motion", forme="flux", quoi="puces soumises à sanctions", debut=66.0, fin=71.5)])

    def test_rien_de_technique_a_l_ecran(self):
        sb = copy.deepcopy(self.SB)
        self.assertGreaterEqual(len(affichage.defauts(sb)), 4)
        affichage.nettoyer(sb, lambda *_: None)
        self.assertEqual(affichage.defauts(sb), [])
        self.assertEqual(sb["titre"], "**Scandale** : Nvidia sous pression après détournements")
        d3 = sb["scenes"][0]
        self.assertEqual([o["id"] for o in d3["objets"]], ["jensen_huang"])
        self.assertEqual([r["texte"] for r in d3["reperes"]], ["CEO Nvidia"])
        self.assertEqual(len(d3["actions"]), 1)
        self.assertEqual(sb["scenes"][1]["auteur"], "Catherine Cortez Masto")
        self.assertEqual(d3["zones_motion"], [dict(debut=61.0, fin=67.0, cote="droite")])

    def test_coupe_au_mot(self):
        self.assertEqual(affichage.couper_au_mot("Nvidia sous pression après détournements de puces vers la Chine", 40),
                         "Nvidia sous pression après détournements")
        self.assertFalse(affichage.mot_coupe("Le plan de Malcolm X"))
        self.assertTrue(affichage.mot_coupe("après détournements de p"))

    def test_regle_affichage(self):
        s = script_de()
        s["animation"] = copy.deepcopy(self.SB)
        with SANS_IA_():
            self.assertIn("affichage", {p["regle"] for p in regles.verifier(s, [])})


class TestHashtags(unittest.TestCase):
    DICO = {"soupons", "exterieures", "audition", "senat", "espionnage", "tech", "chine", "puces"}

    def test_hashtag_mal_ecrit_retire(self):
        s = script_de()
        garde = TP.hashtags_propres(["#nvidia", "#espionnage", "#souponsexterieures", "#jensenhuang", "#techchine", "#actu"],
                                    s, lambda *_: None, dico=self.DICO)
        self.assertEqual(garde, ["#nvidia", "#espionnage", "#jensenhuang", "#techchine", "#actu"])

    def test_sans_dictionnaire_rien_n_est_retire(self):
        self.assertEqual(TP.hashtags_propres(["#xyz"], script_de(), lambda *_: None, dico=set()), ["#xyz"])


if __name__ == "__main__":
    unittest.main()
