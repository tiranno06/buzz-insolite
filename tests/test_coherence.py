"""REJEU DE GIZEH (29/11, l'auteur : « plus on a fait de corrections, moins l'histoire est cohérente… que ça ne se reproduise
plus »). Les VRAIES données de la vidéo r10 (texte, durées de la voix, reconstitution produite) sont rejouées avec le code du
jour : la reconstitution doit raconter EXACTEMENT le texte (robot/coherence.py). Une correction future qui casse l'histoire
fait échouer ce test AVANT d'arriver sur une vraie vidéo. Sans réseau ni IA. Toute modification doit garder ce rejeu au vert.
"""
import copy
import json
import os
import re
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))


def _script():
    with open(os.path.join(ICI, "donnees", "rejeu_gizeh", "script.json"), encoding="utf-8") as f:
        return json.load(f)


def _fabriquer(script):
    """Même chaîne que le robot pour une reconstitution : texte → validation → cohérence → règles physiques → storyboard."""
    from robot import carte, coherence, ia, montage, physique, realisateur
    rien = lambda *a, **k: None
    faux_ia = lambda *a, **k: ({"ecrit": "Les témoins décrivent une scène de cauchemar sur le périphérique.",
                                "voix": "Les témoins décrivent une scène de cauchemar sur le périphérique."}, "essai")
    with mock.patch.object(ia, "demander_json", side_effect=faux_ia), \
            mock.patch("robot.ecrire.verifier", side_effect=lambda s, *a, **k: s):
        coherence.corriger_texte(script, rien, articles=[{"texte": "article"}])
    for p in script["phrases"]:
        p.setdefault("duree", 3.5); p.setdefault("_pause", 0.18)
    with mock.patch.object(carte, "trouver_lieu", lambda nom, secours=None: {"lat": 30.06, "lon": 31.25, "nom": nom.split(",")[0], "genre": "ville"}):
        script["animation"] = realisateur.valider(script["animation"], script, [], rien)
    coherence.corriger(script, rien)
    physique.appliquer_storyboard(script["animation"], script, rien)
    debuts, total = montage.debuts_et_total(script["phrases"])
    return realisateur.pour_rendu(copy.deepcopy(script["animation"]), script, debuts, [], total, "")


class TestRejeuGizeh(unittest.TestCase):

    def test_l_ancien_storyboard_avait_bien_les_defauts(self):
        """Le détecteur voit les vrais défauts de la r10 (sinon ce test ne protégerait de rien)."""
        from robot import coherence, montage, realisateur
        s = _script()
        debuts, total = montage.debuts_et_total(s["phrases"])
        ecarts = " | ".join(coherence.examiner(realisateur.pour_rendu(copy.deepcopy(s["animation"]), s, debuts, [], total, ""), s))
        for attendu in ("bus qui percute", "bus brûle", "questions", "épingle", "31 morts"):
            self.assertIn(attendu, ecarts)

    def test_la_reconstitution_raconte_le_texte(self):
        from robot import coherence
        s = _script()
        sb = _fabriquer(s)
        self.assertEqual(coherence.examiner(sb, s), [])

    def test_details_de_l_histoire(self):
        s = _script()
        sb = _fabriquer(s)
        s3 = [sc for sc in sb["scenes"] if sc["type"] == "3d"]
        types = {o["id"]: o["type"] for sc in s3 for o in sc["objets"]}
        actions = [a for sc in s3 for a in sc["actions"]]
        self.assertTrue(all(types[a["objet"]] == "voiture" for a in actions if a["faire"] == "heurter"))   # c'est la voiture
        self.assertTrue(any(types[a["objet"]] == "bus" and a["faire"] == "bruler" for a in actions))        # le bus brûle
        self.assertGreaterEqual(sum(1 for t in types.values() if t == "ambulance"), 3)                   # « 40 ambulances »
        carte = next(sc for sc in sb["scenes"] if sc["type"] == "carte")
        self.assertTrue(carte["points"])                                                               # épingle sur Le Caire
        affiches = " ".join(e.get("texte", "") for sc in sb["scenes"] for e in sc.get("etiquettes") or [])
        for n in ("31", "21", "40"):
            self.assertIn(n, affiches)                                                                 # bilan affiché
        for sc in s3:                                                                                  # aucun plan > 8 s
            if sc.get("accroche"):
                continue
            debuts = [c["a"] for c in sc["camera"][::2]] + [sc["fin"] - sc["debut"]]
            self.assertLessEqual(max(b - a for a, b in zip(debuts, debuts[1:])), 9.5)
        suivis = {c["suivre"] for sc in s3 for c in sc["camera"]}
        self.assertTrue({"ambulance", "police"} & suivis)                                              # on montre les secours
        questions = [p["ecrit"] for p in s["phrases"] if "?" in p["ecrit"]]
        self.assertEqual(len(questions), 1)                                                            # une seule question
        q = next(sc for sc in sb["scenes"] if sc["type"] == "question")
        self.assertIn(q["texte"].rstrip(" ?!.").lower()[:20], questions[0].lower())                    # la même, à l'écran
        self.assertFalse(re.search(r"s'aligne à", " ".join(p["ecrit"] for p in s["phrases"])))         # « s'élève à »
        self.assertTrue(any(sc.get("fumee_dense") for sc in s3))                                        # fumée noire


# ================================================================== CAUSES DE LA RÉGRESSION (29/11) : protections durables
SCENARIOS = {          # une correction doit tenir sur TOUTES les familles d'événements, pas seulement sur la dernière vidéo
    "explosion": ("Middletown, Iowa", [
        "Une explosion géante secoue un dépôt de munitions dans l'Iowa.", "Le dépôt se trouve à Middletown, dans l'Iowa.",
        "Vers 21 heures, une première explosion retentit dans un entrepôt.", "Une boule de feu s'élève et l'incendie gagne les bâtiments voisins.",
        "Les pompiers arrivent et arrosent les hangars pendant des heures.", "Les habitants sont évacués dans un rayon de deux kilomètres.",
        "On compte 3 blessés légers parmi les employés.", "Les enquêteurs cherchent maintenant la cause de l'explosion.",
        "Tu habiterais près d'un tel dépôt ?"]),
    "accident": ("Lyon, France", [
        "Un camion se renverse sur l'autoroute près de Lyon.", "L'accident se produit sur l'A7, au sud de Lyon.",
        "Une voiture percute le camion qui changeait de voie.", "Le camion se renverse sur le flanc au milieu des voies.",
        "Le camion prend feu quelques minutes plus tard.", "Les pompiers éteignent le feu en une heure.",
        "On compte 2 blessés graves, transportés par ambulance.", "La police ferme l'autoroute pendant cinq heures.",
        "Tu étais sur la route ce jour-là ?"]),
    "inondation": ("Valence, Espagne", [
        "Des pluies torrentielles noient la région de Valence.", "La ville de Valence est sous l'eau depuis la nuit.",
        "L'eau monte de deux mètres en quelques heures dans les rues.", "Des voitures sont emportées par le courant.",
        "Les secours évacuent les habitants en bateau.", "On compte 12 morts et des dizaines de disparus.",
        "Les pompiers fouillent encore les maisons.", "La région attend de nouvelles pluies ce week-end.", "Tu as déjà vu une crue pareille ?"]),
    "manifestation": ("Paris, France", [
        "Des milliers de manifestants envahissent la place de la République.", "Le rassemblement a lieu à Paris en fin d'après-midi.",
        "La foule marche vers le ministère en chantant.", "La police bloque l'avenue avec des camions.", "Des heurts éclatent devant les grilles.",
        "On compte 15 interpellations selon la préfecture.", "Le cortège se disperse vers 20 heures.",
        "Le syndicat promet une nouvelle journée la semaine prochaine.", "Tu serais allé manifester ?"]),
}


def _lieu(nom, secours=None):
    return {"lat": 45.0, "lon": 4.8, "nom": nom.split(",")[0], "genre": "ville"}


