"""(12/12) Les deux niches de la chaîne : « L'Histoire en cartes » (vraies frontières de l'époque) et « Et si… ? »
(scénario scientifique en motion design). Tests sans réseau ni IA : les frontières viennent d'un petit fichier d'essai."""
import importlib
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


def carre(o, s, e, n):
    return {"type": "Polygon", "coordinates": [[[o, s], [e, s], [e, n], [o, n], [o, s]]]}


class FrontieresDEssai(unittest.TestCase):
    """Un faux jeu de données historical-basemaps : 1200 et 1279."""

    def setUp(self):
        self.F = _r("frontieres")
        self.dossier = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dossier, "geojson"))
        index = [{"year": 1200, "filename": "world_1200.geojson", "countries": ["Mongol Empire", "Song Empire", "Kingdom of France"]},
                 {"year": 1279, "filename": "world_1279.geojson",
                  "countries": ["Great Khanate", "Ilkhanate", "Khanate of the Golden Horde", "Chagatai Khanate", "France"]}]
        with open(os.path.join(self.dossier, "index.json"), "w") as f:
            json.dump(index, f)
        cartes = {1200: {"Mongol Empire": carre(90, 40, 120, 52), "Song Empire": carre(105, 22, 122, 34),
                         "Kingdom of France": carre(-4, 43, 7, 51)},
                  1279: {"Great Khanate": carre(90, 20, 130, 52), "Ilkhanate": carre(40, 25, 65, 42),
                         "Khanate of the Golden Horde": carre(35, 42, 75, 58), "Chagatai Khanate": carre(65, 35, 90, 50),
                         "France": carre(-4, 43, 7, 51)}}
        for a, terr in cartes.items():
            with open(os.path.join(self.dossier, "geojson", f"world_{a}.geojson"), "w") as f:
                json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"NAME": n}, "geometry": g}
                                                                     for n, g in terr.items()]}, f)
        self.ancien = self.F.CACHE
        self.F.CACHE = self.dossier
        self.F._INDEX.clear()
        self.F._FICHIERS.clear()

    def tearDown(self):
        self.F.CACHE = self.ancien
        self.F._INDEX.clear()
        self.F._FICHIERS.clear()
        shutil.rmtree(self.dossier, ignore_errors=True)


class TestFrontieres(FrontieresDEssai):
    def test_annee_la_plus_proche_avant(self):
        self.assertEqual(self.F.annee_proche(1241), 1200)
        self.assertEqual(self.F.annee_proche(1290), 1279)
        self.assertEqual(self.F.annee_proche(1000), 1200)     # rien avant : la première carte

    def test_formes_et_cadre(self):
        g = self.F.formes(1279, ["great khanate", "Ilkhanate", "Inventé"])
        self.assertEqual(set(g), {"Great Khanate", "Ilkhanate"})
        o, s, e, n = self.F.boite(g.values())
        self.assertTrue(o < 40 and e > 130 and s < 20 and n > 52)


