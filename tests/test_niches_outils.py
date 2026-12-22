"""(12/12) Outils trouvés par la recherche sur les deux niches : frontières année par année (Cliopatria), voies romaines,
lieux antiques, batailles, relief ombré, parchemin, côtes noyées, impact d'astéroïde, musique classique, boucle et rythme.
Sans réseau : les données téléchargées sont remplacées par de petits faux."""
import importlib
import json
import os
import unittest
from unittest import mock

from tests.test_niches import FrontieresDEssai, carre


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


def script(textes):
    return {"phrases": [{"ecrit": t, "uid": f"u{i}"} for i, t in enumerate(textes)], "titre": "Les Mongols",
            "question": textes[-1]}


class TestCliopatria(FrontieresDEssai):
    """Cliopatria (une forme par année) passe avant historical-basemaps ; l'empire grandit dans la scène."""

    def clio(self):
        C = _r("cliopatria")
        formes = {1206: carre(95, 42, 110, 50), 1220: carre(80, 38, 115, 52), 1240: carre(50, 35, 125, 55),
                  1279: carre(40, 25, 130, 58)}
        def forme(nom, a):
            ans = [x for x in formes if x <= a]
            return formes[max(ans)] if nom == "Mongol Empire" and ans else None
        def etapes(nom, a1, a2, maxi=6):
            return [(x, formes[x]) for x in sorted(formes) if a1 < x <= a2][:maxi]
        return mock.patch.multiple(C, disponible=lambda: True, noms=lambda a: ["Mongol Empire", "Jin", "Song"], forme=forme, etapes=etapes)

    def test_cliopatria_d_abord(self):
        F = self.F
        F._UTILISES.clear()
        with self.clio(), mock.patch.dict(os.environ, {"CLIOPATRIA": "1"}):
            self.assertEqual(F.annee_proche(1241), 1241)                       # l'année exacte, pas 1200
            self.assertIn("Mongol Empire", F.noms(1241))
            self.assertIn("Mongol Empire", F.formes(1241, ["Mongol Empire"]))
            self.assertIn("Cliopatria", F.credit())
            self.assertEqual(F.annees_periode(1200, 1300), [1200, 1220, 1240, 1260, 1280, 1300])
        with mock.patch.dict(os.environ, {"CLIOPATRIA": "0"}):
            self.assertEqual(F.annee_proche(1241), 1200)                       # secours : historical-basemaps

    def test_empire_qui_grandit_et_annees_qui_defilent(self):
        H, R = _r("histoire"), _r("realisateur")
        sc = script(["En 1206, Gengis Khan unit les Mongols.", "En 1279, ses héritiers dominent un immense empire.",
                     "Et toi, tu le savais ?"])
        cartes = [dict(phrases=[0], annee=1206, carte=1206, territoires=[dict(nom="Mongol Empire", couleur="rouge", etiquette="Mongols")],
                       villes=[], fleches=[], etiquette=""),
                  dict(phrases=[1], annee=1279, carte=1279, territoires=[dict(nom="Mongol Empire", couleur="rouge", etiquette="Mongols")],
                       villes=[], fleches=[], etiquette="")]
        with self.clio(), mock.patch.dict(os.environ, {"CLIOPATRIA": "1"}):
            anim = H.storyboard(cartes, sc, "Les Mongols")
        f = anim["scenes"][1]["formes"][0]
        self.assertGreaterEqual(len(f["etapes"]), 3)                               # 1220, 1240, 1279
        self.assertEqual([e["f"] for e in f["etapes"]], sorted(e["f"] for e in f["etapes"]))
        heures = [c["heure"] for c in anim["chrono"]]
        self.assertEqual(heures, ["1206", "1220", "1240", "1279"])
        self.assertEqual(len({c["groupe"] for c in anim["chrono"]}), 2)            # 2 barres de chapitre seulement
        sb = R.pour_rendu(anim, sc, [0, 4, 10], [], 14)
        a = [c["a"] for c in sb["chrono"]]
        self.assertEqual(a, sorted(a))
        self.assertTrue(4 <= a[1] < a[2] < a[3] <= 10)                             # les années défilent PENDANT la phrase 1


