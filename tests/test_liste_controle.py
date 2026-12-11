"""(06/12) Liste de contrôle COMPLÈTE de la 3D, du motion design, de l'habillage et du texte (robot/liste_controle.py), et
rejeu de la vraie vidéo Fort Hood (`tests/donnees/rejeu_fort_hood`), sans réseau ni IA.

L'auteur : « analyse la dernière vidéo, vois tout ce qui ne va pas, crée de nouvelles règles et de nouveaux tests ; une
multitude de listes complètes de tests et de règles pour qu'il n'y ait plus le moindre problème dans les créations 3D et
motion design ».
1. chaque contrôle de `CONTROLES` a ici un EXEMPLE minimal qui le déclenche, et la réparation le fait disparaître ;
2. sur la vraie vidéo Fort Hood, tous les défauts vus sont trouvés, puis réparés sans en créer d'autres ;
3. chaque cause est corrigée à la source (famille, épingle, date, titres coupés, pictogrammes, style, règles physiques,
   commentaires de lecteurs, hashtags, dessin : coupe au mot, compteur, texte blanc, « Et toi », mention sur une ligne)."""
import copy
import json
import os
import re
import shutil
import subprocess
import unittest

from robot import explication, familles, liste_controle as L, osm, physique, regles, sources

ICI = os.path.join(os.path.dirname(__file__), "donnees", "rejeu_fort_hood")
RENDU = os.path.join(os.path.dirname(__file__), "..", "robot", "rendu")


def _lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def fort_hood():
    with open(os.path.join(ICI, "script.json"), encoding="utf-8") as f:
        s = json.load(f)
    with open(os.path.join(ICI, "articles.json"), encoding="utf-8") as f:
        a = json.load(f)
    return s, a


def script(phrases, scenes=(), famille="decision", **anim):
    return dict(titre="Essai", famille=famille, hashtags=["#essai", "#actu", "#justice"],
                phrases=[dict(ecrit=p) for p in phrases], animation=dict(dict(lieu_date="PARIS · 3 MARS 2026", scenes=list(scenes)), **anim))


PH = ["Accroche du sujet ici.", "Le ministre présente la nouvelle loi au Parlement mardi.",
      "Elle interdit la vente des pétards aux mineurs.", "Les vendeurs dénoncent une décision précipitée.",
      "La loi entre en vigueur en 2027.", "Et toi, qu'en penses-tu ?"]
ARTICLES = [dict(media="exemple.fr", texte="The minister presented the law. It bans fireworks sales to minors. Sellers criticized it. "
                                          "The law takes effect in 2027. Officials said the plan was canceled after criticism.")]


def motion(k, **x):
    return dict(dict(type="motion", forme="objet", phrases=[k]), **x)


