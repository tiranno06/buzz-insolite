"""(22/12, n° 6) scènes dessinées des « Et si… ? » : la bonne scène pour la phrase, jamais une scène que la phrase ne raconte pas."""
import os
import re
import unittest

from robot import explication as X
from robot import schemas as S

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAS = [
    ("Et si la Lune disparaissait d'un coup ?", ("lune", "disparait")),
    ("L'attraction gravitationnelle exercée sur les océans s'arrêterait en une seconde.", ("lune", "stop")),
    ("La dissipation habituelle d'énergie cesserait de freiner la Terre.", ("rotation", "")),
    ("L'allongement progressif de la durée de nos journées terrestres serait donc pratiquement stoppé.", ("rotation", "")),
    ("L'inclinaison de l'axe terrestre pourrait vaciller chaotiquement.", ("axe", "vacille")),
    ("Le toit de la gigantesque chambre magmatique s'effondre alors d'un coup.", ("volcan", "effondre")),
    ("En quelques jours, l'explosion projette plus de 1 000 km³ de cendres et de roches.", ("volcan", "eruption")),
    ("L'institut ne détecte aucun signe d'une éruption imminente.", ("sismo", "calme")),
    ("La température mondiale chuterait de 10 °C.", ("thermo", "baisse")),
    ("Les réseaux électriques tombent en panne sur tout un continent.", ("ville", "")),
    ("Tous les vols européens sont annulés pendant six jours.", ("avions", "")),
    ("Le niveau de la mer monterait de sept mètres.", ("mer", "monte")),
    ("Le Gulf Stream ralentit puis s'effondre.", ("courant", "arret")),
    ("L'astéroïde percute la Terre à vingt kilomètres par seconde.", ("asteroide", "impact")),
    ("Tes reins ne suivent plus.", ("corps", "reins")),
    ("Ton cerveau commence à halluciner.", ("corps", "cerveau")),
    ("Sans gravité, tes muscles fondent.", ("gravite", "nulle")),
    ("Les récoltes s'effondrent faute de pollinisation.", ("plantes", "fane")),
    ("Le Soleil s'éteint.", ("ombre", "eteint")),
    ("Le champ magnétique s'affaiblit pendant des siècles.", ("aimant", "faible")),
    ("Internet s'arrête sur toute la planète.", ("reseau", "")),
    ("La Terre cesse de tourner.", ("rotation", "arret")),
    ("Des nuits particulièrement sombres s'installent.", ("nuit", "")),
]
RIEN = ["Les historiens discutent encore de cette idée.", "Le prix du pain double en une semaine.",
        "La Terre ne s'arrêterait pas de tourner.", "Les gouvernements ferment leurs frontières."]


def script_de(phrases):
    return dict(format="et_si", titre=phrases[0], phrases=[dict(ecrit=p) for p in phrases])


class TestScenes(unittest.TestCase):
    def test_la_bonne_scene(self):
        for phrase, attendu in CAS:
            with self.subTest(phrase=phrase):
                self.assertEqual((S.scenes_de(phrase) or [None])[0], attendu)

    def test_rien_d_invente(self):
        for phrase in RIEN:
            with self.subTest(phrase=phrase):
                self.assertEqual(S.scenes_de(phrase), [])

    def test_scenes_dessinees_et_legendees(self):
        js = open(os.path.join(RACINE, "robot/rendu/schemas.js"), encoding="utf-8").read()
        for scene, etat, _, _ in S.REGLES:
            self.assertRegex(js, rf"\n  {scene}\(cx, t")
            self.assertTrue(S.LEGENDES.get(f"{scene}/{etat}") or S.LEGENDES.get(scene), f"{scene}/{etat} sans légende")
        self.assertNotIn("Math.random", js)

    def test_video_entiere(self):
        ph = [c[0] for c in CAS[:9]] + ["Le volcan crache encore des cendres.", "Et toi, tu survivrais ?"]
        sc = script_de(ph)
        pls = X.couvrir([], sc)
        self.assertEqual(sorted(k for p in pls for k in p["phrases"]), list(range(len(ph) - 1)))
        self.assertGreaterEqual(sum(p["forme"] == "schema" for p in pls), 8)
        cles = [(p["scene"], p["etat"]) for p in pls if p["forme"] == "schema" and not p["valeur"]]
        self.assertEqual(len(cles), len(set(cles)))                     # jamais deux fois la même sans chiffre nouveau
        self.assertTrue(all(X.raison_refus(p, sc) is None for p in pls))
        eruption = next(p for p in pls if p.get("etat") == "eruption")
        self.assertRegex(eruption["valeur"], r"1\s000 km³")

    def test_phrase_changee_la_scene_est_refusee(self):
        sc = script_de(["Et si la Lune disparaissait ?", "Les gouvernements se réunissent.", "Et toi ?"])
        pl = dict(forme="schema", scene="maree", etat="faible", valeur="", texte="", phrases=[1])
        self.assertIn("sans rapport", X.raison_refus(pl, sc))

    def test_choix_de_l_auteur_garde(self):
        sc = script_de(["Et si la Lune disparaissait ?", "Et toi ?"])
        pl = dict(forme="mot", mots=["LUNE"], phrases=[0], voulue=True)
        self.assertEqual(S.dessiner([pl], sc)[0]["forme"], "mot")

    def test_pas_dans_l_actualite(self):
        sc = dict(script_de(["La Lune disparaît.", "Et toi ?"]), format="histoire")
        self.assertNotEqual(X.couvrir([], sc)[0]["forme"], "schema")

    def test_jamais_deux_mots_par_dessus_une_virgule(self):
        self.assertNotEqual([w.lower() for w in X.expression_forte("Privée de son bouclier stabilisateur, notre planète change.")],
                            ["stabilisateur", "notre"])


if __name__ == "__main__":
    unittest.main()