class TestDonneesDHistoire(unittest.TestCase):
    def test_bataille_racontee_seulement(self):
        D = _r("histoire_donnees")
        b = D.batailles_dites("En 1241, les Mongols écrasent les Hongrois à la bataille de Mohi.", 1241)
        self.assertEqual(b[0]["nom"], "bataille de Mohi")
        self.assertEqual(D.batailles_dites("Les Mongols campent près de Mohi.", 1241), [])          # aucun combat raconté
        self.assertEqual(D.batailles_dites("La bataille de Mohi est racontée.", 1800), [])          # mauvaise époque

    def test_lieux_antiques_et_voies_romaines(self):
        D = _r("histoire_donnees")
        self.assertAlmostEqual(D.lieu_antique("Alésia")["lat"], 47.54, delta=0.1)
        self.assertIsNone(D.lieu_antique("Wakanda"))
        self.assertTrue(D.voies_romaines([-5, 40, 15, 52], -52, "César conquiert la Gaule."))
        self.assertEqual(D.voies_romaines([-5, 40, 15, 52], 1241, "César conquiert la Gaule."), [])  # pas l'Antiquité
        self.assertEqual(D.voies_romaines([-5, 40, 15, 52], -52, "Les Celtes vivent en tribus."), [])  # Rome jamais citée
        for nom in ("voies_romaines.json", "lieux_antiques.json", "batailles.json"):
            self.assertIn("source", json.load(open(os.path.join(D.DOSSIER, nom), encoding="utf-8")))

    def test_ville_antique_trouvee_par_pleiades(self):
        H = _r("histoire")
        with mock.patch("robot.carte._geonames", return_value=None):
            v = H._ville({"nom": "Alésia"}, ["César assiège Alésia."])
        self.assertAlmostEqual(v["lon"], 4.5, delta=0.1)


class TestRelief(unittest.TestCase):
    def test_ombre_et_image(self):
        import numpy as np
        O = _r("ombrage")
        y, x = np.mgrid[0:64, 0:64]
        h = 2000 * np.exp(-((x - 32) ** 2 + (y - 32) ** 2) / 150.0) - 50          # une montagne au milieu de la mer
        v = O.ombre(h, 1000.0)
        self.assertLess(v[40, 40], v[24, 24])                                      # versant sud-est à l'ombre
        data = O.image(h, h > 0, 1000.0)
        self.assertTrue(data.startswith("data:image/png;base64,"))

    def test_tuiles_bornees(self):
        z, x0, x1, y0, y1 = _r("ombrage")._tuiles([60, 25, 135, 55])
        self.assertLessEqual(x1 - x0 + 1, 6)