# 1. un exemple MINIMAL pour chaque contrôle : (script, articles) qui le déclenche
def EXEMPLES():
    grave = ["Accroche.", "Le tueur a été condamné à mort par le tribunal.", "La Cour suprême rejette son appel.",
             "Le juge prononce la peine.", "Et toi, qu'en penses-tu ?"]
    d = {
        "texte_tronque": (script(PH, [motion(3, titre="DÉNONCENT UNE DÉCISION PRÉCIPIT", emoji="🗣️")]), None),
        "titre_decousu": (script(PH, [motion(1, titre="MINISTRE PARLEMENT", emoji="🏛️")]), None),
        "emoji_generique": (script(PH, [motion(2, titre="LA VENTE DES PÉTARDS", emoji="📌")]), None),
        "emoji_repete": (script(PH, [motion(1, titre="LA NOUVELLE LOI", emoji="⚖️"), motion(2, titre="LA VENTE", emoji="⚖️", cote="gauche"),
                                     motion(3, titre="LES VENDEURS", emoji="⚖️"), motion(4, titre="EN VIGUEUR", emoji="⚖️", cote="gauche")]), None),
        "emoji_deplace": (script(grave, [motion(1, titre="CONDAMNÉ À MORT", emoji="🎖️")], famille="crime"), None),
        "motion_superposees": (script(PH, [motion(1, titre="LA NOUVELLE LOI", emoji="⚖️"), motion(2, titre="LA VENTE DES PÉTARDS", emoji="🧨")]), None),
        "motion_vide": (script(PH, [motion(2, emoji="🧨")]), None),
        "etiquette_doublon": (script(PH, [dict(type="suite", phrases=[1, 2], etiquettes=["NOUVELLE LOI", "Nouvelle loi"])]), None),
        "chiffre_absent": (script(PH, [motion(2, forme="chiffres", titre="LES CHIFFRES", infos=[dict(valeur="45 pétards", texte="")])]), None),
        "repere_incomplet": (script(["Accroche.", "Le juge fédéral Anthony Mattivi suspend l'ordre.", "Et toi ?"],
                                    [dict(type="3d", decor="tribunal", phrases=[0, 1], objets=[dict(id="j", type="personne", role="juge")],
                                          actions=[], reperes=[dict(objet="j", texte="le juge federal Anthony", phrase=1)])]), None),
        "personne_absente": (script(["Accroche.", "Un camion percute un mur sur l'autoroute.", "Le ministre réagit.", "Et toi ?"],
                                    [dict(type="3d", decor="autoroute", phrases=[0, 1, 2],
                                          objets=[dict(id="c", type="camion"), dict(id="m", type="personne", role="le ministre")],
                                          actions=[dict(objet="m", faire="parler", phrase=2)])]), None),
        "paralyse_marche": (script(["Il marche vers la base.", "Touché par la police, il reste paralysé à vie.", "Il est jugé.", "Et toi ?"],
                                   [dict(type="3d", decor="campagne", accroche=True, phrases=[0], objets=[dict(id="h", type="personne", role="le tireur")],
                                         actions=[dict(objet="h", faire="avancer", phrase=0)])]), None),
        "date_tronquee": (script(PH, lieu_date="PARIS · MARDI 3 MARS 202"), None),
        "jour_faux": (script(PH, lieu_date="PARIS · SAMEDI 6 DÉCEMBRE 2026"), None),
        "lieu_faux": (script(PH, reel=dict(lat=1, lon=2, nom="October", precision="quartier")), None),
        "question_double": (script(PH, [dict(type="question", phrases=[5], texte="Et toi, qu'en penses-tu ?")]), None),
        "mention_longue": (script(PH, [dict(type="3d", phrases=[1], objets=[], actions=[],
                                            mention="Reconstitution · plan simplifié · positions approximatives · Relief : Terrain Tiles "
                                                    "(Mapzen, AWS Open Data) · Images : NASA (Blue Marble) · Carte © OpenStreetMap")]), None),
        "faux_ami": (script(["Accroche.", "C'est la première fusillade militaire depuis 1945.", "Et toi ?"]),
                     [dict(media="x", texte="The first execution by firing squad since 1945.")]),
        "motif_invente": (script(["Accroche.", "Le projet est annulé pour éviter un scandale public.", "La loi passe.", "Et toi ?"]),
                          [dict(media="x", texte="The plan was canceled following widespread criticism.")]),
        "hashtag_leger": (dict(script(grave, famille="crime"), hashtags=["#justice", "#insolite", "#buzz"]), None),
        "famille_douteuse": (script(["Accroche.", "Il est toujours en recours devant la cour d'appel.", "Le tribunal le condamne.", "Et toi ?"],
                                    famille="animal"), None),
        "commentaires_lecteurs": (script(PH), [dict(media="x", texte="The minister presented the law.\nPlease share your thoughts and "
                                                                    "opinions below.\nNo sympathy. Rigo")]),
    }
    return d


AVIS = {"scene_3d_vide", "style_inadapte"}      # avis (non bloquants) : la cause est corrigée à la source


class TestChaqueControle(unittest.TestCase):
    def test_chaque_controle_a_son_exemple(self):
        self.assertEqual(L.CODES - AVIS - L.EN_ESSAI, set(EXEMPLES()), "chaque contrôle de la liste doit avoir son exemple de test")

    def test_chaque_exemple_est_trouve(self):
        for code, (s, a) in EXEMPLES().items():
            with self.subTest(code=code):
                trouves = {x["regle"] for x in L.verifier(s, a)}
                self.assertIn(code, trouves)

    def test_chaque_exemple_est_repare(self):
        for code, (s, a) in EXEMPLES().items():
            with self.subTest(code=code):
                s, a = copy.deepcopy(s), copy.deepcopy(a)
                L.nettoyer(s, a, lambda *_: None)
                restes = {x["regle"] for x in L.verifier(s, a) if x["bloquant"]}
                self.assertNotIn(code, restes)

    def test_un_script_propre_ne_declenche_rien(self):
        s = script(PH, [motion(2, titre="LA VENTE DES PÉTARDS", emoji="🧨"), motion(4, forme="chiffres", titre="EN VIGUEUR",
                                                                                     infos=[dict(valeur="2027", texte="")]),
                        dict(type="question", phrases=[5], titre="Ton avis ?", texte="Et toi, qu'en penses-tu ?")])
        self.assertEqual([x["regle"] for x in L.verifier(s, ARTICLES) if x["bloquant"]], [])
        self.assertEqual(L.nettoyer(copy.deepcopy(s), copy.deepcopy(ARTICLES), lambda *_: None)[0], 0)

    def test_chaque_controle_bloquant_est_au_catalogue(self):
        from robot import defauts
        self.assertFalse(L.BLOQUANTS - {c[0] for c in defauts.CATALOGUE})

    def test_les_regles_de_la_video_les_contiennent(self):
        s, a = EXEMPLES()["faux_ami"]
        self.assertIn("faux_ami", {x["regle"] for x in regles.verifier(copy.deepcopy(s), a)})


