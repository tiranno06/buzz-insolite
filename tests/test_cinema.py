"""(18/12) Réalisateur cinématographique (P1) et scènes historiques symboliques (P2) des cartes d'histoire."""
import copy
import json
import os
import subprocess
import tempfile
import unittest

from robot import cinema as C

ICI = os.path.dirname(__file__)
DONNEES = os.path.join(ICI, "donnees", "rejeu_mongols_15_12", "script.json")


class TestIntentions(unittest.TestCase):
    def test_intentions_des_phrases(self):
        cas = {
            "En 1258, les Mongols rasent la cité de Bagdad.": "destruction",
            "En 1219, Gengis Khan écrase l'Empire perse du Khwarezm.": "affrontement",
            "Dès 1209, ses cavaliers envahissent le nord de la Chine.": "conquete",
            "En 1206, il prend le titre suprême de Gengis Khan.": "transformation",
            "En 1272, le monde mongol atteint une superficie record.": "apogee",
            "Mais en 1260, ce territoire immense éclate en quatre khanats.": "declin",
            "Et tout commence par un enfant traqué dans les steppes.": "decouverte",
            "César est assassiné par Brutus.": "trahison",
        }
        for texte, attendu in cas.items():
            self.assertEqual(C.intention_de(texte), attendu, texte)

    def test_repli_par_le_plan(self):
        self.assertEqual(C.intention_de("Rien de net ici.", "siege"), "tension")
        self.assertEqual(C.intention_de("Rien de net ici."), "decouverte")

    def test_jamais_la_meme_composition_ni_transition_de_suite(self):
        its = ["affrontement"] * 6 + ["declin"] * 4 + ["apogee"] * 3
        compos, trans = C.choisir(its)
        for i in range(1, len(compos)):
            self.assertNotEqual(compos[i], compos[i - 1])
            self.assertNotEqual(trans[i], trans[i - 1])
            if i >= 2:
                self.assertNotIn(compos[i], compos[i - 2:i])       # mémoire des 2 plans d'avant
        self.assertEqual(C.variete(compos), 1.0)
        self.assertNotIn("typographie", compos)                     # rien à écrire en grand


class TestScenesHistoriques(unittest.TestCase):
    LIEU = dict(nom="Bagdad", lat=33.34, lon=44.4, source="GeoNames / Pleiades")

    def test_siege_ville_jamais_un_peuple(self):
        e = C.evenement("siege", "Les Mongols rasent la cité de Bagdad.", "Mongols", "Mongols", self.LIEU)
        self.assertEqual(e["ville"], "BAGDAD")
        self.assertTrue(e["pris"])
        centre = dict(nom="", lat=40, lon=100, source="territoire de la carte")
        self.assertIsNone(C.evenement("siege", "Les Mongols assiègent la région.", "Mongols", "Mongols", centre))

    def test_bataille_un_lieu_n_est_pas_un_camp(self):
        lieu = dict(nom="Asie Centrale", lat=41, lon=64, source="territoire de la carte")
        e = C.evenement("bataille", "En 1219, Gengis Khan écrase l'Empire perse du Khwarezm en Asie centrale.",
                        "Gengis Khan", "Asie Centrale", lieu)
        self.assertEqual(e["camps"], ["GENGIS KHAN", "KHWAREZM"])
        self.assertEqual(e["vainqueur"], 0)                          # « écrase » : le vainqueur est dit
        e2 = C.evenement("bataille", "Les deux armées se battent près du fleuve.", "Mongols", "", lieu)
        self.assertIsNone(e2["vainqueur"])                           # rien de dit = aucun vainqueur montré

    def test_couronnement_nouveau_nom(self):
        e = C.evenement(None, "En 1206, lors d'un kurultai, il prend le titre suprême de Gengis Khan.", "Temüjin", "", None, 1206)
        self.assertEqual(e["personne"], "GENGIS KHAN")
        self.assertEqual(e["titre"], "TEMÜJIN DEVIENT")

    def test_rien_sans_lieu(self):
        self.assertIsNone(C.evenement("bataille", "Une bataille.", "A", "B", None))