class TestCotesNoyees(unittest.TestCase):
    def test_montee_et_article(self):
        I = _r("inondation")
        self.assertEqual(I.montee("Et si toute la glace du Groenland fondait ?")[0], 7)
        self.assertEqual(I.montee("Et si toute la glace de la Terre fondait ?")[0], 70)
        self.assertIsNone(I.montee("Et si la Lune disparaissait ?"))
        self.assertIn("70 mètres", I.article("Et si toute la glace de la Terre fondait ?")["texte"])

    def test_avant_apres_avec_fausses_hauteurs(self):
        from PIL import Image
        I = _r("inondation")
        def lire(z, x, y):                                   # terrain qui monte de -20 m à +120 m vers l'est
            img = Image.new("RGB", (256, 256))
            px = img.load()
            for u in range(256):
                h = -20 + (x - 63) * 30 + u * 30 / 256 + 32768
                for v in range(0, 256, 1):
                    px[u, v] = (int(h // 256), int(h % 256), 0)
            return img
        d = I.avant_apres(70, lire=lire)
        self.assertGreater(d["part_noyee"], 0.3)
        self.assertEqual(d["texte_apres"], "APRÈS · mer + 70 m")


class TestImpact(unittest.TestCase):
    def test_ordres_de_grandeur(self):
        I = _r("impact")
        s = I.SCENARIOS["tcheliabinsk"]
        r = I.calculer(s["d"], s["v"], s["rho"], s["angle"])
        self.assertTrue(0.3 < r["energie_mt"] < 0.8)                               # ~0,5 Mt (mesuré : 0,4 à 0,5)
        c = I.SCENARIOS["chicxulub"]
        r = I.calculer(c["d"], c["v"], c["rho"], c["angle"])
        self.assertTrue(80 < r["cratere_km"] < 250)                                # le vrai cratère : ~180 km
        self.assertTrue(9 < r["magnitude"] < 11)

    def test_article_seulement_pour_un_impact(self):
        I = _r("impact")
        a = I.article("Et si un astéroïde fonçait vers la Terre ?")
        self.assertIn("mégatonnes", a["texte"])
        self.assertIsNone(I.article("Et si la Lune disparaissait ?"))
        with mock.patch("robot.sources.article_wikipedia", return_value=None), \
                mock.patch("robot.sources.contexte_wikipedia", return_value=[]):
            arts = _r("niches").articles({"titre": "Et si l'astéroïde des dinosaures n'était jamais tombé ?"}, lambda *a: None)
        self.assertTrue(any("Chicxulub" in a["texte"] for a in arts))


class TestRythmeEtBoucle(FrontieresDEssai):
    def test_carte_trop_longue_coupee_et_boucle(self):
        H = _r("histoire")
        long_ = "En 1206 les Mongols " + " ".join(["avancent"] * 30) + "."
        sc = script([long_, long_, long_, "Et toi, tu le savais ?"])
        cartes = [dict(phrases=[0, 1, 2], annee=1206, carte=1200, territoires=[dict(nom="Mongol Empire", couleur="rouge",
                       etiquette="Mongols")], villes=[], fleches=[], etiquette="")]
        anim = H.storyboard(cartes, sc, "Les Mongols")
        cartes_sb = [s for s in anim["scenes"] if s["type"] == "carte"]
        self.assertGreaterEqual(len(cartes_sb), 3)                                 # coupée + la boucle
        self.assertTrue(cartes_sb[-1]["boucle"])
        self.assertEqual(cartes_sb[-1]["formes"][0]["geometry"], cartes_sb[0]["formes"][0]["geometry"])
        self.assertEqual(anim["scenes"][-1]["type"], "question")
        self.assertEqual(sorted(k for s in cartes_sb if not s.get("boucle") for k in s["phrases"]), [0, 1, 2])

    def test_style_parchemin(self):
        H = _r("histoire")
        sc = script(["En 1206, les Mongols.", "Et toi ?"])
        cartes = [dict(phrases=[0], annee=1206, carte=1200, territoires=[dict(nom="Mongol Empire", couleur="rouge", etiquette="")],
                       villes=[], fleches=[], etiquette="")]
        with mock.patch("robot.commun.reglages", return_value={"video": {"carte_style": "parchemin"}}):
            anim = H.storyboard(cartes, sc)
        c = anim["scenes"][0]
        self.assertTrue(c["parchemin"])
        self.assertFalse(c["satellite"])


class TestMusiqueClassique(unittest.TestCase):
    def test_licence_relue(self):
        M = _r("musiques")
        self.assertTrue(M.licence_libre({"LicenseShortName": {"value": "Public domain"}}))
        self.assertTrue(M.licence_libre({"LicenseShortName": {"value": "CC0"}}))
        self.assertFalse(M.licence_libre({"LicenseShortName": {"value": "CC BY-SA 4.0"}}))
        self.assertFalse(M.licence_libre({}))

    def test_histoire_prefere_le_classique(self):
        S = _r("sons")
        cat = [dict(fichier="a.mp3", humeur="epique", categorie="openverse", tempo=100),
               dict(fichier="b.mp3", humeur="epique", categorie="commons", tempo=100)]
        with mock.patch("builtins.open", mock.mock_open(read_data=json.dumps(cat))), mock.patch("os.path.exists", return_value=True):
            for _ in range(5):
                self.assertTrue(S.musique("epique", classique=True).endswith("b.mp3"))


class TestMoteurCartes(unittest.TestCase):
    def test_moteur_sait_tout_dessiner(self):
        js = open(os.path.join(os.path.dirname(__file__), "..", "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        for mot in ("etapes", "sc.lignes", "sc.parchemin", "SB.ombrage", "placer(", "c.groupe", "texte_apres"):
            self.assertIn(mot, js)


class LigatureCassee(unittest.TestCase):
    def test_vraie_phrase_de_rome(self):                 # 22/12
        from robot import texte_niche
        ph = "En 69, une violente guerre civile oppose quatre empereurs successifs avant la dynastie fl avienne."
        s = dict(phrases=[dict(ecrit=ph), dict(ecrit="Et toi ?")])
        texte_niche.nettoyer(s, lambda *_: None)
        self.assertIn("la dynastie flavienne", s["phrases"][0]["ecrit"])
        self.assertEqual(texte_niche.sans_ligature_cassee("la dynastie ﬂ avienne, le conﬂit et la ﬁn"), "la dynastie flavienne, le conflit et la fin")
        self.assertEqual(texte_niche.sans_ligature_cassee("Une fleur au fil des ans"), "Une fleur au fil des ans")


if __name__ == "__main__":
    unittest.main()