class TestHistoire(FrontieresDEssai):
    PHRASES = ["En 1206, Temüjin unit les tribus de Mongolie et devient Gengis Khan.",
               "Ses cavaliers foncent vers la Chine du Nord.",
               "En 1279, Kubilai achève la conquête de la Chine.",
               "L'empire se divise en quatre khanats, de la Corée à la Hongrie.",
               "Selon toi, quel empire était le plus impressionnant ? Dis-le en commentaire !"]

    def script(self):
        return {"titre": "Les Mongols", "format": "histoire", "phrases": [{"ecrit": t, "voix": t} for t in self.PHRASES]}

    def test_annees_dites(self):
        H = _r("histoire")
        self.assertEqual(H.annees_dites("En 1206, il devient khan."), [1206])
        self.assertEqual(H.annees_dites("En 323 avant J.-C., Alexandre meurt."), [-323])
        self.assertEqual(H.annees_dites("Une armée de 1200 soldats et 300 km parcourus."), [])
        self.assertEqual(H.nom_annee(-323), "323 av. J.-C.")

    def test_rien_d_invente(self):
        H = _r("histoire")
        brut = {"cartes": [
            {"phrases": [0, 1], "annee": 1206, "territoires": [{"nom": "Mongol Empire", "couleur": "rouge", "etiquette": "Empire mongol"},
                                                              {"nom": "Royaume de Narnia"}],
             "villes": [{"nom": "Karakorum", "lat": 47.2, "lon": 102.8}], "etiquette": "GENGIS KHAN"},
            {"phrases": [2, 3], "annee": 1279, "territoires": [{"nom": "Great Khanat"}, {"nom": "Ilkhanate"}],
             "villes": [{"nom": "Chine", "lat": 35, "lon": 105}, {"nom": "Corée", "lat": 37.5, "lon": 127}],
             "fleches": [{"de": "Chine", "vers": "Corée"}], "etiquette": "LA CONQUÊTE DE LA CHINE"}]}
        cartes = H.valider(brut, self.script())
        self.assertEqual([c["phrases"] for c in cartes], [[0, 1], [2, 3]])
        self.assertEqual([t["nom"] for t in cartes[0]["territoires"]], ["Mongol Empire"])          # Narnia retiré
        self.assertEqual([t["nom"] for t in cartes[1]["territoires"]], ["Great Khanate", "Ilkhanate"])   # faute corrigée
        self.assertEqual(cartes[0]["villes"], [])                     # Karakorum n'est ni dans le texte ni dans les sources
        self.assertEqual(len(cartes[1]["fleches"]), 1)
        self.assertEqual(cartes[0]["carte"], 1200)

    def test_sans_ia_chaque_phrase_a_sa_carte(self):
        H = _r("histoire")
        sujet = {"titre": "Mongols", "debut": 1200, "fin": 1300, "cles": ["Mongol Empire", "Great Khanate", "Ilkhanate"]}
        # (13/12) avec les plongées 3D : chaque phrase reste montrée (par une carte ou une plongée sur l'action)
        with mock.patch.object(H.ia, "demander_json", side_effect=H.ia.AucuneIA("essai")):
            anim = H.realiser(self.script(), [], lambda *a: None, sujet)
        self.assertEqual(sorted({k for sc in anim["scenes"] if sc["type"] in ("carte", "plongee") and not sc.get("boucle")
                                 for k in sc["phrases"]}), [0, 1, 2, 3])
        # la couche des cartes seule (sans plongées)
        with mock.patch.object(H.ia, "demander_json", side_effect=H.ia.AucuneIA("essai")):
            anim = H.realiser(dict(self.script(), _sans_plongees=True), [], lambda *a: None, sujet)
        cartes = [sc for sc in anim["scenes"] if sc["type"] == "carte" and not sc.get("boucle")]
        couvertes = sorted(k for sc in cartes for k in sc["phrases"])
        self.assertEqual(couvertes, [0, 1, 2, 3])
        self.assertEqual(anim["scenes"][-1]["type"], "question")
        self.assertTrue(all(sc["formes"] for sc in cartes))
        self.assertTrue(all(sc["frontieres_actuelles"] is False and sc["plan"] is False for sc in cartes))
        # un seul cadre : la caméra ne saute pas (18/12 : sauf une carte qui montre le VRAI trajet d'une campagne ou d'un voyage,
        # où la caméra voyage exprès jusqu'au trajet)
        self.assertEqual(len({json.dumps(sc["cadre"]) for sc in cartes if not (sc.get("campagne") or sc.get("voyage"))}), 1)
        self.assertTrue(cartes[1]["formes_avant"])                                  # l'époque d'avant s'efface
        self.assertEqual([c["heure"] for c in anim["chrono"]], ["1206", "1279"])
        script = dict(self.script(), animation=anim)
        self.assertEqual(_r("tout_montre").non_montrees(script), [])

    def test_storyboard_pour_le_moteur(self):
        H, R = _r("histoire"), _r("realisateur")
        sujet = {"debut": 1200, "fin": 1300, "cles": ["Mongol Empire", "Great Khanate"]}
        script = self.script()
        script["etiquette"] = "HISTOIRE"
        with mock.patch.object(H.ia, "demander_json", side_effect=H.ia.AucuneIA("essai")):
            script["animation"] = H.realiser(script, [], lambda *a: None, sujet)
        sb = R.pour_rendu(script["animation"], script, [0, 4, 8, 12, 16], [], 20)
        self.assertTrue(sb.get("chrono_geant"))
        self.assertEqual(sb["etiquette"], "HISTOIRE")
        cartes = [s for s in sb["scenes"] if s["type"] == "carte"]
        self.assertTrue(cartes and all("historical-basemaps" in s["mention"] for s in cartes))
        self.assertTrue(all(s["formes"][0]["geometry"]["type"] == "MultiPolygon" for s in cartes))