class TestSurLaVraieVideo(unittest.TestCase):
    def setUp(self):
        self.s = json.load(open(DONNEES, encoding="utf-8"))
        self.anim = copy.deepcopy(self.s["animation"])
        C.appliquer(self.anim, self.s, journal=lambda *a: None)
        self.cartes = [sc for sc in self.anim["scenes"] if sc.get("type") == "carte" and "intention" in sc]

    def test_chaque_carte_a_son_plan(self):
        self.assertTrue(self.cartes)
        for sc in self.cartes:
            self.assertIn(sc["intention"], C.INTENTIONS)
            self.assertIn(sc["mouvement"]["type"], C.TOUTES)
            self.assertIn(sc["transition"], C.TRANSITIONS)
        self.assertGreaterEqual(self.anim["cinema"]["variete"], 1.0)

    def test_scenes_historiques_justes(self):
        evs = {sc["evenement"]["phrase"]: sc["evenement"] for sc in self.cartes if sc.get("evenement")}
        planches = {k for sc in self.anim["scenes"] if sc["type"] == "calque" for pl in sc["planches"] for k in pl["phrases"]}
        self.assertFalse(planches & set(evs))                       # jamais une scène historique sous une planche
        self.assertEqual(evs[9]["ville"], "BAGDAD")
        self.assertEqual(evs[6]["camps"], ["GENGIS KHAN", "KHWAREZM"])
        self.assertEqual(evs[3]["personne"], "GENGIS KHAN")
        for e in evs.values():
            self.assertNotIn("MONGOLS", (e.get("ville"), ))           # un peuple n'est jamais une ville

    def test_rejouable(self):
        a2 = copy.deepcopy(self.anim)
        C.appliquer(a2, self.s, journal=lambda *a: None)
        self.assertEqual(json.dumps(a2, sort_keys=True), json.dumps(self.anim, sort_keys=True))


