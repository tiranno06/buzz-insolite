"""(13/12) Réalisateur des vidéos d'histoire : plongées 3D sur l'action, retour à la carte, story-board validé par l'auteur.
Rejeu sur le vrai texte des Mongols (tests/donnees/rejeu_mongols_plans), sans réseau ni IA."""
import copy
import gzip
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from robot import plans_histoire as PH
from robot import validation_plans as VP

ICI = os.path.dirname(__file__)


def donnees():
    with gzip.open(os.path.join(ICI, "donnees", "rejeu_mongols_plans", "donnees.json.gz"), "rt", encoding="utf-8") as f:
        d = json.load(f)
    return d["script"], d["anim"], d["lieux"]


def mise_en_scene(script, anim, lieux):
    with mock.patch.object(PH, "lieu_de_phrase", lambda k, *a, **kw: lieux.get(str(k))):
        return PH.mettre_en_scene(anim, script, lambda *a: None, relief_reel=False)


def couvertes(anim):
    """Phrases montrées par une carte ou une plongée."""
    out = set()
    for s in anim["scenes"]:
        if s.get("type") in ("carte", "plongee"):
            out.update(s.get("phrases") or [])
    return out


class TestPlanDeChaquePhrase(unittest.TestCase):
    def test_plans_reconnus(self):
        self.assertEqual(PH.plan_de("Ses cavaliers assiègent Pékin et rasent la ville", 3, 10), "siege")
        self.assertEqual(PH.plan_de("Son fidèle général Djebé galope vers l'ouest", 3, 10), "chevauchee")
        self.assertIsNone(PH.plan_de("Ce cavalier a-t-il forgé le monde moderne ?", 9, 10))   # D5 : la question reste sur la carte

    def test_annees_relatives(self):
        a = PH.annees_des_phrases(["En 1210, il attaque.", "Cinq ans plus tard, Pékin tombe.", "L'année suivante, il repart."])
        self.assertEqual(a, [1210, 1215, 1216])

    def test_direction(self):
        self.assertEqual(PH.direction_dite("Djebé galope vers l'ouest"), 270)
        self.assertEqual(PH.nom_du_cap(270), "L'OUEST")

    def test_regles_nombreuses(self):
        self.assertGreaterEqual(len(PH.REGLES), 40)
        self.assertEqual(len({r[0] if isinstance(r, (list, tuple)) else r.get("code") for r in PH.REGLES}), len(PH.REGLES))