def _scenario(nom):
    """Chaîne complète du robot SANS IA (recette d'après le texte seul) : modèle fixe → cohérence → règles sous garde → storyboard."""
    from robot import carte, coherence, gabarits, ia, montage, physique, realisateur
    lieu, ph = SCENARIOS[nom]
    s = {"titre": nom, "lieu": lieu, "phrases": [dict(ecrit=p, voix=p, uid=i, duree=3.6, _pause=0.18) for i, p in enumerate(ph)]}
    rien = lambda *a, **k: None
    with mock.patch.object(ia, "demander_json", side_effect=ia.AucuneIA("hors ligne")), mock.patch.object(carte, "trouver_lieu", _lieu):
        s["animation"] = gabarits.realiser(s, [], rien)
        coherence.corriger(s, rien)
        coherence.garde(s, "règles physiques", lambda: physique.appliquer_storyboard(s["animation"], s, rien), rien)
        debuts, total = montage.debuts_et_total(s["phrases"])
        sb = realisateur.pour_rendu(copy.deepcopy(s["animation"]), s, debuts, [], total, "")
    return s, sb


class TestToutesLesFamilles(unittest.TestCase):
    """Cause n° 3 : chaque correctif était essayé sur la dernière vidéo seulement. Ici, 5 familles à chaque changement."""

    def test_chaque_famille_raconte_son_texte(self):
        from robot import coherence
        for nom in SCENARIOS:
            with self.subTest(nom):
                s, sb = _scenario(nom)
                self.assertEqual(coherence.verifier(s), [], nom)
                self.assertEqual(coherence.examiner(sb, s), [], nom)
                h = coherence.note(s)
                self.assertEqual(h["montres"], h["faits"], nom)

    def test_la_fiche_lit_bien_le_texte(self):
        from robot import coherence
        cles = lambda nom: {f["cle"] for f in coherence.contrat(_scenario(nom)[0])}
        self.assertTrue({"explosion", "feu", "chiffre:3"} <= cles("explosion"))
        self.assertTrue({"choc", "percute:voiture", "renverse", "feu", "chiffre:2"} <= cles("accident"))
        self.assertNotIn("choc", cles("manifestation"))          # « des heurts » ≠ un choc de véhicules
        self.assertIn("chiffre:12", cles("inondation"))


class TestGardeDesCorrections(unittest.TestCase):
    """Causes n° 1 et 2 : une correction qui fait perdre un fait du texte est ANNULÉE (la scène revient à son état d'avant)."""

    def test_correction_qui_retire_le_choc_est_annulee(self):
        from robot import coherence
        s, _ = _scenario("accident")
        avant = copy.deepcopy(s["animation"])
        def casse():
            for sc in s["animation"]["scenes"]:
                sc["actions"] = [a for a in sc.get("actions") or [] if a.get("faire") not in ("heurter", "bruler")]
            return 1
        notes = []
        self.assertEqual(coherence.garde(s, "essai", casse, notes.append), 0)
        self.assertEqual(s["animation"], avant)
        self.assertTrue(any("annulé" in n for n in notes))
        self.assertTrue(s["_conflits"])

    def test_correction_utile_est_gardee(self):
        from robot import coherence
        s, _ = _scenario("accident")
        def utile():
            s["animation"]["scenes"][0]["essai_utile"] = True
            return 1
        self.assertEqual(coherence.garde(s, "essai", utile, lambda *a: None), 1)
        self.assertTrue(s["animation"]["scenes"][0].get("essai_utile"))

    def test_trois_cents_corrections_au_hasard(self):
        """Aucune suite de corrections, même absurde, ne peut faire perdre un fait : la garde les arrête toutes."""
        import random
        from robot import coherence
        hasard = random.Random(29)
        for nom in ("accident", "explosion"):
            s, _ = _scenario(nom)
            depart = set(coherence.verifier(s))
            for _ in range(150):
                def abime():
                    scs = [sc for sc in s["animation"]["scenes"] if sc.get("type") == "3d"] or s["animation"]["scenes"]
                    sc = hasard.choice(scs)
                    acts, objs = sc.get("actions") or [], sc.get("objets") or []
                    geste = hasard.randrange(5)
                    if geste == 0 and acts:
                        acts.pop(hasard.randrange(len(acts)))
                    elif geste == 1 and objs:
                        o = hasard.choice(objs); o["type"] = hasard.choice(["bus", "moto", "camion", "personne"])
                    elif geste == 2:
                        for x in s["animation"]["scenes"]:
                            x["etiquettes"] = []
                    elif geste == 3 and acts:
                        hasard.choice(acts)["phrase"] = hasard.randrange(1, 8)
                    elif geste == 4 and objs:
                        sc["objets"] = [o for o in objs if o is not hasard.choice(objs)]
                    return 1
                coherence.garde(s, "hasard", abime, lambda *a: None)
                self.assertLessEqual(set(coherence.verifier(s)), depart, nom)


class TestVersionsEtTexte(unittest.TestCase):
    """Causes n° 4 et 5 : une version moins fidèle que la précédente, ou un texte refait qui perd un fait, est signalé."""

    def test_faits_perdus_par_un_texte_refait(self):
        from robot import coherence
        vieux = {"phrases": [{"ecrit": "Une voiture percute un camion."}, {"ecrit": "Le camion prend feu."},
                             {"ecrit": "On compte 31 morts."}, {"ecrit": "Et toi ?"}]}
        neuf = {"phrases": [{"ecrit": "Un accident a lieu."}, {"ecrit": "Le camion prend feu."}, {"ecrit": "Et toi ?"}]}
        self.assertEqual(coherence.faits_du_texte(vieux) - coherence.faits_du_texte(neuf), {"le choc", "« 31 morts »"})

    def test_note_baisse_quand_un_fait_disparait(self):
        from robot import coherence
        s, _ = _scenario("accident")
        h1 = coherence.note(s)
        for sc in s["animation"]["scenes"]:
            sc["actions"] = [a for a in sc.get("actions") or [] if a.get("faire") != "heurter"]
        h2 = coherence.note(s)
        self.assertLess(h2["montres"] / h2["faits"], h1["montres"] / h1["faits"])

    def test_le_robot_branche_bien_les_gardes(self):
        """Chaque étape qui modifie la scène passe par la garde (un nouveau correcteur oublié = ce test échoue)."""
        with open(os.path.join(ICI, "..", "robot", "principal.py"), encoding="utf-8") as f:
            src = f.read()
        for appel in ("physique.appliquer_storyboard", "equipe.critique_storyboard", "controle.corriger_anime"):
            for m in re.finditer(re.escape(appel) + r"\(", src):
                ligne = src[src.rfind("\n", 0, m.start()) + 1: m.start()]
                self.assertIn("garde", ligne + src[max(0, m.start() - 160): m.start()], f"{appel} sans garde")


