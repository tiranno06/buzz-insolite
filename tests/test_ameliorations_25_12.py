"""(25/12) Les dix améliorations choisies par l'auteur après la 4e vidéo de Pompéi, vérifiées avec ses vraies phrases."""
import datetime
import json
import os
import re
import subprocess
import tempfile
import unittest
from unittest import mock

from robot import chronologie, lieux, mesures, preuves, realisateur, spectacle, voix
from robot.histoire import annees_dites

PH = ["Une ville romaine disparaît sous les cendres du Vésuve.", "Et tout commence avec une colonie romaine prospère en Campanie.",
      "Vers 425 av. J.-C., les Samnites s'emparent de la cité.", "En 80 av. J.-C., Sylla transforme Pompéi en colonie pour 2 000 vétérans.",
      "Les rues s’animent, les thermes s’épanouissent, le commerce fleurit.", "Le 5 février 62, un séisme fracasse thermes et aqueducs de la ville.",
      "Mais les réparations peinent, les fondations restent fragiles.", "Le 24 octobre 79, le Vésuve projette une colonne de trente kilomètres de haut.",
      "Depuis le port de Misène, Pline l'Ancien lance des galères pour secourir la côte.",
      "L'éruption dévastatrice engloutit aussi la ville voisine d'Herculanum.", "Alors la pluie de pyroclastes recouvre Pompéi de 2,8 mètres de cendres.",
      "Sauf que Pline l'Ancien meurt asphyxié à Stabies en tentant d’évacuer les habitants.",
      "Pline le Jeune décrit la nuée comme un pin géant dans ses lettres à Tacite.", "Environ 3 000 âmes restent figées sous les cendres.",
      "En 1763, une inscription révèle l’emplacement perdu du site.", "Alors Giuseppe Fiorelli, en 1860, invente le moulage des empreintes humaines.",
      "Penses-tu que l’éruption a changé à jamais notre vision du passé ? Dis-le en commentaire !"]
SOURCES = [dict(titre="Pompéi", texte="Puis la ville est ensevelie sous une épaisse couche de matériaux éruptifs, jusqu'à 2,8 m de scories (lapilli) "
                "et quelque 1,8 m de cendres volcaniques. Pompéi est transformée en colonie romaine au profit des vétérans de Sylla.")]
TITRE = "Pompéi : le jour où tout bascule"


def lire(f):
    with open(f, encoding="utf-8") as fh:
        return fh.read()


def ecrire(f, t):
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(t)


def phrases(liste=PH):
    return [dict(ecrit=p) for p in liste]


def annees(liste=PH):
    out, a = [], None
    for p in liste:
        d = annees_dites(p)
        a = d[0] if d else a
        out.append(a)
    return out


class TestFaits(unittest.TestCase):
    def test_ce_que_mesure_le_chiffre(self):             # n° 13
        self.assertEqual(mesures.fautes(PH[10], SOURCES), [("de cendres", "de scories", "2,8")])
        s = dict(phrases=phrases())
        self.assertEqual(mesures.corriger(s, SOURCES, lambda *a: None), 1)
        self.assertIn("2,8 mètres de scories", s["phrases"][10]["ecrit"])
        self.assertEqual(mesures.corriger(s, SOURCES, lambda *a: None), 0)

    def test_jamais_un_synonyme(self):                   # le mot de la phrase n'a pas d'autre chiffre dans les sources : on se tait
        self.assertEqual(mesures.fautes("Pompéi est sous 2,8 mètres de pierres.", SOURCES), [])
        self.assertEqual(mesures.fautes("Une couche de 1,8 mètre de cendres.", SOURCES), [])
        self.assertEqual(mesures.fautes("Une colonne de 30 kilomètres de haut.", SOURCES), [])

    def test_un_nombre_a_virgule_est_un_nombre(self):
        self.assertEqual(preuves._nombres("2,8 mètres et 11 000 habitants en 79."), {"2,8", "11000", "79"})
        self.assertEqual(preuves._nombres("2.8 m"), {"2,8"})

    def test_etat_avant_sa_date(self):                   # n° 14
        f = [x for x in chronologie.problemes(dict(phrases=phrases(), titre=TITRE), [], "histoire") if x["code"] == "etat_avant_date"]
        self.assertEqual([x["phrase"] for x in f], [1])
        self.assertIn("etat_avant_date", chronologie.POUR_LA_REECRITURE)        # signalé et réécrit, jamais bloquant

    def test_etat_bien_place(self):
        self.assertEqual(chronologie.etats_en_avance(phrases([PH[0], "Tout commence avec une cité prospère.", *PH[2:]])), [])
        self.assertEqual(chronologie.etats_en_avance(phrases([PH[0], PH[2], PH[3], "La colonie grandit.", PH[5], PH[7], PH[16]])), [])


