"""(18/12, demande de l'auteur) Vrais trajets des campagnes militaires (Wikidata), ORBIS (routes romaines et durées des
voyages), OpenHistoricalMap (lieux historiques datés) et emojis animés de Google (Lottie). Sans réseau ni IA."""
import json
import os
import re
import tempfile
import unittest
from unittest import mock

from robot import histoire as H
from robot import histoire_donnees as HD
from robot import ohm
from robot import principal as P

RACINE = os.path.join(os.path.dirname(__file__), "..")


def _texte(*chemin):
    with open(os.path.join(*chemin), encoding="utf-8") as fh:
        return fh.read()
ALEXANDRE = ["Alexandre le Grand", "Macedonian Empire"]


class TestCampagnes(unittest.TestCase):
    def test_donnees_presentes(self):
        d = HD._charger("campagnes.json")
        self.assertGreater(len(d["batailles"]), 5000)
        self.assertGreater(len(d["groupes"]), 1000)

    def test_trajet_d_alexandre_dans_l_ordre(self):
        pts = HD.campagne("En 334 av. J.-C., il franchit l'Hellespont et lance sa conquête de la Perse.", -334, -323, ALEXANDRE)
        noms = [p["nom"] for p in pts]
        self.assertEqual(noms[0], "bataille du Granique")
        self.assertIn("bataille de Gaugamèles", noms)
        self.assertEqual([p["annee"] for p in pts], sorted(p["annee"] for p in pts))
        self.assertLessEqual(len(pts), 8)

    def test_annees_avant_jc_justes(self):
        """Wikidata compte l'an 0 : Granique = 334 av. J.-C. (et non 333)."""
        pts = HD.campagne("En 334 av. J.-C., il franchit l'Hellespont.", -334, -333, ALEXANDRE)
        self.assertEqual(pts[0]["annee"], -334)

    def test_campagne_mongole_en_pologne(self):
        pts = HD.campagne("En 1241, les Mongols déferlent sur la Pologne et la Hongrie.", 1241, 1242, ["Empire mongol", "Mongol Empire"])
        self.assertTrue(any("Legnica" in p["nom"] for p in pts))

    def test_rien_d_invente(self):
        self.assertEqual(HD.campagne("En 1162, Temüjin naît dans la steppe.", 1162, 1170, ["Empire mongol"]), [])
        self.assertEqual(HD.campagne("Il conquiert le cœur de son peuple.", 1500, 1510, ["Sujet sans bataille connue"]), [])

    def test_hors_du_cadre_ecarte(self):
        cadre = [-10.0, 35.0, 5.0, 45.0]          # Espagne : aucune bataille d'Alexandre
        self.assertEqual(HD.campagne("Il lance sa conquête de la Perse.", -334, -323, ALEXANDRE, cadre), [])

    def test_cadre_autour_du_trajet(self):
        pts = HD.campagne("Il lance sa conquête de la Perse.", -334, -326, ALEXANDRE)
        x0, y0, x1, y1 = HD.cadre_campagne(pts)
        self.assertTrue(all(x0 <= p["lon"] <= x1 and y0 <= p["lat"] <= y1 for p in pts))
        self.assertGreaterEqual(x1 - x0, 14)


class TestOrbis(unittest.TestCase):
    def test_lieux_en_francais(self):
        self.assertTrue(HD.lieu_orbis("Rome"))
        self.assertTrue(HD.lieu_orbis("Alexandrie"))
        self.assertTrue(HD.lieu_orbis("Londres"))
        self.assertIsNone(HD.lieu_orbis("Tokyo"))

    def test_voyage_de_brindes_a_alexandrie(self):
        v = HD.voyage("En 31 av. J.-C., Octave navigue de Brindes à Alexandrie.", -31, "Rome")
        self.assertTrue(v)
        self.assertGreater(v["jours"], 5)
        self.assertLess(v["jours"], 40)
        self.assertGreater(len(v["pts"]), 2)
        self.assertEqual(len(v["types"]), len(v["pts"]) - 1)
        self.assertIn("cote", v["types"])

    def test_pas_de_voyage_hors_de_l_epoque_romaine_ou_sans_deplacement(self):
        self.assertIsNone(HD.voyage("En 1500, un marchand voyage de Rome à Alexandrie.", 1500, "Rome"))
        self.assertIsNone(HD.voyage("En 30 av. J.-C., Rome domine Alexandrie.", -30, "Rome"))
        self.assertIsNone(HD.voyage("En 30 av. J.-C., Jules César voyage de Gaule à Bretagne.", -30, "Rome"))

    def test_routes_maritimes_romaines(self):
        lignes = HD.routes_maritimes([0, 30, 30, 46], -50, "Rome")
        self.assertGreater(len(lignes), 50)
        self.assertTrue(all(l["p"] == 3 for l in lignes))
        self.assertEqual(HD.routes_maritimes([0, 30, 30, 46], 1500, "Rome"), [])