class TestMiseEnScene(unittest.TestCase):
    def setUp(self):
        self.script, self.anim, self.lieux = donnees()

    def test_plongees_sur_l_action(self):
        anim = mise_en_scene(self.script, copy.deepcopy(self.anim), self.lieux)
        pl = [s for s in anim["scenes"] if s.get("type") == "plongee"]
        self.assertGreaterEqual(len(pl), 8)
        self.assertEqual(pl[0]["plan"], "accroche")
        self.assertEqual(anim["scenes"][-1]["type"], "question")           # la question reste à la fin
        n = len(self.script["phrases"])
        self.assertEqual(couvertes(anim), set(range(n - 1)) | (couvertes(anim) & {n - 1}))   # aucune phrase oubliée
        siege = next(s for s in pl if s["plan"] == "siege")
        self.assertTrue(siege["titre_lieu"])
        self.assertFalse(pl[0]["annee"])                                    # l'accroche ne montre pas d'année
        # D4 : jamais plus de 5 plongées de suite
        ks = sorted(s["phrases"][0] for s in pl)
        suite, plus_longue = 1, 1
        for a, b in zip(ks, ks[1:]):
            suite = suite + 1 if b == a + 1 else 1
            plus_longue = max(plus_longue, suite)
        self.assertLessEqual(plus_longue, 5)

    def test_retour_a_la_carte_qui_grandit(self):
        anim = mise_en_scene(self.script, copy.deepcopy(self.anim), self.lieux)
        sc = anim["scenes"]
        for i, s in enumerate(sc[:-1]):
            if s.get("type") == "plongee" and s["part"] < 1:
                suiv = sc[i + 1]
                self.assertEqual(suiv.get("type"), "carte")
                self.assertTrue(suiv.get("_remontee"))                       # C2 : on remonte du lieu vers la carte
                self.assertTrue(suiv.get("cadre_avant"))

    def test_deux_fois_meme_resultat(self):
        """F2 : une 2e mise en scène (choix de l'auteur) repart des cartes d'origine : jamais de phrase perdue."""
        anim = mise_en_scene(self.script, copy.deepcopy(self.anim), self.lieux)
        une = json.dumps(anim["scenes"], sort_keys=True)
        anim = mise_en_scene(self.script, anim, self.lieux)
        self.assertEqual(json.dumps(anim["scenes"], sort_keys=True), une)

    def test_choix_de_l_auteur(self):
        anim = mise_en_scene(self.script, copy.deepcopy(self.anim), self.lieux)
        avant = {s["phrases"][0]: s["plan"] for s in anim["scenes"] if s.get("type") == "plongee"}
        k_siege = next(k for k, c in avant.items() if c == "siege")
        k_libre = next(k for k in range(1, len(self.script["phrases"]) - 1) if k not in avant and str(k) in self.lieux or
                       (k not in avant and k > 0))
        change = PH.appliquer_choix(self.script, {"plans": {str(k_siege): "carte"},
                                                  "remarques": {str(k_libre): "je veux voir la bataille"}})
        self.assertTrue(change)
        self.lieux.setdefault(str(k_libre), dict(nom="Ici", lat=45.0, lon=90.0, source="test"))
        anim = mise_en_scene(self.script, anim, self.lieux)
        apres = {s["phrases"][0]: s for s in anim["scenes"] if s.get("type") == "plongee"}
        self.assertNotIn(k_siege, apres)                                     # « rester sur la carte »
        self.assertEqual(apres[k_libre]["plan"], "bataille")                 # la remarque choisit le plan
        self.assertEqual(apres[k_libre]["remarque"], "je veux voir la bataille")
        n = len(self.script["phrases"])
        self.assertTrue(set(range(n - 1)) <= couvertes(anim))
        self.assertFalse(PH.appliquer_choix(self.script, {"plans": {str(k_siege): "carte"}}))   # rien de neuf

    def test_resume_pour_le_site(self):
        anim = mise_en_scene(self.script, copy.deepcopy(self.anim), self.lieux)
        L = PH.resume(anim, self.script)
        self.assertEqual(len(L), len(self.script["phrases"]))
        self.assertEqual(L[0]["plan"], "accroche")
        self.assertEqual(L[-1]["plan"], "question")
        codes = {c["code"] for c in PH.catalogue()}
        self.assertIn("siege", codes)
        self.assertNotIn("accroche", codes)