class TestRienDInventeToutSource(unittest.TestCase):
    """Priorité de l'auteur (29/11) : une reconstruction PRÉCISE, des faits RÉELS. Rien d'inventé, tout vérifié dans la presse."""

    ARTICLES = [{"titre": "Egypt tanker crash", "texte": ("A tanker truck overturned on the Ring Road in Giza after a car hit it; "
                 "a huge fire broke out. 31 people were killed and 21 injured, 40 ambulances were sent. ") * 4}]

    def test_evenement_invente_retire(self):
        from robot import coherence
        s, _ = _scenario("accident")
        sc = next(x for x in s["animation"]["scenes"] if x["type"] == "3d" and not x.get("accroche"))
        sc["actions"].append({"objet": sc["objets"][0]["id"], "faire": "exploser", "phrase": 4})   # le texte ne parle d'aucune explosion
        self.assertTrue(coherence.inventions(s))
        self.assertTrue(any("ne le raconte pas" in m for m in coherence.verifier(s)))
        coherence.corriger(s, lambda *a: None)
        self.assertEqual(coherence.inventions(s), [])

    def test_garde_refuse_une_invention(self):
        from robot import coherence
        s, _ = _scenario("manifestation")
        def invente():
            sc = next(x for x in s["animation"]["scenes"] if x["type"] == "3d")
            sc["actions"].append({"objet": sc["objets"][0]["id"], "faire": "exploser", "phrase": 3})
            return 1
        coherence.garde(s, "essai", invente, lambda *a: None)     # réparée (invention retirée) ou annulée : jamais gardée
        self.assertEqual(coherence.inventions(s), [])

    def test_faits_de_gizeh_trouves_dans_la_presse_anglaise(self):
        from robot import coherence
        s = _script()
        _fabriquer(s)
        self.assertEqual(coherence.non_sources(s, self.ARTICLES), [])

    def test_chiffre_faux_repere(self):
        from robot import coherence
        s = _script()
        _fabriquer(s)
        s["phrases"][7]["ecrit"] = s["phrases"][7]["ecrit"].replace("31", "57")
        self.assertTrue(any("57" in q for _, q in coherence.non_sources(s, self.ARTICLES)))

    def test_sans_articles_rien_n_est_juge(self):
        from robot import coherence
        s, _ = _scenario("accident")
        self.assertEqual(coherence.non_sources(s, []), [])


class TestTemoinsVisuels(unittest.TestCase):
    """(29/11) Les vidéos et photos de l'événement (TikTok des médias, vidéos et photos des articles) guident la 3D."""

    OBS = [dict(source="vidéo @bbcnews", moment="nuit", lieu="autoroute", voies=8, terre_plein=True, fumee="noire_epaisse",
                feu="grand", vehicules=[{"type": "citerne", "couleur": "blanc", "etat": "renverse"}, {"type": "citerne", "couleur": "blanc", "etat": "en_feu"}]),
           dict(source="vidéo @aljazeeraenglish", moment="nuit", lieu="autoroute", voies=8, fumee="noire_epaisse", feu="grand",
                vehicules=[{"type": "citerne", "couleur": "blanc", "etat": "renverse"}, {"type": "bus", "couleur": "jaune", "etat": "en_feu"}]),
           dict(source="photo (Reuters)", moment="nuit", lieu="ville", voies=6, fumee="noire_epaisse",
                vehicules=[{"type": "citerne", "couleur": "blanc", "etat": "calcine"}])]

    def test_fusion_ne_garde_que_le_sur(self):
        from robot import temoins
        v = temoins.fusionner(self.OBS)
        self.assertEqual(v["moment"], "nuit")
        self.assertEqual(v["voies"], 8)
        self.assertEqual(v["lieu"], "autoroute")
        self.assertEqual(v["vehicules"]["citerne"]["couleur"], "blanc")
        self.assertIn("renverse", v["vehicules"]["citerne"]["etats"])
        self.assertNotIn("bus", v["vehicules"])                      # vu sur une seule image : écarté
        self.assertIsNone(temoins.fusionner(self.OBS[:1])["moment"])   # une seule image : rien de sûr

    def test_la_scene_prend_les_details_vus_jamais_un_evenement(self):
        from robot import coherence, temoins
        s, _ = _scenario("accident")
        s["_visuel"] = temoins.fusionner(self.OBS + [dict(self.OBS[0], vehicules=[{"type": "camion", "couleur": "rouge", "etat": "renverse"},
                                                                                 {"type": "voiture", "couleur": "bleu", "etat": "intact"}]),
                                                    dict(self.OBS[1], vehicules=[{"type": "camion", "couleur": "rouge"}, {"type": "voiture", "couleur": "bleu"}])])
        actions_avant = [copy.deepcopy(sc.get("actions")) for sc in s["animation"]["scenes"]]
        temoins.appliquer(s, lambda *a: None)
        s3 = [sc for sc in s["animation"]["scenes"] if sc["type"] == "3d"]
        self.assertTrue(all(sc["moment"] == "nuit" and sc.get("fumee_dense") for sc in s3))
        self.assertTrue(any(o.get("couleur") == temoins.COULEURS["rouge"] for sc in s3 for o in sc["objets"] if o["type"] == "camion"))
        self.assertEqual([sc.get("actions") for sc in s["animation"]["scenes"]], actions_avant)   # aucun événement ajouté
        coherence.corriger(s, lambda *a: None)          # les vidéos montrent une CITERNE : le camion en devient une
        self.assertEqual(coherence.verifier(s), [])

    def test_un_fait_vu_compte_comme_source(self):
        from robot import coherence, temoins
        s, _ = _scenario("accident")
        articles = [{"titre": "Accident", "texte": "Un camion et une voiture sur l'A7, 2 blessés graves. " * 10}]
        self.assertTrue(any("feu" in q for _, q in coherence.non_sources(s, articles)))
        s["_visuel"] = temoins.fusionner(self.OBS)
        self.assertFalse(any("feu" in q for _, q in coherence.non_sources(s, articles)))

    def test_videos_d_un_article(self):
        from robot import temoins
        page = ('<meta property="og:video" content="https://cdn.exemple.fr/v/accident.mp4?x=1">'
                '<video src="/media/clip.webm"></video><img src="logo.png">')
        self.assertEqual(temoins.videos_de_page(page, "https://exemple.fr/article"),
                         ["https://cdn.exemple.fr/v/accident.mp4?x=1", "https://exemple.fr/media/clip.webm"])

    def test_pseudo_article_pour_les_ia(self):
        from robot import temoins
        a = temoins.texte_pour_ia(temoins.fusionner(self.OBS))
        self.assertIn("nuit", a["texte"]); self.assertIn("8 voies", a["texte"]); self.assertIn("citerne blanc", a["texte"])
        self.assertIsNone(temoins.texte_pour_ia({}))


class TestTemoinsDetailles(unittest.TestCase):
    """(29/11, l'auteur : « bien plus de 4 images par vidéo » et « retenir bien plus de détails »)."""

    def test_seize_images_reparties_sur_les_plans(self):
        from robot import temoins
        t = temoins._instants(40.0, [3.0, 7.5, 12.0, 20.0, 31.0], 16)
        self.assertGreaterEqual(len(t), 14)
        self.assertLessEqual(len(t), 16)
        self.assertTrue(all(b - a >= 0.59 for a, b in zip(t, t[1:])))
        for milieu in (5.25, 9.75, 16.0, 25.5):                        # le milieu de chaque plan est regardé
            self.assertTrue(any(abs(x - milieu) < 1.3 for x in t))
        self.assertEqual(temoins.IMAGES_PAR_VIDEO, 16)

    def test_aucune_source_oubliee_quand_il_y_a_trop_d_images(self):
        from robot import temoins
        imgs = [("vidéo @bbcnews", f"a{k}") for k in range(100)] + [("vidéo @franceinfo", f"b{k}") for k in range(50)] + \
               [("photo (Reuters)", f"c{k}") for k in range(5)]
        r = temoins._repartir(imgs, 30)
        self.assertEqual(len(r), 30)
        self.assertEqual({s for s, _ in r}, {"vidéo @bbcnews", "vidéo @franceinfo", "photo (Reuters)"})

    def test_details_retenus(self):
        from robot import temoins
        base = dict(moment="nuit", eclairage_public=True, lieu="autoroute", voies=8, glissieres=True, feu="grand",
                    feu_ou="plusieurs_vehicules", flammes_hauteur_m=12, fumee="noire_epaisse", fumee_vers="droite", flaque=True,
                    repere="Ring Road", secours_au_travail="arrosent", phase="pendant",
                    vehicules=[{"type": "citerne", "nombre": 1, "couleur": "blanc", "etat": "renverse", "degats": "arriere",
                                "position": "voie_droite"}, {"type": "ambulance", "nombre": 6, "couleur": "blanc"}])
        v = temoins.fusionner([dict(base, source="a"), dict(base, source="b", flammes_hauteur_m=15),
                               dict(base, source="c", vehicules=[{"type": "ambulance", "nombre": 8}])])
        self.assertEqual(v["vehicules"]["citerne"]["degats"], "arriere")
        self.assertEqual(v["vehicules"]["citerne"]["position"], "voie_droite")
        self.assertEqual(v["vehicules"]["ambulance"]["nombre"], 6)
        self.assertEqual(v["reperes"], ["Ring Road"])
        self.assertIn("pendant", v["phases"])
        r = temoins.resume(v)
        for mot in ("éclairage public", "glissières", "dégâts arriere", "voie droite", "flammes d'environ", "poussée vers la droite",
                    "flaque", "secours qui arrosent", "« Ring Road »", "6 × ambulance"):
            self.assertIn(mot, r)

    def test_la_3d_est_comparee_aux_vraies_videos(self):
        from robot import controle
        with open(os.path.join(ICI, "..", "robot", "controle.py"), encoding="utf-8") as f:
            self.assertIn("RÉFÉRENCE — les vraies vidéos", f.read())
        self.assertTrue(hasattr(controle, "_regarder_anime"))