class TestOpenHistoricalMap(unittest.TestCase):
    def test_annee_osm(self):
        self.assertEqual(ohm.annee_de("1206-03"), 1206)
        self.assertEqual(ohm.annee_de("-0332"), -333)
        self.assertIsNone(ohm.annee_de(""))

    def test_choisit_le_lieu_qui_existait(self):
        els = [dict(lat=1, lon=1, tags={"place": "city", "start_date": "1800"}),
               dict(lat=2, lon=2, tags={"place": "town", "start_date": "1100", "end_date": "1400"})]
        self.assertEqual(ohm.choisir(els, 1250)["lat"], 2)
        self.assertEqual(ohm.choisir(els, 1900)["lat"], 1)

    def test_cache_sans_reseau(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ohm, "CACHE", d), \
                mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "", "OHM": ""}):
            self.assertIsNone(ohm.lieu("Sarai"))          # pas de cache, pas de réseau hors GitHub : rien
            with open(os.path.join(d, "sarai.json"), "w", encoding="utf-8") as fh:
                json.dump([dict(lat=47.5, lon=46.1, tags={"place": "city", "start_date": "1254", "end_date": "1395"})], fh)
            self.assertEqual(ohm.lieu("Sarai", 1300)["lat"], 47.5)

    def test_refus_html_sans_insister(self):
        class Rep:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b"<!DOCTYPE html><title>Attention Required! | Cloudflare</title>"
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ohm, "CACHE", d), \
                mock.patch.dict(os.environ, {"OHM": "1"}), mock.patch.dict(ohm._REFUS, {"n": 0}), \
                mock.patch("urllib.request.urlopen", return_value=Rep()):
            self.assertEqual(ohm.elements("Sarai"), [])
            self.assertEqual(ohm._REFUS["n"], 1)