class TestRejeuFortHood(unittest.TestCase):
    """La vraie vidéo du 06/12 : tous les défauts trouvés, puis réparés, sans défaut nouveau."""
    VUS = {"titre_decousu", "texte_tronque", "emoji_deplace", "emoji_generique", "emoji_repete", "motion_superposees",
           "personne_absente", "paralyse_marche", "repere_incomplet", "date_tronquee", "lieu_faux", "question_double",
           "faux_ami", "commentaires_lecteurs", "famille_douteuse", "scene_3d_vide"}

    def test_tous_les_defauts_sont_trouves(self):
        s, a = fort_hood()
        self.assertTrue(self.VUS <= {x["regle"] for x in L.verifier(s, a)})

    def test_reparation_complete(self):
        s, a = fort_hood()
        n, textes = L.nettoyer(s, a, lambda *_: None)
        self.assertGreater(n, 15)
        restes = [x for x in L.verifier(s, a) if x["bloquant"]]
        self.assertEqual(restes, [], restes)
        anim = s["animation"]
        self.assertEqual(anim["lieu_date"], "FORT HOOD, TEXAS · SAMEDI 5 DÉCEMBRE 2026")
        self.assertNotIn("reel", anim)
        self.assertEqual(s["famille"], "crime")
        self.assertIn("exécution par peloton", s["phrases"][3]["ecrit"])
        self.assertEqual(textes, {3})
        titres = [sc.get("titre") for sc in anim["scenes"] if sc["type"] == "motion"]
        self.assertNotIn("NOVEMBRE PÉNÈTRE", titres)
        self.assertFalse(any(re.search(r"diffu$|pr[ée]cipitatio$", str(t), re.I) for t in titres), titres)
        self.assertFalse(any(sc.get("emoji") in ("📌", "🎖️") for sc in anim["scenes"]))
        for sc in anim["scenes"]:
            if sc["type"] == "3d":
                self.assertNotIn("juge", {o["id"] for o in sc["objets"]})
                self.assertFalse([x for x in sc["actions"] if x["objet"] == "nidal" and x["faire"] == "avancer" and sc.get("accroche")])
        q = next(sc for sc in anim["scenes"] if sc["type"] == "question")
        self.assertTrue(q["texte"].startswith("Que penses-tu"))
        self.assertNotIn("Rigo", a[0]["texte"])

    def test_reparer_deux_fois_ne_change_plus_rien(self):
        s, a = fort_hood()
        L.nettoyer(s, a, lambda *_: None)
        avant = json.dumps(s, sort_keys=True, ensure_ascii=False)
        self.assertEqual(L.nettoyer(s, a, lambda *_: None)[0], 0)
        self.assertEqual(json.dumps(s, sort_keys=True, ensure_ascii=False), avant)

    def test_aujourd_hui_ce_sujet_serait_en_motion_design(self):
        s, _ = fort_hood()
        s["famille"] = familles.famille_verifiee(s["famille"], s)
        self.assertEqual(s["famille"], "crime")
        self.assertTrue(explication.choisir(s))

    def test_les_regles_physiques_retirent_juge_et_marche(self):
        s, _ = fort_hood()
        ph = [p["ecrit"] for p in s["phrases"]]
        sc = copy.deepcopy(s["animation"]["scenes"][0])
        faits = physique.appliquer(sc, lambda *_: None, " ".join(ph), ph)
        self.assertTrue(any(f.startswith("E10") for f in faits))
        self.assertTrue(any(f.startswith("P13") for f in faits))
        self.assertNotIn("juge", {o["id"] for o in sc["objets"]})