class TestEvenementPreciseEtReconstitutions(unittest.TestCase):
    """(29/11, l'auteur) seulement les vidéos de l'événement PRÉCIS ; les reconstitutions 3D d'autres rédactions = inspiration."""

    def test_verdict_par_groupe(self):
        from robot import ia, temoins
        rep = {"groupes": [{"n": 1, "meme_evenement": "oui", "genre": "images_reelles", "raison": "même autoroute"},
                           {"n": 2, "meme_evenement": "non", "genre": "images_reelles", "raison": "accident en Inde en 2019"}]}
        groupes = [("vidéo @bbcnews", "Giza tanker fire", ["a.jpg", "b.jpg"]), ("vidéo @cnn", "India crash", ["c.jpg", "d.jpg"]),
                   ("vidéo @skynews", "", ["e.jpg", "f.jpg", "g.jpg", "h.jpg"])]
        with mock.patch.object(ia, "regarder_json", return_value=(rep, "essai")) as m:
            v = temoins.verifier_groupes(groupes, "TITRE : Gizeh", lambda *a: None)
        self.assertEqual(v[0][0], "oui")
        self.assertEqual(v[1][0], "non")
        self.assertEqual(m.call_count, 2)                               # jamais plus de 5 images par regard
        self.assertTrue(all(len(c.args[2]) <= 5 for c in m.call_args_list))

    def test_ia_indisponible_tout_est_ecarte(self):
        from robot import ia, temoins
        with mock.patch.object(ia, "regarder_json", side_effect=ia.AucuneIA("hors ligne")):
            v = temoins.verifier_groupes([("vidéo @x", "", ["a.jpg"])], "TITRE : x", lambda *a: None)
        self.assertEqual(v[0][0], "doute")                              # doute = jamais regardée comme témoin

    def test_source_qui_contredit_toutes_les_autres(self):
        from robot import temoins
        nuit = [dict(source=s, moment="nuit", lieu="autoroute") for s in ("a", "a", "b", "b", "c", "c")]
        intrus = [dict(source="d", moment="jour", lieu="ville"), dict(source="d", moment="jour", lieu="ville")]
        garde = temoins.ecarter_intrus(nuit + intrus, lambda *a: None)
        self.assertEqual({o["source"] for o in garde}, {"a", "b", "c"})

    def test_reconstitution_analysee_plan_par_plan(self):
        from robot import ia, temoins
        rep = {"images": [{"n": 1, "vue": "dessus", "montre": "la citerne roule sur la voie de droite",
                           "objets": [{"type": "citerne", "position": "voie_droite", "action": "roule"}]},
                          {"n": 2, "vue": "dessus", "montre": "la citerne roule sur la voie de droite"},
                          {"n": 3, "vue": "cote", "montre": "une voiture percute l'arrière de la citerne", "effet": "ralenti",
                           "objets": [{"type": "voiture", "action": "percute"}], "etiquette": "IMPACT"}]}
        with mock.patch.object(ia, "regarder_json", return_value=(rep, "essai")):
            ins = temoins.inspirer([("vidéo @bonnequestion.tv", ["1.jpg", "2.jpg", "3.jpg"])], {"titre": "Gizeh"}, lambda *a: None)
        self.assertEqual(len(ins["plans"]), 2)                          # deux images identiques = un seul plan
        a = temoins.inspiration_pour_ia({"inspiration": ins})
        self.assertIn("vue cote : une voiture percute l'arrière de la citerne", a["texte"])
        self.assertIn("sans copier leurs graphismes", a["texte"])
        self.assertEqual(temoins.IMAGES_RECONSTITUTION, 24)

    def test_reconstitutions_jamais_citees(self):
        from robot import buzz, citations
        self.assertIn("bonnequestion.tv", buzz.COMPTES_RECONSTITUTION)
        stock = {"videos": [{"id": "1", "compte": "bonnequestion.tv", "url": "u", "texte": "camion citerne Gizeh incendie autoroute",
                             "reconstitution": True}]}
        sujet = {"titre": "Incendie camion citerne Gizeh autoroute", "videos": [], "mots_cles": ["citerne", "Gizeh"]}
        with mock.patch.object(citations, "lire", return_value=stock), \
                mock.patch("robot.ia.demander_json", return_value=({"garder": [0]}, "essai")):
            self.assertEqual(citations.videos_du_meme_evenement(sujet, lambda *a: None), [])
            self.assertEqual(len(citations.videos_du_meme_evenement(sujet, lambda *a: None, reconstitutions=True)), 1)


class TestCorrectionsR11(unittest.TestCase):
    """Défauts de la r11 (29/11) devenus des règles pour TOUTES les vidéos."""

    def test_nombres_en_lettres(self):
        from robot import coherence
        self.assertEqual(coherence.en_chiffres("Quarante ambulances, quinze blessés, une voiture"), "40 ambulances, 15 blessés, une voiture")

    def test_bilan_contradictoire(self):
        from robot import coherence
        s = {"phrases": [{"ecrit": "Accroche."}, {"ecrit": "Quarante ambulances arrivent, transportant quinze blessés vers les hôpitaux."},
                         {"ecrit": "Le bilan fait état de 21 blessés selon les dernières révisions."}, {"ecrit": "Et toi ?"}]}
        coherence._bilan_sans_contradiction(s, lambda *a: None)
        self.assertEqual(s["phrases"][1]["ecrit"], "Quarante ambulances arrivent, transportant des blessés vers les hôpitaux.")
        self.assertIn("21 blessés", s["phrases"][2]["ecrit"])

    def test_remplissage_retire(self):
        from robot import coherence
        s = {"phrases": [dict(ecrit=t, voix=t) for t in ["Accroche.", "Une colonne de fumée noire obscurcit le ciel nocturne, rappelant un océan d’obsidienne.",
                                                          "Imagine-toi sur l’autoroute, les flammes s’élevant."] + ["Phrase de faits " * 6] * 12 + ["Et toi ?"]]}
        coherence._sans_remplissage(s, lambda *a: None, duree_min=10)
        textes = [p["ecrit"] for p in s["phrases"]]
        self.assertIn("Une colonne de fumée noire obscurcit le ciel nocturne.", textes)
        self.assertFalse(any("Imagine" in t for t in textes))

    def test_bascule_est_un_renversement(self):
        from robot import coherence
        s = {"phrases": [{"ecrit": "Accroche."}, {"ecrit": "Un camion chargé de carburant bascule sur l’autoroute."}, {"ecrit": "Et toi ?"}],
             "animation": {"scenes": [{"type": "3d", "phrases": [1], "objets": [{"id": "citerne", "type": "citerne"}],
                                       "actions": [{"objet": "citerne", "faire": "se_coucher", "phrase": 1}]}]}}
        self.assertEqual(coherence.inventions(s), [])
        self.assertIn("renverse", {f["cle"] for f in coherence.contrat(s)})

    def test_renfort_ecrit_en_lettres(self):
        from robot import coherence
        s = {"phrases": [{"ecrit": "Accroche."}, {"ecrit": "Le feu prend."}, {"ecrit": "Quarante ambulances arrivent sur place."}, {"ecrit": "Et toi ?"}],
             "animation": {"scenes": [{"type": "3d", "phrases": [1, 2], "objets": [{"id": "ambulance", "type": "ambulance", "position": -80}],
                                       "actions": [{"objet": "ambulance", "faire": "avancer", "phrase": 2}]}]}}
        coherence.corriger(s, lambda *a: None)
        sc = s["animation"]["scenes"][0]
        self.assertGreaterEqual(sum(1 for o in sc["objets"] if o["type"] == "ambulance"), 3)
        self.assertIn("40 AMBULANCES", [e["texte"] for e in sc["etiquettes"]])

    def test_camera_sur_celui_qui_agit(self):
        from robot import coherence
        s = {"phrases": [{"ecrit": "Accroche."}, {"ecrit": "Les pompiers maîtrisent le feu tandis qu’un bulldozer retire l’épave."}, {"ecrit": "Et toi ?"}],
             "animation": {"scenes": [{"type": "3d", "phrases": [1], "objets": [{"id": "pompiers", "type": "pompiers"}, {"id": "bulldozer", "type": "bulldozer"}],
                                       "actions": [{"objet": "bulldozer", "faire": "avancer", "phrase": 1}]}]}}
        coherence.corriger(s, lambda *a: None)
        self.assertEqual(s["animation"]["scenes"][0]["suivis"]["1"], "bulldozer")

    def test_orthographe_bonne_suggestion(self):
        from robot.langue import meilleure_suggestion
        self.assertEqual(meilleure_suggestion("arreste", ["arrêté", "arrête", "arrêtes"]), "arrête")


