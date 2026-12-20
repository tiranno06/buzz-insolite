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


ICI = os.path.dirname(__file__)
RACINE = os.path.join(ICI, "..")
LUNE = ["Et si la Lune disparaissait d'un coup ?",
        "Aussitôt, la Terre perdrait son principal réflecteur nocturne et plongerait dans des nuits particulièrement sombres.",
        "L'attraction gravitationnelle exercée sur la croûte terrestre et sur les océans s'arrêterait en une seconde.",
        "Après plusieurs millions d'années, l'inclinaison de l'axe terrestre fixée à 23,44° pourrait vaciller chaotiquement.",
        "Privée de son bouclier stabilisateur, notre planète deviendrait un monde beaucoup plus rude pour le vivant.",
        "Penses-tu que l'humanité réussirait à survivre sans marées ? Dis-le en commentaire !"]


def _lune():
    return dict(titre="Et si la Lune disparaissait d'un coup ?", format="et_si",
                phrases=[dict(ecrit=e, voix=e, uid=k) for k, e in enumerate(LUNE)])


class TestEssais18_12(unittest.TestCase):
    """Défauts vus image par image sur les 2 vidéos d'essai du studio documentaire (Mongols, Lune, 18/12)."""

    def test_jamais_un_mot_de_liaison_en_grand(self):
        from robot import explication as EX
        pl = dict(forme="mot", mots=["ET"], sous="si la Lune disparaissait d'un", phrases=[0])
        self.assertIsNotNone(EX.raison_refus(pl, _lune()))             # « ET » seul : refusée
        pl = dict(forme="mot", mots=["Lune", "ET"], sous="si la Lune disparaissait d'un", phrases=[0])
        EX.raison_refus(pl, _lune())
        self.assertNotIn("ET", pl["mots"])
        self.assertIn(pl["sous"], ("si la Lune disparaissait", "si la Lune disparaissait d'un coup"))   # jamais « … D » ; (20/12) idée complète

    def test_s_arreter_n_est_pas_la_police(self):
        from robot import realisateur
        pictos = dict((e, cles) for cles, e in realisateur.PICTOS)
        import re
        t = LUNE[2].lower()
        self.assertFalse(any(re.search(r"(?<![a-zà-ÿ])" + re.escape(c.strip()), t) for c in pictos["🚔"]))
        self.assertTrue(any(re.search(r"(?<![a-zà-ÿ])" + re.escape(c.strip()), "il a été arrêté par la police")
                            for c in pictos["🚔"]))

    def test_conclusion_qui_est_un_bout_de_phrase(self):
        from robot import explication as EX
        pl = dict(forme="contraste", phrases=[4], conclusion="Pour le vivant",
                  lignes=[dict(quand="Avant", quoi="bouclier stabilisateur", ok=True),
                          dict(quand="Après", quoi="monde beaucoup plus rude", ok=False)])
        EX.raison_refus(pl, _lune())
        self.assertFalse(pl.get("conclusion"))

    def test_planche_de_chiffres_jamais_vide_au_debut(self):
        from robot import explication as EX
        pl = dict(forme="chiffres", titre="PLUSIEURS MILLIONS D'ANNÉES", infos=[dict(valeur="23,44°", texte="axe")])
        mots = [dict(m="Après", d=0.0), dict(m="plusieurs", d=0.3), dict(m="millions", d=0.7), dict(m="23,44°", d=3.8)]
        EX.caler(pl, mots, 8.0)
        self.assertLessEqual(pl["a"]["infos.0"], EX.PREMIER_MAX)

    def test_pas_de_planche_sans_nom(self):
        from robot import plans_histoire as P
        t = "Pourtant, les querelles familiales font éclater une sanglante guerre civile."
        pl = P.planche_de(9, t, "revolte", None, "", "", "steppe")
        self.assertTrue(pl is None or "ourtant" not in str(pl.get("titre", "")))

    def test_couverture_jamais_sur_une_planche(self):
        import json
        from robot import couverture as C
        sb = json.load(open(os.path.join(ICI, "donnees", "storyboard_mongols_18_12.json"), encoding="utf-8"))
        t = C.instant_fort(sb)
        for s in sb["scenes"]:
            if s.get("type") in ("calque", "question", "globe"):
                self.assertFalse(s["debut"] - 0.2 <= t <= s["fin"] + 0.2, s.get("type"))

    def test_dessin(self):
        lire = lambda f: open(os.path.join(RACINE, "robot", "rendu", f), encoding="utf-8").read()
        self.assertIn('"💔"', lire("emoji3d.js"))                       # 💔 animé se recollait en ❤️
        cin = lire("cinema.js")
        self.assertNotIn("roundRect(x - 62", cin)                       # l'enveloppe (symbole OTAN) a disparu
        self.assertIn("W - 190 - w", cin)                               # noms dans la zone sûre de TikTok
        self.assertIn("0.45 * (1 - t / 0.3)", cin)                      # flash adouci
        self.assertIn("evNom", lire("moteur.js"))                       # un nom jamais écrit deux fois
        self.assertIn("W - 400", lire("explication.js"))                # mot géant hors des boutons de TikTok
