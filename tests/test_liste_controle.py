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

from robot import explication, familles, liste_controle as L, regles, sources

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
        "chiffre_absent": (script(PH, [motion(2, forme="chiffres", titre="LES CHIFFRES", infos=[dict(valeur="45 pétards", texte="")])]), None),
        "date_tronquee": (script(PH, lieu_date="PARIS · MARDI 3 MARS 202"), None),
        "jour_faux": (script(PH, lieu_date="PARIS · SAMEDI 6 DÉCEMBRE 2026"), None),
        "question_double": (script(PH, [dict(type="question", phrases=[5], texte="Et toi, qu'en penses-tu ?")]), None),
        "mention_longue": (script(PH, [dict(type="3d", phrases=[1], objets=[], actions=[],
                                            mention="Reconstitution · plan simplifié · positions approximatives · Relief : Terrain Tiles "
                                                    "(Mapzen, AWS Open Data) · Images : NASA (Blue Marble) · Carte © OpenStreetMap")]), None),
        "faux_ami": (script(["Accroche.", "C'est la première fusillade militaire depuis 1945.", "Et toi ?"]),
                     [dict(media="x", texte="The first execution by firing squad since 1945.")]),
        "motif_invente": (script(["Accroche.", "Le projet est annulé pour éviter un scandale public.", "La loi passe.", "Et toi ?"]),
                          [dict(media="x", texte="The plan was canceled following widespread criticism.")]),
        "famille_douteuse": (script(["Accroche.", "Il est toujours en recours devant la cour d'appel.", "Le tribunal le condamne.", "Et toi ?"],
                                    famille="animal"), None),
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
           "date_tronquee", "question_double",
           "faux_ami", "famille_douteuse"}

    def test_tous_les_defauts_sont_trouves(self):
        s, a = fort_hood()
        self.assertTrue(self.VUS <= {x["regle"] for x in L.verifier(s, a)})

    def test_reparation_complete(self):
        s, a = fort_hood()
        n, textes = L.nettoyer(s, a, lambda *_: None)
        self.assertGreater(n, 10)
        restes = [x for x in L.verifier(s, a) if x["bloquant"]]
        self.assertEqual(restes, [], restes)
        anim = s["animation"]
        self.assertEqual(anim["lieu_date"], "FORT HOOD, TEXAS · SAMEDI 5 DÉCEMBRE 2026")
        self.assertEqual(s["famille"], "crime")
        self.assertIn("exécution par peloton", s["phrases"][3]["ecrit"])
        self.assertEqual(textes, {3})
        titres = [sc.get("titre") for sc in anim["scenes"] if sc["type"] == "motion"]
        self.assertNotIn("NOVEMBRE PÉNÈTRE", titres)
        self.assertFalse(any(re.search(r"diffu$|pr[ée]cipitatio$", str(t), re.I) for t in titres), titres)
        self.assertFalse(any(sc.get("emoji") in ("📌", "🎖️") for sc in anim["scenes"]))
        q = next(sc for sc in anim["scenes"] if sc["type"] == "question")
        self.assertTrue(q["texte"].startswith("Que penses-tu"))

    def test_reparer_deux_fois_ne_change_plus_rien(self):
        s, a = fort_hood()
        L.nettoyer(s, a, lambda *_: None)
        avant = json.dumps(s, sort_keys=True, ensure_ascii=False)
        self.assertEqual(L.nettoyer(s, a, lambda *_: None)[0], 0)
        self.assertEqual(json.dumps(s, sort_keys=True, ensure_ascii=False), avant)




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