class TestEtSi(unittest.TestCase):
    def test_toujours_en_motion_design_avec_sa_recette(self):
        EX = _r("explication")
        s = {"format": "et_si", "famille": "catastrophe",
             "phrases": [{"ecrit": t} for t in ["Et si la Lune disparaissait ?", "Une seconde plus tard, les marées baissent.",
                                                "Au bout d'un jour, la mer se calme.", "Après un mois, les nuits sont noires.",
                                                "Dans mille ans, l'axe de la Terre penche.", "Les saisons deviennent folles.",
                                                "Et toi, tu ferais quoi ? Dis-le en commentaire !"]]}
        self.assertTrue(EX.choisir(s, {"video": {"motion_base": False}}))
        rec = EX.recette(s)
        self.assertEqual(rec[0][0], "La question")
        self.assertEqual([c for c, _ in rec][-1], "Bien plus tard")
        self.assertTrue(all(c in EX.TEMPS_ET_SI for c, _ in rec))

    def test_histoire_jamais_en_motion_design(self):
        self.assertFalse(_r("explication").choisir({"format": "histoire", "phrases": [{"ecrit": "En 1206, il devient khan."}]}))

    def test_verification_permet_le_scenario(self):
        E = _r("ecrire")
        self.assertIn("ET SI", E.VERIF_ET_SI)
        self.assertIn("histoire", E.FORMATS)
        self.assertIn("et_si", E.FORMATS)

    def test_hashtags_de_la_niche(self):
        E = _r("ecrire")
        R = {"hashtags": {"fixes": ["#insolite", "#actu", "#buzz"], "nombre": 6}}
        tags = E.hashtags({"format": "histoire", "hashtags": ["mongols"], "phrases": [{"ecrit": "Les Mongols conquièrent la Chine."}]},
                          {"titre": "Mongols"}, R)
        self.assertIn("#histoire", tags)
        self.assertNotIn("#buzz", tags)
        self.assertNotIn("#actu", tags)