class TestDessin(unittest.TestCase):
    def test_chaque_composition_et_scene_se_dessine(self):
        """Chaque composition, transition et scène historique se dessine sans erreur, et deux dessins du même instant
        sont identiques (rendu déterministe sur plusieurs machines)."""
        dossier = tempfile.mkdtemp()
        base = dict(type="carte", histoire=True, inclinaison=16, cadre=[30, 15, 140, 60], formes=[], points=[], etiquettes=[])
        evs = [dict(type="bataille", lat=41, lon=64, camps=["GENGIS KHAN", "KHWAREZM"], vainqueur=0),
               dict(type="siege", lat=39.9, lon=116.4, ville="PÉKIN", pris=True),
               dict(type="conquete", lat=35.5, lon=112, ville="CHINE"),
               dict(type="couronnement", personne="GENGIS KHAN", titre="TEMÜJIN DEVIENT", annee=1206),
               dict(type="chute", lat=45, lon=90)]
        scenes, temps = [], []
        for i, m in enumerate(C.TOUTES):
            scenes.append(dict(base, debut=i * 2.0, fin=i * 2.0 + 2, mouvement=dict(type=m, sens=1 if i % 2 else -1),
                               transition=C.TRANSITIONS[i % len(C.TRANSITIONS)],
                               evenement=dict(evs[i % len(evs)], a=0.1, duree=1.6)))
            temps.append(round(i * 2.0 + 1.5, 2))
        temps.append(temps[0])
        sb = dict(ips=30, duree=len(scenes) * 2.0, titre="Essai", lieu_date="", source="", scenes=scenes, mots=[], chrono=[])
        f = os.path.join(dossier, "sb.json")
        with open(f, "w") as fh:
            json.dump(sb, fh)
        r = subprocess.run(["node", os.path.join(ICI, "..", "robot", "rendu", "rendre.mjs"), f, dossier, "--images",
                            ",".join(str(t) for t in temps)], capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        n = len(temps)
        for k in range(n):
            self.assertGreater(os.path.getsize(os.path.join(dossier, f"img{k:02d}.jpg")), 20000)
        from PIL import Image, ImageChops, ImageStat
        with Image.open(os.path.join(dossier, "img00.jpg")) as a, Image.open(os.path.join(dossier, f"img{n - 1:02d}.jpg")) as b:
            ecart = sum(ImageStat.Stat(ImageChops.difference(a.convert("RGB"), b.convert("RGB"))).mean) / 3
        self.assertLess(ecart, 2.0)                                   # même instant = même image (au bruit JPEG près)


if __name__ == "__main__":
    unittest.main()


class TestIllustrations(unittest.TestCase):
    """(18/12, P3) œuvres d'art anciennes de Commons : licence, vraie œuvre, nomme la scène, date connue."""
    from robot import illustrations as I

    def _meta(self, licence="Public domain", desc="Oil on canvas, Siege of Baghdad", date="1850"):
        return dict(LicenseShortName=dict(value=licence), ImageDescription=dict(value=desc),
                    DateTimeOriginal=dict(value=date), Artist=dict(value="<a>Peintre</a>"))

    def test_regles(self):
        I = self.I
        self.assertTrue(I.oeuvre_valable("File:Siege of Baghdad.jpg", self._meta(), ["Bagdad", "Baghdad"])[0])
        self.assertEqual(I.oeuvre_valable("File:x.jpg", self._meta(licence="CC BY-NC 4.0"), ["Baghdad"])[1], "licence")
        self.assertEqual(I.oeuvre_valable("File:x.jpg", self._meta(desc="Photo of the city, Baghdad"), ["Baghdad"])[1], "photo")
        self.assertEqual(I.oeuvre_valable("File:x.jpg", self._meta(desc="Map of Baghdad"), ["Baghdad"])[1], "pas une œuvre")
        self.assertEqual(I.oeuvre_valable("File:x.jpg", self._meta(desc="Painting of Paris"), ["Baghdad"])[1], "ne nomme pas la scène")
        self.assertEqual(I.oeuvre_valable("File:x.jpg", self._meta(date="unknown"), ["Baghdad"])[1], "date inconnue")
        self.assertEqual(I.annee_oeuvre(dict(DateTimeOriginal=dict(value="14th century"))), 1350)

    def test_pose_sur_la_scene(self):
        I = self.I
        reponse = {"query": {"pages": {"1": {"index": 1, "title": "File:Siege of Baghdad 1258.jpg", "imageinfo": [
            {"thumburl": "https://x/a.jpg", "extmetadata": self._meta()}]}}}}
        anim = {"scenes": [dict(type="carte", annee=1258, evenement=dict(type="siege", phrase=1, ville="BAGDAD"))]}
        script = {"phrases": [{"ecrit": "Accroche."}, {"ecrit": "En 1258, les Mongols rasent la cité de Bagdad."}]}
        I.chercher(anim, script, journal=lambda *a: None, lire=lambda u: reponse, telecharger=lambda u: b"\xff\xd8" * 50)
        tb = anim["scenes"][0]["tableau"]
        self.assertEqual(tb["date"], 1850)
        self.assertIn("domaine public", tb["credit"])
        self.assertIn("1", script["_illustrations"])


class TestStudioSuite(unittest.TestCase):
    """(18/12) P4 à P11 du prompt de ChatGPT."""

    def test_p5_accroches(self):
        from robot import recit as R
        s = {"phrases": [{"ecrit": "Des nomades fondent le plus grand empire.", "voix": "x"}],
             "accroches_possibles": ["Un orphelin a conquis la moitié du monde", "En 1206 tout change.", "Qui était-il ?",
                                     "Vingt-quatre millions de km² en un siècle."]}
        alts = R.accroches_possibles(s)
        self.assertEqual(alts, ["Un orphelin a conquis la moitié du monde."])   # date, question, sans verbe : écartées
        R.changer_accroche(s, alts[0], journal=lambda *a: None)
        self.assertEqual(s["phrases"][0]["voix"], alts[0])
        self.assertIn("promesse", R.CONSIGNE_HISTOIRE.lower())
        self.assertIn("accroches_possibles", R.CONSIGNE_HISTOIRE)

    def test_p6_debit_et_respiration(self):
        from robot import sons as S
        self.assertLess(C.debit("Les Mongols rasent la cité de Bagdad."), 1.0)    # action : plus vif
        self.assertGreater(C.debit("Mais en réalité, personne ne le savait."), 1.0)
        self.assertLess(C.debit("Peu importe.", premiere=True), 1.0)              # accroche vive
        ph = [dict(duree=2, ecrit="Mais en réalité, personne ne le savait."), dict(duree=2, ecrit="Ensuite il part.")]
        S.caler_pauses(ph, [])
        self.assertGreater(ph[0]["_pause"], 0.4)
        self.assertEqual(ph[1]["_pause"], 0.12)

    def test_p7_sons_des_scenes(self):
        from robot import realisateur as R
        sb = dict(duree=20, scenes=[dict(type="carte", histoire=True, debut=0, fin=6, evenement=dict(type="bataille", a=0.5)),
                                    dict(type="carte", histoire=True, debut=6, fin=12, transition="flash",
                                         evenement=dict(type="couronnement", a=0.3))])
        sons = {e["son"] for e in R.sons_histoire(sb)}
        self.assertTrue({"tambours", "choc", "impact", "foule"} <= sons)
        self.assertTrue(os.path.exists(os.path.join(ICI, "..", "sons", "reconstitution", "impact.mp3")))

    def test_p10_grille_de_la_niche(self):
        from robot import equipe as E
        self.assertIn("annee_visible", E.consigne_video("histoire"))
        self.assertIn("prudent", E.consigne_video("et_si"))
        self.assertEqual(E.consigne_video(None), E.CONSIGNE_CHEF_VIDEO)

    def test_p11_faisabilite(self):
        from robot import niches as N
        for f in ("histoire", "et_si"):
            notes = [N.faisabilite(s) for s in N.tous(f)]
            self.assertTrue(all(0 <= x <= 100 for x in notes))
        p = N.prochains("histoire", n=3)
        self.assertEqual([N.faisabilite(s) for s in p], sorted([N.faisabilite(s) for s in p], reverse=True))

    def test_p4_palette_science(self):
        js = open(os.path.join(ICI, "..", "robot", "rendu", "explication.js"), encoding="utf-8").read()
        self.assertIn("science:", js)
        self.assertIn("fond(cx, t, points, sc.palette)", js)