class TestCausesALaSource(unittest.TestCase):
    def test_mots_des_familles_au_debut_d_un_mot(self):
        # « ours » dans « toujours », « lion » dans « million », « chat » dans « achat »
        self.assertNotEqual(familles.famille_du_texte("il est toujours en recours, un million d'achats"), "animal")
        self.assertEqual(familles.famille_du_texte("un ours attaque un randonneur"), "animal")

    def test_famille_de_l_ia_verifiee(self):
        s = dict(phrases=[dict(ecrit="Le tireur est condamné à mort par le tribunal militaire.")])
        self.assertEqual(familles.famille_verifiee("animal", s), "proces")
        self.assertEqual(familles.famille_verifiee("proces", s), "proces")
        self.assertEqual(familles.famille_verifiee("techno", dict(phrases=[dict(ecrit="Rien de précis.")])), "techno")

    def test_jamais_un_mois_pour_un_lieu(self):
        self.assertEqual(osm.candidats(["executed in October at Fort Leavenworth"])[1], ["Fort Leavenworth"])
        for nom in ("October", "Saturday", "Noël", "The"):
            self.assertFalse(osm.lieu_valable(nom))
        self.assertTrue(osm.lieu_valable("Warraq"))

    def test_date_jamais_coupee_au_milieu_de_l_annee(self):
        from robot.realisateur import _lieu_date
        self.assertEqual(_lieu_date("Fort Hood, Texas · samedi 6 décembre 2026"), "FORT HOOD, TEXAS · SAMEDI 6 DÉCEMBRE 2026")
        self.assertEqual(L.corriger_date("X · MARDI 3 MARS 202", "en 2026"), "X · MARDI 3 MARS 2026")
        self.assertEqual(L.corriger_date("X · SAMEDI 6 DÉCEMBRE 2026", ""), "X · 6 DÉCEMBRE 2026")
        self.assertEqual(L.corriger_date("X · DIMANCHE 6 DÉCEMBRE 2026", ""), "X · DIMANCHE 6 DÉCEMBRE 2026")

    def test_titres_d_animation_au_mot_entier(self):
        from robot import motion, tout_montre
        m = motion._propre(dict(titre="dénonce une précipitation barbare"), 3, "objet")
        self.assertTrue(set(m["titre"].split()) <= set("DÉNONCE UNE PRÉCIPITATION BARBARE".split()), m["titre"])
        c = tout_montre._coin(dict(forme="mot", mots=["novembre", "pénètre"], emoji="📌"), 1,
                              "Le 5 novembre 2009, il pénètre armé dans le centre de préparation.")
        self.assertEqual(c["titre"], "PÉNÈTRE ARMÉ")
        self.assertEqual(c["emoji"], "")

    def test_groupe_contigu(self):
        self.assertEqual(L.groupe_contigu("La Cour suprême des États-Unis rejette son appel."), "COUR SUPRÊME")
        self.assertTrue(L.titre_decousu("PEINE NATURE", "la peine est amplifiée par la nature odieuse de ses crimes"))
        self.assertFalse(L.titre_decousu("COUR SUPRÊME", "La Cour suprême rejette"))

    def test_mot_tronque(self):
        self.assertEqual(L.mot_tronque("PROPOSE D'ABORD DE DIFFU", "propose d'abord de diffuser la sentence"), ("diffu", "diffuser"))
        self.assertIsNone(L.mot_tronque("10 MIN", "en 10 minutes"))
        self.assertEqual(L.reparer_tronque("propose de diffu", "propose de diffuser"), "propose de diffuser")

    def test_president_sans_medaille(self):
        self.assertEqual(explication.emoji_role("président"), "🏛️")

    def test_recit_judiciaire_en_motion_design_mais_fusillade_en_3d(self):
        judiciaire = dict(famille="crime", phrases=[dict(ecrit=x) for x in [
            "Il a été exécuté hier.", "En 2009, il tire sur des soldats.", "Il est condamné à mort en 2013.",
            "La cour d'appel annule le sursis.", "La Cour suprême rejette son appel.", "Son avocat dénonce une décision précipitée.",
            "Et toi ?"]])
        self.assertTrue(explication.choisir(judiciaire))
        fusillade = dict(famille="crime", phrases=[dict(ecrit=x) for x in [
            "Un homme ouvre le feu dans un centre commercial.", "Il tire sur la foule.", "Les clients s'enfuient en courant.",
            "La police abat le tireur.", "Et toi ?"]])
        # (11/12, décision de l'auteur) la 3D est réservée aux accidents, incendies, explosions et catastrophes : une
        # fusillade est racontée en motion design
        self.assertTrue(explication.choisir(fusillade))

    def test_commentaires_des_lecteurs_retires(self):
        _, a = fort_hood()
        texte = sources.sans_commentaires(a[0]["texte"].split("\n"))
        self.assertTrue(texte[-1].startswith("Hasan is being held"))
        self.assertFalse(any("sympathy" in x or "By signing up" in x or "Downfall" in x for x in texte))

    def test_pas_de_hashtag_leger_sur_un_drame(self):
        from robot import ecrire
        R = {"hashtags": {"fixes": ["#insolite", "#actu", "#buzz"], "nombre": 6}}
        s = dict(famille="crime", phrases=[dict(ecrit="Il est exécuté après sa condamnation à mort.")], hashtags=["justice", "forthood"])
        tags = ecrire.hashtags(s, {}, R)
        self.assertNotIn("#insolite", tags)
        self.assertNotIn("#buzz", tags)
        self.assertIn("#actu", tags)
        legere = dict(famille="insolite", phrases=[dict(ecrit="Un chat fait du ski.")], hashtags=["chat"])
        self.assertIn("#insolite", ecrire.hashtags(legere, {}, R))

    def test_consignes_d_ecriture(self):
        from robot import ecrire
        self.assertIn("peloton d'exécution", ecrire.CONSIGNE)
        self.assertIn("firing squad", ecrire.CONSIGNE_VERIF)