WIKI = {"Vésuve": (40.821, 14.426, "mountain", 10000), "Pompéi": (40.75, 14.487, "city", 10000), "Misène": (40.786, 14.09, "city", 10000),
        "Stabies": (40.703, 14.498, "city", 1000), "Herculanum": (40.806, 14.347, "landmark", 1000000), "Rome": (41.9, 12.5, "city", 10000),
        "Bagdad": (33.3, 44.4, "city", 10000), "Égypte": (27.0, 30.0, "country", 1000000)}


def faux_wiki(url):
    import urllib.parse
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    pages = {}
    for i, t in enumerate(q["titles"][0].split("|")):
        w = WIKI.get(t)
        pages[str(i)] = dict(title=t, **({"coordinates": [dict(lat=w[0], lon=w[1], type=w[2], dim=str(w[3]), globe="earth")]} if w else {}))
    return json.dumps({"query": {"pages": pages}})


class TestLieux(unittest.TestCase):                      # n° 5 et 6
    def setUp(self):
        lieux._CACHE.clear()

    tearDown = setUp

    def cartes(self, liste, groupes):
        A = annees(liste)
        return [dict(phrases=g, annee=A[g[0]] or 79, carte=79, territoires=[], villes=[], _geo=[]) for g in groupes]

    def test_noms(self):
        self.assertEqual(lieux.noms(PH[11]), ["Pline l'Ancien", "Stabies"])
        self.assertEqual(lieux.noms("Herculanum en Campanie"), ["Herculanum", "Campanie"])
        self.assertEqual(lieux.noms("Il quitte Rio de Janeiro."), ["Rio de Janeiro"])

    def test_pompei_vu_de_pres(self):
        c = self.cartes(PH, [[0], [1], [2], [3, 4], [5, 6], [7], [8], [9, 10], [11], [12, 13], [14], [15]])
        n = lieux.poser(c, dict(phrases=phrases()), dict(titre=TITRE), lambda *a: None, faux_wiki)
        self.assertGreater(n, 6)
        noms = [[v["nom"] for v in x["villes"]] for x in c]
        self.assertEqual(noms[6], ["Misène", "Pompéi"])
        self.assertEqual(noms[7], ["Herculanum", "Pompéi"])
        self.assertTrue(all(x["_zoom"][2] - x["_zoom"][0] < 2 for x in c[2:]))        # la baie de Naples, pas l'Empire
        self.assertNotEqual(c[3]["_zoom"], c[4]["_zoom"])
        z = c[6]["_zoom"]
        self.assertTrue(z[0] < 14.09 < z[2] and z[1] < 40.75 < z[3])

    def test_un_empire_garde_sa_grande_carte(self):
        ph = ["Un berger va faire trembler le monde.", "Les Mongols étendent leur empire jusqu'à Bagdad.", "En 1258, Bagdad tombe en deux semaines.", "Et toi ?"]
        c = self.cartes(ph, [[0], [1], [2]])
        lieux.poser(c, dict(phrases=phrases(ph)), dict(titre="Les Mongols"), lambda *a: None, faux_wiki)
        self.assertNotIn("_zoom", c[1])                  # une étendue se montre en entier
        self.assertEqual(c[2]["_zoom"][2] - c[2]["_zoom"][0], 16.0)

    def test_pays_et_homonymes_refuses(self):
        self.assertEqual(set(lieux.trouver(["Il part de Rome vers l'Égypte."], [1500], lambda *a: None, faux_wiki)), {"Rome"})

    def test_wikipedia_muet(self):
        def panne(url):
            raise OSError("429")
        c = self.cartes(PH, [[0], [1], [2]])
        self.assertEqual(lieux.poser(c, dict(phrases=phrases()), dict(titre=TITRE), lambda *a: None, panne), 0)

    def test_la_camera_ne_part_pas_de_trop_loin(self):
        self.assertEqual(lieux.voyage([0, 0, 60, 40], [14, 40, 15, 41]), [13.7, 39.7, 15.3, 41.3])
        self.assertEqual(lieux.voyage([14, 40, 15, 41], [14.1, 40, 15.3, 41]), [14, 40, 15, 41])


