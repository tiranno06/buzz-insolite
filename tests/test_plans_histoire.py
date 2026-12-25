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

# (14/12) les vidéos d'histoire sont en « carte + planches » par défaut ; les maquettes et les plongées restent au choix
# (video.histoire_rendu) et leurs tests les essaient en les demandant
_MAQUETTES = mock.patch("robot.plans_histoire.rendu_histoire", return_value="motion")


def setUpModule():
    _MAQUETTES.start()


def tearDownModule():
    _MAQUETTES.stop()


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
        S = [PH.signature(sc) for sc in a["scenes"] if sc.get("type") == "plongee"]
        self.assertEqual(len(S), len(set(S)))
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

    def test_motion_au_choix(self):
        _MAQUETTES.stop()                                  # la vraie fonction (remplacée pour les autres tests)
        try:
            with mock.patch("robot.commun.reglages", return_value={"video": {}}):
                self.assertEqual(PH.rendu_histoire(), "planches")       # (14/12) choix de l'auteur
            with mock.patch("robot.commun.reglages", return_value={"video": {"histoire_rendu": "motion"}}):
                self.assertEqual(PH.rendu_histoire(), "motion")
            with mock.patch("robot.commun.reglages", return_value={"video": {"histoire_rendu": "3d"}}):
                self.assertEqual(PH.rendu_histoire(), "3d")
        finally:
            _MAQUETTES.start()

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


