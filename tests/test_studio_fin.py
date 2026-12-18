"""Studio documentaire, suite (18/12) : musique qui évolue par chapitre (P7), fiche des faits (P9)."""
import os
import subprocess
import tempfile
import unittest

from robot import sons


def _ph(texte, temps):
    return {"ecrit": texte, "temps": temps, "duree": 5.0}


class TestMusiqueParChapitre(unittest.TestCase):
    PH = [_ph("Un berger va bâtir un empire.", "L'essentiel"),
          _ph("En 1162, Temüjin naît dans la steppe.", "Le contexte"),
          _ph("Son père est empoisonné par des rivaux.", "Le contexte"),
          _ph("En 1206, il prend le titre de Gengis Khan.", "Les faits"),
          _ph("Ses cavaliers écrasent l'armée du Khwarezm.", "Les faits"),
          _ph("Ils rasent Samarcande et massacrent ses habitants.", "Les faits"),
          _ph("Ses armées envahissent la Chine du Nord.", "Les faits"),
          _ph("En 1368, l'empire s'effondre et décline.", "Le bilan"),
          _ph("Le dernier khan fuit vers la steppe, ruiné.", "Le bilan"),
          _ph("Et toi, qu'en penses-tu ?", "Le bilan")]

    def setUp(self):
        self.debuts = [i * 6.0 for i in range(len(self.PH))]
        self.total = 60.0

    def test_plan_evolue(self):
        plan = sons.plan_musical(self.PH, self.debuts, self.total, "neutre", "histoire")
        self.assertGreaterEqual(len(plan), 2)
        self.assertLessEqual(len(plan), sons.SEGMENTS_MAX)
        self.assertEqual(plan[0][1], 0.0)
        self.assertEqual(plan[-1][2], self.total)
        self.assertIn("epique", [p[0] for p in plan])
        for a, b in zip(plan, plan[1:]):
            self.assertEqual(a[2], b[1])                      # sans trou
            self.assertNotEqual(a[0], b[0])                   # jamais deux fois la même ambiance de suite
        for h, d, f in plan:
            self.assertGreaterEqual(f - d, sons.SEGMENT_MIN_S)

    def test_actualite_une_seule(self):
        self.assertEqual(len(sons.plan_musical(self.PH, self.debuts, self.total, "neutre", "buzz")), 1)

    def test_correction_garde_la_musique(self):
        segs = sons.musiques_du_recit(self.PH, self.debuts, self.total, "neutre", "histoire")
        if len(segs) < 2:
            self.skipTest("catalogue de musique absent")
        encore = sons.musiques_du_recit(self.PH, self.debuts, self.total, "neutre", "histoire", segs)
        self.assertEqual([s["fichier"] for s in segs], [s["fichier"] for s in encore])

    def test_mixage_reel(self):
        segs = sons.musiques_du_recit(self.PH, self.debuts, 20.0 if False else self.total, "neutre", "histoire")
        if len(segs) < 2:
            self.skipTest("catalogue de musique absent")
        with tempfile.TemporaryDirectory() as d:
            voix = os.path.join(d, "v.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=60", "-ar", "44100", voix],
                           check=True)
            sortie = os.path.join(d, "b.wav")
            sons.mixer(voix, self.PH, self.debuts, self.total, "neutre", sortie, segs, "histoire", False)
            duree = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                                   "csv=p=0", sortie]))
            self.assertAlmostEqual(duree, self.total, delta=0.2)


class TestFicheDesFaits(unittest.TestCase):
    def setUp(self):
        from tests.test_banc_histoire import _articles_rome, _rome
        self.script, self.articles = _rome(), _articles_rome()

    def test_vraie_video_de_rome(self):
        from robot import chronologie as CH, fiche
        f = fiche.ranger(self.script, self.articles, journal=lambda *_: None)
        self.assertEqual(len(f), len(self.script["phrases"]))
        r = fiche.resume(f)
        self.assertGreaterEqual(r["retrouves"] / r["faits"], 0.9)
        self.assertFalse([x for x in CH.problemes(self.script, self.articles, "histoire") if x["code"] == "fait_non_source"])

    def test_chiffre_invente_signale_sans_bloquer(self):
        from robot import chronologie as CH, regles
        self.script["phrases"][3]["ecrit"] = "En 212, Rome aligne 987 légions contre Carthage."
        f = [x for x in CH.problemes(self.script, self.articles, "histoire") if x["code"] == "fait_non_source"]
        self.assertEqual(len(f), 1)
        self.assertIn("987", f[0]["texte"])
        self.assertFalse(f[0]["grave"])
        self.assertNotIn("fait_non_source", regles.RECIT_CODES)

    def test_sans_sources_rien(self):
        from robot import fiche
        self.assertEqual(fiche.construire(self.script, []), [])

    def test_nombres_ecrits_autrement(self):
        from robot import fiche
        self.assertTrue(fiche._trouve_nombre("6000", fiche.plat("une armée de 6,000 hommes")))
        self.assertTrue(fiche._trouve_nombre("6000", fiche.plat("une armée de 6 000 hommes")))
        self.assertFalse(fiche._trouve_nombre("600", fiche.plat("une armée de 6000 hommes")))


if __name__ == "__main__":
    unittest.main()


class TestJamaisPublieeSeulePendantLesEssais(unittest.TestCase):
    def test_auto_coupe_garde_les_videos_a_regarder(self):
        """(18/12) « publication.auto » faux : une vidéo n'est jamais mise « à publier » toute seule (mode « auto » ignoré)."""
        source = open(os.path.join(os.path.dirname(__file__), "..", "robot", "principal.py"), encoding="utf-8").read()
        self.assertIn('if not R["publication"].get("auto", False):\n        mode = "cocher"', source)