class TestScenes(unittest.TestCase):                     # n° 8, 9 et 10
    def test_pompei_varie_et_montre_ce_qui_est_dit(self):
        c = spectacle._histoire(PH, TITRE, annees())
        self.assertEqual({k: v["style"] for k, v in c.items()}, {0: "volcan", 3: "volcan", 5: "seisme", 7: "volcan", 8: "galeres", 9: "volcan",
                                                                10: "volcan", 12: "volcan", 14: "fouilles", 15: "moulage"})
        self.assertEqual([c[k].get("vue", "rouge") for k in (7, 9, 10, 12)], ["jour", "rouge", "pluie", "pin"])
        self.assertNotIn(13, c)                          # 3 000 victimes : le compteur
        self.assertTrue(c[8]["lueur"])

    def test_pas_de_scene_d_une_autre_epoque(self):
        ph = ["Un empire vacille.", "En 1755, un séisme détruit Lisbonne.", "En 1281, la flotte mongole coule au large du Japon.", "Un navire part de Rome en 1600.", "Et toi ?"]
        c = spectacle._histoire(ph, "Les catastrophes", annees(ph))
        self.assertFalse([v for v in c.values() if v["style"] in ("seisme", "galeres", "fouilles", "moulage")])

    def test_la_question_revient_a_la_premiere_image(self):
        sb = dict(scenes=[dict(type="carte", debut=0, fin=3), dict(type="spectacle", style="volcan", debut=0, fin=3), dict(type="question", debut=10, fin=15)])
        self.assertEqual(spectacle._boucle(sb, [0, 3, 10], 15), 1)
        self.assertEqual({k: sb["scenes"][-1][k] for k in ("style", "debut", "fin", "boucle")}, dict(style="volcan", debut=10, fin=15, boucle=3))
        self.assertFalse(realisateur._sons_spectacle(dict(scenes=[sb["scenes"][-1]])))

    def test_styles_connus_du_moteur(self):
        js = lire("robot/rendu/spectacle.js")
        for st in ("seisme", "galeres", "fouilles", "moulage"):
            self.assertRegex(js, rf"\n  {st}\(t, d")
            self.assertIn(st, spectacle.MAXI)
            self.assertIn(st, realisateur.COUT_SCENE)


