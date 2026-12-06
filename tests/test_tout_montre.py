"""(06/12) RÈGLE PRINCIPALE de l'auteur : « tout ce qui est dit doit être reconstruit en 3D ou fait en motion design ».
Vidéo Nvidia r9 : 7 planches pour 68 s, figées 10 à 15 s ; contrebande, 11 heures, Alice Huang, 53 M$… jamais montrés."""
import unittest
from unittest import mock

from robot import coherence, explication as EX, tout_montre as TM, regles, ia

R9 = [
    "Des puces Nvidia ont été introduites en contrebande en Chine, et Jensen Huang admet ne pas pouvoir tout contrôler.",
    "Jensen Huang a passé près de 11 heures d'audition à huis clos devant des commissions de la Chambre des représentants.",
    "Il a été question de sa relation avec Alice Huang, liée selon des élus à une agence d'espionnage chinoise.",
    "La sénatrice Catherine Cortez Masto a déclaré que son jugement et sa crédibilité étaient en cause.",
    "Le sénateur Tim Scott a prévenu : « Si la sécurité nationale était compromise, vous pourriez faire partie du nettoyage. »",
    "Tim Teter, directeur juridique, a dit que Nvidia devait déposer son rapport trimestriel vendredi.",
    "L'action Nvidia a gagné 2,7 % malgré le scandale.",
    "Donald Trump a défendu Jensen Huang tout en détenant 53 millions de dollars en actions Nvidia.",
    "Le comité du Sénat a menacé d'assigner en justice le conseil d'administration.",
    "Et toi, tu en penses quoi ?",
]


def script_r9():
    return dict(titre="Contrebande Nvidia en Chine", famille="techno",
                phrases=[dict(uid=i, ecrit=t, duree=5.0) for i, t in enumerate(R9)])


class TestToutCeQuiEstDitEstMontre(unittest.TestCase):
    def test_montre(self):
        self.assertTrue(EX.montre({"forme": "argent", "valeur": "53 millions de dollars"}, R9[7]))
        self.assertFalse(EX.montre({"forme": "objet", "emoji": "📰", "titre": "NVIDIA"}, R9[7]))   # planche vide : refusée

    def test_secours_une_planche_par_phrase_qui_montre(self):
        pls = EX.secours(script_r9())
        self.assertEqual(sorted(p["phrases"][0] for p in pls), list(range(len(R9) - 1)))
        for p in pls:
            self.assertTrue(EX.montre(p, R9[p["phrases"][0]]), p)
        formes = {p["phrases"][0]: p["forme"] for p in pls}
        self.assertEqual(formes[0], "trajet")           # contrebande vers la Chine
        self.assertEqual(formes[1], "audition")         # 11 heures à huis clos
        self.assertEqual(formes[2], "reseau")           # Alice Huang → agence d'espionnage
        self.assertEqual(formes[6], "bourse")
        self.assertEqual(formes[7], "argent")           # 53 millions de dollars
        self.assertIn(formes[8], ("document", "audition"))

    def test_sans_ia_toutes_les_phrases_montrees(self):
        s = script_r9()
        with mock.patch.object(ia, "demander_json", side_effect=RuntimeError("pas d'IA")):
            s["animation"] = EX.realiser(s, [], lambda *_: None)
        self.assertEqual(TM.non_montrees(s), [])
        self.assertEqual([x for x in regles.verifier(s, []) if x["regle"] == "non_montre"], [])

    def test_planche_vide_reperee_puis_refaite(self):
        s = script_r9()
        with mock.patch.object(ia, "demander_json", side_effect=RuntimeError("pas d'IA")):
            s["animation"] = EX.realiser(s, [], lambda *_: None)
            sc = s["animation"]["scenes"][0]
            pl = [p for p in sc["planches"] if p["phrases"] == [7]][0]
            pl.clear(); pl.update(forme="objet", emoji="📰", titre="NVIDIA", phrases=[7])   # comme la r9
            self.assertEqual(TM.non_montrees(s), [7])
            pbs = [x for x in regles.verifier(s, []) if x["regle"] == "non_montre"]
            self.assertEqual([x["ecran"] for x in pbs], [7])
            TM.montrer(s, [7], lambda *_: None)
        self.assertEqual(TM.non_montrees(s), [])

    def test_3d_phrase_sans_rien_recoit_une_animation(self):
        s = script_r9()
        s["animation"] = dict(style="anime", scenes=[
            dict(type="3d", phrases=list(range(9)), actions=[dict(objet="a", faire="parler", phrase=k) for k in range(7)]),
            dict(type="question", phrases=[9])])
        self.assertEqual(TM.non_montrees(s), [7, 8])
        TM.montrer(s, [7, 8], lambda *_: None)
        self.assertEqual(TM.non_montrees(s), [])

    def test_calage_sur_la_voix(self):
        pl = {"forme": "argent", "nom": "Donald Trump", "valeur": "53 millions de dollars", "texte": "en actions Nvidia"}
        mots = [dict(m=m, d=i * 0.4, f=i * 0.4 + 0.35) for i, m in enumerate(R9[7].split())]
        EX.caler(pl, mots, 5.0)
        self.assertLess(pl["a"]["nom"], pl["a"]["valeur"])          # le nom apparaît quand il est dit, la somme ensuite

    def test_citation_coupee_apres_le_guillemet(self):
        s = {"phrases": [{"uid": 0, "ecrit": R9[4] + " " + R9[5]}, {"uid": 1, "ecrit": R9[-1]}]}
        coherence.decouper(s, lambda *_: None)
        textes = [p["ecrit"] for p in s["phrases"]]
        self.assertTrue(any(x.startswith("Tim Teter") for x in textes), textes)

    def test_passages_figes(self):
        ecarts = [(t / 2, 1.5 if 10 <= t / 2 <= 20 else 8.0) for t in range(2, 60)]
        self.assertEqual(TM.passages_figes(ecarts, 3.0), [(9.0, 20.5)])
        self.assertEqual(TM.passages_figes([(t / 2, 8.0) for t in range(2, 60)], 3.0), [])

    def test_ecran_fige_relance(self):
        s = script_r9()
        with mock.patch.object(ia, "demander_json", side_effect=RuntimeError("pas d'IA")):
            s["animation"] = EX.realiser(s, [], lambda *_: None)
        n = len(s["animation"]["scenes"][0]["planches"])
        self.assertEqual(TM.relancer(s, [6], lambda *_: None), 1)
        self.assertEqual(len(s["animation"]["scenes"][0]["planches"]), n + 1)
        self.assertEqual(TM.non_montrees(s), [])


if __name__ == "__main__":
    unittest.main()