@unittest.skipUnless(shutil.which("node"), "node absent")
class TestDessin(unittest.TestCase):
    """Le dessin (robot/rendu) : coupe au mot, petits nombres sans défilement, texte blanc, « Et toi » une fois, mention."""

    def _fonction(self, fichier, nom):
        src = _lire(os.path.join(RENDU, fichier))
        m = re.search(r"(?:export )?function " + nom + r"\([\s\S]*?\n\}", src)
        self.assertTrue(m, nom)
        return m.group(0).replace("export ", "")

    def _node(self, code):
        return subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30).stdout.strip()

    def test_au_mot(self):
        src = _lire(os.path.join(RENDU, "moteur.js"))
        petits = re.search(r"const PETITS = .*;", src).group(0)
        f = self._fonction("moteur.js", "auMot")
        out = self._node(petits + f + 'console.log(JSON.stringify([auMot("dénonce une précipitation barbare", 24), '
                                       'auMot("PROPOSE D\'ABORD DE DIFFUSER", 24), auMot("COURT", 24)]))')
        self.assertEqual(json.loads(out), ["dénonce", "PROPOSE D'ABORD", "COURT"])

    def test_plus_aucune_coupe_en_plein_mot(self):
        for f in ("motion.js", "explication.js"):
            src = _lire(os.path.join(RENDU, f))
            self.assertFalse(re.search(r"String\([^;()]*\)(?:\.toUpperCase\(\))?\.slice\(0, \d+\)", src), f)

    def test_petit_nombre_sans_defilement(self):
        src = _lire(os.path.join(RENDU, "motion.js"))
        date = re.search(r"const DATE = .*;", src).group(0)
        f = self._fonction("motion.js", "compte")
        out = self._node(date + f + 'console.log(JSON.stringify([compte("2 magistrats", 0.4), compte("12+", 0.5), compte("200", 0.5)]))')
        self.assertEqual(json.loads(out), ["2 magistrats", "12+", "100"])

    def test_texte_des_listes_toujours_blanc(self):
        src = _lire(os.path.join(RENDU, "motion.js"))
        self.assertIn('cx.fillStyle = "#fff"; texteCoupe(cx, l.texte', src)

    def test_et_toi_une_seule_fois(self):
        f = self._fonction("moteur.js", "sansEtToi")
        out = self._node(f + 'console.log(JSON.stringify([sansEtToi("Et toi, que penses-tu ?", ""), sansEtToi("Et toi, que penses-tu ?", "Ton avis ?")]))')
        self.assertEqual(json.loads(out), ["Que penses-tu ?", "Et toi, que penses-tu ?"])

    def test_mention_sur_une_ligne(self):
        page = _lire(os.path.join(RENDU, "page.html"))
        regle = re.search(r"#mention \{[^}]*\}", page).group(0)
        self.assertIn("white-space: nowrap", regle)
        self.assertIn("right: 150px", regle)
        self.assertIn("ajusterMention(", _lire(os.path.join(RENDU, "moteur.js")))

    def test_fenetres_eteintes_le_jour_et_sol_sous_le_relief(self):
        src = _lire(os.path.join(RENDU, "scenes3d.js"))
        self.assertIn('nuit: o.nuit ?? ((sc.moment || "soir") !== "jour")', src)
        self.assertIn("if (o.userData.sol) o.position.y = -2", src)


if __name__ == "__main__":
    unittest.main()