class TestStoryboardAValider(unittest.TestCase):
    def test_seulement_depuis_le_site(self):
        s = dict(format="histoire", valider_plans=180)
        self.assertTrue(VP.doit_valider(s, "site"))
        self.assertFalse(VP.doit_valider(s, ""))                             # création automatique : jamais d'attente
        self.assertFalse(VP.doit_valider(dict(s, valider_plans=0), "site"))
        self.assertFalse(VP.doit_valider(dict(s, format="buzz"), "site"))
        self.assertFalse(VP.doit_valider(dict(s, _plans_valides=True), "site"))

    def test_instants_dans_la_plongee(self):
        sb = dict(duree=12, scenes=[dict(type="plongee", phrases=[0], debut=0), dict(type="carte", phrases=[0, 1], debut=2.0),
                                    dict(type="plongee", phrases=[2], debut=6.0), dict(type="carte", phrases=[2], debut=8.0),
                                    dict(type="question", phrases=[3], debut=10.0)])
        t = VP.instants(sb, [0, 3, 6, 10], 4)
        self.assertEqual(len(t), 3)                                          # pas d'image pour la question
        self.assertTrue(0 < t[0] < 2.0)                                      # au milieu de la plongée de l'accroche
        self.assertTrue(3 <= t[1] < 6)
        self.assertTrue(6 < t[2] < 8.0)

    def test_boucle_sans_reponse_dessine_tel_quel(self):
        script = dict(format="histoire", valider_plans=10, phrases=[dict(ecrit="a"), dict(ecrit="b")],
                      animation=dict(style="histoire", scenes=[]))
        sb = dict(duree=4, scenes=[])
        with mock.patch("robot.realisateur.apercus", return_value=[]), \
             mock.patch("robot.avancement.publier_planches", return_value=True) as pub, \
             mock.patch("robot.avancement.attendre_reponse", return_value=None):
            r = VP.boucle(script, lambda: sb, [0, 2], tempfile.mkdtemp(), lambda *a: None)
        self.assertIsNone(r)
        self.assertTrue(script["_plans_valides"])
        self.assertEqual(pub.call_count, 1)

    def test_boucle_applique_les_choix(self):
        s0, anim, lieux = donnees()
        anim = mise_en_scene(s0, copy.deepcopy(anim), lieux)
        script = dict(s0, valider_plans=30, animation=anim)
        k_siege = next(s["phrases"][0] for s in anim["scenes"] if s.get("plan") == "siege")
        reponses = iter([{"ok": False, "plans": {str(k_siege): "carte"}}, {"ok": True}])
        compte = {"sb": 0}

        def refaire():
            compte["sb"] += 1
            return dict(duree=60, scenes=[])
        with mock.patch("robot.realisateur.apercus", return_value=[]), \
             mock.patch("robot.avancement.publier_planches", return_value=True) as pub, \
             mock.patch("robot.avancement.attendre_reponse", side_effect=lambda *a, **k: next(reponses)), \
             mock.patch.object(PH, "lieu_de_phrase", lambda k, *a, **kw: lieux.get(str(k))):
            r = VP.boucle(script, refaire, [i * 4 for i in range(len(s0["phrases"]))], tempfile.mkdtemp(), lambda *a: None)
        self.assertIsNotNone(r)
        self.assertEqual(pub.call_count, 2)                                  # 2e story-board publié après les changements
        self.assertNotIn(k_siege, {s["phrases"][0] for s in script["animation"]["scenes"] if s.get("type") == "plongee"})


class TestStoryboardEtSi(unittest.TestCase):
    PHRASES = ["Et si la Lune disparaissait demain ?", "Tout de suite, les marées baisseraient des deux tiers.",
               "Les nuits deviendraient beaucoup plus sombres.", "En quelques années, l'axe de la Terre se mettrait à osciller.",
               "Les saisons deviendraient folles.", "Des millions d'espèces perdraient leurs repères.",
               "Et toi, tu regarderais encore le ciel la nuit ?"]

    def script(self):
        from robot import explication as EX
        s = dict(format="et_si", titre="Et si la Lune disparaissait ?", famille="science",
                 phrases=[dict(ecrit=t, duree=4.0, uid=i) for i, t in enumerate(self.PHRASES)])
        with mock.patch("robot.ia.demander_json", side_effect=RuntimeError("sans IA")):
            s["animation"] = EX.realiser(s, [], lambda *a: None)
        return s

    def test_lignes_et_choix(self):
        s = self.script()
        L = VP.lignes_motion(s["animation"], s)
        self.assertEqual(len(L), len(self.PHRASES))
        self.assertEqual(L[-1]["plan"], "question")
        self.assertTrue(all(x["nom"] for x in L))
        doc = VP.contenu(s, s["animation"], {}, 1, 30, "x")
        self.assertTrue(doc["motion"])
        codes = {c["code"] for c in doc["catalogue"]}
        self.assertIn("chronologie", codes)
        with mock.patch("robot.ia.demander_json", side_effect=RuntimeError("sans IA")):
            ok = VP.appliquer(s, {"plans": {"2": "contraste"}, "remarques": {"4": "montre les saisons qui changent"}}, lambda *a: None)
        self.assertTrue(ok)
        self.assertEqual(s["_remarques_auteur"]["4"], "montre les saisons qui changent")
        sc = next(x for x in s["animation"]["scenes"] if x["type"] == "explication")
        self.assertEqual(sorted(k for p in sc["planches"] for k in p["phrases"]), list(range(len(self.PHRASES) - 1)))
        with mock.patch("robot.ia.demander_json", side_effect=RuntimeError("sans IA")):
            self.assertFalse(VP.appliquer(s, {"remarques": {"4": "montre les saisons qui changent"}}, lambda *a: None))