class TestTemoinsNeBloquentJamais(unittest.TestCase):
    """r12 (29/11) : plus d'une heure bloquée sur les témoins visuels. Ils ne doivent JAMAIS retenir la vidéo."""

    def test_ia_saturee_on_arrete_vite(self):
        from robot import ia, temoins
        appels = []
        def rate(*a, **k):
            appels.append(1); raise ia.AucuneIA("saturée")
        imgs = [(f"vidéo {k % 4}", f"{k}.jpg") for k in range(120)]
        with mock.patch.object(ia, "regarder_json", side_effect=rate):
            temoins._ETAT.update(fin=None, rates=0)
            obs = temoins.regarder(imgs, {"titre": "x"}, lambda *a: None)
        self.assertEqual(obs, [])
        self.assertLessEqual(len(appels), 3 + temoins.EN_PARALLELE)      # 24 paquets, mais l'arrêt vient après 3 échecs
        temoins._ETAT.update(fin=None, rates=0)

    def test_budget_de_temps(self):
        import time
        from robot import ia, temoins
        temoins._ETAT.update(fin=time.time() - 1, rates=0)               # budget déjà épuisé
        with mock.patch.object(ia, "regarder_json", side_effect=AssertionError("ne doit pas être appelé")):
            self.assertEqual(temoins.regarder([("v", "a.jpg")], {"titre": "x"}, lambda *a: None), [])
        temoins._ETAT.update(fin=None, rates=0)

    def test_un_regard_ne_depasse_pas_son_delai(self):
        import time
        import urllib.error
        from robot import ia
        def lent(*a, **k):
            time.sleep(0.3)
            raise urllib.error.HTTPError("u", 429, "trop", {}, None)
        with mock.patch.object(ia, "_appel", side_effect=lent), mock.patch.object(ia, "a_cle", return_value=True), \
                mock.patch.object(ia, "modeles", return_value=[f"m{k}" for k in range(20)]), \
                mock.patch.object(ia, "_image_b64", return_value="data:"), mock.patch("time.sleep"):
            t = time.time()
            with self.assertRaises(ia.AucuneIA):
                ia.regarder_json("c", "t", ["a.jpg"], journal=lambda *a: None, delai=4)
            self.assertLess(time.time() - t, 6)


class TestCamionDeCarburant(unittest.TestCase):
    """r12 (29/11, vue par l'auteur dans l'aperçu) : « un camion transportant du carburant » dessiné en petit camion."""

    def _s(self, phrase):
        return {"phrases": [{"ecrit": "Un mur de flammes."}, {"ecrit": phrase}, {"ecrit": "Et toi ?"}],
                "animation": {"scenes": [{"type": "3d", "phrases": [1], "objets": [{"id": "principal", "type": "camion", "couleur": "#8a9099"},
                                                                                   {"id": "bouchon2", "type": "camion"}],
                                          "actions": [{"objet": "principal", "faire": "se_coucher", "phrase": 1}]}]}}

    def test_camion_de_carburant_devient_citerne(self):
        from robot import coherence
        s = self._s("Sur le périphérique de Gizeh, un camion transportant du carburant se renverse.")
        self.assertTrue(coherence.est_citerne(s))
        self.assertIn("le camion est un camion-citerne", coherence.verifier(s))
        coherence.corriger(s, lambda *a: None)
        types = {o["id"]: o["type"] for o in s["animation"]["scenes"][0]["objets"]}
        self.assertEqual(types, {"principal": "citerne", "bouchon2": "camion"})     # la circulation n'est pas touchée
        self.assertEqual(coherence.verifier(s), [])

    def test_titre_ou_videos_disent_citerne(self):
        from robot import coherence
        s = self._s("Un camion se renverse sur l'autoroute.")
        self.assertFalse(coherence.est_citerne(s))
        s["sujet_titre"] = "Camion-citerne en feu à Gizeh"
        self.assertTrue(coherence.est_citerne(s))
        s2 = self._s("Un camion se renverse sur l'autoroute.")
        s2["_visuel"] = {"vehicules": {"citerne": {"vu": 5}}}
        self.assertTrue(coherence.est_citerne(s2))

    def test_un_simple_camion_reste_un_camion(self):
        from robot import coherence
        self.assertFalse(coherence.est_citerne(self._s("Un camion de déménagement percute un pont.")))

    def test_la_garde_refuse_de_remettre_un_petit_camion(self):
        from robot import coherence
        s = self._s("Un camion chargé d'essence bascule.")
        coherence.corriger(s, lambda *a: None)
        def casse():
            s["animation"]["scenes"][0]["objets"][0]["type"] = "camion"
            return 1
        coherence.garde(s, "essai", casse, lambda *a: None)
        self.assertEqual(s["animation"]["scenes"][0]["objets"][0]["type"], "citerne")