class TestCatalogue(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dossier, "donnees"))
        self.C = _r("commun")
        self.ancien = self.C.DONNEES
        self.C.DONNEES = os.path.join(self.dossier, "donnees")

    def tearDown(self):
        self.C.DONNEES = self.ancien
        shutil.rmtree(self.dossier, ignore_errors=True)

    def test_sujets_uniques_et_sources(self):
        N = _r("niches")
        for f in N.NICHES:
            ids = [s["id"] for s in N.tous(f)]
            self.assertEqual(len(ids), len(set(ids)), f)
            self.assertGreaterEqual(len(ids), 30, f)
            self.assertTrue(all(s["wiki_fr"] or s["wiki_en"] for s in N.tous(f)))

    def test_prochain_sujet_jamais_deja_fait(self):
        N = _r("niches")
        premier = N.tous("histoire")[0]
        self.C.ecrire("file.json", {"videos": [{"id": "v1", "sujet_id": premier["id"], "statut": "nouvelle"}]})
        self.assertNotEqual(N.prochains("histoire", 1)[0]["id"], premier["id"])
        self.C.ecrire("file.json", {"videos": [{"id": "v1", "sujet_id": premier["id"], "statut": "ecartee"}]})
        self.assertEqual(N.prochains("histoire", 1)[0]["id"], premier["id"])     # vidéo écartée : le sujet est libre

    def test_robot_choisit_dans_la_niche(self):
        P = _r("principal")
        self.C.ecrire("file.json", {"videos": []})
        s = P.choisir_sujets(1, format_="et_si", journal=lambda *a: None)
        self.assertTrue(s and s[0]["niche"] == "et_si" and s[0]["wiki_fr"])
        plan = P.planifier(3, "histoire", journal=lambda *a: None)
        self.assertEqual(len({x["sujets"] for x in plan}), 3)                  # un sujet différent par machine
        libre = P.choisir_sujets(1, libre="La guerre de Troie", format_="histoire", journal=lambda *a: None)
        self.assertEqual(libre[0]["wiki_fr"], ["La guerre de Troie"])

    def test_creation_automatique_dans_les_niches(self):
        PA = _r("publication_auto")
        import datetime
        R = {"creation": {"niches": ["histoire", "et_si"], "heures": ["07:15", "16:15"], "formats": {}, "series": True}}
        vus = {PA.format_auto(R, datetime.datetime(2026, 12, 14, 7, 15), "07:15")}
        self.C.ecrire("garde.json", {"creation": {"2026-12-14": ["07:15"]}})
        vus.add(PA.format_auto(R, datetime.datetime(2026, 12, 14, 16, 15), "16:15"))
        self.assertEqual(vus, {"histoire", "et_si"})

    def test_catalogue_du_site_a_jour(self):
        N = _r("niches")
        with open(os.path.join(RACINE, "docs", "donnees", "niches.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), N.pour_le_site(), "lance « python -m robot.niches » après un changement du catalogue")


class TestGrandNettoyage(unittest.TestCase):
    """(12/12) Fin de l'actualité : plus aucun relevé, et une création de l'ancien thème n'est jamais reprise."""

    def test_releve_coupe(self):
        from robot import buzz
        with mock.patch.object(buzz, "reglages", lambda: {"buzz": {"actif": False}}), \
                mock.patch.object(buzz, "relever", side_effect=AssertionError("relevé lancé")):
            buzz.main()
        with mock.patch.object(buzz, "reglages", lambda: {"buzz": {}}):
            self.assertTrue(buzz.actif())

    def test_ancien_format_jamais_repris(self):
        from robot import depot, publication_auto as P
        G = {"en_attente": [], "reprises": {}}
        with mock.patch.object(depot, "en_ligne", lambda: True), \
                mock.patch.object(depot, "enregistrer", lambda f, m, **k: f()), \
                mock.patch.object(P, "reglages", lambda: {"creation": {"niches": ["histoire", "et_si"]}}), \
                mock.patch.object(P, "creations_coupees", lambda depuis: [("7", "creer (1, )", {"nombre": "1", "format": "region"}),
                                                                         ("8", "creer (1, )", {"nombre": "1", "format": "histoire"})]), \
                mock.patch.object(P, "lire", lambda nom: G if nom == "garde.json" else {}), \
                mock.patch.object(P, "ecrire", lambda nom, x: None), mock.patch.object(P, "noter", lambda *a, **k: None):
            P.reprendre_coupees(dict(G))
        self.assertEqual([x["inputs"]["format"] for x in G["en_attente"]], ["histoire"])


if __name__ == "__main__":
    unittest.main()


class TestNomCurieuseTerre(unittest.TestCase):
    def test_nom_et_logo(self):
        import os
        from robot import commun, realisateur
        ch = commun.REGLAGES_DEFAUT["chaine"]
        self.assertEqual(ch["nom"], "Curieuse Terre")
        self.assertTrue(os.path.exists(os.path.join(os.path.dirname(__file__), "..", "docs", "marque", ch["logo"])))
        e = realisateur._etiquette({"phrases": [{"ecrit": "Une carte ancienne montre la Terre."}], "titre": "Carte"})
        self.assertNotIn("BUZZ", e)
