"""(22/12, n° 7) une accroche préparée pour CHAQUE sujet du catalogue, conforme aux règles du récit."""
import unittest

from robot import chronologie as CH
from robot import niches, recit
from robot.accroches import ACCROCHES


class TestAccroches(unittest.TestCase):
    def test_chaque_sujet_a_la_sienne(self):
        titres = {s["titre"] for f in niches.NICHES for s in niches.CATALOGUE[f]}
        self.assertEqual(titres, set(ACCROCHES))
        self.assertEqual(len(set(ACCROCHES.values())), len(ACCROCHES))

    def test_histoire_regles_de_l_accroche(self):
        for s in niches.tous("histoire"):
            a = s["accroche"]
            with self.subTest(a=a):
                sc = dict(format="histoire", titre=s["titre"], accroches_possibles=[a],
                          phrases=[dict(ecrit=a), dict(ecrit="Et tout commence par un pari fou."), dict(ecrit="Et toi ?")])
                self.assertEqual(recit.accroches_possibles(sc), [a])
                self.assertEqual([p for p in CH.problemes(sc, [], "histoire") if p["phrase"] == 0 and p["grave"]], [])

    def test_et_si_phrase_courte_et_tutoiement(self):
        for s in niches.tous("et_si"):
            with self.subTest(a=s["accroche"]):
                self.assertLessEqual(len(s["accroche"].split()), 20)
                self.assertTrue(s["accroche"].endswith((".", "!")))
                self.assertNotRegex(s["accroche"].lower(), r"\bvous\b|\bvotre\b")

    def test_donnee_a_l_ecrivain(self):
        for f, ou in (("histoire", "la phrase 0"), ("et_si", "la phrase 1")):
            s = niches.tous(f)[0]
            t = recit._entree(s, [], None)
            self.assertIn(s["accroche"], t)
            self.assertIn(ou, t)


if __name__ == "__main__":
    unittest.main()