class TestCorrectionsR12(unittest.TestCase):
    """Défauts de la r12 (29/11) devenus des règles pour toutes les vidéos."""

    def test_limite_a_la_minute_n_est_pas_du_jour(self):
        from robot import ia
        groq = "rate limit reached on tokens per minute (tpm): limit 6000. please try again in 2.5s. upgrade at console.groq.com/settings/billing"
        gemini = "you exceeded your current quota, please check your plan and billing details. limit: 10. please retry in 41.2s."
        self.assertTrue(ia.limite_minute(groq)); self.assertTrue(ia.limite_minute(gemini))
        self.assertFalse(ia.limite_minute("rate limit reached on requests per day (rpd): limit 1000"))
        ia._MORTS.clear(); ia._SAUTES.clear()
        ia._mort("groq", "m1", 429, groq); ia._mort("gemini", "g1", 429, gemini)
        self.assertEqual((ia._MORTS, ia._SAUTES), (set(), set()))
        ia._mort("groq", "m2", 429, "limit reached on tokens per day (tpd)")
        self.assertIn(("groq", "m2"), ia._MORTS)
        ia._MORTS.clear(); ia._SAUTES.clear()

    def test_milliers_et_statistiques_generales(self):
        from robot import coherence
        self.assertEqual(coherence.en_chiffres("près de 6 000 personnes"), "près de 6000 personnes")
        s = {"phrases": [{"ecrit": "Accroche."}, {"ecrit": "Le bilan est de 31 morts."},
                         {"ecrit": "Près de 6 000 personnes ont perdu la vie sur les routes égyptiennes l’an dernier."}, {"ecrit": "Et toi ?"}],
             "animation": {"scenes": [{"type": "suite", "phrases": [1, 2], "etiquettes": []}]}}
        coherence.corriger(s, lambda *a: None)
        self.assertEqual([e["texte"] for e in s["animation"]["scenes"][0]["etiquettes"]], ["31 MORTS"])

    def test_chiffre_perime_n_est_pas_un_fait_perdu(self):
        from robot import coherence
        vieux = {"phrases": [{"ecrit": "A."}, {"ecrit": "Les ambulances transportent quinze blessés."}, {"ecrit": "Bilan : 21 blessés et 31 morts."}, {"ecrit": "?"}]}
        neuf = {"phrases": [{"ecrit": "A."}, {"ecrit": "Le bilan fait état de 31 morts et 21 blessés."}, {"ecrit": "?"}]}
        self.assertEqual(coherence.faits_du_texte(vieux) - coherence.faits_du_texte(neuf), set())


class TestCorrectionsR13(unittest.TestCase):
    """Défauts de la r13 (29/11, la citerne était enfin la bonne) devenus des règles."""

    def test_quarantaine_et_anglais_sont_des_sources(self):
        from robot import coherence
        s = {"phrases": [{"ecrit": "A."}, {"ecrit": "40 ambulances ont été dépêchées sur place."}, {"ecrit": "?"}]}
        self.assertEqual(coherence.non_sources(s, [{"titre": "x", "texte": "Une quarantaine d'ambulances sont arrivées. " * 20}]), [])
        self.assertEqual(coherence.non_sources(s, [{"titre": "x", "texte": "Forty ambulances rushed to the scene. " * 20}]), [])
        self.assertTrue(coherence.non_sources(s, [{"titre": "x", "texte": "Des ambulances sont arrivées. " * 20}]))

    def test_etiquettes_du_bilan_d_abord(self):
        from robot import realisateur
        e = realisateur.etiquettes_prioritaires(["FLAMMES NOIR", {"texte": "31 MORTS"}, "DEGAGER", {"texte": "21 BLESSÉS"}, "INCENDIE"])
        textes = [x if isinstance(x, str) else x["texte"] for x in e]
        self.assertEqual(textes, ["31 MORTS", "21 BLESSÉS", "FLAMMES NOIR"])

    def test_phrase_ajoutee_a_sa_place(self):
        from robot import controle
        ph = [{"ecrit": f"p{k}"} for k in range(8)]
        self.assertEqual(controle.place_ajout({"apres": 2}, ph), 3)
        self.assertEqual(controle.place_ajout({}, ph), 7)                  # sans indication : avant la question
        self.assertEqual(controle.place_ajout({"apres": 99}, ph), 7)       # jamais après la question
        self.assertEqual(controle.place_ajout({"apres": -5}, ph), 1)       # jamais avant l'accroche

    def test_redite_retiree(self):
        from robot import coherence
        textes = ["Accroche.", "L’impact a déclenché un énorme feu qui a envahi plusieurs véhicules, dont des bus bondés."] + \
                 ["Les pompiers arrivent sur place en quelques minutes.", "Le parquet ouvre une enquête pour homicide.",
                  "Le conducteur reconnaît avoir roulé trop vite.", "Des analyses ADN doivent identifier les victimes.",
                  "La circulation reprend dans la soirée sur le périphérique.", "Le ministère relève son niveau d'alerte.",
                  "Quarante ambulances évacuent les blessés vers les hôpitaux.", "Les témoins décrivent une chaleur insoutenable.",
                  "Un bulldozer dégage la carcasse d'une voiture.", "Le gouverneur se rend sur les lieux du drame."] + \
                 ["Le feu a rapidement envahi plusieurs bus bondés, provoquant la panique.", "Et toi ?"]
        s = {"phrases": [dict(ecrit=t, voix=t) for t in textes]}
        coherence._sans_doublons(s, lambda *a: None, duree_min=5)
        self.assertFalse(any("rapidement envahi" in p["ecrit"] for p in s["phrases"]))
        self.assertEqual(len(s["phrases"]), len(textes) - 1)


from robot import coherence  # noqa: E402