class TestCartePlanches(unittest.TestCase):
    """(14/12, l'auteur : « uniquement du motion design, sans aucune reconstitution ») la carte reste à l'écran et une
    planche de motion design (personne, chiffre, bataille) se pose dessus, une phrase sur deux au plus ; tout vient de la
    phrase. Vrai texte de la vidéo des Mongols du 14/12 (5 défauts de scène vus sur la version « maquettes »)."""

    TEXTE = ["Un chef nomade a conquis le plus grand empire continental.",
             "Et tout commence par un enfant traqué dans la steppe.",
             "En 1203, Temüjin écrase ses rivaux et soumet les tribus nomades.",
             "En 1206, lors d'un grand qurultay, il devient Gengis Khan.",
             "Il impose aussitôt une discipline militaire de fer à ses cavaliers.",
             "En 1215, ses guerriers foncent vers le nord et prennent Pékin.",
             "En 1218, son général Djebé annexe le vaste domaine des Kara-Khitans.",
             "Puis en 1219, Gengis Khan fond sur l'Empire khwarazmien.",
             "En 1220, ses cavaliers rasent Samarcande et causent d'importantes pertes humaines.",
             "En août 1227, le terrible conquérant meurt pendant une campagne militaire.",
             "Pourtant, ses héritiers galopent sans relâche de la Russie au Proche-Orient.",
             "En 1271, son petit-fils Kubilaï Khan fonde la dynastie Yuan.",
             "En 1272, le territoire mongol atteint 23,5 millions de kilomètres carrés.",
             "Mais l'empire se déchire et éclate vite en quatre royaumes rivaux.",
             "En 1368, la nouvelle dynastie Ming chasse définitivement les Mongols de Chine.",
             "Gengis Khan était-il un barbare sanguinaire ou un bâtisseur de génie ? Dis-le en commentaire !"]

    def setUp(self):
        self.p = mock.patch("robot.plans_histoire.rendu_histoire", return_value="planches")
        self.p.start()
        sc, an, _ = donnees()
        self.d = dict(script=sc, anim=an)

    def tearDown(self):
        self.p.stop()

    def _faire(self, portraits=None):
        s = dict(self.d["script"], phrases=[dict(ecrit=t) for t in self.TEXTE])
        if portraits is not None:
            s["_portraits"] = portraits
        a = PH.mettre_en_scene(copy.deepcopy(self.d["anim"]), s, lambda *x: None)
        return a, s

    def test_les_plans_de_la_video(self):
        n = len(self.TEXTE)
        attendus = {2: "bataille", 10: "chevauchee", 14: "revolte", 1: "enfance", 7: "chevauchee"}
        for k, code in attendus.items():
            self.assertEqual(PH.plan_de(self.TEXTE[k], k, n), code, self.TEXTE[k])

    def test_sujet_jamais_une_ville(self):
        dernier = ""
        vus = []
        for t in self.TEXTE:
            dernier = PH.sujet(t, dernier) or dernier
            vus.append(dernier)
        self.assertEqual(vus[3], "Temüjin")                      # « il devient Gengis Khan »
        self.assertEqual(vus[6], "Djebé")
        self.assertEqual(vus[9], "Gengis Khan")                   # « le terrible conquérant », jamais Samarcande
        self.assertEqual(vus[11], "Kubilaï Khan")
        self.assertNotIn("Samarcande", vus)

    def test_planches_sur_la_carte(self):
        a, s = self._faire()
        types = [sc["type"] for sc in a["scenes"]]
        self.assertNotIn("plongee", types)
        cal = [sc for sc in a["scenes"] if sc["type"] == "calque"]
        ks = sorted(sc["phrases"][0] for sc in cal)
        n = len(self.TEXTE)
        self.assertTrue(3 <= len(ks) <= (n - 2) // 2)
        self.assertNotIn(0, ks)
        self.assertNotIn(n - 1, ks)
        self.assertNotIn(12, ks)                                  # le chiffre est déjà sur la carte (compteur)
        self.assertFalse(any(b - a_ == 1 for a_, b in zip(ks, ks[1:])))   # jamais deux phrases de suite
        par = {sc["phrases"][0]: sc["planches"][0] for sc in cal}
        for pl in par.values():
            self.assertIn(pl["forme"], ("personne", "lieu", "chiffres"))
            self.assertNotEqual(pl.get("nom"), "Samarcande")
        if 3 in par:
            self.assertEqual((par[3]["nom"], par[3]["role"]), ("Temüjin", "devient Gengis Khan"))
        if 13 in par:
            self.assertEqual(par[13]["infos"][0]["valeur"], "4 ROYAUMES")
        # rejouable (choix de l'auteur) : même résultat
        a2 = PH.mettre_en_scene(copy.deepcopy(a), s, lambda *x: None)
        self.assertEqual([x["type"] for x in a2["scenes"]], types)

    def test_portrait_dans_le_medaillon(self):
        pt = {"11": dict(data="data:image/png;base64,AAAA", nom="Kubilaï Khan")}
        a, _ = self._faire(pt)
        pls = [sc["planches"][0] for sc in a["scenes"] if sc["type"] == "calque"]
        kub = [pl for pl in pls if pl.get("nom") == "Kubilaï Khan"]
        if kub:
            self.assertEqual(kub[0]["portrait"], pt["11"]["data"])
            self.assertNotIn("initiales", kub[0])
            self.assertFalse(any((sc.get("portrait") or {}).get("nom") == "Kubilaï Khan" for sc in a["scenes"]))
        autres = [pl for pl in pls if pl["forme"] == "personne" and pl.get("nom") != "Kubilaï Khan"]
        self.assertTrue(all(pl.get("initiales") for pl in autres))

    def test_planches_dessinees(self):
        """Une planche de chaque forme se dessine sur la carte (aucune erreur dans la page)."""
        dossier = tempfile.mkdtemp()
        pls = [dict(forme="personne", nom="Temüjin", role="devient Gengis Khan", points=["1206"], emoji="👑", initiales="T"),
               dict(forme="lieu", emoji="⚔️", titre="Temüjin", cartes=[dict(grand="1203", petit="écrase ses rivaux")]),
               dict(forme="chiffres", infos=[dict(valeur="4 ROYAUMES", texte="")])]
        scenes = [dict(type="fond", debut=0, fin=9)]
        for i, pl in enumerate(pls):
            scenes.append(dict(type="calque", debut=i * 3.0, fin=i * 3.0 + 3, sans_voile=True,
                               planches=[dict(pl, debut=0, fin=3)]))
        sb = dict(ips=30, duree=9, titre="Essai", lieu_date="", source="", scenes=scenes, mots=[], chrono=[])
        f = os.path.join(dossier, "sb.json")
        with open(f, "w") as fh:
            json.dump(sb, fh)
        r = subprocess.run(["node", os.path.join(ICI, "..", "robot", "rendu", "rendre.mjs"), f, dossier, "--images", "1.5,4.5,7.5"],
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        for k in range(3):
            self.assertGreater(os.path.getsize(os.path.join(dossier, f"img{k:02d}.jpg")), 20000)


class TestCartePlanchesR2(unittest.TestCase):
    """(14/12, 2e vidéo des Mongols en carte + planches : seulement 2 planches) naissance, campagne, prise d'une ville,
    invasion et nouveau chef (« Ögedei, son troisième fils, devient… ») sont reconnus."""

    TEXTE = ["Un peuple conquiert tout et tout commence quand un jeune orphelin défie son clan.",
             "En 1162, le futur Temüjin naît dans les steppes mongoles.",
             "En 1187, il subit une défaite cuisante contre Djamuqa, chef rival.",
             "En 1206, le qurultay proclame Temüjin grand khan, Gengis Khan.",
             "En 1209, il lance la première campagne contre les Xia occidentaux.",
             "En 1215, il capture Zhongdu, future Pékin, sous le drapeau mongol.",
             "En 1219, il envahit le Khwarezm, ravageant villes et caravanes.",
             "En 1227, Gengis Khan meurt en campagne contre les Xia rebelles.",
             "En 1229, Ögedei, son troisième fils, devient le nouveau grand khan.",
             "En 1241, les Mongols écrasent l'armée polono-allemande à Liegnitz.",
             "Génie ou barbare ? Dis-le en commentaire !"]

    def test_plans(self):
        attendus = {1: "enfance", 4: "invasion", 5: "siege", 6: "invasion", 7: "mort", 8: "couronnement", 9: "bataille"}
        for k, code in attendus.items():
            self.assertEqual(PH.plan_de(self.TEXTE[k], k, len(self.TEXTE)), code, self.TEXTE[k])

    def test_sujet_et_action(self):
        self.assertEqual(PH.sujet(self.TEXTE[8], "Gengis Khan"), "Ögedei")
        self.assertEqual(PH._apres(self.TEXTE[8], "Ögedei"), "devient le nouveau grand khan")
        self.assertEqual(PH._apres(self.TEXTE[3], "Temüjin"), "grand khan")

    def test_planches(self):
        with mock.patch("robot.plans_histoire.rendu_histoire", return_value="planches"):
            sc, an, _ = donnees()
            s = dict(sc, phrases=[dict(ecrit=t) for t in self.TEXTE])
            a = PH.mettre_en_scene(copy.deepcopy(an), s, lambda *x: None)
        cal = [x for x in a["scenes"] if x["type"] == "calque"]
        self.assertGreaterEqual(len(cal), 4)