class TestVitesse(unittest.TestCase):                    # n° 21
    def test_taches_fantomes_ignorees(self):
        ancien = [dict(workflowName="Morceau de rendu 3D", createdAt="2026-12-07T10:00:00Z")] * 9
        recent = [dict(workflowName="Métronome", createdAt=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))]
        with mock.patch.object(realisateur, "_gh", side_effect=lambda *a, **k: mock.Mock(returncode=0, stdout=json.dumps(ancien + recent if "queued" in a else []))):
            self.assertEqual(realisateur.places_libres(), 20 - 2 - 1)

    def test_ia_muette_ne_bloque_pas_la_preparation(self):
        from robot import credits
        vus = []

        def muette(f, m, msgs, t, n, timeout=180, json_libre=False):
            vus.append(timeout)
            raise TimeoutError("The read operation timed out")
        with mock.patch.object(credits.ia, "_appel", muette):
            self.assertEqual(credits._essayer("groq", ["a", "b", "c", "d"], "?"), (False, "ne répond pas (30 s)"))
        self.assertEqual(vus, [30, 30])

    def test_grande_ia_de_groq_libre(self):              # (27/12) refusée à tort : place trop courte et mode JSON
        from robot import credits
        vus = []

        class Reponse:
            headers = {}
            __enter__ = lambda s: s
            __exit__ = lambda s, *a: False
            read = lambda s: b'{"choices": [{"message": {"content": "{}"}}]}'

        def ouvrir(req, timeout=0):
            vus.append(json.loads(req.data))
            return Reponse()
        with mock.patch.object(credits.ia.urllib.request, "urlopen", ouvrir), mock.patch.object(credits.ia, "entetes", lambda f: {}):
            self.assertTrue(credits._essayer("groq", ["openai/gpt-oss-120b"], "?")[0])
        self.assertNotIn("response_format", vus[0])
        self.assertGreaterEqual(vus[0]["max_tokens"], 200)
        self.assertEqual(vus[0]["reasoning_effort"], "low")

    def test_gemini_en_partie_muet(self):                # (27/12) Magellan attendait : le 4e grand modèle n'était pas essayé
        from robot import credits

        def appel(f, m, msgs, t, n, timeout=180, json_libre=False):
            if m != "gemini-3.6-flash":
                raise TimeoutError("timed out")
        with mock.patch.object(credits.ia, "_appel", appel), \
             mock.patch.object(credits.ia, "modeles", lambda f, vision=False: credits.ia.FOURNISSEURS[f]["modeles"]):
            self.assertEqual(credits._essai_texte("gemini"), (True, "gemini-3.6-flash"))

    def test_travail_partage(self):
        sb = dict(scenes=[dict(type="carte", espace="espace", debut=0, fin=60), dict(type="spectacle", style="volcan", debut=0, fin=20)])
        b = realisateur.partager(sb, 1800, 6)
        self.assertEqual((b[0], b[-1], len(b)), (0, 1800, 7))
        self.assertEqual(b, sorted(set(b)))
        self.assertLess(b[1] - b[0], b[-1] - b[-2])      # les volcans : des morceaux plus courts
        self.assertEqual(realisateur.partager({}, 100, 4), [0, 25, 50, 75, 100])

    def _voix(self, renfort):
        """Joue la répartition avec de fausses machines ; renvoie (réponse, phrases dites ici, fichiers écrits)."""
        d = tempfile.mkdtemp()
        bruts, ici, travaux = [os.path.join(d, f"b{i}.wav") for i in range(12)], [], {}

        def gh(*a, **k):
            if a[:2] == ("release", "create"):
                for f in a[3:5]:
                    travaux[re.search(r"-(\d)\.json", f).group(1)] = json.loads(lire(f))
            if a[:2] == ("release", "download"):
                k_ = re.search(r"voix-(\d)", a[4]).group(1)
                if not renfort:
                    return mock.Mock(returncode=1)
                src = tempfile.mkdtemp()
                for p in travaux[k_]["phrases"]:
                    ecrire(os.path.join(src, p["chemin"]), "renfort")
                import shutil
                shutil.make_archive(os.path.join(a[6], f"voix-{k_}"), "zip", src)
            return mock.Mock(returncode=0)

        def dire(textes, br, *a, **k):
            for t, b in zip(textes, br):
                ici.append(t)
                ecrire(b, "ici")
        h = [0.0]
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "1", "GH_TOKEN": "x"}), mock.patch.object(realisateur, "_gh", gh), \
                mock.patch.object(realisateur, "places_libres", return_value=9), mock.patch.object(voix, "_chatterbox", dire), \
                mock.patch("time.sleep", lambda s: h.__setitem__(0, h[0] + s)), mock.patch("time.time", lambda: h[0]):
            r = voix._voix_repartie([f"phrase {i}" for i in range(12)], bruts, [0.5] * 12, "qwen-epique", lambda *a: None)
        return r, ici, [lire(b) for b in bruts]

    def test_voix_sur_plusieurs_machines(self):
        r, ici, sons = self._voix(True)
        self.assertTrue(r)
        self.assertEqual(sons.count("ici"), len(ici))
        self.assertGreaterEqual(sons.count("renfort"), 6)

    def test_voix_machines_muettes(self):                # rien ne revient : tout est dit ici, une seule fois
        r, ici, sons = self._voix(False)
        self.assertTrue(r)
        self.assertEqual((sorted(ici), sons), (sorted(f"phrase {i}" for i in range(12)), ["ici"] * 12))

    def test_jamais_hors_de_github(self):
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "", "GH_TOKEN": ""}):
            self.assertFalse(voix._voix_repartie(["a"] * 12, ["b"] * 12, [0.5] * 12, "qwen-epique", print))

    def test_machine_de_renfort_sans_rien_installer(self):
        r = subprocess.run(["python3", "-S", "-c", "import robot.voix_morceau, robot.voix"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])


if __name__ == "__main__":
    unittest.main()