class TestCorrectionsR14(unittest.TestCase):
    """Gizeh r14 (29/11, 90/100, « à vérifier ») : défauts devenus règles pour toutes les vidéos."""

    def test_une_quarantaine_devient_40(self):
        self.assertEqual(coherence.en_chiffres("avec une quarantaine d’ambulances et une dizaine de pompiers, des dizaines de bus"),
                         "avec 40 ambulances et 10 pompiers, des dizaines de bus")

    def test_phrase_sur_la_fumee_remise_avant_la_fin_du_feu(self):
        textes = ["Des flammes géantes embrasent le camion.", "Un camion de carburant se renverse.", "Le feu gagne les bus.",
                  "Les secours interviennent avec des ambulances.", "Un bulldozer dégage les épaves calcinées.",
                  "Le périphérique rouvre progressivement.", "Des images montrent des colonnes de fumée noire.",
                  "Tu serais resté pour aider ?"]
        script = {"phrases": [{"ecrit": t, "voix": t} for t in textes]}
        n = coherence._feu_a_sa_place(script, lambda *a: None)
        self.assertEqual(n, 1)
        dits = [p["ecrit"] for p in script["phrases"]]
        self.assertLess(dits.index("Des images montrent des colonnes de fumée noire."),
                        dits.index("Un bulldozer dégage les épaves calcinées."))
        self.assertEqual(dits[0], textes[0]); self.assertEqual(dits[-1], textes[-1])

    def _scene(self):
        return dict(type="3d", decor="autoroute",
                    objets=[dict(id="c", type="citerne", voie=2, position=0), dict(id="v", type="voiture", voie=2, position=-30),
                            dict(id="p", type="police", voie=1, position=-150)],
                    actions=[dict(objet="v", faire="heurter", cible="c", phrase=1, duree=2.2),
                             dict(objet="c", faire="bruler", phrase=2, duree=1.0),
                             dict(objet="p", faire="avancer", phrase=6, duree=2.2, vers_position=-8)])

    def test_feu_eteint_avant_le_bulldozer_et_police_pres_de_l_epave(self):
        from robot import physique
        sc = self._scene()
        phrases = ["Flammes.", "Une voiture percute la citerne.", "La citerne prend feu.", "31 morts.",
                   "Les secours arrivent.", "Un bulldozer dégage les épaves calcinées.", "Le conducteur est arrêté par la police.",
                   "Et toi ?"]
        physique.appliquer(sc, lambda *a: None, " ".join(phrases), phrases)
        a = {(x["objet"], x["faire"]): x for x in sc["actions"]}
        self.assertEqual(a[("c", "eteindre")]["phrase"], 4)            # éteint AVANT la phrase du bulldozer
        self.assertEqual(a[("p", "avancer")]["vers_position"], -8)     # feu éteint : la police va jusqu'à l'épave

    def test_feu_encore_allume_la_police_reste_a_distance(self):
        from robot import physique
        sc = self._scene()
        sc["actions"][-1]["phrase"] = 3
        phrases = ["Flammes.", "Une voiture percute la citerne.", "La citerne prend feu.", "La police arrive.", "Et toi ?"]
        physique.appliquer(sc, lambda *a: None, " ".join(phrases), phrases)
        p = next(x for x in sc["actions"] if x["objet"] == "p" and x["faire"] == "avancer")
        self.assertLessEqual(p["vers_position"], -16)

    def test_controle_final_corrige_la_voix_meme_sans_correction_3d(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "robot", "principal.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("if not corrige_3d and not fautifs:", src)


class TestCorrectionsR15(unittest.TestCase):
    """Gizeh r15 (29/11, 40/100, 69 min) : défauts devenus règles pour toutes les vidéos."""

    def test_une_partie_du_bilan_n_est_pas_une_contradiction(self):
        textes = ["31 morts.", "Le bilan : 31 morts et 21 blessés.", "4 blessés se trouvent dans un état critique.",
                  "Et toi ?"]
        script = {"phrases": [{"ecrit": t, "voix": t} for t in textes]}
        self.assertEqual(coherence._bilan_sans_contradiction(script, lambda *a: None), 0)
        self.assertIn("21 blessés", script["phrases"][1]["ecrit"])
        self.assertTrue(coherence.partiel("dont 4 blessés graves", len("dont 4 blessés")))
        s2 = {"phrases": [{"ecrit": t, "voix": t} for t in ["a", "21 blessés.", "4 blessés graves.", "Et toi ?"]]}
        self.assertEqual(coherence._bilan_sans_contradiction(s2, lambda *a: None), 0)
        self.assertFalse(coherence.partiel("21 blessés selon les autorités", len("21 blessés")))
        self.assertEqual(coherence.faits_du_texte(script) & {"« 4 blessés »"}, set())

    def test_phrase_essentielle_jamais_retiree(self):
        self.assertFalse(coherence.phrase_essentielle("Le Premier ministre exige des investigations approfondies."))
        self.assertTrue(coherence.phrase_essentielle("Le liquide inflammable s'embrase sur la route."))
        self.assertTrue(coherence.phrase_essentielle("Le bilan est de 31 morts."))

    def test_duree_reelle_pour_retirer_une_phrase(self):
        from robot import controle
        ph = [{"voix": "un deux", "ecrit": "un deux", "duree": 4.0} for _ in range(18)]
        self.assertGreaterEqual(controle._duree_sans(ph, 5), 62)

    def test_voix_refaite_sans_redessiner_a_chaque_essai(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "robot", "controle.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('plafond = 2 if niche else 6', src)          # (20/12) 6 prises, 2 pour les niches
        self.assertIn('l.get("prises", 0) >= plafond', src)

    def test_date_du_jour_donnee_aux_ia(self):
        from robot import ia
        import datetime
        self.assertIn(str(datetime.date.today().year), ia.date_du_jour())


class TestCorrectionsR16(unittest.TestCase):
    """Gizeh r16 (30/11, 75/100, 54 min) : défauts devenus règles pour toutes les vidéos."""

    def test_personnes_qui_perissent_sont_des_morts(self):
        s = {"phrases": [{"ecrit": t, "voix": t} for t in
                         ["a", "31 personnes périssent dans le feu.", "21 blessés sont transportés.", "Et toi ?"]]}
        self.assertTrue({"« 31 morts »", "« 21 blessés »"} <= coherence.faits_du_texte(s))
        s2 = {"phrases": [{"ecrit": t, "voix": t} for t in ["a", "6 personnes attendaient le bus.", "Et toi ?"]]}
        self.assertFalse(any("personnes" in f for f in coherence.faits_du_texte(s2)))

    def test_deux_phrases_collees_separees(self):
        s = {"phrases": [{"ecrit": t, "voix": t} for t in
                         ["a", "40 ambulances arrivent pour les blessés Le ministère élève son alerte.",
                          "Il habite à La Réunion.", "Et toi ?"]]}
        coherence._phrases_collees(s, lambda *a: None)
        self.assertIn("blessés. Le ministère", s["phrases"][1]["ecrit"])
        self.assertEqual(s["phrases"][2]["ecrit"], "Il habite à La Réunion.")

    def test_redite_retiree_puis_faits_ajoutes(self):
        textes = ["Flammes géantes sur la route.", "Un camion-citerne se renverse au Caire.",
                  "Plus de deux douzaines de voitures et de motos ont été réduites en cendres.",
                  "Le brasier atteint plusieurs bus bondés.",
                  "Plus de deux douzaines de voitures et motos sont consumées par les flammes.", "Et toi ?"]
        s = {"phrases": [{"ecrit": t, "voix": t} for t in textes]}
        ajout = lambda script, articles, journal=print: script["phrases"].insert(
            -1, {"ecrit": "Quarante ambulances arrivent sur les lieux du drame.", "voix": "x"})
        with mock.patch("robot.controle.controle_texte_ajout", side_effect=ajout), \
                mock.patch("robot.ecrire.verifier", return_value=None):
            coherence.corriger_texte(s, lambda *a: None, articles=[{"texte": "x" * 400}])
        dits = [p["ecrit"] for p in s["phrases"]]
        self.assertEqual(sum("douzaines" in d for d in dits), 1)
        self.assertIn("Quarante ambulances arrivent sur les lieux du drame.", dits)


class TestCorrectionsR17(unittest.TestCase):
    """Gizeh r17 (30/11, 90/100, 67 min) : défauts devenus règles pour toutes les vidéos."""

    def test_nom_etranger_entendu_autrement_compte_comme_compris(self):
        from robot import voix as V
        t = "Mercredi 25 novembre 2026, la route du Caire à Warraq près de Gizeh brûle."
        bon = [(w, 0, 0) for w in "Mercredi 25 novembre 2026 la route du Caire à Warak près de Guizé brûle".split()]
        faux = [(w, 0, 0) for w in "Mercredi 25 novembre 2026 la route du Caire à la rue près de la plage brûle".split()]
        self.assertGreaterEqual(V.ressemblance(t, bon), V.SEUIL_COMPRIS)
        self.assertLess(V.ressemblance(t, faux), V.SEUIL_COMPRIS)

    def test_epave_calcinee_ne_rallume_pas_le_feu(self):
        textes = ["Flammes.", "Une voiture percute la citerne.", "Le feu embrase la citerne et une voiture.",
                  "31 morts.", "Un bulldozer retire l'épave calcinée d'une voiture.", "Et toi ?"]
        script = {"phrases": [{"ecrit": t, "voix": t} for t in textes],
                  "animation": {"scenes": [
                      {"type": "3d", "phrases": [1, 2, 3, 4],
                       "objets": [{"id": "citerne", "type": "citerne"}, {"id": "v2", "type": "voiture"},
                                  {"id": "bull", "type": "bulldozer"}],
                       "actions": [{"objet": "citerne", "faire": "bruler", "phrase": 2}]},
                      {"type": "question", "phrases": [5]}]}}
        coherence.corriger(script, lambda *a: None)
        feux = [a for a in script["animation"]["scenes"][0]["actions"] if a["objet"] == "v2" and a["faire"] == "bruler"]
        self.assertTrue(feux)
        self.assertTrue(all(a["phrase"] == 2 for a in feux))

    def test_circulation_progressivement_retablie_eteint_le_feu(self):
        from robot import physique
        self.assertTrue(re.search(physique.EXTINCTION, "la circulation est progressivement rétablie."))

    def test_ia_ne_change_pas_un_nom_non_demande(self):
        from robot import prononciation as P
        reponse = {"mots": [{"mot": "Gizeh", "dire": "Jizé"}, {"mot": "Warraq", "dire": "Warak"}]}
        with mock.patch("robot.ia.demander_json", return_value=(reponse, "x")):
            trouves = P.preparer_etrangers(["La route à Warraq près de Gizeh."], journal=lambda *a: None)
        self.assertNotIn("Gizeh", trouves)


class TestCorrectionsR18(unittest.TestCase):
    """Gizeh r18 (30/11, 100/100, 30 min) : une phrase-fleuve de 4 phrases collées, sans point ni majuscule."""

    def test_phrase_fleuve_decoupee(self):
        fleuve = ("le ministère de la Santé a levé son niveau d'alerte à l'état d'urgence le procureur général a ouvert une "
                  "instruction judiciaire des analyses ADN sont en cours pour identifier les victimes Le bilan grimpe à 31 morts, "
                  "21 blessés.")
        normales = ["La police a arrêté le conducteur qui a fui après avoir percuté le camion sur la route du Caire.",
                    "Plus de deux douzaines de voitures et motos sont consumées par le feu qui a tout ravagé."]
        s = {"phrases": [{"ecrit": t, "voix": t} for t in ["Accroche.", fleuve] + normales + ["Et toi ?"]]}
        coherence._phrases_collees(s, lambda *a: None)
        coherence.decouper(s, lambda *a: None)
        dits = [p["ecrit"] for p in s["phrases"]]
        self.assertIn("Le ministère de la Santé a levé son niveau d'alerte à l'état d'urgence.", dits)
        self.assertIn("Des analyses ADN sont en cours pour identifier les victimes.", dits)
        self.assertIn("Le bilan grimpe à 31 morts, 21 blessés.", dits)
        for t in normales:
            self.assertIn(t, dits)                             # une phrase normale n'est jamais coupée
        self.assertTrue(all(d[0].isupper() for d in dits))

    def test_decouper_appele_a_la_fin_du_texte(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "robot", "principal.py"), encoding="utf-8") as fh:
            self.assertIn("coherence.decouper(script, journal)", fh.read())


class TestSeismeLosAngeles(unittest.TestCase):
    """Séisme de magnitude 5 à Los Angeles (30/11) : « pas de gros dégât », seulement une cheminée effondrée."""

    def _script(self, textes):
        return {"phrases": [{"ecrit": t, "voix": t} for t in textes]}

    def test_pas_d_immeuble_effondre_ni_de_fuite_inventes(self):
        from robot import gabarits
        s = self._script(["9h30, la terre gronde.", "Los Angeles tremble sous un séisme de magnitude cinq.",
                          "Une cheminée s'est effondrée à Manhattan Beach.",
                          "Les pompiers ne rapportent pas de blessé ni de gros dégât.", "Et toi ?"])
        f = {"type": "seisme", "acteurs": [], "deroule": []}
        gabarits._naturel(f, s)
        actions = {d["action"] for d in f["deroule"]}
        self.assertIn("trembler", actions)
        self.assertNotIn("effondrer", actions)
        self.assertNotIn("fuir", actions)

    def test_immeuble_effondre_quand_c_est_dit(self):
        from robot import gabarits
        s = self._script(["Accroche.", "Un séisme de magnitude 7 frappe la ville.", "Un immeuble de dix étages s'est effondré.",
                          "Les habitants ont fui dans la rue.", "Et toi ?"])
        f = {"type": "seisme", "acteurs": [], "deroule": []}
        gabarits._naturel(f, s)
        actions = {d["action"] for d in f["deroule"]}
        self.assertTrue({"trembler", "effondrer", "fuir"} <= actions)

    def test_magnitude_avant_le_chiffre(self):
        from robot import gabarits, realisateur
        self.assertEqual(gabarits.chiffre_et_unite("5", "magnitude"), "magnitude 5")
        self.assertEqual(gabarits.chiffre_et_unite("31", "morts"), "31 morts")
        self.assertEqual(realisateur._ordre_unite("4,5 MAGNITUDE"), "MAGNITUDE 4,5")
        self.assertEqual(realisateur._ordre_unite("21 BLESSÉS"), "21 BLESSÉS")


class TestSeismeLosAngelesFini(unittest.TestCase):
    """Vidéo finie du séisme de LA (30/11, 50/100) : feu de raffinerie jamais montré, avion Delta qui roulait en ville."""

    def test_feu_raconte_pendant_un_seisme_montre(self):
        from robot import gabarits
        s = {"phrases": [{"ecrit": t, "voix": t} for t in [
            "9h30, la terre gronde.", "Los Angeles tremble sous un séisme de magnitude cinq.",
            "Une raffinerie du groupe Chevron a craché des flammes.", "Pas de gros dégât.", "Et toi ?"]]}
        f = {"type": "seisme", "acteurs": [], "deroule": []}
        gabarits._naturel(f, s)
        site = next(a for a in f["acteurs"] if a["id"] == "site_en_feu")
        self.assertEqual(site["type"], "entrepot")
        self.assertIn(dict(phrase=2, qui="site_en_feu", action="bruler"), f["deroule"])

    def test_pas_de_feu_invente(self):
        from robot import gabarits
        s = {"phrases": [{"ecrit": t, "voix": t} for t in [
            "Accroche.", "Un séisme frappe la ville.", "Aucun incendie n'a été signalé.", "Et toi ?"]]}
        f = {"type": "seisme", "acteurs": [], "deroule": []}
        gabarits._naturel(f, s)
        self.assertFalse(any(d["action"] == "bruler" for d in f["deroule"]))

    def test_avion_hors_aeroport_en_vol(self):
        from robot import physique
        sc = {"type": "3d", "decor": "ville", "objets": [{"id": "avion_delta", "type": "avion"}],
              "actions": [{"objet": "avion_delta", "faire": "avancer", "phrase": 4, "duree": 2.2, "vers_position": 0}]}
        physique.appliquer(sc, journal=lambda *a: None)
        self.assertGreaterEqual(sc["objets"][0]["altitude"], 60)
        self.assertEqual(sc["actions"][0]["faire"], "voler")
        sc3 = {"type": "3d", "decor": "ville", "objets": [{"id": "avion", "type": "avion", "altitude": 60}],
               "actions": [{"objet": "avion", "faire": "voler", "phrase": 3, "vers_position": -20}]}
        physique.appliquer(sc3, journal=lambda *a: None)
        self.assertGreaterEqual(sc3["actions"][0]["altitude"], 60)        # r2 : jamais posé dans la rue
        sc2 = {"type": "3d", "decor": "aeroport", "objets": [{"id": "a", "type": "avion"}],
               "actions": [{"objet": "a", "faire": "avancer", "phrase": 1, "vers_position": 0}]}
        physique.appliquer(sc2, journal=lambda *a: None)
        self.assertEqual(sc2["actions"][0]["faire"], "avancer")           # sur la piste, il roule


class TestSeismeLosAngelesR1(unittest.TestCase):
    def test_jour_en_majuscule_ouvre_une_phrase(self):
        t = "5,0 sur l'échelle de Richter au milieu de la matinée Samedi à 9h30, la côte californienne subit une secousse."
        s = {"phrases": [{"ecrit": x, "voix": x} for x in ["Accroche.", t, "Et toi ?"]]}
        coherence._phrases_collees(s, lambda *a: None)
        self.assertIn("matinée. Samedi à 9h30", s["phrases"][1]["ecrit"])

    def test_virgule_decimale(self):
        t = "À 10h30, une réplique de magnitude 3.8 surprend les habitants, puis 4.5, et 6.000 personnes l'ont ressentie."
        s = {"phrases": [{"ecrit": t, "voix": t}]}
        coherence.decimales_francaises(s, lambda *a: None)
        e = s["phrases"][0]["ecrit"]
        self.assertIn("magnitude 3,8", e)
        self.assertIn("puis 4,5", e)
        self.assertIn("6.000 personnes", e)
        self.assertIn("10h30", e)


class TestSeismeLosAngelesTexte(unittest.TestCase):
    def test_phrase_collee_par_une_majuscule_separee_a_la_fin(self):
        t = ("12h30, les pompiers de Los Angeles ne rapportent pas de blessé ni de gros dégât La maire Karen Bass assure "
             "que tout fonctionne normalement dans la ville.")
        s = {"phrases": [{"ecrit": x, "voix": x} for x in ["Accroche.", t, "Et toi ?"]]}
        coherence.decouper(s, lambda *a: None)              # sans _phrases_collees avant : decouper s'en charge
        dits = [p["ecrit"] for p in s["phrases"]]
        self.assertIn("La maire Karen Bass assure que tout fonctionne normalement dans la ville.", dits)