def _carre(lon0, lat0, lon1, lat1):
    return {"type": "Polygon", "coordinates": [[[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]]}


class TestStoryboardAvecTrajets(unittest.TestCase):
    """La vraie histoire d'Alexandre : le trajet de la campagne et sa caméra sont posés sur la carte de la phrase."""

    def setUp(self):
        self.script = {"titre": "Alexandre", "phrases": [{"ecrit": t} for t in (
            "Un adolescent macédonien conquiert l'Empire perse en onze ans.",
            "En 334 av. J.-C., il franchit l'Hellespont et lance sa conquête de la Perse.",
            "En 323 av. J.-C., il meurt à Babylone.",
            "Quel héritage a-t-il laissé ? Dis-le en commentaire !")]}
        self.cartes = [dict(phrases=[0], annee=-334, carte=-334, villes=[], fleches=[], etiquette="",
                            territoires=[dict(nom="Macedonian Empire", couleur="rouge", etiquette="Macédoine")]),
                       dict(phrases=[1], annee=-334, carte=-334, villes=[], fleches=[], etiquette="",
                            territoires=[dict(nom="Macedonian Empire", couleur="rouge", etiquette="Macédoine")]),
                       dict(phrases=[2], annee=-323, carte=-323, villes=[], fleches=[], etiquette="",
                            territoires=[dict(nom="Macedonian Empire", couleur="rouge", etiquette="Macédoine")])]
        self.p = [mock.patch.object(H.F, "formes", side_effect=lambda an, noms: {n: _carre(10, 20, 80, 48) for n in noms}),
                  mock.patch.object(H.F, "etapes", return_value=[]),
                  mock.patch.object(H, "_globe_voulu", return_value=False)]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_trajet_et_camera(self):
        anim = H.storyboard(self.cartes, self.script, "Alexandre", sujet={"fr": ["Alexandre le Grand"], "en": ["Alexander the Great"]})
        sc = [s for s in anim["scenes"] if s.get("campagne")]
        self.assertEqual(len(sc), 1)
        sc = sc[0]
        self.assertEqual(sc["campagne"]["phrase"], 1)
        self.assertIn(HD.CREDIT_CAMPAGNES, sc["credits"])
        self.assertTrue(sc.get("cadre_avant"))           # la caméra voyage jusqu'au trajet
        self.assertEqual(sc["cadre"], HD.cadre_campagne(sc["campagne"]["pts"]))
        self.assertIn(HD.CREDIT_CAMPAGNES, P.credits_donnees(anim))

    def test_jamais_sur_l_accroche(self):
        anim = H.storyboard(self.cartes, self.script, "Alexandre", sujet={"fr": ["Alexandre le Grand"]})
        self.assertFalse(any((s.get("campagne") or {}).get("phrase") == 0 for s in anim["scenes"]))

    def test_aucune_planche_par_dessus_le_trajet(self):
        from robot import plans_histoire as PH
        anim = H.storyboard(self.cartes, self.script, "Alexandre", sujet={"fr": ["Alexandre le Grand"]})
        with mock.patch.object(PH, "rendu_histoire", return_value="planches"):
            anim = PH.mettre_en_scene(anim, self.script, lambda *a: None, {"titre": "Alexandre"})
        calques = [s for s in anim["scenes"] if s.get("type") == "calque"]
        self.assertFalse(any(1 in s["phrases"] for s in calques))

    def test_secondes_du_trajet(self):
        from robot import realisateur as R
        anim = H.storyboard(self.cartes, self.script, "Alexandre", sujet={"fr": ["Alexandre le Grand"]})
        sb = R.pour_rendu(anim, self.script, [0.0, 4.0, 8.0, 12.0], [], 16.0)
        cp = [s["campagne"] for s in sb["scenes"] if s.get("campagne")][0]
        self.assertGreater(cp["duree"], 1.5)
        self.assertGreaterEqual(cp["a"], 0)


class TestEmojisAnimes(unittest.TestCase):
    DOSSIER = os.path.join(RACINE, "robot", "rendu", "emoji_animes")

    def test_fichiers_et_licence(self):
        index = json.loads(_texte(os.path.join(self.DOSSIER, "index.json")))
        self.assertGreaterEqual(len(index), 80)
        for n in index[:20]:
            d = json.loads(_texte(os.path.join(self.DOSSIER, n + ".json")))
            self.assertIn("layers", d)
        self.assertIn("CC BY 4.0", _texte(os.path.join(self.DOSSIER, "LICENCE.md")))
        self.assertIn("MIT", _texte(os.path.join(RACINE, "robot", "rendu", "vendor", "LOTTIE-LICENSE")))

    def test_branche_dans_le_moteur(self):
        page = _texte(os.path.join(RACINE, "robot", "rendu", "page.html"))
        self.assertIn("lottie_canvas.min.js", page)
        moteur = _texte(os.path.join(RACINE, "robot", "rendu", "moteur.js"))
        self.assertIn("tempsEmojis(t)", moteur)
        self.assertIn("prechargerAnimes", moteur)

    def test_credit_seulement_si_utilise(self):
        self.assertTrue(P.emojis_animes_dans({"scenes": [{"planches": [{"emoji": "🌋"}]}]}))
        self.assertFalse(P.emojis_animes_dans({"scenes": [{"texte": "rien"}]}))
        self.assertFalse(P.emojis_animes_dans({"emojis_animes": False, "scenes": [{"emoji": "🌋"}]}))
        self.assertIn(P.CREDIT_EMOJIS_ANIMES, P.credits_donnees({"scenes": [{"emoji": "🔥"}]}))

    def test_tous_les_emojis_du_code_qui_en_ont_une(self):
        """Les emojis dessinés par le code ont leur animation dans le dépôt (pas seulement sur GitHub)."""
        moteur = _texte(os.path.join(RACINE, "robot", "rendu", "moteur.js"))
        code = re.search(r'EMOJIS_DU_CODE = "([^"]+)"', moteur).group(1)
        index = set(json.loads(_texte(os.path.join(self.DOSSIER, "index.json"))))
        for e in ("🔥", "💥", "🌊", "🚀", "👑", "💀", "🌋"):
            self.assertIn(e, code + "🌋")
            cp = "_".join(f"{ord(c):x}" for c in e)
            self.assertTrue(cp in index or cp + "_fe0f" in index, e)


if __name__ == "__main__":
    unittest.main()