@unittest.skipUnless(shutil.which("node") and os.path.isdir(os.path.join(ICI, "..", "robot", "rendu", "node_modules")),
                     "node et robot/rendu/node_modules nécessaires")
class TestPlongeeDessinee(unittest.TestCase):
    def test_une_image_de_chaque_plongee(self):
        """Chaque plan sait se dessiner (aucune erreur dans la page)."""
        dossier = tempfile.mkdtemp()
        scenes, t, debuts = [], 0.0, []
        for code in ("chevauchee", "siege", "bataille", "mort", "apogee", "partage", "flotte", "couronnement"):
            scenes.append(dict(type="plongee", phrases=[len(debuts)], debut=t, plan=code, variante=0, camera=PH.PLANS[code]["camera"],
                               lieu=dict(nom="Test", lat=45.0, lon=100.0), biome="steppe", relief=None, cap=270, direction="",
                               moment=PH.PLANS[code]["moment"], couleur="rouge", adversaire="bleu", armee=200, moderne=False,
                               asie_est=True, titre_lieu="TEST", annee="1215", part=1, remarque="", sans_voile=True))
            debuts.append(t)
            t += 3.0
        sb = dict(ips=30, duree=t, titre="Essai", lieu_date="", source="", scenes=scenes, mots=[], chrono=[])
        f = os.path.join(dossier, "sb.json")
        with open(f, "w") as fh:
            json.dump(sb, fh)
        temps = ",".join(f"{d + 1.5:.2f}" for d in debuts)
        r = subprocess.run(["node", os.path.join(ICI, "..", "robot", "rendu", "rendre.mjs"), f, dossier, "--images", temps],
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        for k in range(len(debuts)):
            self.assertGreater(os.path.getsize(os.path.join(dossier, f"img{k:02d}.jpg")), 20000)


if __name__ == "__main__":
    unittest.main()


class TestPlongeesMontrees(unittest.TestCase):
    """(13/12, Mongols) une phrase jouée par une plongée 3D est MONTRÉE : jamais la règle « rien de montré »."""

    def test_plongee_compte_comme_montree(self):
        from robot import tout_montre as TM
        ph = [dict(ecrit=f"Phrase {k}.") for k in range(4)]
        anim = dict(style="histoire", scenes=[
            dict(type="plongee", plan="accroche", phrases=[0]),
            dict(type="carte", formes=[{"nom": "Empire mongol"}], phrases=[1]),
            dict(type="plongee", plan="siege", phrases=[2]),
            dict(type="question", phrases=[3])])
        self.assertEqual(TM.non_montrees(dict(phrases=ph, animation=anim)), [])
        anim["scenes"][2]["plan"] = None
        self.assertEqual(TM.non_montrees(dict(phrases=ph, animation=anim)), [2])


class TestPlansFidelesSansClone(unittest.TestCase):
    """(13/12, l'auteur : « des plans clonés », « ce qui est dit doit vraiment être créé », « aucun zoom, un plan global »)."""
    PHRASES = ["Des nomades à cheval ont bâti le plus grand empire.", "En 1206, il devient Gengis Khan et unifie les tribus mongoles.",
               "Cinq ans plus tard, les Mongols assiègent et pillent Pékin.", "En 1218, son général Djébé annexe les terres du Kara-Khitaï.",
               "En 1219, Gengis Khan ravage l'immense Empire khwarazmien.",
               "Mais en 1227, le redoutable conquérant meurt lors d'une campagne militaire.",
               "En 1229, son fils Ögedei prend la tête de l'empire unifié.", "En 1260, une guerre civile éclate et divise le territoire en quatre.",
               "En 1271, son petit-fils Kubilaï Khan fonde la dynastie Yuan en Chine.",
               "Pourtant, la dynastie Yuan s'effondre en Chine en 1368."]

    def test_bon_plan_pour_chaque_phrase(self):
        n = len(self.PHRASES) + 1                              # + la question finale
        plans = [PH.plan_de(t, k, n) for k, t in enumerate(self.PHRASES)]
        self.assertEqual(plans[1:], ["couronnement", "siege", "soumission", "invasion", "mort", "couronnement", "partage",
                                     "couronnement", "chute"])   # Ögedei « prend la tête » n'est plus un siège, la chute de Yuan n'est plus un couronnement

    def test_acteurs_dits_dans_la_phrase(self):
        A = lambda k, code, lieu=None, avant="": PH.acteurs(self.PHRASES[k], code, lieu, avant)
        self.assertEqual(A(3, "soumission"), ("Djébé", "Kara-Khitaï"))
        self.assertEqual(A(5, "mort", None, "Gengis Khan")[0], "Gengis Khan")      # « le redoutable conquérant » = le chef d'avant
        self.assertEqual(A(6, "couronnement")[0], "Ögedei")
        self.assertEqual(A(9, "chute", PH.pays_dit(self.PHRASES[9]))[0], "Dynastie Yuan")
        self.assertEqual(PH.pays_dit(self.PHRASES[8])["nom"], "Chine")

    def test_jamais_une_personne_comme_lieu(self):
        forme = dict(etiquette="GENGIS KHAN", geometry=dict(type="Polygon", coordinates=[[[100, 45], [102, 45], [102, 47], [100, 45]]]))
        with mock.patch.object(PH, "lieu_par_territoire", lambda *a: None):
            L = PH.lieu_de_phrase(5, self.PHRASES[5], dict(formes=[forme]), 1227, chercher=lambda *a, **k: None)
        self.assertEqual(L["nom"], "")
        self.assertEqual(PH.titre_du_plan("mort", self.PHRASES[5], L), "")

    def test_decor_selon_la_phrase(self):
        self.assertEqual(PH.composition("couronnement", self.PHRASES[6], None)["decor"], "camp")
        self.assertEqual(PH.composition("couronnement", self.PHRASES[8], None)["decor"], "ville")
        self.assertTrue(PH.composition("siege", self.PHRASES[2], None)["feu"])

    def test_aucun_clone_dans_la_video(self):
        script, anim, lieux = donnees()
        a = copy.deepcopy(anim)
        mise_en_scene(script, a, lieux)
        self.assertEqual(PH.clones(a), [])
        # un plan joué deux fois revient avec une autre variante
        vus = {}
        for sc in a["scenes"]:
            if sc.get("type") == "plongee":
                self.assertNotIn((sc["plan"], sc["variante"]), vus)
                vus[(sc["plan"], sc["variante"])] = 1

    def test_cameras_d_ensemble(self):
        js = open(os.path.join(ICI, "..", "robot", "rendu", "plongee.js"), encoding="utf-8").read()
        self.assertNotIn("contre_plongee\": p.set", js)
        self.assertNotRegex(js, r"c\.z \+ \d+ - t \*")           # plus aucune poussée vers l'avant
        self.assertTrue(any(r[0] == "A10" for r in PH.REGLES))


class TestMotion3D(unittest.TestCase):
    """(13/12, l'auteur : « repasser sur ce style-là ») les plongées sont dessinées en « Motion 3D » : maquette illustrée
    posée sur la vraie carte (robot/rendu/tableau.js) ; l'ancienne 3D reste au choix (video.histoire_rendu = "3d")."""

    def test_motion_par_defaut(self):
        from unittest import mock
        with mock.patch("robot.commun.reglages", return_value={"video": {}}):
            self.assertEqual(PH.rendu_histoire(), "motion")
        with mock.patch("robot.commun.reglages", return_value={"video": {"histoire_rendu": "3d"}}):
            self.assertEqual(PH.rendu_histoire(), "3d")

    def test_chaque_plan_a_sa_maquette(self):
        js = open(os.path.join(ICI, "..", "robot", "rendu", "tableau.js"), encoding="utf-8").read()
        for code in PH.PLANS:
            if code != "carte":
                self.assertIn(f'"{code}"', js, code)
        moteur = open(os.path.join(ICI, "..", "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        self.assertIn('sc.rendu === "3d" ? creerPlongee', moteur)
        self.assertIn("EMOJIS_TABLEAU", moteur)


class TestRechercheMotion3D(unittest.TestCase):
    """(13/12, l'auteur : « intègre tout ça ») dessins game-icons recolorés, morphing flubber, blocs d'unités milsymbol,
    police Cinzel, grain, zones sûres de TikTok."""

    def test_dessins_et_licences(self):
        d = os.path.join(ICI, "..", "robot", "rendu", "dessins")
        for n in ("catapult", "trebuchet", "siege-tower", "galley", "caravel", "drakkar", "castle", "stone-throne", "coffin"):
            self.assertTrue(os.path.exists(os.path.join(d, f"{n}.svg")), n)
        self.assertIn("CC BY 3.0", open(os.path.join(d, "LICENCE.md"), encoding="utf-8").read())
        v = os.path.join(ICI, "..", "robot", "rendu", "vendor")
        for f in ("flubber.min.js", "flubber.LICENSE", "milsymbol.js", "MILSYMBOL-LICENSE"):
            self.assertTrue(os.path.exists(os.path.join(v, f)), f)
        self.assertTrue(os.path.exists(os.path.join(ICI, "..", "polices", "Cinzel.ttf")))

    def test_credit_dans_la_description(self):
        from robot import principal
        sb = dict(scenes=[dict(type="plongee", rendu="motion", credit="Dessins : game-icons.net (CC BY 3.0)")])
        self.assertIn("Dessins : game-icons.net (CC BY 3.0)", principal.credits_donnees(sb))


class TestDefautsMongols1312(unittest.TestCase):
    """(13/12, vidéo des Mongols en Motion 3D) frise et période jusqu'à la dernière année racontée, étiquette de carte limitée
    à SA phrase, pas d'année de carte avant la 1re année dite, voile rouge quand la caméra est très près, accroche sans article."""

    def test_annee_de_carte_jamais_avant_la_premiere_dite(self):
        ph = [{"ecrit": "Un berger de la steppe a bâti l'empire."}, {"ecrit": "Et tout commence par un enfant banni."},
              {"ecrit": "En 1162, Temüjin naît dans les steppes."}, {"ecrit": "En 1170, son père meurt."}]
        a = PH.annees_des_phrases(ph, [1219, 1219, 1162, 1162])
        self.assertEqual(a, [None, None, 1162, 1170])

    def test_frise_et_periode_jusqu_a_la_derniere_annee(self):
        anim = {"frise": dict(debut=1162, fin=1227, debut_txt="1162", fin_txt="1227", marques=[]),
                "lieu_date": "EURASIE · 1162 – 1227"}
        PH.frise_et_periode(anim, [None, None, 1162, 1227, 1241, 1370])
        self.assertEqual((anim["frise"]["debut"], anim["frise"]["fin"]), (1162, 1370))
        self.assertEqual(anim["lieu_date"], "EURASIE · 1162 – 1370")
        self.assertEqual([m["annee"] for m in anim["frise"]["marques"]], [1162, 1227, 1241, 1370])

    def test_etiquette_reste_sur_sa_phrase(self):
        script, anim, lieux = donnees()
        for sc in anim["scenes"]:
            if sc.get("type") == "carte" and len(sc.get("phrases") or []) >= 3:
                sc["etiquettes"] = [dict(texte="MORT DE GENGIS KHAN", phrase=sc["phrases"][0])]
        a = mise_en_scene(script, anim, lieux)
        for sc in a["scenes"]:
            for e in sc.get("etiquettes") or []:
                self.assertIn(e["phrase"], sc["phrases"])
        js = open(os.path.join(ICI, "..", "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        self.assertIn("d._z = e.z", js)            # l'étiquette s'efface à la fin de sa phrase
        self.assertIn("aplat = 1 - 0.82 * pres", js)   # caméra très près : plus de voile rouge plein écran

    def test_accroche_sans_article(self):
        from robot import chronologie as CH
        from robot.phonetique import GENRES, charger
        charger()
        if not GENRES:
            self.skipTest("Lexique absent")
        self.assertEqual(CH.article_manquant("Berger de la steppe a bâti l'empire le plus vaste."), "Un")
        for bon in ("Un berger a bâti l'empire.", "Gengis Khan a bâti un empire.", "Pendant vingt ans, il conquiert tout.",
                    "Enfant banni, il devient le maître du monde.", "Mars devient rouge.", "Rome brûle pendant six jours."):
            self.assertEqual(CH.article_manquant(bon), "", bon)
        s = {"phrases": [{"ecrit": "Berger de la steppe a bâti l'empire le plus vaste."}]}
        CH.ajouter_article(s, lambda *a: None)
        self.assertEqual(s["phrases"][0]["ecrit"], "Un berger de la steppe a bâti l'empire le plus vaste.")


class TestFiguresDEpoque(unittest.TestCase):
    """(14/12, l'auteur : « des bâtiments modernes alors qu'on parle de l'an 1260 », « des personnages normaux au lieu de
    cavaliers mongols ») chaque maquette est dessinée dans le style de la culture et de l'époque (robot/rendu/kit.js)."""

    def test_culture_du_lieu(self):
        cas = [((47, 107, 1206), "steppe"), ((39.9, 116.4, 1215), "chine"), ((35.7, 58.0, 1219), "islam"),
               ((50.45, 30.5, 1240), "europe_medievale"), ((41.9, 12.5, -50), "antique"), ((60, 10, 900), "viking"),
               ((48.8, 2.3, 1805), "europe_moderne"), ((19.4, -99.1, 1500), "amerique"), ((19.4, -99.1, 1600), "europe_moderne"),
               ((16.8, -3.0, 1324), "sahel"), ((49, 5, 1916), "moderne"), ((37.4, -4.8, 1000), "islam"),
               ((37.4, -4.8, 1500), "europe_moderne"), ((41.0, 28.9, 1453), "islam")]
        for (lat, lon, an), attendu in cas:
            self.assertEqual(PH.culture_du_lieu(lat, lon, an), attendu, (lat, lon, an))

    def test_peuple_du_sujet(self):
        self.assertEqual(PH.peuple_du_sujet("Comment les Mongols ont conquis le plus grand empire de l'histoire"), "steppe")
        self.assertEqual(PH.peuple_du_sujet("Comment Rome est passée d'une ville à un empire"), "antique")
        self.assertEqual(PH.peuple_du_sujet("La campagne de Russie de Napoléon"), "europe_moderne")
        self.assertEqual(PH.peuple_du_sujet("Les Vikings : de la Scandinavie à l'Amérique"), "viking")
        self.assertIsNone(PH.peuple_du_sujet("Un sujet sans peuple connu"))
        self.assertEqual(PH.cultures_du_plan("steppe", "chine", 1215), ("steppe", "chine"))
        self.assertEqual(PH.cultures_du_plan("europe_moderne", "europe_moderne", 1916), ("moderne", "moderne"))

    def test_mongols_dessines_en_mongols(self):
        script, anim, lieux = donnees()
        script["sujet_titre"] = "Comment les Mongols ont conquis le plus grand empire de l'histoire"
        a = mise_en_scene(script, anim, lieux)
        pl = [s for s in a["scenes"] if s.get("type") == "plongee"]
        self.assertTrue(pl)
        self.assertTrue(all(s["culture"] == "steppe" for s in pl))         # l'armée et le chef sont mongols partout
        siege = next(s for s in pl if s["plan"] == "siege" and "kin" in s["lieu"]["nom"])
        self.assertEqual(siege["culture_lieu"], "chine")                    # Pékin : rempart et toits chinois

    def test_plus_aucun_emoji_moderne(self):
        js = open(os.path.join(ICI, "..", "robot", "rendu", "tableau.js"), encoding="utf-8").read()
        for e in ("💂", "⛺", "🛖", "🏘️", "🤴", "👶", "🧒", "🐑", "🏚️", "🏯", "🏰", "🪖", "📦", "✊", "🦠", "🏳️", "✍️", "🤝", "🏗️", "⚰️"):
            self.assertNotIn(e, js, e)
        kit = open(os.path.join(ICI, "..", "robot", "rendu", "kit.js"), encoding="utf-8").read()
        for mot in ("yourte", "tug", "porte_chine", "coupole", "chateau", "temple", "pyramide", "mosquee_terre", "drakkar", "jonque"):
            self.assertIn(mot, kit, mot)


@unittest.skipUnless(shutil.which("node") and os.path.isdir(os.path.join(ICI, "..", "robot", "rendu", "node_modules")),
                     "node et robot/rendu/node_modules nécessaires")
class TestFiguresDEpoqueDessinees(unittest.TestCase):
    def test_chaque_culture_se_dessine(self):
        """Chaque culture × quelques plans : la page se dessine sans erreur."""
        dossier = tempfile.mkdtemp()
        scenes, t, debuts = [], 0.0, []
        for cul in PH.CULTURES:
            for code in ("siege", "couronnement", "commerce"):
                scenes.append(dict(type="plongee", phrases=[len(debuts)], debut=t, plan=code, variante=0, camera=PH.PLANS[code]["camera"],
                                   lieu=dict(nom="Test", lat=45.0, lon=10.0), biome="plaine", relief=None, cap=90, direction="",
                                   moment=PH.PLANS[code]["moment"], couleur="rouge", adversaire="bleu", armee=20, moderne=cul == "moderne",
                                   asie_est=False, titre_lieu="", annee="1200", part=1, remarque="", sans_voile=True, rendu="motion",
                                   culture=cul, culture_lieu=cul, an=1916 if cul == "moderne" else 1200, composition={}))
                debuts.append(t)
                t += 3.0
        sb = dict(ips=30, duree=t, titre="Essai", lieu_date="", source="", scenes=scenes, mots=[], chrono=[])
        f = os.path.join(dossier, "sb.json")
        with open(f, "w") as fh:
            json.dump(sb, fh)
        temps = ",".join(f"{d + 2.0:.2f}" for d in debuts)
        r = subprocess.run(["node", os.path.join(ICI, "..", "robot", "rendu", "rendre.mjs"), f, dossier, "--images", temps],
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        for k in range(len(debuts)):
            self.assertGreater(os.path.getsize(os.path.join(dossier, f"img{k:02d}.jpg")), 20000)
