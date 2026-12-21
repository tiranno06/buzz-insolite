"""Tests du robot (aucun appel réseau ni IA) : python -m unittest discover -s tests"""
import datetime
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
TMP = tempfile.mkdtemp()
os.environ.update(ROBOT_DOCS=os.path.join(TMP, "docs"), ROBOT_SORTIE=os.path.join(TMP, "sortie"), ROBOT_CACHE=os.path.join(TMP, "cache"))
shutil.copytree(os.path.join(RACINE, "docs"), os.environ["ROBOT_DOCS"])

from robot import buzz, commande, ecrire, publication_auto, voix  # noqa: E402
from robot.commun import PARIS, lire, reglages  # noqa: E402
import robot.commun as _commun  # noqa: E402


def reglages_actualite():
    """(12/12) La chaîne est passée à ses niches : les tests de l'ACTUALITÉ (buzz, séries, reprises) gardent les réglages
    d'avant (réglages par défaut du code), quel que soit le fichier reglages.json du site."""
    vrai = _commun.lire
    return mock.patch.object(_commun, "lire", lambda nom: {} if nom == "reglages.json" else vrai(nom))


class TestCalage(unittest.TestCase):
    def test_nombre_en_chiffres(self):
        aff = voix.mots_affiches("378 jours, sans sortir.")
        ent = [("Trois", 0.0, 0.2), ("cent", 0.2, 0.4), ("soixante-dix-huit", 0.4, 1.0), ("jours,", 1.0, 1.3),
               ("sans", 1.4, 1.6), ("sortir.", 1.6, 2.0)]
        t = voix.caler(aff, ent, 2.0)
        self.assertAlmostEqual(t[0][0], 0.0); self.assertAlmostEqual(t[0][1], 1.0)
        self.assertAlmostEqual(t[1][0], 1.0); self.assertAlmostEqual(t[3][1], 2.0)

    def test_ponctuation_collee(self):
        self.assertEqual(voix.mots_affiches("Et James : quatre ?"), ["Et", "James :", "quatre ?"])

    def test_mot_absent(self):
        t = voix.caler(["un", "deux", "trois"], [("un", 0, 0.3), ("trois", 0.6, 0.9)], 1.0)
        self.assertTrue(t[0][1] <= t[1][0] <= t[2][0])


class TestBuzz(unittest.TestCase):
    B = {"vues_min": 500000, "jaime_min": 10000, "commentaires_min": 1000, "heures": 72}

    def video(self, **k):
        v = dict(id="1", compte="a", url="", vues=600000, jaime=20000, commentaires=2000, partages=0, date=time.time() - 3600, texte="")
        v.update(k); return v

    def test_seuils(self):
        ok = buzz.virales([self.video(), self.video(vues=400000), self.video(commentaires=50),
                           self.video(date=time.time() - 100 * 3600)], self.B)
        self.assertEqual(len(ok), 1)

    def test_score_plusieurs_comptes(self):
        un = {"videos": [self.video()], "insolite": 5}
        deux = {"videos": [self.video(), self.video(compte="b")], "insolite": 5}
        self.assertGreater(buzz.score(deux), 2 * buzz.score(un))

    def test_identifiant_stable(self):
        self.assertEqual(buzz.identifiant("Tempête : rafales record !"), buzz.identifiant("rafales record tempête"))

    def test_doublons_fusionnes(self):
        S = [{"id": "a", "titre": "Policier vole vélo à cycliste à Toulouse", "score": 79, "statut": "nouveau",
              "videos": [{"id": "1", "vues": 10, "jaime": 1, "commentaires": 1}]},
             {"id": "b", "titre": "Policier vole vélo cycliste Toulouse : vidéo choque", "score": 76, "statut": "utilise",
              "videos": [{"id": "2", "vues": 20, "jaime": 2, "commentaires": 2}]},
             {"id": "c", "titre": "Macron inaugure une ligne Airbus à Toulouse", "score": 50, "statut": "nouveau", "videos": []}]
        out = buzz.sans_doublons(S)
        self.assertEqual(len(out), 2); self.assertEqual(out[0]["vues"], 30)
        self.assertEqual(out[0]["statut"], "utilise")                  # déjà traité sous l'autre titre : pas refait

    def test_meme_video_meme_sujet(self):
        S = [{"id": "a", "titre": "Nvidia dépasse 5 000 milliards", "score": 9, "vu_le": "2026-12-03T08:00:00",
              "videos": [{"id": "v1", "vues": 5}]},
             {"id": "b", "titre": "Le géant des puces bat un record en Bourse", "score": 20, "vu_le": "2026-12-04T08:00:00",
              "videos": [{"id": "v1", "vues": 5}, {"id": "v2", "vues": 7}]}]
        out = buzz.sans_doublons(S)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["titre"], "Nvidia dépasse 5 000 milliards")     # le titre déjà affiché reste
        self.assertIn("b", out[0]["alias"]); self.assertEqual(out[0]["vues"], 12)

    def test_doublons_relus_par_ia(self):
        S = [{"id": "a", "titre": "Nvidia : record en Bourse", "score": 9, "statut": "nouveau", "vu_le": "2026-12-03", "videos": []},
             {"id": "b", "titre": "Le géant des puces vaut 5 000 milliards", "score": 20, "statut": "nouveau", "vu_le": "2026-12-04", "videos": []},
             {"id": "c", "titre": "Séisme au Japon", "score": 5, "statut": "nouveau", "videos": []}]
        with mock.patch.object(buzz.ia, "demander_json", return_value=({"groupes": [["b", "a"], ["c"]]}, "essai")):
            out = buzz.doublons_par_ia(S, journal=lambda *a: None)
        self.assertEqual([s["id"] for s in out], ["a", "c"]); self.assertEqual(out[0]["score"], 20)

    def test_sujet_deja_connu_garde_son_titre(self):
        anciens = [{"id": "a", "titre": "Ancien titre", "statut": "nouveau", "score": 1, "vu_le": "x",
                    "alias": ["z"], "derniere_vue": time.time(), "videos": []}]
        out = buzz.fusionner(anciens, [{"id": "z", "titre": "Autre titre", "score": 5, "videos": []},
                                       {"id": "a", "titre": "Encore un", "score": 3, "videos": []}])
        self.assertEqual(len(out), 1); self.assertEqual(out[0]["titre"], "Ancien titre")

    def test_un_releve_par_jour(self):
        import datetime
        h = lambda s: datetime.datetime.fromisoformat(s)
        self.assertFalse(buzz.releve_du_jour_a_faire("2026-12-03T06:05:00", h("2026-12-04T05:47:00")))   # avant 6 h
        self.assertTrue(buzz.releve_du_jour_a_faire("2026-12-03T06:05:00", h("2026-12-04T06:47:00")))
        self.assertFalse(buzz.releve_du_jour_a_faire("2026-12-04T06:02:00", h("2026-12-04T06:47:00")))  # déjà fait

    def test_statut_garde(self):
        anciens = [{"id": "x", "statut": "utilise", "score": 1, "derniere_vue": time.time()}]
        nouveaux = [{"id": "x", "score": 5, "titre": "t"}]
        self.assertEqual(buzz.fusionner(anciens, nouveaux)[0]["statut"], "utilise")


class TestTextes(unittest.TestCase):
    def test_hashtags(self):
        with reglages_actualite():
            R = reglages()
        h = ecrire.hashtags({"hashtags": ["NASA", "mars planète"]}, {"hashtags_viraux": ["fyp", "espace"], "hashtags": []}, R)
        self.assertEqual(h[:3], ["#nasa", "#marsplanète", "#espace"])
        self.assertIn("#insolite", h)
        self.assertLessEqual(len(h), R["hashtags"]["nombre"])

    def test_reponse_en_liste(self):
        """Bug du 25/11 : l'IA répondait par une liste et le contrôle des images plantait."""
        from robot import ia
        self.assertEqual(ia._objet([{"n": 1}])["images"], [{"n": 1}])
        self.assertEqual(ia._objet({"images": []}), {"images": []})

    def test_json_entoure(self):
        from robot import ia
        self.assertEqual(ia.lire_json('Voici : ```json\n{"a": {"b": 1}}\n``` voilà'), {"a": {"b": 1}})


class TestPublication(unittest.TestCase):
    def test_creneaux(self):
        now = datetime.datetime(2026, 11, 24, 13, 0, tzinfo=PARIS)
        self.assertEqual(publication_auto.creneaux_dus(["12:30", "19:00"], [], now), ["12:30"])
        self.assertEqual(publication_auto.creneaux_dus(["12:30"], ["12:30"], now), [])
        self.assertEqual(publication_auto.creneaux_dus(["08:00"], [], now), [])      # plus de 3 h : trop tard

    def test_ordre_de_coche(self):
        f = {"videos": [{"id": "a", "statut": "a_publier", "coche_le": "2026-11-24T10:00"},
                        {"id": "b", "statut": "a_publier", "coche_le": "2026-11-24T09:00"},
                        {"id": "c", "statut": "a_publier", "coche_le": "2026-11-24T08:00", "essai": True}]}
        self.assertEqual(publication_auto.prochaine(f)["id"], "b")

    def test_reglages_bornes(self):
        commande.appliquer_reglages({"buzz": {"vues_min": -5, "comptes": "@brut, hugodecrypte"}, "video": {"vitesse": 5},
                                     "publication": {"heures": ["12:30", "nimp"], "mode": "auto"}})
        R = reglages()
        self.assertEqual(R["buzz"]["vues_min"], 0); self.assertEqual(R["buzz"]["comptes"], ["brut", "hugodecrypte"])
        self.assertEqual(R["video"]["vitesse"], 1.1); self.assertEqual(R["publication"]["heures"], ["12:30"])


class TestNouveautes(unittest.TestCase):
    def test_bruitages(self):
        from robot import sons
        ph = [{"ecran": "TITRE"}, {"ecran": "378 JOURS", "media": None}, {"ecran": "", "media": {"type": "video"}},
              {"ecran": "3… 2… 1…"}, {"ecran": "", "reponse": "faux"}]
        b = sons.bruitages(ph, [0, 2, 4, 6, 8])
        noms = [x[0] for x in b]
        self.assertNotIn("woosh.wav", noms)                                    # coupé par défaut (choix de l'auteur)
        self.assertIn("woosh.wav", [x[0] for x in sons.bruitages(ph, [0, 2, 4, 6, 8], transitions=True)])
        self.assertEqual(noms.count("dun_dun.wav"), 1)
        self.assertIn("ding.wav", noms)

    def test_images_pertinentes(self):
        from robot import images
        self.assertTrue(images.pertinent("rapper microphone stage", "microphone, music, singer"))
        self.assertFalse(images.pertinent("rapper microphone stage", "thistle, flower, insect"))
        self.assertFalse(images.pertinent("angry face", "emoji, green screen, angry"))

    def test_musique_existe(self):
        from robot import sons
        for h in sons.HUMEURS:
            self.assertTrue(sons.musique(h), h)

    def test_carte_point_dans_pays(self):
        from robot import carte
        carre = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertTrue(carte._dedans(5, 5, carre)); self.assertFalse(carte._dedans(15, 5, carre))
        self.assertGreater(carte._merc(60), carte._merc(40))

    def test_carte_secours_ia(self):
        from robot import carte
        carte._photon = carte._nominatim = lambda lieu: (_ for _ in ()).throw(OSError("hors ligne"))
        r = carte.trouver_lieu("Lieu imaginaire de test", [48.6, -2.0])
        self.assertEqual((r["lat"], r["lon"], r["genre"]), (48.6, -2.0, "ia"))

    def test_stats(self):
        from robot import stats
        now = datetime.datetime(2026, 12, 10, 12, 0, tzinfo=PARIS)
        vids = []
        for i, (h, vues) in enumerate([(12, 1000), (12, 3000), (19, 9000), (19, 7000), (8, 500)]):
            vids.append({"id": str(i), "titre": f"v{i}", "statut": "publiee", "format": "vrai_faux" if vues > 5000 else "buzz",
                         "hashtags": ["#insolite"], "publiee_le": datetime.datetime(2026, 12, 1, h, 0, tzinfo=PARIS).isoformat(),
                         "stats": {"vues": vues, "jaime": 1, "commentaires": 1, "partages": 0}})
        S = stats.analyser(vids, now)
        self.assertEqual(S["meilleures_heures"], ["12:00", "19:00"])
        self.assertEqual(S["formats"][0]["nom"], "vrai_faux")
        tiktok = [{"id": "99", "date": datetime.datetime(2026, 12, 1, 19, 5, tzinfo=PARIS).timestamp(), "texte": "fausse base martienne #insolite"}]
        nos = [{"id": "a", "statut": "publiee", "publiee_le": datetime.datetime(2026, 12, 1, 19, 0, tzinfo=PARIS).isoformat(),
                "description": "Ils ont vécu dans une fausse base martienne", "hashtags": ["#insolite"]}]
        self.assertEqual(stats.rapprocher(nos, tiktok)["a"]["id"], "99")

    def test_format_auto(self):
        with reglages_actualite():
            R = reglages()
        dimanche = datetime.datetime(2026, 11, 29, 16, 20, tzinfo=PARIS)
        self.assertEqual(publication_auto.format_auto(R, dimanche, "16:15"), "semaine")
        # (la rotation compte les créations réelles de garde.json : le résultat dépend des données du jour)
        self.assertIn(publication_auto.format_auto(R, dimanche, "07:15"), ("buzz", "vrai_faux", "chiffre", "region"))


class TestControleQualite(unittest.TestCase):
    def script(self, n=14, mots=16):
        ph = [dict(voix=" ".join(["mot"] * mots) + ".", ecrit=" ".join(["mot"] * mots) + f" {k}.", ecran="", image="x")
              for k in range(n)]
        ph[-1]["ecrit"] += " Et toi ?"; ph[0]["voix"] = "Accroche courte et choc."
        return {"phrases": ph}

    def test_nombres_en_lettres(self):
        from robot.nombres import dire_les_nombres, en_lettres
        self.assertEqual(en_lettres(378), "trois cent soixante-dix-huit")
        self.assertEqual(en_lettres(2027), "deux mille vingt-sept")
        self.assertEqual(en_lettres(80), "quatre-vingts")
        self.assertEqual(dire_les_nombres("16 000 km"), "seize mille kilomètres")

    def test_regles_texte(self):
        from robot import controle
        s = self.script()
        self.assertEqual(controle.regles_texte(s), [])
        s["phrases"][3]["voix"] = "Il y a 378 jours."; s["phrases"][4]["ecran"] = "UN TITRE BEAUCOUP TROP LONG POUR L'ÉCRAN"
        pb = controle.regles_texte(s)
        controle.corriger_sans_ia(s, pb)
        self.assertEqual(s["phrases"][3]["voix"], "Il y a trois cent soixante-dix-huit jours.")
        self.assertLessEqual(len(s["phrases"][4]["ecran"]), 24)
        self.assertTrue(any(i is None for i, _, _ in controle.regles_texte(self.script(n=6))))   # trop court

    def test_note(self):
        from robot import controle
        B = controle.Bulletin()
        B.ouvrir("images", "hors sujet", 2); B.ouvrir("images", "toujours hors sujet", 2)   # même passage : un 2e essai
        self.assertEqual(len(B.ouverts()), 1); self.assertEqual(B.ouverts()[0]["essais"], 2)
        self.assertEqual(B.note(), 90)
        B.fermer("images", 2, "écran de texte")
        self.assertEqual(B.note(), 100); self.assertEqual(B.resume()["graves_restants"], 0)
        B.saute("regard de l'IA")
        self.assertEqual(B.resume()["graves_restants"], 1)                                 # contrôle non fait : pas publiée seule

    def test_solutions_garanties(self):
        from robot import controle
        s = {"phrases": [dict(voix="Accroche.", ecrit="Accroche.", ecran="", image="x"),
                         dict(voix="un, " * 20 + "deux trois quatre cinq six sept huit neuf dix onze douze treize.",
                              ecrit="un, " * 20 + "deux trois quatre cinq six sept huit neuf dix onze douze treize.", ecran="", image="x"),
                         dict(voix="Fin.", ecrit="Fin.", ecran="", image="x")]}
        pb = [(1, "phrase trop longue (plus de 32 mots)", False), (2, "la dernière phrase n'est pas une question au spectateur", False)]
        controle.solutions_garanties(s, pb)
        self.assertTrue(s["phrases"][-1]["ecrit"].endswith("?") or "?" in s["phrases"][-1]["ecrit"])
        self.assertEqual(len(s["phrases"]), 5)                                              # coupée en deux + question ajoutée

    def test_jamais_une_video_sans_images(self):
        """Cas de la vidéo des étoiles du 24/11 : toutes les recherches échouent. Les écrans gardent une vraie image (prise
        sur un autre écran, à un autre moment) au lieu de devenir des écrans de texte."""
        from robot import controle
        video = dict(type="video", chemin="x.mp4", debut=0, duree=40, id="yt-A-0", credit="c")
        s = {"titre": "Étoiles", "phrases": [dict(ecrit=f"phrase {k}", image="stars", entite="") for k in range(6)]}
        s["phrases"][0]["media"] = video
        s["phrases"][0]["_valide"] = True                                                # validée par l'IA des images
        garde = (controle.images.trouver, controle.images.videos_du_sujet)
        controle.images.trouver = lambda *a, **k: None
        controle.images.videos_du_sujet = lambda *a, **k: []
        try:
            for i in range(1, 5):
                controle.nouvelle_image(s, i, TMP, set(), lambda *a: None)
        finally:
            controle.images.trouver, controle.images.videos_du_sujet = garde
        self.assertTrue(all(p.get("media") for p in s["phrases"][:5]))
        self.assertEqual(len({p["media"]["id"] for p in s["phrases"][:5]}), 5)          # chacun son passage
        self.assertEqual(controle.part_illustree(s), (5, 5))

    def test_titres_de_presse_ne_comptent_pas(self):
        """Demande de l'auteur du 24/11 : un titre de journal n'est pas une vraie image, et n'est jamais recopié ailleurs."""
        from robot import controle
        presse = dict(type="photo", chemin="p.png", id="presse-x", presse=True)
        s = {"phrases": [dict(media=presse, _valide=True), dict(media=None), dict(media=None)]}
        self.assertEqual(controle.part_illustree(s), (0, 2))
        self.assertIsNone(controle._image_deja_bonne(s, 1))

    def test_tri_des_mots(self):
        from robot import images
        self.assertEqual(images._mots_sujet("CAN 2025 : Sénégal vainqueur, you can't, the"), {"sénégal", "vainqueur"})

    def test_peu_d_images_jamais_100(self):
        from robot import controle
        s = {"phrases": [dict(ecrit=f"p{k}", media=None) for k in range(8)]}
        B = controle.Bulletin()
        garde = controle.juger_images; controle.juger_images = lambda *a, **k: {}
        try:
            controle.controle_images(s, TMP, B, lambda *a: None, set(), "Sujet")
        finally:
            controle.juger_images = garde
        r = B.resume()
        self.assertLess(r["note"], 100); self.assertTrue(r["graves_restants"])            # « à vérifier », jamais publiée seule

    def test_image_noire(self):
        from robot import controle
        from PIL import Image
        noir = os.path.join(TMP, "noir.jpg"); Image.new("RGB", (64, 64), (3, 3, 3)).save(noir)
        self.assertLess(controle.mesures_image(noir)[0], 20)

    def test_avant_publication(self):
        from robot import controle
        v = {"duree": 70, "description": "ok", "hashtags": ["#a", "#b", "#c"], "url": "file:///x", "controles": {"graves_restants": 1}}
        pb = controle.avant_publication(v, {"publication": {"compte": "buzz.insolite"}})
        self.assertTrue(any("grave" in p for p in pb)); self.assertTrue(any("adresse" in p for p in pb))
        self.assertFalse(any("grave" in p for p in controle.avant_publication(v, {"publication": {"compte": "x"}}, forcer=True)))

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
    def test_image_d_une_video_trop_courte(self):
        from robot import controle
        f = os.path.join(TMP, "court.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x240:d=1", f], check=True)
        img = controle._image_de({"type": "video", "chemin": f, "debut": 5}, TMP, "court.jpg")    # 5 s demandées sur 1 s
        self.assertTrue(os.path.getsize(img) > 0)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
    def test_ecran_noir_detecte(self):
        from robot import controle
        f = os.path.join(TMP, "noir.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x240:d=2", "-f", "lavfi",
                        "-i", "color=c=black:s=320x240:d=2", "-filter_complex", "[0][1]concat=n=2:v=1", f], check=True)
        self.assertEqual(controle.ecrans_noirs(f, [0, 2]), {1})


class TestAnalyseDesErreurs(unittest.TestCase):
    def test_journal_garde_les_erreurs(self):
        from robot import commun
        commun.noter("⚠️ « Sujet » abandonné : essai", "erreur")
        commun.ecrire("journal.json", {"evenements": []})          # comme un retour à la version en ligne
        commun.rejouer_journal()
        self.assertIn("abandonné", lire("journal.json")["evenements"][0]["texte"])
        commun.A_ENVOYER.clear()

    def test_verification_seulement_phrases_nouvelles(self):
        from robot import ia
        vu = {}
        def fausse_ia(consigne, texte, **k):
            vu["texte"] = texte
            return {"problemes": [{"phrase": 0, "correction": ""}, {"phrase": 2, "correction": "Il y a 3 chats."}]}, "test:modele"
        garde, ia.demander_json = ia.demander_json, fausse_ia
        try:
            s = {"phrases": [dict(voix="a", ecrit="Accroche."), dict(voix="b", ecrit="Fait vérifié."),
                             dict(voix="c", ecrit="Nouvelle phrase."), dict(voix="d", ecrit="Question ?")]}
            ecrire.verifier(s, [], seulement=[2])
        finally:
            ia.demander_json = garde
        self.assertIn("[À JUGER] Nouvelle", vu["texte"]); self.assertNotIn("[À JUGER] Accroche", vu["texte"])
        self.assertEqual(len(s["phrases"]), 4)                                  # la phrase 0 (non jugée) reste
        self.assertEqual(s["phrases"][2]["voix"], "Il y a trois chats.")        # corrigée, nombres en lettres

    def test_modele_retire_oublie(self):
        from robot import ia
        ia._mort("groq", "vieux-modele", 404, '{"message": "The model does not exist"}')
        self.assertIn(("groq", "vieux-modele"), ia._MORTS)


class TestJamaisAbandonnee(unittest.TestCase):
    def test_reprise_sur_le_meme_sujet(self):
        from robot import principal
        appels = []
        def fausse_fabrique(s, R, n, total, journal, format_, secours=False, etat=None, attendre=None):
            appels.append(secours)
            if len(appels) < 3:
                raise RuntimeError("panne passagère")
            return dict(id="v1", titre="t", duree=70, ecrans_illustres=5, statut="nouvelle")
        garde, principal.fabriquer = principal.fabriquer, fausse_fabrique
        dort, principal.time.sleep = principal.time.sleep, lambda s: None
        try:
            faites = principal.creer(1, libre="Un sujet libre")
        finally:
            principal.fabriquer = garde; principal.time.sleep = dort
        self.assertEqual(len(faites), 1); self.assertEqual(appels, [False, False, False])   # même sujet, 3e essai réussi
        self.assertEqual(lire("file.json")["videos"][0]["id"], "v1")                        # et sur le site

    def test_etape_ratee_reprise_seule(self):
        """Une étape qui plante recommence seule : les étapes d'avant ne sont jamais refaites."""
        from robot import principal, montage
        os.environ["SIMULATION"] = "1"
        comptes = {"ecrire": 0, "monter": 0}
        vrai_script, vrai_monter = principal.script_simulation, montage.monter
        def script(s):
            comptes["ecrire"] += 1; return vrai_script(s)
        def monter(*a, **k):
            if k.get("dessiner") is False:                # vérification avant le dessin (22/12) : rien n'est dessiné
                return 70.0
            comptes["monter"] += 1
            if comptes["monter"] <= 4:                    # 3 essais dans l'étape + 1 dans la 1re reprise : puis ça passe
                raise RuntimeError("montage planté")
            return 70.0
        vrai_anime = montage.monter_anime
        principal.script_simulation, montage.monter, montage.monter_anime = script, monter, monter   # (les deux styles)
        dort, principal.time.sleep = principal.time.sleep, lambda s: None
        verif = principal.controle.controle_video
        principal.controle.controle_video = lambda *a, **k: {}
        mini, principal.montage.miniature = principal.montage.miniature, lambda *a: None
        try:
            faites = principal.creer(1, libre="Un sujet qui plante au montage")
        finally:
            principal.script_simulation, montage.monter, principal.time.sleep = vrai_script, vrai_monter, dort
            montage.monter_anime = vrai_anime
            principal.controle.controle_video, principal.montage.miniature = verif, mini
            os.environ.pop("SIMULATION", None)
        self.assertEqual(len(faites), 1)
        self.assertEqual(comptes["ecrire"], 1)            # le texte n'a été écrit qu'une fois
        self.assertEqual(comptes["monter"], 5)
        self.assertEqual(faites[0]["reprises"], 1)

    def test_texte_court_ne_bloque_pas(self):
        from robot import controle
        s = {"phrases": [dict(voix="Accroche courte.", ecrit="Accroche courte.", ecran="", image="x"),
                         dict(voix="Et toi ?", ecrit="Et toi ?", ecran="", image="x")]}
        garde, controle.ia.demander_json = controle.ia.demander_json, lambda *a, **k: (_ for _ in ()).throw(controle.ia.AucuneIA("x"))
        try:
            controle.controle_texte(s, [], controle.Bulletin())                                # plus de LookupError
        finally:
            controle.ia.demander_json = garde


class TestSujetsRiches(unittest.TestCase):
    def test_presse_anglaise(self):
        """Actu du monde : la presse en anglais est cherchée quand l'IA a donné des mots-clés anglais."""
        from robot import sources
        demandes = []
        def faux_bing(q, n=12, langue="fr"):
            demandes.append(langue)
            return [("Tokyo robot waiter goes viral", "https://www.bbc.com/news/1", "A robot waiter in Tokyo")] if langue == "en" else []
        garde = (sources.bing, sources.lire_flux, sources.texte_article)
        sources.bing, sources.lire_flux, sources.texte_article = faux_bing, lambda u: [], lambda u: "x" * 900
        try:
            arts = sources.chercher("Tokyo : un robot serveur", ["robot", "Tokyo"], mots_en=["Tokyo", "robot", "waiter"])
            nb = sources.nombre_de_medias("Tokyo : un robot serveur", ["robot", "Tokyo"], ["Tokyo", "robot", "waiter"])
        finally:
            sources.bing, sources.lire_flux, sources.texte_article = garde
        self.assertIn("en", demandes); self.assertEqual(arts[0]["media"], "bbc.com"); self.assertEqual(nb, 1)

    def test_richesse(self):
        from robot import sources
        arts = [dict(media=m, titre="t", texte="x" * 2000) for m in ("ladepeche.fr", "ici.fr", "leparisien.fr")]
        self.assertTrue(sources.assez_riche(arts))
        self.assertFalse(sources.assez_riche(arts[:2]))                                   # 2 médias seulement
        self.assertFalse(sources.assez_riche(arts[:2] + [dict(media="Google Actualités", titre="t", texte="x" * 9000)]))

    def test_sujet_maigre_ecarte(self):
        """Un sujet trop maigre n'est jamais commencé : le robot passe au suivant, riche en articles."""
        from robot import principal
        from robot.commun import ecrire
        ecrire("buzz.json", {"sujets": [{"id": "maigre", "titre": "Sujet maigre", "statut": "nouveau", "score": 9},
                                        {"id": "riche", "titre": "Sujet riche", "statut": "nouveau", "score": 5}]})
        riche = [dict(media=m, titre="t", lien="", texte="x" * 2000) for m in ("a.fr", "b.fr", "c.fr")]
        faits = []
        def fabrique(s, R, n, total, journal, format_, secours=False, etat=None, attendre=None):
            faits.append((s["id"], len(etat.get("articles") or [])))
            return dict(id="v-" + s["id"], titre="t", duree=70, ecrans_illustres=5, statut="nouveau")
        garde = (principal.fabriquer, principal.sources.chercher_large)
        principal.fabriquer = fabrique
        principal.sources.chercher_large = lambda t, *a, **k: riche if "riche" in t else riche[:1]
        try:
            principal.creer(1)
        finally:
            principal.fabriquer, principal.sources.chercher_large = garde
        self.assertEqual(faits, [("riche", 3)])                                          # articles déjà lus, gardés
        self.assertEqual({s["id"]: s["statut"] for s in lire("buzz.json")["sujets"]}["maigre"], "sans_source")

    def test_videos_du_sujet_licence(self):
        """Seules les vidéos sous licence Creative Commons, avec au moins 2 mots du sujet dans le titre, sont reprises."""
        from robot import images
        import json as J
        appels = []
        def faux(args, timeout=120):
            appels.append(args)
            if "--flat-playlist" in args:
                return J.dumps({"entries": [dict(id="A", title="Policier vole un vélo à Toulouse", duration=60),
                                            dict(id="B", title="Policier vélo Toulouse caméra", duration=60),
                                            dict(id="C", title="Recette de crêpes", duration=60)]})
            if "-J" in args:
                return J.dumps(dict(license="Creative Commons Attribution license (reuse allowed)" if "v=A" in args[-1]
                                    else "", channel="Auteur", title="x", duration=60))
            open(args[args.index("-o") + 1], "wb").close(); return ""
        def faux_json(url, *a, **k):
            if "sepiasearch" in url:
                return {"data": [dict(url="https://pt.fr/w/1", uuid="P1", name="Toulouse : le policier et le vélo volé",
                                      duration=40, licence={"id": 1}, account={"displayName": "Témoin"}),
                                 dict(url="https://pt.fr/w/2", uuid="P2", name="BFM : policier vélo Toulouse",
                                      duration=40, licence={"id": 1}, account={"displayName": "BFMTV"})]}
            raise OSError("hors ligne")
        garde = (images._ytdlp, images.shutil_which, images.subprocess.check_output, images._json, images.commons_video)
        images._ytdlp, images.shutil_which, images._json = faux, lambda n: "/x", faux_json
        images.subprocess.check_output = lambda *a, **k: b"30.0"
        images.commons_video = lambda *a: None
        try:
            clips = images.videos_du_sujet("Policier vole vélo cycliste Toulouse", [], TMP, journal=lambda *a: None)
        finally:
            (images._ytdlp, images.shutil_which, images.subprocess.check_output, images._json, images.commons_video) = garde
        self.assertEqual({c["id"].split("-")[1] for c in clips}, {"A", "P1"})          # B : licence non libre ; C : hors
        self.assertTrue(any("PeerTube" in c["credit"] for c in clips))                  # sujet ; P2 : chaîne de télé
        self.assertEqual(clips[0]["id"].split("-")[0] != clips[1]["id"].split("-")[0], True)   # passages alternés
        clips = [c for c in clips if c["id"].startswith("yt-")]
        self.assertEqual([c["debut"] for c in clips], [0, 10, 20])                    # morceaux de 10 s
        self.assertIn("CC BY", clips[0]["credit"])

    def test_vimeo_licences_libres(self):
        from robot import images
        def faux(url, entetes=None, *a):
            self.assertIn("bearer", entetes["Authorization"])
            dl = [dict(link="https://dl/1.mp4", height=540, size=9e6), dict(link="https://dl/0.mp4", height=240, size=2e6)]
            return {"data": [dict(link="https://vimeo.com/1", name="n", duration=30, user={"name": "A"}, license="by", download=dl),
                             dict(link="https://vimeo.com/2", name="n", duration=30, user={"name": "B"}, license="by-nc", download=dl),
                             dict(link="https://vimeo.com/3", name="n", duration=30, user={"name": "C"}, license="by")]}
        garde = images._json; images._json = faux
        os.environ["VIMEO_TOKEN"] = "essai"
        try:
            c = images._cand_vimeo("Sujet", print)
        finally:
            images._json = garde; os.environ.pop("VIMEO_TOKEN")
        self.assertEqual({x["page"] for x in c}, {"https://vimeo.com/1"})               # « by-nc » jamais repris ; sans lien
        self.assertEqual(c[0]["fichier"], "https://dl/1.mp4")                            # de téléchargement : écartée
        self.assertEqual(images._cand_vimeo("Sujet", print), [])                          # sans clé : Vimeo sauté

    def test_preuves_et_mention_ia(self):
        from robot import principal, publier
        s = {"phrases": [dict(media=dict(type="video", id="yt-A-0", page="https://y/A", licence="CC BY", auteur="X", credit="c")),
                         dict(media=dict(type="video", id="yt-A-0-bis1", page="https://y/A", licence="CC BY", auteur="X", credit="c")),
                         dict(media=dict(type="carte")), dict(media=None)]}
        p = principal.preuves_licences(s)
        self.assertEqual(len(p), 1); self.assertEqual(p[0]["page"], "https://y/A")
        v = dict(description="d", question="q", hashtags=["#a"])
        self.assertIn("IA", publier.texte(v, mention_ia=True)); self.assertNotIn("IA", publier.texte(v))

    def test_extension_selon_le_contenu(self):
        """Bug du 25/11 : un PNG enregistré en « .jpg » ne s'ouvrait pas sur GitHub ; il est renommé selon son contenu."""
        from robot import images
        from PIL import Image
        c = os.path.join(TMP, "faux.jpg")
        Image.new("RGB", (40, 40), (200, 30, 30)).save(c, format="PNG")
        bon = images.bonne_extension(c)
        self.assertTrue(bon.endswith(".png")); self.assertTrue(os.path.exists(bon)); self.assertFalse(os.path.exists(c))

    def test_photo_standard(self):
        """JPEG CMYK (refusé par ffmpeg) → JPEG RGB standard, lisible."""
        from robot import images
        from PIL import Image
        import random
        c = os.path.join(TMP, "cmyk.jpg")
        im = Image.new("CMYK", (400, 300))
        im.putdata([tuple(random.randrange(256) for _ in range(4)) for _ in range(400 * 300)])
        im.save(c, "JPEG")
        std = images.photo_standard(c)
        with Image.open(std) as x:
            self.assertEqual(x.mode, "RGB")
        self.assertEqual(images.lisible(std), "")

    def test_image_d_un_autre_aspect_du_sujet_acceptee(self):
        from robot import controle
        s = {"phrases": [dict(ecrit="La chaîne de montage de l'A320", media=dict(type="photo", chemin="x", id="a")), dict(ecrit="Et toi ?")]}
        garde = (controle._image_de, controle.mesures_image, controle.juger_images)
        controle._image_de = lambda *a, **k: "x.jpg"; controle.mesures_image = lambda c: (120, 40)
        controle.juger_images = lambda *a, **k: {0: {"rapport": "sujet", "colle": False, "probleme": "avion en vol"}}
        B = controle.Bulletin()
        try:
            controle.controle_images(s, TMP, B, lambda *a: None, set(), "Airbus A320")
        finally:
            controle._image_de, controle.mesures_image, controle.juger_images = garde
        self.assertFalse([l for l in B.ouverts() if l["niveau"] == "images" and l["ecran"] is not None])

    def test_licences(self):
        from robot import images
        self.assertTrue(images.licence_ok("https://creativecommons.org/licenses/by/3.0/"))
        self.assertTrue(images.licence_ok("https://creativecommons.org/publicdomain/zero/1.0/"))
        self.assertFalse(images.licence_ok("http://creativecommons.org/licenses/by-nc-sa/2.0/"))
        self.assertFalse(images.licence_ok("https://creativecommons.org/licenses/by-nd/4.0/"))
        self.assertTrue(images._interdit("Reportage BFMTV", "") or images._interdit("reportage BFM", ""))


class TestQualite(unittest.TestCase):
    def test_coupes_sur_le_rythme(self):
        from robot import sons
        temps = sons.battements(sorted(glob.glob(os.path.join(RACINE, "sons", "musique", "neutre_*.mp3")))[0])
        self.assertGreater(len(temps), 20)
        ph = [dict(duree=2.37), dict(duree=3.11), dict(duree=1.9)]
        sons.caler_pauses(ph, temps)
        t = 0.0
        for p in ph[:-1]:
            t += p["duree"] + p["_pause"]
            self.assertTrue(0.08 <= p["_pause"] <= 0.45)
            self.assertLess(min(abs(b - t) for b in temps), 0.002)                 # l'écran suivant tombe sur un temps

    def test_zones_libres_tiktok(self):
        from robot import montage
        x, y = montage.LOGO_XY
        self.assertGreaterEqual(y, montage.ZONE_HAUT)                               # sous la loupe et « Pour toi »
        self.assertLess(montage.H - montage.SOUS_TITRES_MARGE, montage.ZONE_BAS)   # sous-titres au-dessus de la description

    def test_accroche_et_couverture(self):
        from robot import principal
        s = {"phrases": [dict(duree=2, media=dict(type="photo", id="p")), dict(duree=2, media=dict(type="carte")),
                         dict(duree=2, ecran="378 JOURS", media=dict(type="video", id="v", reelle=True)), dict(duree=2)]}
        principal.accroche(s)
        self.assertEqual(s["phrases"][0]["media"]["id"], "v"); self.assertEqual(s["phrases"][2]["media"]["id"], "p")
        self.assertGreater(principal.couverture_ms(s), 4000)                       # écran 3 : vraie image + gros titre


class TestFormatsEtSujets(unittest.TestCase):
    def test_sujet_deja_traite_dans_la_semaine(self):
        from robot import principal
        from robot.commun import ecrire, iso
        ecrire("file.json", {"videos": [dict(id="v", sujet="Policier vole vélo à cycliste à Toulouse", titre="t", cree_le=iso(),
                                             statut="publiee")]})
        self.assertTrue(principal.deja_traite(dict(id="x", titre="Policier vole vélo cycliste Toulouse : vidéo choque")))
        self.assertFalse(principal.deja_traite(dict(id="y", titre="Golden retriever sauve un enfant au Brésil")))
        ecrire("file.json", {"videos": []})

    def test_formats_et_categories(self):
        from robot import ecrire as E, buzz
        from robot.commun import ecrire
        for f in ("chiffre", "monde60", "region"):
            self.assertIn(f, E.FORMATS)
        ecrire("stats.json", {"vues_mediane": 1000, "categories": [{"nom": "animaux", "vues_mediane": 3000}]})
        self.assertEqual(buzz.facteur_categorie("animaux"), 1.8); self.assertEqual(buzz.facteur_categorie("sport"), 1.0)
        ecrire("stats.json", {})


class TestRefaire(unittest.TestCase):
    def test_refaire_les_images_corrige(self):
        """Refaire « images » : seuls les écrans signalés changent, et leurs anciennes images sont interdites."""
        from robot import refaire, commun
        d1 = os.path.join(TMP, "travail1"); os.makedirs(d1, exist_ok=True)
        for k in range(3):
            with open(os.path.join(d1, f"media{k:02d}.jpg"), "wb") as f:
                f.write(b"x")
        script = {"titre": "t", "phrases": [dict(voix=f"phrase {k}", ecrit=f"phrase {k}", uid=k, mots=[["a", 0, 1]], son="s",
                                                 media=dict(type="photo", id=f"wiki-{k}", chemin=os.path.join(d1, f"media{k:02d}.jpg")))
                                            for k in range(3)] + [dict(voix="Et toi ?", ecrit="Et toi ?", uid=3)]}
        bulletin = {"lignes": [dict(niveau="images", ecran=1, probleme="image hors sujet", corrige=False)]}
        arch = refaire.archiver(script, [dict(media="a.fr", titre="t", texte="x")], bulletin, d1, "v1")
        vrai = refaire.urllib.request.urlopen
        refaire.urllib.request.urlopen = lambda req, timeout=0: open(arch, "rb")
        try:
            v = dict(id="v1", tag="v-v1", titre="t", _nouvel_id="v1-r1", controles=bulletin)
            etat, etape = refaire.preparer(v, dict(id="s", titre="t"), "auto", "et l'écran 3 aussi", os.path.join(TMP, "r1"),
                                           "x/y", commun.REGLAGES_DEFAUT, journal=lambda *a: None)
        finally:
            refaire.urllib.request.urlopen = vrai
        ph = etat["script"]["phrases"]
        self.assertEqual(etape, "images")
        self.assertIn("media", ph[0]); self.assertNotIn("media", ph[1]); self.assertNotIn("media", ph[2])   # écrans 2 et 3
        self.assertTrue({"wiki-1", "wiki-2"} <= etat["deja"]); self.assertNotIn("wiki-0", etat["deja"])
        self.assertTrue(os.path.exists(ph[0]["media"]["chemin"]))                                       # fichier gardé
        self.assertNotIn("mots", ph[0])                                                                  # voix : mémoire
        self.assertEqual(refaire.ecrans_cites("écrans 2, 4 et 5", 6), {1, 3, 4})


class TestJamaisSansImages(unittest.TestCase):
    def test_publication_refusee_sans_images_meme_forcee(self):
        from robot import controle
        v = dict(ecrans_illustres=1, ecrans_total=14, duree=70, description="d", hashtags=["#a", "#b", "#c"], url="")
        self.assertTrue(any("vraies images" in x for x in controle.avant_publication(v, {"publication": {}}, forcer=True)))

    def test_peertube_essaye_quand_youtube_refuse(self):
        """Essai du 24/11 : les 8 premiers candidats étaient des YouTube refusés ; PeerTube doit être essayé quand même."""
        from robot import images
        import json as J
        def faux(args, timeout=120):
            if "--flat-playlist" in args:
                return J.dumps({"entries": [dict(id=f"Y{k}", title="Macron malaise Toulouse étudiant", duration=60) for k in range(9)]})
            if "-J" in args:
                raise RuntimeError("ERROR: Sign in to confirm you're not a bot")
            open(args[args.index("-o") + 1], "wb").close(); return ""
        def faux_json(url, *a, **k):
            if "sepiasearch" in url:
                return {"data": [dict(url="https://pt.fr/w/9", uuid="P9", name="Macron à Toulouse : malaise d'un étudiant",
                                      duration=40, licence={"id": 1}, account={"displayName": "Témoin"})]}
            raise OSError("hors ligne")
        garde = (images._ytdlp, images.shutil_which, images.subprocess.check_output, images._json, images.commons_video)
        images._ytdlp, images.shutil_which, images._json = faux, lambda n: "/x", faux_json
        images.subprocess.check_output = lambda *a, **k: b"30.0"
        images.commons_video = lambda *a: None
        images.YOUTUBE["refuse"] = False
        try:
            clips = images.videos_du_sujet("Malaise étudiant devant Macron à Toulouse", [], TMP, journal=lambda *a: None)
        finally:
            (images._ytdlp, images.shutil_which, images.subprocess.check_output, images._json, images.commons_video) = garde
            images.YOUTUBE["refuse"] = False
        self.assertTrue(clips); self.assertTrue(all("PeerTube" in c["credit"] for c in clips))


class TestComposition(unittest.TestCase):
    def test_morceaux_continus(self):
        """Un morceau de 10 s couvre deux phrases : la 2e reprend la vidéo là où la 1re s'arrête."""
        from robot import montage
        clip = dict(type="video", chemin="c.mp4", debut=20, id="pt-x-2")
        ph = [dict(media=clip), dict(media=dict(clip, id="pt-x-2-suite", suite=True)), dict(media=None)]
        montage.enchainer(ph, [0.0, 4.3, 8.9])
        self.assertEqual(ph[1]["media"]["debut"], 24.3)

    def test_scenes_de_5_a_10_secondes(self):
        from robot import principal
        mots = lambda n: " ".join(["mot"] * n)
        ph = [dict(voix=mots(n)) for n in (8, 10, 30, 6, 7, 9, 12)] + [dict(voix="Et toi ?")]
        scenes = principal.scenes_de(ph)
        self.assertEqual(sum(scenes, []), list(range(7)))                            # chaque phrase dans une scène, dans l'ordre
        for sc in scenes:
            d = sum(len(ph[j]["voix"].split()) / 3.5 + 0.18 for j in sc)
            self.assertTrue(len(sc) == 1 or 5 <= d <= 10.2, (sc, d))                 # 5 à 10 s (une longue phrase reste seule)

    def test_jamais_deux_fois_le_meme_passage(self):
        from robot import controle
        v = dict(type="video", chemin="c.mp4", debut=0, duree=60, id="pt-a-0")
        s = {"phrases": [dict(media=v, _valide=True), dict(media=None), dict(media=dict(v, debut=10, id="pt-a-1")), dict(media=None)]}
        m = controle._image_deja_bonne(s, 1)
        self.assertTrue(m["suite"])                                                  # la scène d'avant continue
        s["phrases"][2]["_valide"] = False
        m = controle._image_deja_bonne(s, 3)
        self.assertEqual(m["debut"], 20)                                             # passage jamais montré (20 s → 30 s)

    def test_articles_sans_doublons(self):
        from robot import sources
        texte = "Le président a inauguré la nouvelle ligne d'assemblage de l'avion à Toulouse devant les ouvriers " * 5
        A = [dict(media="a.fr", titre="Macron à Toulouse", lien="u1", texte=texte),
             dict(media="b.fr", titre="Inauguration chez Airbus", lien="u2", texte=texte + " Une phrase de plus."),
             dict(media="c.fr", titre="Autre angle", lien="u3", texte="Les syndicats dénoncent les cadences et les salaires " * 8)]
        garde = sources.sans_doublons(A, journal=lambda *a: None)
        self.assertEqual(sorted(a["media"] for a in garde), ["b.fr", "c.fr"])     # copie d'agence écartée, la plus complète gardée


class TestParallele(unittest.TestCase):
    def test_sujets_differents_par_machine(self):
        from robot import principal
        from robot.commun import ecrire
        ecrire("buzz.json", {"sujets": [{"id": f"s{k}", "titre": f"Sujet {k}", "statut": "nouveau", "score": 10 - k} for k in range(8)]})
        plan = principal.planifier(3)
        ids = [i for m in plan for i in m["sujets"].split(",")]
        self.assertEqual(len(plan), 3); self.assertEqual(len(ids), len(set(ids)))       # jamais deux fois le même sujet
        self.assertEqual([m["sujets"].split(",")[0] for m in plan], ["s0", "s1", "s2"])
        B = lire("buzz.json")
        self.assertEqual({s["id"] for s in B["sujets"] if s["statut"] == "en_cours"}, set(ids))
        deuxieme = {i for m in principal.planifier(3) for i in m["sujets"].split(",") if i}
        self.assertFalse(deuxieme & set(ids))                                            # une 2e série ne reprend pas les mêmes


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
class TestVideoComplete(unittest.TestCase):
    def test_essai_sans_reseau(self):
        env = dict(os.environ, SIMULATION="1")
        env.pop("GITHUB_ACTIONS", None)                  # sur GitHub aussi : ni Release, ni envoi dans le dépôt
        # (06/12) le robot lancé ici écrit dans le dossier de test de CE fichier (env ROBOT_DOCS) ; dans la série complète,
        # `lire` peut viser un autre dossier (robot.commun chargé avant par un autre fichier de tests) : on lit donc le fichier
        # directement, et on prend la vidéo NOUVELLE (d'autres tests laissent les leurs dans la file)
        file_json = os.path.join(env["ROBOT_DOCS"], "donnees", "file.json")

        def videos():
            try:
                with open(file_json, encoding="utf-8") as f:
                    return json.load(f).get("videos") or []
            except (OSError, ValueError):
                return []
        avant = {x.get("id") for x in videos()}
        r = subprocess.run([sys.executable, "-m", "robot.principal", "--libre", "Essai"], cwd=RACINE, env=env,
                           capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        v = next(x for x in videos() if x.get("id") not in avant)
        self.assertTrue(v["essai"]); self.assertGreater(v["duree"], 15)
        mp4 = glob.glob(os.path.join(TMP, "sortie", v["id"], "*.mp4"))
        self.assertTrue(mp4)
        dims = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                        "-of", "csv=p=0", mp4[0]], text=True).strip()
        self.assertEqual(dims, "1080,1920")


class TestFichiers(unittest.TestCase):
    def test_workflows_lisibles(self):
        import yaml
        for f in glob.glob(os.path.join(RACINE, ".github", "workflows", "*.yml")):
            with open(f, encoding="utf-8") as fh:
                d = yaml.safe_load(fh)
            self.assertIn("jobs", d, f); self.assertTrue(d.get("name"), f)

    def test_donnees_valides(self):
        for f in glob.glob(os.path.join(RACINE, "docs", "donnees", "*.json")):
            json.load(open(f, encoding="utf-8"))



from robot import depot  # noqa: E402
from robot.commun import ecrire as ecrire_donnees  # noqa: E402


# (04/12) créations coupées par GitHub (machine arrêtée pendant la voix, mémoire pleine) : reprises par la garde
class TestReprisesDesCreationsCoupees(unittest.TestCase):
    FICHIERS = ("garde.json", "buzz.json", "journal.json", "file.json")

    def setUp(self):
        # les données du site sont communes à tous les tests : remises telles quelles à la fin
        self.sauve = {f: lire(f) for f in self.FICHIERS}
        self.anciens = depot.en_ligne, depot.enregistrer, publication_auto.creations_coupees, publication_auto.noter
        self.notes = []
        publication_auto.noter = lambda texte, *a, **k: self.notes.append(texte)       # rien dans le journal commun des tests
        depot.en_ligne = lambda: True
        depot.enregistrer = lambda f, m, **k: f()
        ecrire_donnees("garde.json", {"en_attente": []})
        ecrire_donnees("buzz.json", {"sujets": [{"id": "nv", "titre": "Affaire Nvidia", "statut": "en_cours"}]})
        self.actu = reglages_actualite(); self.actu.start()

    def tearDown(self):
        self.actu.stop()
        depot.en_ligne, depot.enregistrer, publication_auto.creations_coupees, publication_auto.noter = self.anciens
        for f, d in self.sauve.items():
            if d is not None:
                ecrire_donnees(f, d)

    def test_demande_retrouvee(self):
        self.assertEqual(publication_auto.demande_de("Créer 1 vidéo(s) buzz site", "creer (1, nv,b2)")["sujet"], "nv,b2")
        self.assertEqual(publication_auto.demande_de("Refaire v-1 (images)", "creer (1, )"), {"refaire": "v-1", "etape": "images", "origine": "reprise"})
        self.assertIsNone(publication_auto.demande_de("Créer 1 vidéo(s) buzz site", "creer (1, )"))     # sujet écrit à la main : inconnu

    def test_remise_en_file_une_fois_puis_arret(self):
        d = {"nombre": "1", "sujet": "nv", "format": "buzz", "origine": "reprise"}
        # 3 coupures du même sujet d'un coup : UNE seule création remise dans la file
        publication_auto.creations_coupees = lambda depuis: [(str(r), "creer (1, nv)", dict(d)) for r in (1, 2, 3)]
        E = lire("garde.json"); publication_auto.reprendre_coupees(E)
        G = lire("garde.json")
        self.assertEqual([x["inputs"] for x in G["en_attente"]], [d])
        publication_auto.reprendre_coupees(lire("garde.json"))                                         # passage suivant : rien de nouveau
        self.assertEqual(len(lire("garde.json")["en_attente"]), 1)
        # la reprise est partie (file vidée) puis coupée encore : 2e reprise, puis plus rien
        for run, attendu in (("4", 1), ("5", 0)):
            G = lire("garde.json"); G["en_attente"] = []; ecrire_donnees("garde.json", G)
            publication_auto.creations_coupees = lambda depuis, run=run: [(run, "creer (1, nv)", dict(d))]
            publication_auto.reprendre_coupees(lire("garde.json"))
            self.assertEqual(len(lire("garde.json")["en_attente"]), attendu)
        self.assertIn("Plus de reprise", self.notes[-1])

    def test_sujet_fusionne_retrouve_par_son_ancien_identifiant(self):
        from robot import principal
        fusion = buzz.sans_doublons([{"id": "neuf", "titre": "Affaire Nvidia Jensen Huang Sénat Chine", "score": 9, "vu_le": "2026-12-03"},
                                     {"id": "nv", "titre": "Affaire Nvidia Jensen Huang interrogé Chine", "score": 3, "vu_le": "2026-12-04"}])
        self.assertEqual(fusion[0]["alias"], ["nv"])
        ecrire_donnees("buzz.json", {"sujets": fusion})
        self.assertEqual([s["id"] for s in principal.choisir_sujets(1, "nv")], ["neuf"])
        # sujet disparu sans trace : pas de reprise impossible, un mot dans le journal
        ecrire_donnees("buzz.json", {"sujets": []})
        publication_auto.creations_coupees = lambda depuis: [("8", "creer (1, nv)", {"nombre": "1", "sujet": "nv", "format": "buzz", "origine": "reprise"})]
        publication_auto.reprendre_coupees(lire("garde.json"))
        self.assertEqual(lire("garde.json")["en_attente"], [])
        self.assertIn("plus dans l'onglet", self.notes[-1])

    def test_sujet_deja_fait_pas_repris(self):
        ecrire_donnees("buzz.json", {"sujets": [{"id": "nv", "titre": "Affaire Nvidia", "statut": "utilise"}]})
        publication_auto.creations_coupees = lambda depuis: [("9", "creer (1, nv)", {"nombre": "1", "sujet": "nv", "format": "buzz", "origine": "reprise"})]
        publication_auto.reprendre_coupees(lire("garde.json"))
        self.assertEqual(lire("garde.json")["en_attente"], [])


class TestFileDAttente(unittest.TestCase):
    def test_une_creation_par_place_libre(self):
        A = [{"inputs": {"sujet": "a"}}, {"inputs": {"refaire": "v1"}}, {"inputs": {"refaire": "v1"}}, {"inputs": {"sujet": "b"}}]
        self.assertEqual(publication_auto.a_lancer(A, 2), A[:2])
        self.assertEqual(publication_auto.a_lancer(A, 3), [A[0], A[1], A[3]])          # jamais deux fois la même vidéo
        self.assertEqual(publication_auto.a_lancer(A, 0), A[:1])


class TestVoixSelonLaMemoire(unittest.TestCase):
    def test_moins_de_calculs_si_peu_de_memoire(self):
        ancien = voix._memoire_dispo_go
        try:
            voix._memoire_dispo_go = lambda: 30
            self.assertEqual(voix.processus_voix(10, moteur="qwen", coeurs=4), 2)
            voix._memoire_dispo_go = lambda: 5
            self.assertEqual(voix.processus_voix(10, moteur="qwen", coeurs=4), 1)
            self.assertEqual(voix.processus_voix(1, moteur="qwen", coeurs=4), 1)
        finally:
            voix._memoire_dispo_go = ancien


if __name__ == "__main__":
    unittest.main()


class TestDeuxiemeAvis(unittest.TestCase):
    def test_image_gardee_ou_ecran_de_texte(self):
        import tempfile
        from robot import controle, ia
        d = tempfile.mkdtemp()
        img = os.path.join(d, "r.jpg"); vid = os.path.join(d, "v.mp4")
        for f in (img, vid):
            open(f, "wb").write(b"x")
        m = dict(type="video", chemin=vid, id="a", debut=0)
        script = {"titre": "CAN", "phrases": [dict(ecrit="Le Sénégal gagne.", _rejetees=[dict(media=m, img=img)]),
                                              dict(ecrit="Et toi ?")]}
        ancien = ia.regarder_json
        try:
            ia.regarder_json = lambda *a, **k: ({"garder": True, "raison": "même équipe"}, "x")
            self.assertTrue(controle.deuxieme_avis(script, 0, "CAN", journal=lambda *_: None))
            self.assertEqual(script["phrases"][0]["media"]["chemin"], vid)
            script["phrases"][0].pop("media")
            ia.regarder_json = lambda *a, **k: ({"garder": False}, "x")
            self.assertFalse(controle.deuxieme_avis(script, 0, "CAN", journal=lambda *_: None))
        finally:
            ia.regarder_json = ancien


class TestCitations(unittest.TestCase):
    def test_longueur_et_moment(self):
        from robot import citations as C
        self.assertEqual(C.duree_extrait(15), 0)            # moins de 20 s : pas citée
        self.assertEqual(C.duree_extrait(24), 10.0)
        self.assertEqual(C.duree_extrait(30), 12.0)
        self.assertEqual(C.duree_extrait(120), 15.0)
        d = C.meilleur_moment([50, 51, 52, 53, 54], 100, 10)
        self.assertTrue(44 <= d <= 50)

    def test_placement(self):
        from robot import principal as P, citations as C
        ph = [dict(ecrit="un deux trois quatre cinq six sept huit neuf dix onze douze") for _ in range(12)] + [dict(ecrit="Et toi ?")]
        script = {"phrases": ph}
        scenes = P.scenes_de(ph)
        ext = [dict(type="video", chemin="x.mp4", duree=12, debut=0, id=f"citation-{k}", citation=True, compte=f"c{k}",
                    credit="c") for k in range(4)]
        ancien, ancien_sim = C.extraits, P.simulation
        try:
            C.extraits = lambda *a, **k: ext
            P.simulation = lambda: False
            P.placer_citations(script, scenes, {"videos": []}, "/tmp", set(), lambda *_: None,
                               {"video": {"citations": True}}, {}, "buzz")
        finally:
            C.extraits, P.simulation = ancien, ancien_sim
        cites = [p for p in ph if (p.get("media") or {}).get("citation")]
        self.assertTrue(ph[0]["media"]["citation"])         # l'accroche est une citation
        self.assertEqual(len({p["media"]["chemin"] + p["media"]["id"].split("-suite")[0] for p in cites}), 4)

    def test_bandeau_source(self):
        from robot import montage
        import tempfile
        f = os.path.join(tempfile.mkdtemp(), "c.png")
        montage.calque(f, titre="TEST", source="Images : @brutofficiel (TikTok)")
        self.assertTrue(os.path.getsize(f) > 0)


class TestPlusieursExtraits(unittest.TestCase):
    def test_moments_sans_chevauchement(self):
        from robot import citations as C
        m = C.moments([20, 21, 60, 61, 62, 90], 120, 15, int(120 * C.PART_TOTALE // 15))
        self.assertEqual(len(m), 4)
        self.assertTrue(all(b - a >= 15 for a, b in zip(m, m[1:])))
        self.assertEqual(len(C.moments([], 24, 10, max(1, int(24 * C.PART_TOTALE // 10)))), 1)   # vidéo de 24 s : 1 seul


class TestVideosLues(unittest.TestCase):
    def test_stock_et_meme_evenement(self):
        from robot import buzz, citations as C
        ancien_b, ancien_c = buzz.lire, C.lire
        try:
            buzz.lire = lambda n: {"videos": [dict(id="1", compte="a", url="u1", date=time.time(), texte="vieux")]}
            lues = buzz.garder_videos_lues([dict(id="2", compte="b", url="u2", date=time.time(), texte="Sénégal TAS titre CAN")])
            self.assertEqual({v["id"] for v in lues}, {"1", "2"})
            C.lire = lambda n: {"videos": lues + [dict(id="3", compte="c", url="u3", texte="Sénégal vainqueur, récupère son titre")]}
            def sans_ia(*a, **k):
                raise RuntimeError("pas d'IA")
            ancien_ia = C.ia.demander_json; C.ia.demander_json = sans_ia
            try:
                v = C.videos_du_meme_evenement({"titre": "CAN : Sénégal vainqueur après TAS", "mots_cles": ["Sénégal", "TAS", "titre"],
                                                "videos": [dict(id="9", url="u9", vues=5)]}, journal=lambda *_: None)
            finally:
                C.ia.demander_json = ancien_ia
            self.assertEqual([x["id"] for x in v][0], "9")
            self.assertIn("3", [x["id"] for x in v])
        finally:
            buzz.lire, C.lire = ancien_b, ancien_c


class TestPhotosPresse(unittest.TestCase):
    def test_images_de_page(self):
        from robot import sources
        page = ('<meta property="og:image" content="https://ex.fr/photo-senegal.jpg">'
                '<article><img src="/logo.png"><img src="/img/joueurs.jpg" width="900"><img src="/mini.jpg" width="80"></article>')
        self.assertEqual(sources.images_de_page(page, "https://ex.fr/article"),
                         ["https://ex.fr/photo-senegal.jpg", "https://ex.fr/img/joueurs.jpg"])

    def test_empreinte_doublon(self):
        from robot import citations as C
        from PIL import Image
        d = tempfile.mkdtemp()
        a, b = os.path.join(d, "a.jpg"), os.path.join(d, "b.jpg")
        im = Image.new("RGB", (800, 600), (200, 30, 30)); im.paste((10, 10, 200), (0, 0, 400, 600)); im.save(a)
        im.resize((1200, 900)).save(b)
        self.assertLessEqual(bin(C._empreinte(a) ^ C._empreinte(b)).count("1"), 6)


class TestAuditCAN(unittest.TestCase):
    def test_hashtags_en_chaine(self):
        from robot import ecrire
        self.assertEqual(ecrire.liste_hashtags("#can2025 #senegal"), ["can2025", "senegal"])
        self.assertEqual(ecrire.liste_hashtags(["", "c", "a", "can2025"]), ["can2025"])


class TestVision(unittest.TestCase):
    def test_caler_sur_plans(self):
        from robot import vision
        self.assertEqual(vision.caler_sur_plans(3.0, 15, [4.2, 9.0, 16.5, 17.8], 40), (4.2, 13.6))
        self.assertEqual(vision.caler_sur_plans(3.0, 12, [], 40), (3.0, 12))

    def test_moments_notes_ia(self):
        from robot import citations as C
        # l'IA voit l'action vers 80 s, un présentateur au début : le passage choisi est celui de l'action
        m = C.moments([], 120, 15, 1, notes=[(15, 1), (30, 2), (80, 9), (85, 10)])
        self.assertTrue(70 <= m[0] <= 85)

    def test_agrandir_sans_modele(self):
        from robot import vision
        self.assertEqual(vision.agrandir("/inexistant.jpg"), "/inexistant.jpg")


class TestVoixParallele(unittest.TestCase):
    def test_emotion_et_processus(self):
        from robot import voix
        self.assertEqual(voix.emotion("Imagine un titre volé.", premiere=True), 0.72)
        self.assertEqual(voix.emotion("Et toi, tu en penses quoi ?"), 0.65)
        self.assertEqual(voix.emotion("Le TAS a rendu sa décision."), 0.55)
        os.environ["CHATTERBOX_PROCESSUS"] = "3"
        try:
            self.assertEqual(voix.processus_voix(2), 2)
            self.assertEqual(voix.processus_voix(10), 3)
        finally:
            del os.environ["CHATTERBOX_PROCESSUS"]


class TestAudienceSecurite(unittest.TestCase):
    def test_tendance_google(self):
        from robot import sources
        t = [("grève eurostar", "FR", "200+", ["Le trafic des trains Eurostar perturbé par une grève"])]
        self.assertEqual(sources.en_tendance({"titre": "Grève surprise chez Eurostar", "mots_cles": ["Eurostar", "grève"]}, t)["pays"], "FR")
        self.assertIsNone(sources.en_tendance({"titre": "CAN 2025 : Sénégal", "mots_cles": ["Sénégal"]}, t))

    def test_series(self):
        import datetime
        from robot import publication_auto as P
        R = {"creation": {"heures": ["07:15", "16:15"], "series": True, "formats": {}}}
        lundi = datetime.datetime(2026, 11, 23, 7, 15)
        self.assertEqual(P.format_auto(R, lundi, "07:15"), "chiffre")
        vendredi = datetime.datetime(2026, 11, 27, 7, 15)
        self.assertEqual(P.serie_du_jour(R, vendredi, "07:15")[1], "VRAI OU FAUX DU VENDREDI")
        self.assertIsNone(P.serie_du_jour(R, vendredi, "16:15"))


class TestExtraitsPerdus(unittest.TestCase):
    def test_extraits_perdus_remis(self):
        from robot import controle
        d = tempfile.mkdtemp()
        f = [os.path.join(d, f"c{k}.mp4") for k in range(3)]
        for x in f:
            open(x, "wb").write(b"x")
        ext = [dict(type="video", chemin=f[k], id=f"citation-{k}-0", citation=True, compte=f"c{k}") for k in range(3)]
        script = {"_citations_toutes": ext, "phrases": [
            dict(ecrit="a", media=dict(ext[0])), dict(ecrit="b", media=None), dict(ecrit="c", media=dict(type="carte")),
            dict(ecrit="d", media=dict(type="photo", chemin="p.jpg", id="wiki")), dict(ecrit="e", media=dict(ext[0], id="citation-0-0-suite4", suite=True)),
            dict(ecrit="Et toi ?", media=None)]}
        self.assertEqual([m["compte"] for m in controle.extraits_perdus(script)], ["c1", "c2"])
        self.assertEqual(controle.reposer_extraits(script, journal=lambda *_: None), 2)
        self.assertEqual(controle.extraits_perdus(script), [])
        self.assertEqual(script["phrases"][1]["media"]["compte"], "c1")       # l'écran de texte d'abord
        self.assertEqual(script["phrases"][3]["media"]["compte"], "c2")       # puis la photo Wikipédia
        self.assertEqual(script["phrases"][2]["media"]["type"], "carte")      # la carte jamais

    def test_publication_bloquee(self):
        from robot import controle
        v = dict(extraits_perdus=2, duree=70, description="x", hashtags=["#a", "#b", "#c"], url="", ecrans_illustres=10, ecrans_total=10)
        self.assertTrue(any("extrait" in p for p in controle.avant_publication(v, {}, forcer=True)))


class TestAccrocheMeilleurExtrait(unittest.TestCase):
    def test_meilleur_extrait_en_premier_et_comptes_espaces(self):
        from robot import principal as P, citations as C
        ph = [dict(ecrit="un deux trois quatre cinq six sept huit neuf dix onze douze") for _ in range(10)] + [dict(ecrit="Et toi ?")]
        ext = [dict(type="video", chemin="x.mp4", duree=12, debut=0, id=f"citation-{k}", citation=True, compte=c, note_ia=n, credit="c")
               for k, (c, n) in enumerate([("aljazeera", 3), ("aljazeera", 4), ("brut", 9), ("franceinfo", 6), ("bfmtv", 5)])]
        ancien, ancien_sim, ancien_pp = C.extraits, P.simulation, C.photos_presse
        try:
            C.extraits = lambda *a, **k: ext; C.photos_presse = lambda *a, **k: []
            P.simulation = lambda: False
            script = {"phrases": ph}
            P.placer_citations(script, P.scenes_de(ph), {"videos": []}, "/tmp", set(), lambda *_: None,
                               {"video": {"citations": True}}, {"articles": []}, "buzz")
        finally:
            C.extraits, P.simulation, C.photos_presse = ancien, ancien_sim, ancien_pp
        self.assertEqual(ph[0]["media"]["compte"], "brut")                    # le mieux noté ouvre la vidéo
        comptes = [p["media"]["compte"] for p in ph[:-1] if p.get("media") and not p["media"].get("suite")]
        self.assertFalse(any(a == b for a, b in zip(comptes, comptes[1:])), comptes)


class TestPhraseAbsurde(unittest.TestCase):
    def test_simplification_et_regle(self):
        from robot import controle, regles
        self.assertTrue(controle.phrase_absurde("18 7 18"))
        self.assertFalse(controle.phrase_absurde("Le Maroc peut encore faire appel."))
        avant = "Le Maroc peut encore saisir le Tribunal fédéral suisse pour contester le verdict."
        self.assertFalse(controle.simplification_valable(avant, "18 7 18"))
        self.assertFalse(controle.simplification_valable(avant, "Il fait beau aujourd'hui à Paris."))
        self.assertTrue(controle.simplification_valable(avant, "Le Maroc peut encore contester ce verdict en Suisse."))
        script = {"phrases": [dict(ecrit="Le titre revient au Sénégal !", media={"type": "photo"}),
                              dict(ecrit="18 7 18", media={"type": "photo"}),
                              dict(ecrit="Et toi, tu en penses quoi ? Dis-le en commentaire !")]}
        pbs = regles.verifier(script, [], None, None, "desc", "Et toi ?")
        self.assertIn("phrase_absurde", {p["regle"] for p in pbs})
        regles.reparer(script, [p for p in pbs if p["regle"] == "phrase_absurde"], [], {}, journal=lambda *_: None)
        self.assertEqual(len(script["phrases"]), 2)
        self.assertNotIn("phrase_absurde", {p["regle"] for p in regles.verifier(script, [], None, None, "desc", "Et toi ?")})


class TestReglesMarees(unittest.TestCase):
    def test_unites_et_titres(self):
        from robot import regles
        self.assertEqual(regles.convertir_unites("Le niveau sera de 2,8 ft au-dessus."), "Le niveau sera de 0,9 m au-dessus.")
        self.assertEqual(regles.convertir_unites("Des vagues de 20-30 ft."), "Des vagues de 6 à 9 m.")
        self.assertEqual(regles.titre_hors_phrase("CLOSED BEACHES", "Les autorités ferment les plages."), ["closed", "beaches"])
        self.assertEqual(regles.titre_hors_phrase("GAVIN NEWSOM", "Le gouverneur Gavin Newsom a parlé."), [])
        script = {"phrases": [dict(ecrit="Des vagues de 20-30 ft menacent les baigneurs.", ecran="20-30 FT", media={"type": "photo"}),
                              dict(ecrit="Les autorités ferment les plages.", ecran="CLOSED BEACHES", media={"type": "photo"}),
                              dict(ecrit="Et toi, tu ferais quoi ? Dis-le en commentaire !")]}
        pbs = [p for p in regles.verifier(script, [], None, None, "d", "Et toi ?") if p["regle"] in ("unites", "titre")]
        self.assertEqual({p["regle"] for p in pbs}, {"unites", "titre"})
        regles.reparer(script, pbs, [], {}, journal=lambda *_: None)
        self.assertEqual(script["phrases"][0]["ecrit"], "Des vagues de 6 à 9 m menacent les baigneurs.")
        self.assertEqual(script["phrases"][1]["ecran"], "")

    def test_une_image_fixe_par_phrase(self):
        from robot import principal as P, citations as C
        ph = [dict(ecrit="un deux trois quatre cinq six sept huit neuf dix") for _ in range(8)] + [dict(ecrit="Et toi ?")]
        fixes = [dict(type="photo", chemin=f"p{k}.jpg", id=f"presse-{k}", citation=True, compte="m", credit="c") for k in range(8)]
        ancien, ancien_sim, ancien_pp = C.extraits, P.simulation, C.photos_presse
        try:
            C.extraits = lambda *a, **k: []; C.photos_presse = lambda *a, **k: fixes; P.simulation = lambda: False
            P.placer_citations({"phrases": ph}, P.scenes_de(ph), {"videos": []}, "/tmp", set(), lambda *_: None,
                               {"video": {"citations": True}}, {"articles": []}, "buzz")
        finally:
            C.extraits, P.simulation, C.photos_presse = ancien, ancien_sim, ancien_pp
        ids = [p["media"]["id"] for p in ph[:-1]]
        self.assertEqual(len(set(ids)), len(ids), f"la même photo sur plusieurs écrans : {ids}")


class TestProblemeDePhraseRetiree(unittest.TestCase):
    def test_probleme_clos_quand_la_phrase_est_retiree(self):
        """Une vidéo en simulation dont une phrase absurde est retirée par les règles : son problème de voix est clos."""
        from robot import principal, controle
        os.environ["SIMULATION"] = "1"
        vrai = principal.script_simulation
        def script(s):
            d = vrai(s)
            d["phrases"].insert(5, dict(voix="18 7 18", ecrit="18 7 18", ecran="", image=""))
            return d
        verif = controle.controle_video
        def faux_controle(fichier, sc, dossier, B, *a, **k):     # la voix de la phrase absurde est jugée mauvaise
            i = next((n for n, p in enumerate(sc["phrases"]) if p["ecrit"] == "18 7 18"), None)
            if i is not None:
                B.ouvrir("voix", "voix et sous-titres ne correspondent pas (0%)", controle.uid(sc, i))
            return {}
        principal.script_simulation, controle.controle_video = script, faux_controle
        try:
            faites = principal.creer(1, libre="Sujet avec une phrase absurde")
        finally:
            principal.script_simulation, controle.controle_video = vrai, verif
            os.environ.pop("SIMULATION", None)
        v = faites[0]
        self.assertNotIn("18 7 18", v["texte"])
        self.assertFalse([l for l in v["controles"]["lignes"] if not l["corrige"] and "0%" in l["probleme"]])


class TestCreditsIA(unittest.TestCase):
    def _avec(self, reponses):
        """reponses : {fournisseur: exception ou None (= répond)}"""
        from robot import credits, ia
        import urllib.error, io
        def appel(fourn, modele, messages, t, m):
            e = reponses.get(fourn)
            if e:
                raise urllib.error.HTTPError("u", e[0], "x", {}, io.BytesIO(e[1].encode()))
            return '{"ok": true}'
        ancien, env = ia._appel, dict(os.environ)
        ia._appel = appel
        for f in ia.ORDRE:
            if ia.FOURNISSEURS[f]["cle"]:            # OVH : appelé sans clé
                os.environ[ia.FOURNISSEURS[f]["cle"]] = "x"
        avant_or = ia._modeles_openrouter
        ia._modeles_openrouter = lambda vision=False: ("m:free",)
        try:
            return credits.verifier(1, 0, journal=lambda *_: None)
        finally:
            ia._appel, ia._modeles_openrouter = ancien, avant_or
            os.environ.clear(); os.environ.update(env)

    def test_saturees_mise_en_attente(self):
        ok, resume, detail = self._avec({"mistral": (402, "You need a subscription"), "groq": (429, "Rate limit (RPD) per day"),
                                         "gemini": (429, "quota per day"), "openrouter": (429, "free-models-per-day"),
                                         "github": (429, "UserByModelByDay"), "cerebras": (429, "tokens per day"),
                                         "cloudflare": (429, "daily neurons"), "zai": (429, "quota")})
        self.assertFalse(ok)
        self.assertIn("abonnement", detail["mistral"]["raison"])
        self.assertIn("limite du jour", detail["openrouter"]["raison"])

    def test_assez_d_ia(self):
        ok, resume, detail = self._avec({"mistral": (402, "You need a subscription")})
        self.assertTrue(ok, resume)

    def test_places(self):
        from robot import credits
        self.assertEqual(credits.places(0), credits.MAX_EN_MEME_TEMPS)
        self.assertEqual(credits.places(5), 0)

    def test_fournisseur_sans_abonnement_plus_essaye(self):
        from robot import ia
        ia._SAUTES.discard("mistral")
        ia._mort("mistral", "m", 402, '{"message":"You need a subscription to access this API."}')
        self.assertIn("mistral", ia._SAUTES)
        ia._SAUTES.discard("mistral")


class TestPhrasesNombres(unittest.TestCase):
    def test_normaliser_et_ajouts_refusent_les_nombres(self):
        from robot import controle, ecrire, ia
        d = {"titre": "t", "accroche": "A", "phrases": [dict(voix=f"Phrase numéro {k} avec assez de mots ici.") for k in range(9)]
             + [dict(voix="74"), dict(voix="2026"), dict(voix="Et toi, tu en penses quoi ?")]}
        n = ecrire.normaliser(d, {"titre": "t"}, "buzz", "x")
        self.assertFalse([p for p in n["phrases"] if p["ecrit"] in ("74", "2026")])
        script = {"phrases": [dict(voix="Une phrase.", ecrit="Une phrase.") for _ in range(3)] + [dict(voix="Et toi ?", ecrit="Et toi ?")]}
        ancien = ia.demander_json
        ia.demander_json = lambda *a, **k: ({"phrases": {}, "ajouts": [{"voix": "74"}, {"voix": "2"},
                                             {"voix": "Les avocats ont tenté de reporter la peine."}]}, "x")
        try:
            B = controle.Bulletin()
            texte_court = controle.regles_texte
            controle.regles_texte = lambda s: [(None, "trop court", False)] if len(s["phrases"]) < 5 else []
            controle.controle_texte(script, [], B, journal=lambda *_: None)
        finally:
            ia.demander_json = ancien; controle.regles_texte = texte_court
        ecrits = [p["ecrit"] for p in script["phrases"]]
        self.assertNotIn("74", ecrits); self.assertNotIn("2", ecrits)
        self.assertIn("Les avocats ont tenté de reporter la peine.", ecrits)


class TestPrononciation(unittest.TestCase):
    def test_mise_en_forme_et_sigles(self):
        from robot import prononciation as P
        d = {"Ferguson": "Feurgueusonne"}
        t = P.pour_voix("Bob Ferguson accuse l'ICE et la FIFA, à 18h30, n° 3, Louis XIV, 50 %.", d)
        self.assertIn("Feurgueusonne", t)
        self.assertIn("i cé eu", t)
        self.assertIn("fifa", t)
        self.assertIn("dix-huit heures trente", t)
        self.assertIn("numéro trois", t)
        self.assertIn("Louis quatorze", t)          # (12/12) chiffres romains lus
        self.assertIn("pour cent", t)
        self.assertEqual(P.pour_voix("le 1er et la 2e", {}), "le premier et la deuxième")

    def test_candidats_et_espeak(self):
        from robot import prononciation as P
        entendus = [(m, 0, 0) for m in "Le gouverneur Bob a parlé".split()]
        self.assertEqual(P.candidats("Le gouverneur Bob Ferguson a parlé.", entendus), ["Ferguson"])
        self.assertEqual(P.candidats("Le gouverneur a parlé longuement.", [(m, 0, 0) for m in "Le gouverneur a parlé".split()]), [])
        francais = P.ipa_vers_francais(P.ipa("Ferguson"))
        if francais:                                  # eSpeak-NG présent (installé avec Kokoro)
            self.assertTrue(francais.startswith("f"))

    def test_l_auteur_passe_avant_le_robot(self):
        from robot import prononciation as P, commun
        vrai = commun.lire
        commun.lire = lambda n: {"mots": {"Gueye": {"dire": "Gaille", "source": "robot"}, "Newsom": {"dire": "Niouzeum", "source": "auteur"}}}
        try:
            P.oublier_cache()
            d = P.charger()
        finally:
            commun.lire = vrai; P.oublier_cache()
        self.assertEqual(d["Gueye"], "Gaille"); self.assertEqual(d["Newsom"], "Niouzeum")


class TestModelesDeSecours(unittest.TestCase):
    def test_retires_sautes_et_secours_ajoutes(self):
        from robot import ia
        ancien = dict(ia._EN_LIGNE)
        ia._EN_LIGNE.update({
            "groq": {"openai/gpt-oss-120b": {"context_window": 131072}, "qwen/qwen3.8-27b": {},
                     "meta-llama/llama-4-nouveau": {"context_window": 131072}, "whisper-large-v3": {},
                     "playai-tts": {}, "nouveau-modele": {"context_window": 32000}},
            "mistral": {"mistral-small-latest": {"capabilities": {"vision": True}},
                        "pixtral-large-latest": {"capabilities": {"vision": True, "completion_chat": True}},
                        "mistral-embed": {"capabilities": {}}},
            "gemini": {"gemini-flash-latest": {}, "gemini-3-flash": {}, "gemini-2.5-flash-preview-tts": {},
                       "gemini-2.5-flash-image": {}, "gemini-3.1-flash-lite-image": {},
                       "text-embedding-004": {}}})
        try:
            g = ia.modeles("groq")
            self.assertEqual(g[0], "openai/gpt-oss-120b")                  # préféré encore publié, en tête
            self.assertNotIn("openai/gpt-oss-20b", g)                      # préféré retiré : sauté
            self.assertIn("nouveau-modele", g)                             # secours ajouté
            self.assertFalse({"whisper-large-v3", "playai-tts"} & set(g))
            gv = ia.modeles("groq", vision=True)
            self.assertEqual(gv[0], "qwen/qwen3.8-27b")
            self.assertIn("meta-llama/llama-4-nouveau", gv)
            self.assertNotIn("nouveau-modele", gv)
            mv = ia.modeles("mistral", vision=True)
            self.assertEqual(mv, ("mistral-small-latest", "pixtral-large-latest"))
            gm = ia.modeles("gemini", vision=True)
            self.assertEqual(gm, ("gemini-flash-latest", "gemini-3-flash"))
        finally:
            ia._EN_LIGNE.clear(); ia._EN_LIGNE.update(ancien)

    def test_liste_inconnue_garde_les_preferes(self):
        from robot import ia
        ancien = dict(ia._EN_LIGNE)
        ia._EN_LIGNE["groq"] = None
        try:
            self.assertEqual(ia.modeles("groq"), ia.FOURNISSEURS["groq"]["modeles"])
        finally:
            ia._EN_LIGNE.clear(); ia._EN_LIGNE.update(ancien)


class TestLimiteDuJour(unittest.TestCase):
    def test_gemini_seul_le_modele_ecarte(self):
        from robot import ia
        ia._mort("gemini", "gemini-flash-latest", 429, '{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}')
        self.assertIn(("gemini", "gemini-flash-latest"), ia._MORTS)
        self.assertNotIn("gemini", ia._SAUTES)
        ia._mort("gemini", "gemini-2.5-flash", 429, "You exceeded your current quota, please check your plan and billing details.")
        self.assertIn(("gemini", "gemini-2.5-flash"), ia._MORTS)
        self.assertNotIn("gemini", ia._SAUTES)
        ia._MORTS.discard(("gemini", "gemini-2.5-flash"))
        ia._mort("mistral", "m", 402, '{"message": "You need a subscription"}')
        self.assertIn("mistral", ia._SAUTES); ia._SAUTES.discard("mistral")
        ia._mort("openrouter", "x:free", 429, "Rate limit exceeded: free-models-per-day")
        self.assertIn("openrouter", ia._SAUTES)
        ia._MORTS.discard(("gemini", "gemini-flash-latest")); ia._SAUTES.discard("openrouter")


class TestPublierAVerifier(unittest.TestCase):
    def test_description_vide_remplacee(self):
        from robot.controle import description_secours
        v = {"titre": "Bois de l'Arche", "description": "  ", "question": "Tu y crois ?"}
        self.assertEqual(description_secours(v), "Bois de l'Arche 👀\nTu y crois ?")
        self.assertEqual(description_secours({"titre": "x", "description": "déjà là"}), "déjà là")

    def test_a_verifier_cochee_puis_retiree(self):
        from robot import commande
        file = {"videos": [{"id": "v1", "titre": "T", "statut": "a_verifier"}]}
        anciens = commande.lire, commande.ecrire, commande.noter, commande.publier.mettre_a_jour
        commande.lire = lambda n: file; commande.ecrire = lambda n, d: None; commande.noter = lambda *a, **k: None
        commande.publier.mettre_a_jour = lambda f: f
        try:
            commande.appliquer("a_publier", "v1", "")
            self.assertEqual(file["videos"][0]["statut"], "a_publier"); self.assertTrue(file["videos"][0]["force"])
            commande.appliquer("retirer", "v1", "")
            self.assertEqual(file["videos"][0]["statut"], "a_verifier"); self.assertNotIn("force", file["videos"][0])
        finally:
            commande.lire, commande.ecrire, commande.noter, commande.publier.mettre_a_jour = anciens


class TestAuditComplet(unittest.TestCase):
    def test_buzz_regroupe_avec_les_hashtags(self):
        """25/11 : `ecrire` désignait la fonction d'enregistrement ET le module d'écriture → regroupement du buzz en panne."""
        from robot import buzz, ia
        ancien = ia.demander_json
        ia.demander_json = lambda *a, **k: ({"sujets": [{"titre": "Sujet", "videos": [0], "hashtags": "#chat #insolite"}]}, "x")
        try:
            liste = [dict(texte="Un chat", compte="c", vues=1, jaime=1, commentaires=1)]
            s = buzz.grouper(liste, journal=lambda *a: None)
            self.assertEqual(s[0]["titre"], "Sujet")                # formé par l'IA, pas « une vidéo = un sujet »
            self.assertEqual(s[0]["hashtags"], ["chat", "insolite"])
        finally:
            ia.demander_json = ancien

    def test_buffer_sans_reponse_jamais_renvoye(self):
        from robot import publier
        appels = []
        anciens = publier._gql, publier.compte
        publier.compte = lambda R: {"id": "c", "nom": "n"}
        def gql(req):
            appels.append(req)
            raise publier.ErreurBuffer("Buffer injoignable : timed out")
        publier._gql = gql
        try:
            with self.assertRaises(publier.ErreurBuffer):
                publier.envoyer({"url": "https://x/v.mp4", "description": "d", "hashtags": []}, {})
            self.assertEqual(len(appels), 1)                  # UN seul envoi : jamais de double publication
        finally:
            publier._gql, publier.compte = anciens


class TestTousLesFichiers(unittest.TestCase):
    def test_chaque_fichier_du_robot_se_charge(self):
        """25/11 : sante.py cassé (commentaire au milieu d'une ligne) sans qu'aucun test ne le voie."""
        import importlib, pkgutil, robot
        for m in pkgutil.iter_modules(robot.__path__):
            if m.name != "chatterbox_voix":                   # tourne dans son propre espace Python
                importlib.import_module(f"robot.{m.name}")


class TestRealisateur(unittest.TestCase):
    """Nouveau style (26/11) : l'IA réalisatrice propose, le robot contrôle tout ce qu'elle propose."""
    def _script(self):
        ph = ["Mercredi soir, au Caire, un camion-citerne se renverse.", "Le bilan : 31 morts.", "Une voiture touche le camion.",
              "Le camion se couche et prend feu.", "Le conducteur a été arrêté.", "Et toi, faut-il interdire ces camions ?"]
        return {"titre": "Camion-citerne en feu", "lieu": "", "question": ph[-1], "phrases": [{"ecrit": p} for p in ph]}

    def test_controle_de_ce_que_propose_l_ia(self):
        from robot import realisateur as R
        articles = [{"titre": "Le Caire", "texte": "Le ministre a déclaré : « Nous allons revoir les règles ». Bilan de 31 morts et 21 blessés."}]
        d = {"titre": "Camion en feu : 31 morts", "cles": {"1": ["31", "inventé"]}, "scenes": [
            {"phrases": [0], "type": "chiffre", "valeur": "48", "unite": "morts"},                 # chiffre inventé
            {"phrases": [1], "type": "chiffre", "valeur": "31", "unite": "morts"},
            {"phrases": [2, 3], "type": "3d", "decor": "lune", "objets": [{"id": "c", "type": "citerne"}, {"id": "x", "type": "soucoupe"}],
             "actions": [{"objet": "c", "faire": "se_coucher", "phrase": 3}, {"objet": "x", "faire": "voler"}, {"objet": "c", "faire": "danser"}]},
            {"phrases": [4], "type": "citation", "texte": "Je suis innocent", "auteur": "le conducteur"},  # citation absente
        ]}
        a = R.valider(d, self._script(), articles, journal=lambda *x: None)
        sc = a["scenes"]
        self.assertEqual([x for s in sc for x in s["phrases"]], list(range(6)))     # toutes les phrases, dans l'ordre
        self.assertNotEqual(sc[0].get("valeur"), "48")                               # chiffre inventé remplacé
        self.assertEqual(sc[1]["valeur"], "31")
        trois = next(s for s in sc if s["type"] == "3d")
        self.assertEqual([o["type"] for o in trois["objets"]], ["citerne"])          # objet inconnu écarté
        self.assertEqual([x["faire"] for x in trois["actions"]], ["se_coucher"])     # action inconnue écartée
        self.assertEqual(trois["decor"], "route")
        self.assertNotIn("citation", [s["type"] for s in sc])                        # fausse citation refusée
        self.assertEqual(sc[-1]["type"], "question"); self.assertEqual(sc[-1]["phrases"], [5])
        self.assertEqual(a["cles"][1], ["31"])                                       # mot absent de la phrase écarté

    def test_sans_ia_scenes_sures(self):
        from robot import realisateur as R
        a = R.valider({}, self._script(), [], journal=lambda *x: None)
        self.assertEqual([x for s in a["scenes"] for x in s["phrases"]], list(range(6)))
        self.assertEqual(a["scenes"][-1]["type"], "question")
        self.assertIn("**", a["titre"])

    def test_numeros_de_phrases_en_secondes(self):
        from robot import realisateur as R
        s = self._script()
        anim = {"titre": "t", "lieu_date": "", "source": "", "cles": {}, "scenes": [
            {"phrases": [0, 1], "type": "chiffre", "valeur": "31"},
            {"phrases": [2, 3, 4], "type": "3d", "decor": "autoroute", "objets": [{"id": "c", "type": "citerne", "voie": 2, "position": 0}],
             "actions": [{"objet": "c", "faire": "avancer", "phrase": 3, "duree": 2, "vers_position": 50}], "reperes": [{"objet": "c", "texte": "le camion", "phrase": 2}]},
            {"phrases": [5], "type": "question", "texte": "?"}]}
        debuts = [0, 3, 6, 9, 12, 15]
        sb = R.pour_rendu(anim, s, debuts, [], 19.0)
        self.assertTrue(sb["scenes"][0]["implicite"])                  # un encadré n'est jamais posé sur du vide : carte dessous
        self.assertEqual((sb["scenes"][0]["debut"], sb["scenes"][0]["fin"]), (0, 6))
        sc = sb["scenes"][1:]
        self.assertEqual([(x["debut"], x["fin"]) for x in sc], [(0, 6), (6, 15), (15, 19.0)])
        act = sc[1]["actions"][0]
        self.assertEqual(act["a"], 3); self.assertEqual(act["vers"], [50.0, sc[1]["objets"][0]["z"]])
        self.assertEqual(sc[1]["reperes"][0]["a"], 0)
        self.assertTrue(sc[1]["mention"].startswith("Reconstitution · plan simplifié"))


class TestIADeSecours(unittest.TestCase):
    def test_github_models_et_cles_facultatives(self):
        from robot import ia
        ancien, env = dict(ia._EN_LIGNE), dict(os.environ)
        ia._EN_LIGNE["github"] = {"openai/gpt-4.1-mini": {"supported_input_modalities": ["text", "image"]},
                                  "openai/gpt-4o-mini": {"supported_input_modalities": ["text", "image"]},
                                  "deepseek/deepseek-r1": {"supported_input_modalities": ["text"], "rate_limit_tier": "custom"},
                                  "openai/text-embedding-3-small": {"supported_input_modalities": ["text"], "rate_limit_tier": "embeddings"}}
        try:
            self.assertEqual(ia.modeles("github", vision=True)[:2], ("openai/gpt-4.1-mini", "openai/gpt-4o-mini"))
            self.assertNotIn("deepseek/deepseek-r1", ia.modeles("github", vision=True))      # ne voit pas les images
            self.assertNotIn("openai/text-embedding-3-small", ia.modeles("github"))
            os.environ.pop("CLOUDFLARE_ACCOUNT_ID", None); os.environ["CLOUDFLARE_API_TOKEN"] = "x"
            self.assertFalse(ia.a_cle("cloudflare"))                                         # il faut aussi le n° de compte
            os.environ["CLOUDFLARE_ACCOUNT_ID"] = "abc"
            self.assertTrue(ia.a_cle("cloudflare"))
            self.assertIn("abc", ia.FOURNISSEURS["cloudflare"]["url"].format(**os.environ))
            self.assertNotIn("github", ia.VISION_ORDRE)          # GitHub Models fermé le 30/07/2026
            self.assertNotIn("github", ia.ORDRE)
            self.assertNotIn("github", [f for f, _ in ia.GRANDS])
        finally:
            ia._EN_LIGNE.clear(); ia._EN_LIGNE.update(ancien); os.environ.clear(); os.environ.update(env)


class TestScenesDeSecours(unittest.TestCase):
    def test_ni_date_ni_faux_pictogramme(self):
        from robot import realisateur as R
        f = lambda x: R._secours({"phrases": [{"ecrit": x}]}, 0, 0)
        self.assertEqual(f("Le compte a publié le 5 novembre 2025 un visuel.")["type"], "icone")   # une date n'est pas un « chiffre »
        self.assertNotEqual(f("NBC diffusera un replay jeudi.")["emoji"], "🎮")                     # « jeu » dans « jeudi »
        self.assertEqual(f("Le report pourrait coûter 2000 dollars.")["unite"], "dollars")


class TestMenageClassique(unittest.TestCase):
    def test_seul_le_nouveau_style_reste(self):
        from robot import commande
        file = {"videos": [{"id": "a", "titre": "A", "statut": "nouvelle", "style": "anime"},
                           {"id": "b", "titre": "B", "statut": "ecartee"}, {"id": "c", "titre": "C", "statut": "publiee", "style": "classique"}]}
        anciens = commande.lire, commande.ecrire, commande.noter, commande.publier.mettre_a_jour, commande.depot.supprimer_release
        supprimees = []
        commande.lire = lambda n: file; commande.ecrire = lambda n, d: None; commande.noter = lambda *a, **k: None
        commande.publier.mettre_a_jour = lambda f: f; commande.depot.supprimer_release = supprimees.append
        try:
            commande.appliquer("menage_classique", "", "")
        finally:
            commande.lire, commande.ecrire, commande.noter, commande.publier.mettre_a_jour, commande.depot.supprimer_release = anciens
        self.assertEqual([v["id"] for v in file["videos"]], ["a"])
        self.assertEqual(len(supprimees), 2)


class TestGabarits(unittest.TestCase):
    def test_recette_accident(self):
        from robot import gabarits
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in ["Au Caire, un camion se renverse.", "31 morts.", "La route est chargée.",
                  "Une voiture touche le camion.", "Le camion se couche.", "Il prend feu.", "27 véhicules brûlent.", "Les secours arrivent.",
                  "Le conducteur est arrêté.", "Et toi ?"]]}
        f = {"type": "accident_route", "lieu": "Le Caire, Égypte", "pays": ["EGY"],
             "acteurs": [{"id": "c", "type": "citerne", "role": "le camion"}, {"id": "v", "type": "voiture", "role": "une voiture"}],
             "deroule": [{"phrase": 3, "qui": "v", "action": "heurter", "cible": "c"}, {"phrase": 4, "qui": "c", "action": "se_coucher"},
                         {"phrase": 5, "qui": "c", "action": "bruler"}, {"phrase": 9, "qui": "x", "action": "voler"}],
             "chiffres": [{"phrase": 1, "valeur": "31", "unite": "morts"}, {"phrase": 6, "valeur": "27", "unite": "véhicules"}]}
        a = gabarits.composer(f, script)
        types = [s["type"] for s in a["scenes"]]
        self.assertEqual(types[0], "3d"); self.assertIn("carte", types[1:3]); self.assertEqual(types[-1], "question")
        self.assertTrue(a["scenes"][0]["accroche"])                                          # moment fort dès la 1re phrase
        self.assertEqual({x["phrase"] for x in a["scenes"][0]["actions"]}, {0})
        self.assertIn("3d", types); self.assertEqual(types.count("chiffre"), 1)
        # pendant la 3D, le chiffre ne cache plus l'action : étiquette « 27 VÉHICULES » par-dessus
        self.assertIn("27 véhicules", [e.get("texte") for s in a["scenes"] for e in s.get("etiquettes") or [] if isinstance(e, dict)])
        self.assertEqual([x for s in a["scenes"] for x in s["phrases"]], list(range(10)))      # chaque phrase une fois, dans l'ordre
        trois = next(s for s in a["scenes"] if s["type"] == "3d" and not s.get("accroche"))
        self.assertIn(("v", "heurter"), [(x["objet"], x["faire"]) for x in trois["actions"]])
        self.assertNotIn("x", [x["objet"] for x in trois["actions"]])                        # acteur inconnu : action ignorée
        self.assertIn("suite", types)                                                         # la 3D revient après l'encadré

    def test_heures_chapitres_jauge_maquette(self):
        """D'après bonnequestion.tv : horloge + chapitres (heures vraiment dites), jauge de vitesse, vue maquette."""
        from robot import gabarits
        dits = ["Ce concert va s'arrêter.", "Paris, 21 h 40.", "Trois hommes arrivent.", "Ils roulent à 143 km/h.",
                "22 h 15 : la police entre.", "Un incendie éclate à 23 h.", "Le bilan est lourd.", "Et toi ?"]
        f = {"heures": [{"phrase": 1, "heure": "21 h 40", "etape": "l'attaque"}, {"phrase": 4, "heure": "22 h 15", "etape": "LA POLICE"},
                        {"phrase": 5, "heure": "4 h 00", "etape": "INVENTÉE"}, {"phrase": 3, "heure": "21 h 50"}]}
        h = gabarits._heures(f, len(dits), dits)
        self.assertEqual([(x["phrase"], x["heure"], x["chapitre"]) for x in h], [(1, "21:40", "L'ATTAQUE"), (4, "22:15", "LA POLICE")])
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        a = gabarits.composer({"type": "manifestation", "lieu": "Paris, France", "pays": ["FRA"],
                               "chiffres": [{"phrase": 3, "valeur": "143", "unite": "km/h"}]}, script)
        self.assertIn("jauge", [s["type"] for s in a["scenes"]])
        self.assertEqual(next(s for s in a["scenes"] if s["type"] == "3d")["vue"], "iso")

    def test_reconstitution_complete(self):
        """L'auteur (27/11) : « tu ne reconstitues pas entièrement les faits » : chaque étape dite est montrée."""
        from robot import gabarits, realisateur
        dits = ["Au Caire, un camion-citerne se renverse.", "31 morts.", "La route est chargée.", "Une voiture percute le camion.",
                "Le camion se couche sur la route.", "L'essence se répand et prend feu.", "27 véhicules brûlent.",
                "Les secours arrivent en nombre.", "Le conducteur est arrêté.", "Et toi ?"]
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        a = gabarits.composer({"type": "accident_route", "lieu": "Le Caire", "acteurs": [], "deroule": []}, script)
        trois = next(s for s in a["scenes"] if s["type"] == "3d" and not s.get("accroche"))
        faits = {(x["faire"], x["phrase"]) for x in trois["actions"]}
        for attendu in [("heurter", 3), ("se_coucher", 4), ("deverser", 5), ("bruler", 5), ("bruler", 6)]:
            self.assertIn(attendu, faits)
        self.assertTrue(any(o["type"] == "citerne" for o in trois["objets"]))
        self.assertTrue(any(o["type"] == "ambulance" for o in trois["objets"]))           # les secours
        self.assertGreaterEqual(sum(1 for o in trois["objets"] if o["id"].startswith("bouchon")), 6)
        # un plan de caméra par étape, le choc en premier
        acts = [dict(x, a=float(x["phrase"]) * 3) for x in trois["actions"]]
        cam = realisateur.plans_camera(acts, trois["objets"], "principal", 30)
        self.assertGreaterEqual(len(cam), 6)
        self.assertEqual(gabarits.type_du_texte("Une énorme explosion dans une usine de l'armée"), "explosion")
        self.assertEqual(gabarits.type_du_texte("Un jet privé s'écrase en Floride"), "crash_avion")

    def test_scenario_plan_par_plan(self):
        """Scénario de l'IA (reconstitution.py) : tout est vérifié, puis il commande la 3D, les angles et les étiquettes."""
        from robot import gabarits, realisateur, reconstitution
        dits = ["Le choc fait 31 morts.", "Mercredi soir au Caire.", "Un camion-citerne roule.", "Une voiture le percute.",
                "Il se renverse.", "L'essence prend feu.", "Les pompiers arrosent.", "Et toi ?"]
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        rep = {"decor": "autoroute", "moment": "nuit",
               "objets": [{"id": "c", "type": "citerne", "voie": 2, "position": -40}, {"id": "v", "type": "voiture", "voie": 9, "position": -60},
                          {"id": "p", "type": "pompiers", "position": -120}, {"id": "x", "type": "soucoupe"}],
               "plans": [{"phrase": 2, "cadre": "suivi", "actions": [{"objet": "c", "faire": "avancer", "vers_position": 0}]},
                         {"phrase": 3, "cadre": "cote", "actions": [{"objet": "v", "faire": "heurter", "cible": "c"},
                                                                    {"objet": "v", "faire": "teleporter"}], "etiquette": "120 KM/H"},
                         {"phrase": 4, "cadre": "face", "actions": [{"objet": "c", "faire": "se_coucher"}], "etiquette": "LE CHOC"},
                         {"phrase": 6, "cadre": "large", "actions": [{"objet": "p", "faire": "arroser", "cible": "c"}]},
                         {"phrase": 5, "actions": [{"objet": "c", "faire": "bruler"}]},          # dans le désordre : remis en ordre
                         {"phrase": 7, "actions": [{"objet": "c", "faire": "exploser"}]}]}        # la question : jamais
        sc = reconstitution.valider(rep, script, journal=lambda *_: None)
        self.assertEqual([o["id"] for o in sc["objets"]], ["c", "v", "p"])                     # type inconnu retiré
        self.assertEqual(sc["objets"][1]["voie"], 3)                                            # voie ramenée dans 1-3
        self.assertEqual([p["phrase"] for p in sc["plans"]], [2, 3, 4, 5, 6])
        self.assertEqual(sc["plans"][1]["etiquette"], "")                                       # « 120 » n'est pas dans le texte
        self.assertEqual([a["faire"] for a in sc["plans"][1]["actions"]], ["heurter"])          # action inconnue retirée
        f = {"type": "accident_route", "lieu": "Le Caire", "_scenario": sc}
        a = gabarits.composer(f, script)
        trois = next(s for s in a["scenes"] if s["type"] == "3d" and not s.get("accroche"))
        self.assertIn(("p", "arroser", "c"), [(x["objet"], x["faire"], x.get("cible")) for x in trois["actions"]])
        self.assertEqual(trois["cadres"].get(4), "face")
        self.assertNotIn("cadres", a["scenes"][0])                                              # l'accroche a ses plans
        self.assertIn("LE CHOC", [e["texte"] for s_ in a["scenes"] for e in s_.get("etiquettes") or [] if isinstance(e, dict)])
        cam = realisateur.plans_camera([dict(x, a=x["phrase"] * 3.0) for x in trois["actions"]], trois["objets"], "c", 30,
                                       [(9.0, "cote", "c"), (12.0, "face", "c"), (15.0, "interieur", "v")])
        self.assertNotIn("interieur", [c["_cle"] for c in cam])        # (28/11 : plus de plan serré, ni vue du conducteur)
        self.assertEqual(gabarits.type_du_texte("Explosion dans une usine de munitions"), "explosion")

    def test_explosion_toujours_montree(self):
        """Vidéo de l'Iowa (27/11) : « deux détonations », usine de munitions → explosion, fumée, décor usine."""
        from robot import gabarits
        dits = ["L'armée a fait exploser un stock.", "C'était dans une usine de munitions.", "Le stock était instable.",
                "Deux détonations rapides ont retenti.", "Un immense nuage de fumée.", "Les habitants ont été évacués.", "Et toi ?"]
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        a = gabarits.composer({"type": "explosion", "lieu": "Middletown, Iowa"}, script)
        trois = next(s for s in a["scenes"] if s["type"] == "3d" and not s.get("accroche"))
        faits = {(x["faire"], x["phrase"]) for x in trois["actions"]}
        self.assertIn(("exploser", 3), faits); self.assertIn(("bruler", 4), faits)
        self.assertEqual(trois["decor"], "usine")
        self.assertEqual(next(o for o in trois["objets"] if o["id"] == "principal")["type"], "entrepot")

    def test_apres_evenement_montre(self):
        """Iowa (27/11) : la 2e moitié restait figée → barrières, mousse des pompiers, drone, experts sont montrés."""
        from robot import gabarits
        dits = ["L'armée a fait exploser un stock.", "C'était dans une usine de munitions.", "Deux détonations ont retenti.",
                "Des barrières en terre ont été installées.", "De la mousse a été utilisée.", "Un drone a filmé le nuage.",
                "Des échantillons d'air ont été prélevés.", "Et toi ?"]
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        a = gabarits.composer({"type": "explosion", "lieu": "Middletown, Iowa"}, script)
        trois = next(s for s in a["scenes"] if s["type"] == "3d" and not s.get("accroche"))
        faits = {(x["objet"], x["faire"]) for x in trois["actions"]}
        for attendu in [("barrieres", "apparaitre"), ("pompiers", "arroser"), ("drone", "voler"), ("techniciens", "avancer")]:
            self.assertIn(attendu, faits)
        self.assertNotIn("barrieres", [o["id"] for o in gabarits.composer({"type": "explosion", "lieu": "Londres"},
            {"titre": "t", "phrases": [{"ecrit": p} for p in ["Une explosion en Angleterre.", "Une usine.", "Elle explose.", "Et toi ?"] * 2]})
            ["scenes"][0].get("objets") or []])

    def test_meteo_reste_sur_la_carte(self):
        from robot import gabarits
        script = {"titre": "t", "phrases": [{"ecrit": "Le Jura en vigilance orange."}] * 7 + [{"ecrit": "Et chez toi ?"}]}
        a = gabarits.composer({"type": "meteo", "lieu": "Jura", "departements": ["39"], "chiffres": [{"phrase": 3, "valeur": "100", "unite": "mm"}]}, script)
        self.assertNotIn("3d", [s["type"] for s in a["scenes"]])
        self.assertEqual(a["scenes"][0]["effet"], "pluie")


class TestPhonetiqueEtBruitages(unittest.TestCase):
    """27/11 : prononciation française de référence (WikiPron), mots courants (Lexique) ; bruitages des reconstitutions."""

    def test_api_vers_ecrit(self):
        from robot import phonetique
        self.assertEqual(phonetique.api_fr_vers_ecrit("w a ʃ i ŋ t ɔ n"), "ouachingtonne")
        self.assertEqual(phonetique.api_fr_vers_ecrit("ʒ ɑ̃"), "jan")
        self.assertEqual(phonetique.api_fr_vers_ecrit("s j a t œ l"), "syateule")

    def test_hors_ligne_sans_plantage(self):
        from robot import phonetique
        anciens = phonetique._PRON, phonetique._MOTS
        try:
            phonetique._PRON, phonetique._MOTS = {"Seattle": ["sjatœl"]}, {"camion"}
            phonetique._COMPLET["fr"] = {}
            self.assertEqual(phonetique.api_fr("Seattle"), "sjatœl")
            self.assertEqual(phonetique.api_fr("Inconnu"), "")
            self.assertTrue(phonetique.mot_courant("Camion"))
        finally:
            phonetique._PRON, phonetique._MOTS = anciens
            phonetique._COMPLET.pop("fr", None)

    def test_evenements_sonores(self):
        from robot import realisateur
        sb = {"duree": 30.0, "scenes": [
            {"type": "3d", "debut": 2.0, "fin": 10.0, "objets": [{"id": "c", "type": "citerne"}, {"id": "a", "type": "ambulance"}],
             "actions": [{"objet": "v", "faire": "heurter", "a": 1.0, "d": 2.0}, {"objet": "c", "faire": "exploser", "a": 4.0},
                         {"objet": "c", "faire": "bruler", "a": 4.2}, {"objet": "a", "faire": "avancer", "a": 12.0}]},
            {"type": "carte", "debut": 20.0, "fin": 30.0}]}
        ev = {e["son"]: e for e in realisateur.evenements_sonores(sb)}
        self.assertEqual(ev["choc"]["t"], 5.0)                       # 2 + 1 + 2 : à l'impact
        self.assertEqual(ev["explosion"]["t"], 6.0)
        self.assertEqual(ev["feu"]["duree"], 13.8)                   # jusqu'au décor suivant (20 s)
        self.assertEqual(ev["sirene"]["t"], 14.0)
        import os
        for f, _ in realisateur.EFFETS.values():
            self.assertTrue(os.path.exists(os.path.join("sons", "reconstitution", f)), f)

    def test_scenario_sans_empilement_ni_absents(self):
        """Iowa r4 (27/11) : 4 entrepôts au même endroit, le président et l'agence sur place → écartés / espacés."""
        from robot import reconstitution
        script = {"phrases": [{"ecrit": p} for p in ["a", "b", "c", "Ça explose.", "Et toi ?"]]}
        rep = {"objets": [{"id": "u", "type": "entrepot", "position": 0}, {"id": "s", "type": "entrepot", "position": 0},
                          {"id": "c1", "type": "camion", "voie": 1, "position": -30}, {"id": "c2", "type": "camion", "voie": 1, "position": -30},
                          {"id": "president", "type": "personne", "role": "le président Trump"}, {"id": "epa", "type": "personne", "role": "l'EPA"},
                          {"id": "temoin", "type": "personne", "role": "un témoin"}],
               "plans": [{"phrase": 3, "actions": [{"objet": "u", "faire": "exploser"}]}]}
        sc = reconstitution.valider(rep, script, journal=lambda *_: None)
        pos = {o["id"]: o["position"] for o in sc["objets"]}
        self.assertNotIn("president", pos); self.assertNotIn("epa", pos); self.assertIn("temoin", pos)
        self.assertGreaterEqual(abs(pos["u"] - pos["s"]), 46)
        self.assertGreaterEqual(abs(pos["c1"] - pos["c2"]), 9)

    def test_toujours_la_carte_du_lieu(self):
        """Gizeh (27/11) : phrases 1 et 2 en encadrés, 3D ensuite → plus aucune carte. Le 1er encadré devient la carte."""
        from robot import gabarits
        dits = ["Flammes sur le Ring Road.", "31 morts en un instant.", "Mercredi 25 novembre.", "Un camion-citerne bascule.",
                "Une voiture le percute.", "Il prend feu.", "Des voitures brûlent.", "Les secours arrivent.", "Et toi ?"]
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        a = gabarits.composer({"type": "accident_route", "lieu": "Le Caire, Égypte", "pays": ["EGY"],
                               "chiffres": [{"phrase": 1, "valeur": "31", "unite": "morts"}],
                               "date": {"phrase": 2, "jour": "25", "mois": "NOVEMBRE"},
                               "deroule": [{"phrase": 4, "qui": "v", "action": "heurter", "cible": "c"}],
                               "acteurs": [{"id": "c", "type": "citerne"}, {"id": "v", "type": "voiture"}]}, script)
        cartes = [s_ for s_ in a["scenes"] if s_["type"] == "carte"]
        self.assertTrue(cartes)
        self.assertIn("31 MORTS", cartes[0]["etiquettes"])

    def test_catastrophes_naturelles_en_3d(self):
        """27/11 (« une multitude d'événements ») : inondation, séisme, feu de forêt, tempête reconstitués en 3D."""
        from robot import gabarits, realisateur
        attendus = {"inondation": ("inonder", "ville"), "seisme": ("trembler", "ville"), "feu_foret": ("bruler", "foret"),
                    "tempete": ("tempete", "foret")}
        for typ, (action, decor) in attendus.items():
            dits = ["Une catastrophe.", "C'était hier.", "Le feu, l'eau, la secousse et le vent arrivent.", "Les dégâts sont lourds.",
                    "Les secours arrivent.", "Le bilan.", "Et toi ?"]
            script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
            a = gabarits.composer({"type": typ, "lieu": "Valence"}, script)
            trois = next(s_ for s_ in a["scenes"] if s_["type"] == "3d" and not s_.get("accroche"))
            self.assertIn(action, [x["faire"] for x in trois["actions"]], typ)
            self.assertEqual(trois["decor"], decor, typ)
            cam = realisateur.plans_camera([dict(x, a=1.0) for x in trois["actions"]], trois["objets"], trois["objets"][0]["id"], 10)
            self.assertTrue(cam, typ)                                                       # jamais sans caméra
        self.assertEqual(gabarits.type_du_texte("Une crue a submergé le village"), "inondation")
        self.assertEqual(gabarits.type_du_texte("Un feu de forêt a brûlé 500 hectares"), "feu_foret")

    def test_nombres_accordes(self):
        from robot import nombres, phonetique
        anciens = dict(phonetique.GENRES)
        try:
            phonetique.GENRES.update({"victimes": "f", "victime": "f", "morts": "m", "mort": "m"})
            self.assertEqual(nombres.dire_les_nombres("31 victimes"), "trente-et-une victimes")
            self.assertEqual(nombres.dire_les_nombres("31 morts"), "trente-et-un morts")
        finally:
            phonetique.GENRES.clear(); phonetique.GENRES.update(anciens)

    def test_coherence_gizeh(self):
        """Gizeh r2 (27/11) : camion-citerne qui « s'élève » à 20 m, voiture qui percute le vide après l'incendie."""
        from robot import gabarits, reconstitution
        dits = ["Un camion s'embrase.", "Au Caire.", "Le liquide s'embrase.", "Des voitures brûlent.", "La fumée noire s'élève.",
                "Les ambulances arrivent.", "Le bilan.", "Un conducteur a été arrêté pour avoir percuté le camion.", "Et toi ?"]
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in dits]}
        rep = {"objets": [{"id": "c", "type": "citerne", "voie": 2, "position": 0}, {"id": "v", "type": "voiture", "voie": 2, "position": -40}],
               "plans": [{"phrase": 2, "actions": [{"objet": "c", "faire": "bruler"}]},
                         {"phrase": 4, "actions": [{"objet": "c", "faire": "voler", "altitude": 20}]},
                         {"phrase": 7, "actions": [{"objet": "v", "faire": "heurter", "cible": "c"}]}]}
        sc = reconstitution.valider(rep, script, journal=lambda *_: None)
        self.assertNotIn("voler", [a["faire"] for p in sc["plans"] for a in p["actions"]])        # un camion ne vole pas
        a = gabarits.composer({"type": "accident_route", "lieu": "Le Caire", "_scenario": sc}, script)
        trois = next(s_ for s_ in a["scenes"] if s_["type"] == "3d" and not s_.get("accroche"))
        choc = next(x for x in trois["actions"] if x["faire"] == "heurter")
        feu = next(x for x in trois["actions"] if x["faire"] == "bruler" and x["objet"] == "c")
        self.assertLessEqual(choc["phrase"], feu["phrase"])                                       # le choc AVANT le feu
        self.assertGreater(float(feu.get("retard") or 0) + feu["phrase"] * 10, choc["phrase"] * 10)

    def test_controle_3d_et_plans_varies(self):
        """27/11 : jamais plus de 6 s sur le même plan ; un plan 3D signalé par l'IA passe en plan large, puis perd son action."""
        from robot import realisateur, controle
        cam = realisateur.plans_camera([{"objet": "c", "faire": "bruler", "a": 1.0}], [{"id": "c", "type": "citerne"}], "c", 30)
        debuts = [c["a"] for c in cam[::2]]
        self.assertTrue(all(3.5 <= b - a <= 8.5 for a, b in zip(debuts, debuts[1:])))   # (28/11 : plans de 3,5 à 8 s)
        script = {"phrases": [{"ecrit": "a"}] * 4, "animation": {"scenes": [{"type": "3d", "phrases": [1, 2],
                  "actions": [{"objet": "c", "faire": "voler", "phrase": 2}, {"objet": "c", "faire": "bruler", "phrase": 2}],
                  "etiquettes": ["X"]}]}}
        f = {2: ("3D : flotte", "anime")}
        self.assertEqual(controle.corriger_anime(script, f, 0, lambda *_: None), 1)
        self.assertEqual(script["animation"]["scenes"][0]["cadres"]["2"], "large")
        controle.corriger_anime(script, f, 1, lambda *_: None)
        self.assertEqual([a["faire"] for a in script["animation"]["scenes"][0]["actions"]], ["bruler"])

    def test_noms_etrangers_avant_la_voix(self):
        """27/11 : « Ring Road » mal prononcé → noms étrangers (toutes langues) préparés avant la 1re prise."""
        from unittest import mock
        from robot import prononciation as P, ia
        P.APPRIS.clear()
        rep = ({"mots": [{"mot": "Ring Road", "langue": "en", "dire": "Rinng Rôde"},
                         {"mot": "Mostafa Madbouly", "langue": "ar", "dire": "Moustafa Madbouli"}]}, "essai")
        with mock.patch.object(ia, "demander_json", return_value=rep):
            P.preparer_etrangers(["Incendie sur le Ring Road, a dit Mostafa Madbouly."], journal=lambda *_: None)
        self.assertIn("Rinng Rôde", P.pour_voix("Incendie sur le Ring Road."))
        self.assertIn("Moustafa Madbouli", P.pour_voix("Mostafa Madbouly a parlé."))
        P.APPRIS.clear()

    def test_equipe_de_controle(self):
        """27/11 : réalisateur critique (corrections sûres avant le rendu) et rédacteur en chef (défaut grave = à vérifier)."""
        from unittest import mock
        from robot import equipe, ia, controle
        script = {"phrases": [{"ecrit": p} for p in ["a", "b", "c", "d", "e"]]}
        anim = {"scenes": [{"type": "3d", "phrases": [1, 2, 3], "objets": [{"id": "c", "type": "citerne"}, {"id": "p", "type": "personne"}],
                            "actions": [{"objet": "c", "faire": "bruler", "phrase": 1}, {"objet": "c", "faire": "voler", "phrase": 2},
                                        {"objet": "p", "faire": "avancer", "phrase": 3}]}]}
        rep = ({"erreurs": [{"explication": "un camion ne vole pas", "correction": {"retirer": 1}},
                            {"explication": "le président n'était pas là", "correction": {"retirer_objet": "p"}}]}, "essai")
        with mock.patch.object(ia, "demander_json", return_value=rep):
            n = equipe.critique_storyboard(script, anim, journal=lambda *_: None)
        self.assertEqual(n, 2)
        self.assertEqual([a["faire"] for a in anim["scenes"][0]["actions"]], ["bruler"])
        self.assertEqual([o["id"] for o in anim["scenes"][0]["objets"]], ["c"])
        self.assertNotIn("_n", anim["scenes"][0]["actions"][0])



class TestCiternePercutee(unittest.TestCase):
    """27/11 : une citerne percutée se déchire et perd son carburant juste après l'impact (toutes les vidéos)."""
    def test_fuite_automatique(self):
        from robot import gabarits
        import inspect
        src = inspect.getsource(gabarits)
        self.assertIn('c.get("type") == "citerne"', src)
        self.assertIn('faire="deverser"', src)

    def test_moteur_dechire_la_citerne(self):
        js = open(os.path.join(os.path.dirname(__file__), "..", "robot", "rendu", "scenes3d.js"), encoding="utf-8").read()
        self.assertIn("function dechirer(", js)
        self.assertIn("MASSES", js)
        self.assertIn("Raycaster(depart", js)       # le trou est posé SUR la tôle, jamais dans le vide


class TestCodeReconstitution(unittest.TestCase):
    """27/11 : code de la reconstitution (robot/physique.py), appliqué à toutes les scènes 3D de toutes les vidéos."""
    def sc(self, objets, actions, decor="autoroute"):
        return dict(type="3d", decor=decor, objets=objets, actions=actions, reperes=[])

    def test_liste_des_regles(self):
        from robot import physique
        codes = [c for c, _ in physique.REGLES]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertGreaterEqual(len(codes), 35)
        self.assertFalse(any(c.startswith("D") for c in codes))

    def test_physique(self):
        from robot import physique
        sc = self.sc([dict(id="c", type="citerne", voie=2, position=-40), dict(id="m", type="maison", position=0, z=-26),
                      dict(id="p", type="personne", position=5, z=9)],
                     [dict(objet="c", faire="voler", phrase=2), dict(objet="m", faire="avancer", phrase=2),
                      dict(objet="m", faire="se_coucher", phrase=3), dict(objet="c", faire="effondrer", phrase=3),
                      dict(objet="p", faire="se_coucher", phrase=3), dict(objet="p", faire="bruler", phrase=3)])
        physique.appliquer(sc, journal=lambda *a: None)
        faits = {(a["objet"], a["faire"]) for a in sc["actions"]}
        self.assertNotIn(("c", "voler"), faits)               # P1
        self.assertNotIn(("m", "avancer"), faits)             # P6
        self.assertIn(("m", "effondrer"), faits)              # P9 : un bâtiment s'effondre
        self.assertIn(("c", "se_coucher"), faits)             # P9 : un véhicule se renverse
        self.assertIn(("p", "se_coucher"), faits)             # règles de décence retirées (27/11, demande de l'auteur)

    def test_chronologie(self):
        from robot import physique
        sc = self.sc([dict(id="v", type="voiture", voie=3, position=-60), dict(id="c", type="citerne", voie=2, position=-40),
                      dict(id="pomp", type="pompiers", voie=1, position=-90)],
                     [dict(objet="c", faire="exploser", phrase=2, duree=1.0), dict(objet="v", faire="heurter", cible="c", phrase=4, duree=2.2),
                      dict(objet="c", faire="avancer", phrase=5, duree=2.0), dict(objet="pomp", faire="avancer", phrase=1, vers_position=-22),
                      dict(objet="pomp", faire="arroser", cible="c", phrase=1)])
        physique.appliquer(sc, journal=lambda *a: None)
        acts = sc["actions"]
        choc = next(a for a in acts if a["faire"] == "heurter")
        boum = next(a for a in acts if a["faire"] == "exploser")
        self.assertLessEqual(choc["phrase"], boum["phrase"])                 # C3 : la cause avant
        self.assertFalse(any(a["objet"] == "c" and a["faire"] == "avancer" for a in acts))   # C1
        self.assertTrue(any(a["objet"] == "c" and a["faire"] == "bruler" for a in acts))     # V1
        self.assertTrue(any(a["objet"] == "c" and a["faire"] == "deverser" for a in acts))   # V3
        pomp = [a for a in acts if a["objet"] == "pomp"]
        self.assertTrue(all(a["phrase"] >= 2 for a in pomp))                # C6 / C7
        arrivee = next(a for a in pomp if a["faire"] == "avancer")
        self.assertGreaterEqual(abs(arrivee["vers_position"] - (-40)), 16)   # E5 : à distance du feu

    def test_espace(self):
        from robot import physique
        sc = self.sc([dict(id="v", type="voiture", voie=2, position=-40), dict(id="w", type="camion", voie=2, position=-40),
                      dict(id="foule", type="foule", position=0, z=8), dict(id="b1", type="immeuble", position=0, z=-26),
                      dict(id="b2", type="immeuble", position=10, z=-26)],
                     [dict(objet="v", faire="heurter", cible="foule", phrase=2)], decor="ville")
        physique.appliquer(sc, journal=lambda *a: None)
        self.assertTrue(any(a["faire"] == "heurter" for a in sc["actions"]))           # (plus de règle D3)
        pos = {o["id"]: o["position"] for o in sc["objets"]}
        self.assertGreaterEqual(abs(pos["v"] - pos["w"]), 7)                           # E1
        self.assertGreaterEqual(abs(pos["b1"] - pos["b2"]), 24)                        # E2

    def test_decor_et_limites(self):
        from robot import physique
        sc = self.sc([dict(id="b", type="bateau", position=0, voie=1)] + [dict(id=f"x{k}", type="voiture", voie=1 + k % 3, position=-20 * k) for k in range(5)],
                     [dict(objet="b", faire="couler", phrase=2)] + [dict(objet=f"x{k}", faire="exploser", phrase=3) for k in range(5)])
        physique.appliquer(sc, journal=lambda *a: None)
        self.assertEqual(sc["decor"], "port")                                         # E4
        self.assertEqual(sum(a["faire"] == "exploser" for a in sc["actions"]), 3)      # L2

    def test_scene_saine_intacte(self):
        """Une bonne scène (choc puis feu, secours après) ne perd rien d'essentiel."""
        from robot import physique
        sc = self.sc([dict(id="c", type="citerne", voie=2, position=-40), dict(id="v", type="voiture", voie=3, position=-62),
                      dict(id="amb", type="ambulance", voie=1, position=-100)],
                     [dict(objet="c", faire="avancer", phrase=2, duree=2.2, vers_position=0),
                      dict(objet="v", faire="heurter", cible="c", phrase=3, duree=2.2),
                      dict(objet="c", faire="se_coucher", phrase=3, duree=1.5), dict(objet="c", faire="bruler", phrase=4, duree=1.0),
                      dict(objet="amb", faire="avancer", phrase=5, duree=3.0, vers_position=-60)])
        physique.appliquer(sc, journal=lambda *a: None)
        faits = {(a["objet"], a["faire"]) for a in sc["actions"]}
        for x in [("c", "avancer"), ("v", "heurter"), ("c", "se_coucher"), ("c", "bruler"), ("amb", "avancer")]:
            self.assertIn(x, faits)
        couche = next(a for a in sc["actions"] if a["faire"] == "se_coucher")
        self.assertGreaterEqual(couche["retard"], 2.2)                                 # C4 : après l'impact


class TestPlansLarges(unittest.TestCase):
    """27/11 : ouverture en plan large, rapproché court sur le seul choc, feu et secours de loin."""
    def test_regles_des_plans(self):
        """28/11 (l'auteur après la r7 : « micro-changements de plan », « plus de plan serré ») : ouverture, plans de 3,5 s au
        moins, tout plan au moins MOYEN (40 m d'un véhicule), feu et secours de loin."""
        from robot import realisateur as R
        objets = [dict(id="c", type="citerne"), dict(id="v", type="voiture"), dict(id="amb", type="ambulance")]
        actions = [dict(objet="c", faire="avancer", a=0.5, d=3), dict(objet="v", faire="heurter", cible="c", a=1.5, d=2.2),
                   dict(objet="v", faire="heurter", cible="c", a=6.0, d=2.2), dict(objet="c", faire="bruler", a=12.0, d=1),
                   dict(objet="amb", faire="avancer", a=18.0, d=3)]
        cam = R.plans_camera(actions, objets, "c", 30)
        coupes = cam[::2]
        self.assertEqual(coupes[0]["a"], 0.0)
        self.assertTrue(all(b["a"] - a["a"] >= R.DUREE_MIN_PLAN - 0.01 for a, b in zip(coupes, coupes[1:])))   # pas de micro-plan
        for c in cam:
            self.assertGreaterEqual(sum(v * v for v in c["pos"]) ** 0.5, 40 - 0.01)       # jamais serré
        self.assertFalse(any(c["_cle"] in ("bruler", "secours", "interieur") for c in cam))

    def test_coupes_sur_la_parole_et_pas_pendant_le_choc(self):
        from robot import realisateur as R
        objets = [dict(id="c", type="citerne"), dict(id="v", type="voiture")]
        actions = [dict(objet="v", faire="heurter", cible="c", a=5.0, d=1.5), dict(objet="c", faire="bruler", a=9.0, d=1)]
        phrases = [0.0, 3.2, 7.9, 12.6, 17.4, 22.0, 26.5]
        cam = R.plans_camera(actions, objets, "c", 30, phrases_t=phrases)
        for c in cam[2::2]:
            self.assertTrue(any(abs(c["a"] - p) < 0.05 for p in phrases) or c["_cle"] in ("heurter", "exploser"), c)
            self.assertFalse(c["_cle"] not in ("heurter",) and 4.5 < c["a"] < 7.0, c)   # pas de coupe en plein choc

    def test_personne_et_salle(self):
        from robot import realisateur as R
        cam = R.plans_camera([dict(objet="p", faire="avancer", a=1.0, d=3)], [dict(id="p", type="personne")], "p", 12, decor="tribunal")
        self.assertTrue(all(sum(v * v for v in c["pos"]) ** 0.5 <= 30 for c in cam))     # dans la salle, pas à 40 m

    def test_accroche_sans_ouverture(self):
        from robot import realisateur as R
        cam = R.plans_camera([dict(objet="v", faire="heurter", cible="c", a=0.2, d=1.4)],
                             [dict(id="c", type="citerne"), dict(id="v", type="voiture")], "c", 4, accroche=True)
        self.assertIn(cam[0]["_cle"], R.DEJA_LARGES)                 # (30/11) que des plans larges, même l'accroche


class TestQueDesPlansLarges(unittest.TestCase):
    """30/11, consigne de l'auteur : « garder QUE des plans larges pour la reconstruction 3D »."""

    def test_aucun_plan_rapproche(self):
        from robot import realisateur as R
        objets = [dict(id="c", type="citerne"), dict(id="v", type="voiture"), dict(id="a", type="ambulance")]
        actions = [dict(objet="v", faire="heurter", cible="c", a=3.0, d=1.5), dict(objet="c", faire="se_coucher", a=5.0, d=1),
                   dict(objet="c", faire="deverser", a=6.0, d=2), dict(objet="c", faire="bruler", a=8.0, d=1),
                   dict(objet="a", faire="avancer", a=14.0, d=3)]
        for accroche in (False, True):
            cam = R.plans_camera(actions, objets, "c", 25, accroche=accroche)
            self.assertTrue(all(c["_cle"] in R.DEJA_LARGES for c in cam), [c["_cle"] for c in cam])
            # et de loin : 40 m au moins de ce qu'on filme
            self.assertTrue(all(sum(v * v for v in c["pos"]) ** 0.5 >= 40 for c in cam))


class TestGizehR3(unittest.TestCase):
    """28/11 : défauts de la vidéo de Gizeh r3 (rendu planté 7 fois, collision perdue, 27 véhicules absents)."""
    def test_cles_melangees_ne_plantent_plus(self):
        from robot import controle
        script = {"animation": {"scenes": [dict(type="3d", cadres={3: "cote"}, actions=[], phrases=[3])]}}
        controle.corriger_anime(script, {4: ("x", "anime")}, 0, journal=lambda *a: None)
        cad = script["animation"]["scenes"][0]["cadres"]
        self.assertTrue(all(isinstance(k, str) for k in cad))
        import json
        json.dumps(script, sort_keys=True)

    def test_bouchon_en_mots(self):
        from robot import gabarits
        phrases = ["Un camion-citerne s'est renversé.", "Il transportait du carburant.", "Le choc a allumé un feu.",
                   "Les flammes ont embrasé plus de deux douzaines de voitures et de motos.", "Le bilan est lourd.",
                   "Le conducteur a perdu le contrôle après une collision.", "Et toi ?"]
        f = {"type": "accident_route", "acteurs": [dict(id="c", type="citerne")], "deroule": [dict(phrase=2, qui="c", action="bruler")]}
        gabarits._completer(f, {"phrases": [{"ecrit": p} for p in phrases]})
        self.assertIn("_bouchon", f)                                     # « deux douzaines » = le feu gagne d'autres véhicules
        choc = next(e for e in f["deroule"] if e["action"] == "heurter")
        self.assertLessEqual(choc["phrase"], 2)                          # collision dite à la fin = jouée avant le feu
        self.assertFalse(any(e["action"] == "deverser" and e["phrase"] == 1 for e in f["deroule"]))   # « transportait du carburant »


class TestGizehR4(unittest.TestCase):
    """28/11 : défauts de la vidéo de Gizeh r4 (accroche sans feu, feu qui cachait le renversement, « renverse » sans
    « se », feux jamais éteints, voiture accidentée qui repartait)."""
    def test_verbes_pronominaux(self):
        from robot.langue import pronominaux as P
        self.assertEqual(P("un camion-citerne chargé de carburant renverse sur le périphérique"),
                         "un camion-citerne chargé de carburant se renverse sur le périphérique")
        self.assertEqual(P("L'avion écrase dans un champ"), "L'avion s'écrase dans un champ")
        for juste in ("Le camion se renverse sur la route", "le policier la renverse sur le sol",
                      "il renverse un piéton sur le trottoir", "Le feu s'est propagé aux maisons"):
            self.assertEqual(P(juste), juste)

    def _scene(self):
        return dict(type="3d", decor="autoroute",
                    objets=[dict(id="c", type="citerne", voie=2, position=0), dict(id="v", type="voiture", voie=2, position=-30),
                            dict(id="b", type="bus", voie=1, position=20)],
                    actions=[dict(objet="v", faire="heurter", cible="c", phrase=2, duree=2.2),
                             dict(objet="c", faire="se_coucher", phrase=2, duree=1.0, retard=2.5),
                             dict(objet="c", faire="bruler", phrase=2, duree=1.0, retard=2.5),
                             dict(objet="b", faire="bruler", phrase=4, duree=1.0),
                             dict(objet="v", faire="avancer", phrase=8, duree=2.0, vers_position=0)])

    def test_feu_apres_renversement_extinction_et_epave_immobile(self):
        from robot import physique
        sc = self._scene()
        phrases = ["Flammes.", "Une citerne se renverse.", "Le choc allume un brasier.", "Fumée.", "Les bus brûlent.",
                   "31 morts.", "Blessés.", "Ambulances.", "Le conducteur est arrêté.", "Enquête.",
                   "Un bulldozer retire les carcasses.", "La route est rouverte.", "Et toi ?"]
        faits = physique.appliquer(sc, lambda *a: None, " ".join(phrases), phrases)
        a = {(x["objet"], x["faire"]): x for x in sc["actions"]}
        self.assertGreaterEqual(a[("c", "bruler")]["retard"], 2.5 + 1.0 + 0.8)          # V7
        # V6 : « carcasses retirées » suppose le feu déjà éteint → il s'éteint pendant la phrase d'avant (r14 du 29/11)
        self.assertEqual(a[("c", "eteindre")]["phrase"], 9)
        self.assertIn(("b", "eteindre"), a)
        self.assertNotIn(("v", "avancer"), a)                                           # C10
        self.assertTrue(any(f.startswith("V6") for f in faits) and any(f.startswith("C10") for f in faits))

    def test_pas_d_extinction_si_le_texte_ne_le_dit_pas(self):
        from robot import physique
        sc = self._scene()
        phrases = ["a", "b", "c", "d", "e", "f", "g", "h", "i", "Et toi ?"]
        physique.appliquer(sc, lambda *a: None, "", phrases)
        self.assertFalse(any(x["faire"] == "eteindre" for x in sc["actions"]))

    def test_accroche_le_drame_dans_la_premiere_seconde(self):
        from robot import gabarits, physique
        sc = self._scene()
        sc["actions"][0:0] = [dict(objet="c", faire="avancer", phrase=2, duree=3.0, vers_position=0)]
        acc = gabarits._accroche(sc)
        physique.appliquer(acc, lambda *a: None, "", ["x"] * 13)
        a = {(x["objet"], x["faire"]): x for x in acc["actions"]}
        self.assertLessEqual(a[("v", "heurter")]["duree"], 0.6)
        self.assertLessEqual(a[("c", "bruler")]["retard"], 1.4)                         # le feu avant la fin de l'accroche
        self.assertGreater(a[("c", "bruler")]["retard"], a[("c", "se_coucher")]["retard"])
        self.assertGreaterEqual(a[("b", "bruler")]["retard"], a[("c", "bruler")]["retard"])   # les voisins après
        v = next(o for o in acc["objets"] if o["id"] == "v")
        self.assertGreaterEqual(v["position"], -15)                                     # la voiture part tout près
        self.assertNotIn(("v", "avancer"), a)


class TestGizehR5(unittest.TestCase):
    """28/11 : défauts de la vidéo de Gizeh r5 (foule sur l'autoroute dès la 1re seconde, caméra dans le brasier, bulldozer
    jamais montré, épaves restées après la réouverture, « BUZZ INSOLITE » pour 31 morts, même fait raconté deux fois)."""
    PHRASES = ["Flammes géantes.", "Un camion-citerne se renverse à Warraq.", "La voiture percute la citerne.", "Le feu prend.",
               "Les bus brûlent.", "31 morts.", "21 blessés.", "40 ambulances arrivent.",
               "Un bulldozer dégage la carcasse devant la foule rassemblée.", "Le conducteur est arrêté.",
               "Après plusieurs heures, la route est rouverte à la circulation.", "Le ministre se rend sur place.", "Et toi ?"]

    def _scene(self, accroche=False):
        return dict(type="3d", decor="autoroute", accroche=accroche,
                    objets=[dict(id="c", type="citerne", voie=2, position=0), dict(id="v", type="voiture", voie=2, position=-30),
                            dict(id="b", type="bus", voie=1, position=-160), dict(id="foule", type="foule", voie=3, position=-5),
                            dict(id="amb", type="ambulance", voie=1, position=-200), dict(id="bull", type="bulldozer", voie=1, position=-10),
                            dict(id="auto", type="voiture", voie=1, position=-140)],
                    actions=[dict(objet="c", faire="avancer", phrase=2, duree=3, vers_position=0),
                             dict(objet="v", faire="heurter", cible="c", phrase=2, duree=2.2),
                             dict(objet="c", faire="bruler", phrase=3, duree=1.0),
                             dict(objet="b", faire="avancer", phrase=2, duree=3, vers_position=-20),
                             dict(objet="b", faire="bruler", phrase=4, duree=1.0),
                             dict(objet="amb", faire="avancer", phrase=7, duree=3, vers_position=-22),
                             dict(objet="bull", faire="avancer", phrase=8, duree=2, vers_position=0),
                             dict(objet="auto", faire="avancer", phrase=10, duree=3, vers_position=80)])

    def test_foule_bulldozer_secours_et_route_rouverte(self):
        from robot import physique
        sc = self._scene()
        faits = physique.appliquer(sc, lambda *a: None, " ".join(self.PHRASES), self.PHRASES)
        o = {x["id"]: x for x in sc["objets"]}
        a = {(x["objet"], x["faire"]): x for x in sc["actions"]}
        self.assertEqual(a[("foule", "apparaitre")]["phrase"], 8)                     # C11 : à sa phrase, pas avant
        self.assertGreater(abs(o["foule"]["z"]), 6 * 3.6 / 2 + 4)                       # E3 : au bord, pas sur la chaussée
        self.assertLessEqual(a[("amb", "avancer")]["vers_position"], -20 - 18)         # E5 : avant le bus en feu (place finale)
        self.assertEqual(a[("bull", "apparaitre")]["phrase"], 8)
        self.assertLess(abs(a[("bull", "avancer")]["vers_position"] - (-9.75)), 16)    # V8 : près de l'épave
        for oid in ("c", "v", "b", "foule", "amb", "bull"):
            self.assertEqual(a[(oid, "disparaitre")]["phrase"], 10)                    # V9 : route rouverte
        self.assertNotIn(("auto", "disparaitre"), a)                                    # la circulation reprend
        self.assertEqual(sc["rouvert"], 10)
        self.assertTrue(any(f.startswith("V9") for f in faits))

    def test_accroche_sans_foule(self):
        from robot import physique
        sc = self._scene(accroche=True)
        for x in sc["actions"]:
            x["phrase"] = 0
        physique.appliquer(sc, lambda *a: None, " ".join(self.PHRASES), self.PHRASES)
        self.assertNotIn("foule", {o["id"] for o in sc["objets"]})
        self.assertNotIn("bull", {o["id"] for o in sc["objets"]})
        self.assertNotIn("rouvert", sc)

    def test_manifestation_garde_sa_foule(self):
        from robot import physique
        sc = dict(type="3d", decor="place", objets=[dict(id="foule", type="foule", position=0, z=8), dict(id="p", type="police", voie=1, position=-20)],
                  actions=[dict(objet="p", faire="avancer", phrase=2, duree=2, vers_position=0)])
        physique.appliquer(sc, lambda *a: None, "Une manifestation devant le parlement.", ["a", "Manifestation.", "La police arrive.", "Et toi ?"])
        self.assertFalse(any(x["faire"] == "apparaitre" for x in sc["actions"]))

    def test_etiquette_drame(self):
        from robot import ecrire, realisateur
        self.assertEqual(ecrire.etiquette({"phrases": [{"ecrit": "Le ministère confirme 31 morts."}]}), "ACTUALITÉ")
        self.assertEqual(ecrire.etiquette({"phrases": [{"ecrit": "Un homme mange 40 croissants."}]}), "INSOLITE")
        self.assertEqual(ecrire.etiquette({"phrases": [{"ecrit": "Un chat grimpe sur la tour Eiffel."}]}), "ANIMAUX")
        self.assertEqual(realisateur._etiquette({"phrases": [{"ecrit": "Un homme mange 40 croissants."}]}), "CURIEUSE TERRE")   # (12/12) nom de la chaîne
        self.assertEqual(ecrire.etiquette({"etiquette": "LE CHIFFRE DU LUNDI", "phrases": [{"ecrit": "3 morts"}]}), "LE CHIFFRE DU LUNDI")

    def test_meme_fait_raconte_deux_fois(self):
        from robot import regles
        ph = [{"ecrit": x} for x in ("Flammes géantes.", "Mercredi, un camion-citerne se renverse à Warraq.",
                                     "Le camion se renverse directement sur cette voie rapide.", "Une explosion secoue le quartier.",
                                     "Une deuxième explosion suit.", "Et toi ?")]
        self.assertEqual(regles.repetitions(ph), [(2, 1)])

    def test_phrase_retiree_aussi_du_storyboard(self):
        from robot import commun
        s = {"phrases": [{"ecrit": str(k)} for k in range(5)],
             "animation": {"cles": {"0": ["a"], "3": ["c"]},
                           "scenes": [{"phrases": [0]}, {"phrases": [2], "actions": [{"phrase": 2}]},
                                      {"phrases": [1, 3], "rouvert": 3, "cadres": {"3": "large", "1": "face"}}, {"phrases": [4]}]}}
        commun.retirer_phrase(s, 2)
        a = s["animation"]
        self.assertEqual(len(s["phrases"]), 4)
        self.assertEqual([x["phrases"] for x in a["scenes"]], [[0], [1, 2], [3]])
        self.assertEqual(a["scenes"][1], {"phrases": [1, 2], "rouvert": 2, "cadres": {"2": "large", "1": "face"}})
        self.assertEqual(a["cles"], {"0": ["a"], "2": ["c"]})

    def test_bulldozer_reconnu(self):
        from robot import reconstitution
        script = {"phrases": [{"ecrit": x} for x in self.PHRASES]}
        sc = reconstitution.valider({"decor": "autoroute", "objets": [dict(id="bulldozer", type="camionnette", role="le bulldozer")],
                                     "plans": [dict(phrase=8, actions=[dict(objet="bulldozer", faire="avancer")])]}, script, lambda *a: None)
        self.assertEqual(sc["objets"][0]["type"], "bulldozer")


class TestFamillesEtExplications(unittest.TestCase):
    """28/11 (l'auteur : « des règles pour toutes les futures vidéos, même des événements totalement différents ») : familles
    de sujets, trames de récit, scènes d'explication pour les sujets sans action à reconstituer."""
    PHRASES = ["4 000 mètres de haut.", "Des chercheurs ont découvert un volcan géant sous l'océan Pacifique.",
               "Il mesure 4000 mètres.", "Avant, on pensait qu'il n'y avait que des plaines.", "Maintenant, on sait qu'il y a des montagnes.",
               "Le nombre de volcans connus est passé de 1000 en 2010 à 5000 en 2024.", "« C'est une découverte majeure », dit la chercheuse.",
               "Le volcan est éteint.", "Il a 2 millions d'années.", "Il abrite des poissons inconnus.", "La NASA va l'étudier.",
               "Une mission partira en 2027.", "Et toi, tu irais l'explorer ? Dis-le en commentaire !"]

    def test_familles(self):
        from robot import familles as F
        self.assertEqual(F.famille_du_texte("Un camion-citerne se renverse et prend feu, 31 morts"), "accident")
        self.assertEqual(F.famille_du_texte("Le tribunal a condamné l'escroc à 5 ans de prison ferme"), "proces")
        self.assertEqual(F.famille_du_texte("Un chien retrouve son maître après 3 ans"), "animal")
        self.assertEqual(F.famille_du_texte("La NASA découvre une planète géante"), "science_espace")
        self.assertEqual(F.famille_du_texte("Le gouvernement interdit les trottinettes à partir de lundi"), "decision")
        self.assertEqual(F.famille_du_texte("Un homme mange 40 croissants"), "insolite")
        for nom, f in F.FAMILLES.items():
            self.assertIn(f["recit"], F.RECITS, nom)
            self.assertEqual(len(F.RECITS[f["recit"]]), 5)
            self.assertIn("5 temps", F.consigne(nom))

    def test_ton_d_un_drame(self):
        from robot import familles as F
        self.assertEqual(F.humeur("animal", "Un chien sauvé, 3 morts dans l'incendie", "joie"), "tension")
        self.assertEqual(F.etiquette("animal", "3 morts"), "ACTUALITÉ")
        self.assertEqual(F.etiquette("science_espace", "une planète"), "SCIENCE")
        self.assertEqual(F.humeur("record", "le plus grand gâteau", None), "epique")

    def test_recette_explication_sans_lieu(self):
        from robot import gabarits, realisateur, familles
        script = {"titre": "Un volcan géant", "phrases": [{"ecrit": p} for p in self.PHRASES], "question": self.PHRASES[-1]}
        f = {"type": "autre", "famille": familles.famille_de(script),
             "comparaisons": [{"phrase": 2, "valeur": "4000", "nom": "le volcan", "emoji": "🌋", "reference": "tour_eiffel"}],
             "avant_apres": [{"phrase": 3, "avant": "Que des plaines", "apres": "Des montagnes"}],
             "evolutions": [{"phrase": 5, "points": [["2010", 1000], ["2024", 5000]], "unite": "volcans"}],
             "citations": [{"phrase": 6, "texte": "C'est une découverte majeure", "auteur": "la chercheuse"}],
             "pictos": [{"phrase": i, "emoji": e, "valeur": "X"} for i, e in ((0, "🌋"), (1, "🔬"), (4, "⛰️"), (7, "💤"), (8, "📅"), (9, "🐟"))]}
        anim = realisateur.valider(gabarits.composer(f, script), script, [{"titre": "", "texte": " ".join(self.PHRASES)}], lambda *a: None)
        types = [s["type"] for s in anim["scenes"]]
        for t in ("chiffre", "echelle", "avant_apres", "courbe", "citation", "question"):
            self.assertIn(t, types)
        ech = next(s for s in anim["scenes"] if s["type"] == "echelle")
        self.assertEqual((ech["ref_valeur"], ech["rapport"]), (330, "× 12"))         # la taille vient du robot
        self.assertNotIn("carte", types)                                              # pas de lieu : un fond animé
        self.assertFalse(any("📅" in str(s.get("emoji")) for s in anim["scenes"]))   # « July 17 » en anglais
        vides = 0
        for s in anim["scenes"]:                                                      # jamais 2 phrases de suite sans visuel
            vides = vides + len(s["phrases"]) if s["type"] == "fond" else 0
            self.assertLessEqual(vides, 2)

    def test_rien_d_invente(self):
        from robot import realisateur
        script = {"titre": "t", "phrases": [{"ecrit": p} for p in self.PHRASES], "question": "?"}
        d = {"scenes": [{"phrases": [0], "type": "chiffre", "valeur": "4000"},
                        {"phrases": [1], "type": "echelle", "valeur": "99999", "reference": "tour_eiffel"},
                        {"phrases": [2], "type": "echelle", "valeur": "4000", "reference": "lune"},
                        {"phrases": [3], "type": "courbe", "points": [["2010", 1000], ["2024", 7777]]},
                        {"phrases": [4], "type": "avant_apres", "avant": "12 €", "apres": "plus cher"},
                        {"phrases": [5], "type": "question"}]}
        anim = realisateur.valider(d, script, [], lambda *a: None)
        types = [s["type"] for s in anim["scenes"]]
        for t in ("echelle", "courbe", "avant_apres"):
            self.assertNotIn(t, types)

    def test_consigne_d_ecriture_avec_trame(self):
        from robot import ecrire
        self.assertEqual(ecrire.famille_du_sujet({"titre": "Record du monde du plus grand gâteau"}), "record")


class TestReconstitutionPourTousLesSujets(unittest.TestCase):
    """28/11, consigne permanente : TOUT sujet est une reconstitution 3D du vrai événement (décors, animaux, lieux fermés)."""
    def test_decor_d_apres_le_texte(self):
        from robot import gabarits as G
        self.assertEqual(G.decor_du_texte("Le PSG gagne le match au Parc des Princes, les supporters exultent"), "stade")
        self.assertEqual(G.decor_du_texte("Le procès s'ouvre devant la cour d'assises"), "tribunal")
        self.assertEqual(G.decor_du_texte("Un randonneur secouru en montagne"), "montagne")
        self.assertEqual(G.decor_du_texte("Braquage d'une bijouterie à Nice"), "interieur")
        self.assertEqual(G.decor_du_texte("La fusée a décollé", "ville"), "espace")
        self.assertEqual(G.decor_du_texte("rien de précis", "campagne"), "campagne")

    def test_animaux_physique(self):
        from robot import physique as P
        sc = dict(type="3d", decor="campagne",
                  objets=[dict(id="c", type="chien", voie=1, position=0), dict(id="v", type="vache", voie=2, position=5),
                          dict(id="a", type="aigle", voie=1, position=0, altitude=15)],
                  actions=[dict(objet="c", faire="fuir", phrase=1, duree=2), dict(objet="v", faire="voler", phrase=1, duree=2),
                           dict(objet="a", faire="voler", phrase=2, duree=2, altitude=15)])
        P.appliquer(sc, lambda *a: None, "", ["a", "b", "c", "d"])
        faits = {(a["objet"], a["faire"]) for a in sc["actions"]}
        self.assertIn(("c", "fuir"), faits)                  # un chien s'enfuit
        self.assertNotIn(("v", "voler"), faits)              # une vache ne vole pas
        self.assertIn(("a", "voler"), faits)                 # un aigle vole
        self.assertEqual(next(o for o in sc["objets"] if o["id"] == "a")["altitude"], 15)

    def test_lieu_ferme(self):
        from robot import physique as P
        sc = dict(type="3d", decor="tribunal", objets=[dict(id="juge", type="personne", position=80), dict(id="v", type="voiture", position=0)],
                  actions=[dict(objet="v", faire="avancer", phrase=1, duree=2, vers_position=60)])
        P.appliquer(sc, lambda *a: None, "", ["a", "b", "c"])
        self.assertEqual([o["id"] for o in sc["objets"]], ["juge"])
        self.assertLessEqual(abs(sc["objets"][0]["position"]), 24)

    def test_tout_sujet_passe_par_la_3d(self):
        from robot import gabarits as G
        appels = {}
        import robot.reconstitution as R
        ancien = R.ecrire
        R.ecrire = lambda script, articles, journal: appels.setdefault("ok", None)
        try:
            ph = ["Un chien sauve un enfant.", "Il se jette dans la rivière.", "Il le ramène sur la berge.", "Les pompiers arrivent.",
                  "L'enfant va bien.", "Le chien est un héros.", "Il reçoit une médaille.", "Et toi ?"]
            script = {"titre": "Un chien héros", "phrases": [{"ecrit": p} for p in ph], "question": "Et toi ?"}
            import robot.gabarits as mod
            ext = mod.extraire
            mod.extraire = lambda *a, **k: {"type": "autre"}             # (sans lieu : aucun appel réseau)
            try:
                G.realiser(script, [], lambda *a: None)
            except Exception:
                pass
            finally:
                mod.extraire = ext
        finally:
            R.ecrire = ancien
        self.assertIn("ok", appels)                          # le scénario 3D a été demandé pour un sujet « animal »


class TestSoleil(unittest.TestCase):
    """28/11 : la vraie lumière du moment (date, heure, lieu)."""
    def test_position_du_soleil(self):
        from robot import soleil as S
        nuit = S.lumiere(30.0, 31.2, "Mercredi 25 novembre, 17 h 40")              # Le Caire : la nuit tombe
        self.assertEqual(nuit["moment"], "nuit"); self.assertLess(nuit["hauteur"], -5)
        midi = S.lumiere(30.0, 31.2, "Mercredi 25 novembre à midi")
        self.assertTrue(30 < midi["hauteur"] < 45 and 170 < midi["azimut"] < 210)  # plein sud, 38°
        ete = S.lumiere(48.85, 2.35, "le 21 juin au soir")                         # Paris : soleil à l'ouest
        self.assertTrue(250 < ete["azimut"] < 320 and ete["moment"] == "jour")
        self.assertFalse(S.lumiere(48.85, 2.35, "un jour")["sure"])


class TestDictionnairesPhonetiques(unittest.TestCase):
    """28/11 : « Caire » appris « Kaïr » par erreur → dictionnaire mondial écrit à la main + Wiktionnaire français COMPLET."""

    def setUp(self):
        from robot import phonetique, prononciation
        self.F, self.P = phonetique, prononciation
        self.ancien = dict(phonetique._COMPLET)
        phonetique._COMPLET.update({"fr": {"Caire": "kɛʁ", "Pyongyang": "pjɔ̃ɡjɑ̃ɡ", "Netanyahou": "netanyau"}, "en": {}})
        prononciation._DICO["charge"] = None

    def tearDown(self):
        self.F._COMPLET.clear(); self.F._COMPLET.update(self.ancien)
        self.P._DICO["charge"] = None

    def test_dictionnaire_mondial(self):
        m = self.F.monde()
        self.assertGreater(len(m), 300)
        self.assertEqual(m["Caire"], "Caire")                        # protégé : lu tel quel
        self.assertEqual(m["Shenzhen"], "Chènne-djène")

    def test_erreur_apprise_corrigee(self):
        from unittest import mock
        with mock.patch("robot.commun.lire", return_value={"mots": {"Caire": {"dire": "Kaïr", "source": "robot"},
                                                                    "Bidule": {"dire": "Bidoul", "source": "auteur"}}}):
            d = self.P.charger()
        self.assertNotIn("Caire", d)                                 # l'erreur du robot est retirée
        self.assertEqual(d["Bidule"], "Bidoul")                      # l'auteur garde toujours le dernier mot
        t = self.P.pour_voix("Un camion s'est renversé au Caire, près du square, à Shenzhen.", d)
        self.assertIn("Caire", t); self.assertIn("square", t); self.assertIn("Chènne-djène", t)

    def test_wiktionnaire_complet_et_conversion(self):
        self.assertEqual(self.F.api_fr("Caire"), "kɛʁ")
        self.assertEqual(self.F.api_fr_vers_ecrit(self.F.api_fr("Pyongyang")), "pyong-yang")
        self.assertEqual(self.F.api_fr_vers_ecrit(self.F.api_fr("Netanyahou")), "nétanyaou")
        self.assertEqual(self.F.references("Caire")[0], ("fr", "kɛʁ"))

    def test_rien_appris_sur_un_nom_du_dictionnaire(self):
        from unittest import mock
        ecrit = {}
        with mock.patch("robot.commun.lire", return_value={"mots": {}}), \
                mock.patch("robot.commun.ecrire", side_effect=lambda nom, f: ecrit.update(f)), \
                mock.patch("robot.depot.enregistrer", side_effect=lambda f, msg: f()):
            self.P.enregistrer_appris({"Caire": "Kaïr", "Zorglub": "Zorgloub"}, journal=lambda *a: None)
        self.assertNotIn("Caire", ecrit["mots"]); self.assertIn("Zorglub", ecrit["mots"])


class TestVoixQwenParDefaut(unittest.TestCase):
    """28/11 : l'auteur préfère Qwen3 → voix d'homme par défaut ; panne = Chatterbox (homme), puis Kokoro (femme)."""

    def test_defaut(self):
        import json
        from robot import commun
        # (04/12) choix de l'auteur après écoute : le narrateur inventé (Qwen3-TTS, clonage complet)
        self.assertIn('"voix": "qwen-epique"', open(commun.__file__, encoding="utf-8").read())
        self.assertEqual(json.load(open("docs/donnees/reglages.json", encoding="utf-8"))["video"]["voix"], "qwen-epique")

    def test_ordre_des_secours(self):
        from unittest import mock
        from robot import voix
        essais = []

        def panne(textes, bruts, emotions=None, moteur="chatterbox", journal=print, **_):
            essais.append(moteur); raise RuntimeError("panne")
        with mock.patch.object(voix, "_chatterbox", side_effect=panne), \
                mock.patch.object(voix, "_dire_kokoro", side_effect=RuntimeError("stop")):
            with self.assertRaises(RuntimeError):
                voix._preparer([{"voix": "Bonjour à tous.", "son": "/tmp/x.wav"}], "qwen-bernard", 0.8, journal=lambda *a: None)
        self.assertEqual(essais, ["qwen", "chatterbox"])


class TestControle3DAvantRendu(unittest.TestCase):
    """28/11 (« la construction met une éternité ») : la 3D est regardée sur des images fixes AVANT le rendu, une seule fois."""

    def test_images_seulement_sur_la_3d_et_pas_de_2e_regard(self):
        from unittest import mock
        from robot import controle
        script = {"phrases": [{"ecrit": "Carte.", "duree": 3}, {"ecrit": "Le choc.", "duree": 3}, {"ecrit": "Le feu.", "duree": 3}]}
        sb = {"scenes": [{"type": "carte", "debut": 0}, {"type": "3d", "debut": 3}, {"type": "chiffre", "debut": 6}]}
        vus = {}

        def apercus(sb_, temps, dossier, journal=print):
            vus["temps"] = temps
            return [os.path.join(dossier, f"img{k:02d}.jpg") for k in range(len(temps))]
        B = mock.Mock()
        with mock.patch("robot.realisateur.apercus", side_effect=apercus), \
                mock.patch("os.path.exists", return_value=True), mock.patch("os.path.getsize", return_value=10), \
                mock.patch.object(controle, "_regarder_anime", return_value={2: ("3D : flotte", "anime")}):
            f = controle.regarder_3d_avant_rendu(script, sb, [0, 3, 6], "/tmp", B, journal=lambda *a: None)
        self.assertEqual(len(vus["temps"]), 2)                       # phrases 2 et 3 (la 3D reste sous l'encadré)
        self.assertEqual(f, {2: ("3D : flotte", "anime")})
        self.assertEqual(controle.regarder_3d_avant_rendu(script, sb, [0, 3, 6], "/tmp", B, sans_ia=True), {})

    def test_machines_selon_les_places_libres(self):
        from unittest import mock
        from robot import realisateur
        en_cours = json.dumps([{"workflowName": "Créer des vidéos"}, {"workflowName": "Métronome"}])
        rep = lambda *a, **k: mock.Mock(returncode=0, stdout=en_cours if "in_progress" in a else "[]")
        with mock.patch.object(realisateur, "_gh", side_effect=rep):
            self.assertEqual(realisateur.places_libres(), 20 - 2 - 3)          # création = 2, métronome = 1
        with mock.patch.object(realisateur, "_gh", return_value=mock.Mock(returncode=1, stdout="")):
            self.assertIsNone(realisateur.places_libres())


class TestRedessinPartiel(unittest.TestCase):
    """28/11 (idée de l'auteur) : contrôle final sur la vidéo finie + seuls les passages corrigés redessinés."""

    def test_image_changee(self):
        import tempfile
        from PIL import Image, ImageDraw
        from robot import realisateur
        d = tempfile.mkdtemp()
        a, b, c = (os.path.join(d, n) for n in ("a.png", "b.png", "c.png"))
        Image.new("RGB", (270, 480), (30, 40, 60)).save(a)
        Image.new("RGB", (270, 480), (30, 40, 60)).save(b)
        im = Image.new("RGB", (270, 480), (30, 40, 60)); ImageDraw.Draw(im).rectangle((20, 40, 120, 60), fill=(220, 30, 30)); im.save(c)
        self.assertFalse(realisateur.image_changee(a, b))
        self.assertTrue(realisateur.image_changee(a, c))              # une étiquette changée se voit

    def test_etiquette_mal_ecrite_retiree(self):
        from robot import realisateur
        sb = {"scenes": [{"etiquettes": [{"texte": "TRANSPORT DE PÉROLE"}, {"texte": "31 MORTS"}, {"texte": "PERIPHERIQUE"}]}]}
        realisateur._etiquettes_sans_faute(sb, {"phrases": [{"ecrit": "Un camion de pétrole sur le périphérique : 31 morts."}]})
        self.assertEqual([e["texte"] for e in sb["scenes"][0]["etiquettes"]], ["31 MORTS", "PERIPHERIQUE"])

    def test_duree_changee_rendu_complet(self):
        import tempfile
        from robot import realisateur
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "a.json"), "w") as f:
            json.dump({"duree": 30}, f)
        self.assertIsNone(realisateur.rendre_partiel(os.path.join(d, "a.json"), {"duree": 31}, "x.mp4", os.path.join(d, "y.mp4")))


class TestCorrectionsGizehR8(unittest.TestCase):
    """28/11, Gizeh r8 : carte sans épingle (« Le Caire » introuvable), étiquette coupée, plan rapproché sur le bulldozer."""

    def test_lieu_hors_ligne_verifie_le_pays(self):
        from robot import carte
        ancien = carte._VILLES
        try:
            carte._VILLES = {"caire": [(30.06, 31.25, 9e6, {"egypte", "egypt", "eg", "le caire"})],
                             "middletown": [(40.39, -74.12, 66000, {"new jersey", "etats-unis", "united states", "us"})]}
            self.assertEqual(carte._geonames("Le Caire, Égypte")["lat"], 30.06)
            self.assertIsNone(carte._geonames("Middletown, Iowa"))           # jamais une autre ville du même nom
        finally:
            carte._VILLES = ancien

    def test_bout_de_mot_refuse(self):
        from robot import realisateur
        sb = {"scenes": [{"etiquettes": [{"texte": "RENVERSEMENT DU POIDS LO"}, {"texte": "120 KM/H"}]}]}
        realisateur._etiquettes_sans_faute(sb, {"phrases": [{"ecrit": "Le renversement du poids lourd à 120 km/h."}]})
        self.assertEqual([e["texte"] for e in sb["scenes"][0]["etiquettes"]], ["120 KM/H"])

    def test_pas_de_plan_rapproche_sans_moment_fort(self):
        from robot import realisateur
        objets = [{"id": "citerne", "type": "citerne"}, {"id": "bulldozer", "type": "bulldozer"}]
        actions = [{"objet": "citerne", "faire": "bruler", "a": 2.0, "duree": 5}, {"objet": "bulldozer", "faire": "avancer", "a": 20.0, "duree": 4}]
        cam = realisateur.plans_camera(actions, objets, "citerne", 40, cadres=[(20.0, "cote", "bulldozer")])
        self.assertFalse([p for p in cam if p.get("suivre") == "bulldozer" and p.get("_cle") == "heurter"])


class TestCorrectionsGizehR9(unittest.TestCase):
    """28/11, Gizeh r9 : la correction automatique retirait l'extinction du feu et le bulldozer (épaves en feu jusqu'à la fin)."""

    def test_extinction_et_secours_jamais_retires(self):
        from robot import controle
        script = {"animation": {"scenes": [{"type": "3d", "phrases": [9],
                                            "objets": [{"id": "citerne", "type": "citerne"}, {"id": "b", "type": "bulldozer"}, {"id": "v", "type": "voiture"}],
                                            "actions": [{"objet": "citerne", "faire": "eteindre", "phrase": 9},
                                                        {"objet": "b", "faire": "avancer", "phrase": 9},
                                                        {"objet": "v", "faire": "avancer", "phrase": 9}]}]}}
        controle.corriger_anime(script, {9: ("3D : incoherent", "anime")}, 1, journal=lambda *a: None)
        faits = [(a["objet"], a["faire"]) for a in script["animation"]["scenes"][0]["actions"]]
        self.assertIn(("citerne", "eteindre"), faits)
        self.assertIn(("b", "avancer"), faits)
        self.assertNotIn(("v", "avancer"), faits)                    # le reste peut toujours être retiré


class TestCorrectionsGizehR10(unittest.TestCase):
    """28/11, Gizeh r10 : 9 s de route vide en suivant de petits « techniciens » de nuit."""

    def test_personnage_secondaire_jamais_seul_a_l_ecran(self):
        from robot import realisateur
        objets = [{"id": "citerne", "type": "citerne"}, {"id": "techniciens", "type": "personne"}]
        actions = [{"objet": "citerne", "faire": "bruler", "a": 2.0, "duree": 5},
                   {"objet": "techniciens", "faire": "avancer", "a": 20.0, "duree": 6}]
        cam = realisateur.plans_camera(actions, objets, "citerne", 40)
        self.assertFalse([p for p in cam if p.get("suivre") == "techniciens"])
        objets2 = [{"id": "nageur", "type": "personne"}]
        cam2 = realisateur.plans_camera([{"objet": "nageur", "faire": "avancer", "a": 3.0, "duree": 5}], objets2, "nageur", 20)
        self.assertTrue(all(p.get("suivre") == "nageur" for p in cam2))   # sujet principal : toujours suivi


class TestProfondeurNvidia(unittest.TestCase):
    """(04/12, vidéo Nvidia jugée « assez nulle » par l'auteur) : dossier du sujet, grands modèles, fiches d'explication,
    salle d'audience, phrases coupées, Markdown, familles."""

    def _script(self, phrases):
        return {"phrases": [{"ecrit": t, "voix": t} for t in phrases], "titre": "Nvidia"}

    def test_dossier_nettoye_et_trie(self):
        from robot import dossier as DS
        d = DS.nettoyer({"essentiel": "x", "points": ["petit fait", {"fait": "gros fait", "importance": 9}, {"fait": ""}],
                         "personnes": [{"nom": "Jensen Huang", "qui": "patron de Nvidia"}, {"nom": ""}],
                         "termes": [{"terme": "10-Q", "explication": ""}, {"terme": "puce H20", "explication": "processeur d'IA"}],
                         "citations": [{"texte": "court"}, {"texte": "« Je ne me souviens pas »", "auteur": "J. Huang"}]})
        self.assertEqual([p["fait"] for p in d["points"]], ["gros fait", "petit fait"])
        self.assertEqual(len(d["personnes"]), 1); self.assertEqual(d["personnes"][0]["emoji"], "👤")
        self.assertEqual([t["terme"] for t in d["termes"]], ["puce H20"])
        self.assertEqual(d["citations"][0]["texte"], "Je ne me souviens pas")
        self.assertFalse(DS.riche(d))
        self.assertTrue(DS.riche({"points": [{"fait": "x"}] * 8}))
        self.assertIn("Jensen Huang", DS.texte_pour_ia(d))

    def test_manques_et_completer(self):
        from robot import dossier as DS
        d = DS.nettoyer({"points": [{"fait": "Nvidia vend des puces H20 en Chine malgré l'interdiction", "importance": 9}],
                         "pourquoi": "les sanctions visent à freiner la Chine"})
        sc = self._script(["Nvidia est convoquée.", "Le patron répond aux sénateurs.", "Et toi, tu en penses quoi ?"])
        with mock.patch("robot.ia.demander_json", side_effect=RuntimeError("pas d'IA")):
            m = DS.manques(sc, d, journal=lambda *a: None)
        self.assertEqual(m["points"], [0])
        self.assertTrue(any("AJOUTER" in ligne for ligne in DS.demandes(m, d)))
        self.assertEqual(DS.completer(sc, {"points": []}, [], journal=lambda *a: None), [])

    def test_phrase_coupee_et_date(self):
        from robot import regles
        self.assertTrue(regles.phrase_coupee("Jensen Huang, 63 ans, dirige Nvidia depuis."))
        self.assertTrue(regles.phrase_coupee("Jeudi 3 décembre, il reconnaît :."))
        self.assertFalse(regles.phrase_coupee("Jensen Huang dirige Nvidia depuis 1993."))
        self.assertEqual(regles._sans_date("Il dirige Nvidia depuis 1993.", ["1993"]), "Il dirige Nvidia.")

    def test_vouvoiement_dans_une_citation(self):
        from robot import regles
        self.assertFalse(regles.VOUVOIEMENT.search("Il répond : « Vous savez, je ne sais pas. »"))

    def test_markdown_et_coupe_apres_deux_points(self):
        from robot import coherence
        sc = self._script(["Il répond : **Je ne sais pas** devant le Sénat.", "Et toi ?"])
        coherence.sans_markdown(sc, journal=lambda *a: None)
        self.assertNotIn("*", sc["phrases"][0]["ecrit"])
        mots = "Jeudi le patron de Nvidia reconnaît : les puces ont été vendues et elles sont arrivées en Chine".split()
        k = coherence._point_de_coupe(mots)
        self.assertTrue(k is None or not mots[k - 1].endswith(":"))

    def test_fiches_qui_est_qui(self):
        from robot import gabarits
        sc = self._script(["Nvidia dans la tourmente.", "Elizabeth Warren accuse Nvidia.", "Le rapport 10-Q le montre.",
                           "Et toi ?"])
        sc["_dossier"] = {"personnes": [{"nom": "Elizabeth Warren", "qui": "sénatrice américaine", "emoji": "🏛️"}],
                          "termes": [{"terme": "10-Q", "explication": "rapport trimestriel obligatoire"}]}
        enc = {}
        gabarits._dossier(sc, enc, {3: "question"})
        self.assertEqual(enc[1]["titre"], "QUI EST QUI ?"); self.assertEqual(enc[1]["fiches"][0]["nom"], "Elizabeth Warren")
        self.assertEqual(enc[2]["titre"], "LE MOT")
        self.assertNotIn(0, enc); self.assertNotIn(3, enc)

    def test_salle_d_audience(self):
        from robot import physique
        sc = {"type": "3d", "decor": "tribunal", "objets": [
            {"id": "huang", "type": "personne", "voie": 0}, {"id": "warren", "type": "personne", "voie": 1},
            {"id": "senat", "type": "batiment_officiel"}],
            "actions": [{"objet": "huang", "faire": "avancer", "a": 1, "duree": 2},
                        {"objet": "warren", "faire": "avancer", "a": 2, "duree": 2, "cible": "huang"}]}
        physique.appliquer(sc, journal=lambda *a: None)
        ids = {o["id"]: o for o in sc["objets"]}
        self.assertNotIn("senat", ids)
        self.assertEqual(ids["huang"]["z"], -3.0); self.assertEqual(ids["warren"]["z"], -13.3)
        self.assertFalse([a for a in sc["actions"] if a["faire"] == "avancer"])

    def test_grands_modeles_d_abord(self):
        from robot import ia
        with mock.patch.object(ia, "disponibles", return_value=["mistral", "groq"]), \
             mock.patch.object(ia, "modeles", side_effect=lambda f, vision=False: [f + "-petit"]):
            essais = ia.ordre_des_essais(grand=True)
            self.assertEqual(essais[0], ("groq", "openai/gpt-oss-120b"))
            self.assertEqual(ia.ordre_des_essais(), [("mistral", "mistral-petit"), ("groq", "groq-petit")])

    def test_audition_au_senat_est_un_proces(self):
        from robot import familles
        self.assertEqual(familles.famille_du_texte(
            "Le patron de Nvidia est auditionné sous serment par une commission d'enquête du Sénat sur la contrebande de puces."),
            "proces")


class TestReconstitutionIntegrale(unittest.TestCase):
    """04-05/12 (sauvetage sur les rails de Da Nang) : la reconstitution montre TOUT l'événement, ce que la bibliothèque n'a
    pas est fabriqué pièce par pièce, la cible du choc est celle du texte, rien n'est inventé, aucun lieu d'après sur place."""
    def _script(self, phrases):
        return {"phrases": [{"ecrit": p} for p in phrases]}

    def test_pieces_bornees(self):
        from robot.reconstitution import pieces_sures, taille_sur_mesure
        p = pieces_sures([dict(forme="boite", taille=[1000, -3, "x"], pos=[500, 0, 0], couleur="rouge"),
                          dict(forme="dragon"), "rien"] + [dict(forme="sphere")] * 40)
        self.assertEqual(p[0]["taille"], [300.0, 0.05, 1.0])
        self.assertEqual(p[0]["pos"][0], 60.0)
        self.assertEqual(p[0]["couleur"], "#9aa0a6")
        self.assertEqual(len(p), 30)
        self.assertGreater(taille_sur_mesure(p), 0)

    def test_valider_garde_le_sur_mesure_et_les_gestes(self):
        from robot.reconstitution import valider
        sc = self._script(["Accroche.", "Un train arrive.", "Un homme court vers son ami.", "Il l'emmène hors des rails.", "Et toi ?"])
        d = dict(decor="voie_ferree", objets=[
            dict(id="barriere", type="sur_mesure", pieces=[dict(forme="boite", taille=[6, 0.2, 0.2], pos=[0, 1, 0])], nom="barrière"),
            dict(id="vide", type="sur_mesure", pieces=[]),
            dict(id="h", type="personne", z=-8, cap=90), dict(id="ami", type="personne", z=0)],
            plans=[dict(phrase=2, actions=[dict(objet="h", faire="rejoindre", cible="ami")]),
                   dict(phrase=3, actions=[dict(objet="h", faire="emmener", cible="ami", vers_z=-10),
                                           dict(objet="h", faire="rejoindre", cible="inconnu")])])
        r = valider(d, sc, journal=lambda *a: None)
        ids = [o["id"] for o in r["objets"]]
        self.assertIn("barriere", ids); self.assertNotIn("vide", ids)
        h = next(o for o in r["objets"] if o["id"] == "h")
        self.assertEqual((h["z"], h["cap"]), (-8, 90))
        acts = [a for p in r["plans"] for a in p["actions"]]
        self.assertEqual([a["faire"] for a in acts], ["rejoindre", "emmener"])   # le geste sans vraie cible est retiré
        self.assertEqual(acts[1]["vers_z"], -10)

    def test_relire_ne_perd_jamais_une_phrase(self):
        from robot import reconstitution as R
        sc = self._script(["Accroche.", "Le train arrive.", "Il freine.", "Et toi ?"])
        r = R.valider(dict(objets=[dict(id="t", type="train")], plans=[dict(phrase=1, actions=[dict(objet="t", faire="avancer")]),
                                                                        dict(phrase=2, actions=[dict(objet="t", faire="freiner")])]),
                      sc, journal=lambda *a: None)
        moins = dict(objets=[dict(id="t", type="train")], plans=[dict(phrase=1, actions=[dict(objet="t", faire="avancer")])])
        plus = dict(manques=["personne sur les rails"], objets=[dict(id="t", type="train"), dict(id="p", type="personne", z=0)],
                    plans=[dict(phrase=1, actions=[dict(objet="t", faire="avancer")]),
                           dict(phrase=2, actions=[dict(objet="t", faire="freiner"), dict(objet="p", faire="fuir")])])
        with mock.patch.object(R.ia, "demander_json", return_value=(moins, "x:1")):
            self.assertIs(R.relire(r, sc, [], journal=lambda *a: None, auteur="y:2"), r)
        with mock.patch.object(R.ia, "demander_json", return_value=(plus, "x:1")):
            self.assertIn("p", [o["id"] for o in R.relire(r, sc, [], journal=lambda *a: None)["objets"]])
        with mock.patch.object(R.ia, "demander_json", side_effect=RuntimeError("panne")):
            self.assertIs(R.relire(r, sc, [], journal=lambda *a: None), r)

    def test_cible_du_choc_selon_le_texte(self):
        from robot.gabarits import _cible_du_choc
        moto = dict(id="m", type="moto", voie=1)
        a = [moto]
        self.assertEqual(_cible_du_choc("La moto percute la barrière du passage à niveau.", a, moto), "obstacle")
        self.assertEqual(a[-1]["type"], "sur_mesure")                     # barrière fabriquée, pas une 2e moto
        a = [moto]
        self.assertIsNone(_cible_du_choc("Le motard perd le contrôle et percute.", a, moto))   # rien d'inventé
        self.assertEqual(len(a), 1)
        a = [dict(id="c", type="citerne")]
        self.assertEqual(_cible_du_choc("La citerne est percutée par une voiture.", a, a[0]), "autre")
        a = [dict(id="v", type="voiture")]
        self.assertIsNone(_cible_du_choc("Le véhicule percute violemment.", a, a[0]))

    def test_physique_hopital_et_gestes(self):
        from robot import physique
        sc = dict(type="3d", decor="voie_ferree", objets=[
            dict(id="h", type="personne", position=0, z=-6), dict(id="ami", type="personne", position=0, z=0),
            dict(id="hop", type="hopital", position=30), dict(id="gare", type="batiment", position=60)],
            actions=[dict(objet="h", faire="rejoindre", cible="ami", t=2, duree=2),
                     dict(objet="h", faire="emmener", cible="ami", t=4, duree=2, vers=[0, -8])])
        physique.appliquer(sc, journal=lambda *a: None)
        ids = [o["id"] for o in sc["objets"]]
        self.assertNotIn("hop", ids)                                      # E9 : l'hôpital d'après n'est pas sur les rails
        self.assertEqual(next(o for o in sc["objets"] if o["id"] == "gare").get("z"), -26)   # E2 : bâtiment à côté des voies
        self.assertEqual([a["faire"] for a in sc["actions"]], ["rejoindre", "emmener"])
        self.assertIn("sur_mesure", physique.TAILLE)
        for f in ("rejoindre", "emmener"):
            self.assertIn(f, physique.PEUT)


class TestTexteDaNang(unittest.TestCase):
    """04/12 (sauvetage de Da Nang) : anglicisme, jargon, âge redit, récit dans le désordre, même fait dit deux fois."""
    def _sc(self, phrases):
        return {"phrases": [{"ecrit": p, "voix": p} for p in phrases]}

    def test_style_propre(self):
        from robot.coherence import style_propre
        sc = self._sc(["Une seconde avant le train !", "Than Nhon, 59 ans, le voit et fonce.",
                       "Un passage à niveau, au point kilométrique huit cent soixante-dix-sept, près de Tam Anh, sonne.",
                       "Il rush vers les rails.", "Than Nhon, cinquante-neuf ans, il quitte son scooter.", "Le rush des soldes.", "Et toi ?"])
        style_propre(sc, journal=lambda *a: None)
        e = [p["ecrit"] for p in sc["phrases"]]
        self.assertEqual(e[1], "Than Nhon, 59 ans, le voit et fonce.")
        self.assertEqual(e[2], "Un passage à niveau, près de Tam Anh, sonne.")
        self.assertEqual(e[3], "Il se rue vers les rails.")
        self.assertEqual(e[4], "Than Nhon quitte son scooter.")
        self.assertEqual(e[5], "La ruée des soldes.")
        self.assertEqual(sc["phrases"][3]["voix"], e[3])

    def test_ordre_sans_ia(self):
        from robot import coherence as C
        sc = self._sc(["Une seconde avant le train !", "Un motard percute la barrière.", "Le train repart à 12h12.",
                       "À l'hôpital, les médecins diagnostiquent trois côtes fracturées.", "Than Nhon le tire des rails.",
                       "Et toi ?"])
        from robot import ia
        with mock.patch.object(ia, "demander_json", side_effect=RuntimeError("pas d'IA")):
            C.ordre_du_recit(sc, journal=lambda *a: None)
        e = [p["ecrit"] for p in sc["phrases"]]
        self.assertEqual(e[2], "Than Nhon le tire des rails.")              # le sauvetage avant l'hôpital et le départ du train
        self.assertEqual((e[0], e[-1]), ("Une seconde avant le train !", "Et toi ?"))

    def test_ordre_ia_refuse_un_melange(self):
        from robot import coherence as C, ia
        sc = self._sc(["A.", "B un.", "C deux.", "D trois.", "E quatre.", "F ?"])
        with mock.patch.object(ia, "demander_json", return_value=({"ordre": [1, 2, 9, 4]}, "x")):
            self.assertEqual(C.ordre_du_recit(sc, journal=lambda *a: None), 0)
        with mock.patch.object(ia, "demander_json", return_value=({"ordre": [2, 1, 3, 4]}, "x")):
            self.assertEqual(C.ordre_du_recit(sc, journal=lambda *a: None), 2)
        self.assertEqual(sc["phrases"][1]["ecrit"], "C deux.")

    def test_freinage_dit_deux_fois(self):
        from robot.regles import repetitions
        ph = [{"ecrit": t} for t in ["A.", "Le train arrive.", "Son freinage d'urgence évite une catastrophe.",
                                       "Le train freine en urgence, évitant le pire.", "Et toi ?"]]
        self.assertEqual(repetitions(ph), [(3, 2)])


class TestTop5DuBuzz(unittest.TestCase):
    """05/12 : la liste des sujets ne garde que le top 5 des nouveaux sujets (les sujets déjà utilisés restent)."""
    def test_top5(self):
        from robot.buzz import garder_top
        s = [dict(id=f"n{k}", statut="nouveau", score=k) for k in range(9)] + [dict(id="u", statut="utilise", score=0),
                                                                                 dict(id="i", statut="ignore", score=1)]
        ids = [x["id"] for x in garder_top(s, 5)]
        self.assertEqual(sorted(i for i in ids if i.startswith("n")), ["n4", "n5", "n6", "n7", "n8"])
        self.assertIn("u", ids); self.assertIn("i", ids)


class TestCoupesSuresNvidia(unittest.TestCase):
    """05/12 (vidéo Nvidia bloquée : « écran 17 : vous au lieu de tu ») : une phrase n'est jamais coupée dans une citation,
    avant « qui… », ni au milieu d'un groupe (« commission. / Des Affaires étrangères, a menacé ») ; une fin de citation
    seule n'est pas un vouvoiement."""
    def test_coupes(self):
        from robot import controle, coherence as C
        for t in ["Tim Scott a averti Huang : « Si la sécurité nationale a été compromise, vous pourriez être tenu pour responsable. »",
                  "Brian Mast, président de la commission des Affaires étrangères, a menacé de convoquer le conseil de Nvidia.",
                  "Brian Mast note que Tim Teter maîtrisait les détails, contrairement à Jensen Huang, qui avait répondu « je ne sais pas »."]:
            self.assertIsNone(C._point_de_coupe(t.split()))
            self.assertEqual(len(controle.couper_en_deux({"ecrit": t, "voix": t})), 1)
        t = "Le ministère a levé son niveau d'alerte, le procureur général a ouvert une instruction judiciaire sur les causes."
        self.assertEqual(len(controle.couper_en_deux({"ecrit": t, "voix": t})), 2)

    def test_fin_de_citation(self):
        from robot.regles import VOUVOIEMENT
        self.assertIsNone(VOUVOIEMENT.search("La sécurité a été compromise, vous pourriez être tenu responsable. »"))
        self.assertIsNone(VOUVOIEMENT.search("Elle lance : « Je ne crois aucun mot de ce que vous"))
        self.assertIsNotNone(VOUVOIEMENT.search("Et vous, qu'en pensez-vous ?"))

    def test_subpoena(self):
        from robot.coherence import style_propre
        sc = {"phrases": [{"ecrit": t, "voix": t} for t in ["A.", "Il menace de convoquer sous suborna le conseil.", "Q ?"]]}
        style_propre(sc, journal=lambda *a: None)
        self.assertEqual(sc["phrases"][1]["ecrit"], "Il menace de convoquer par une assignation le conseil.")


class TestMenageAutomatique(unittest.TestCase):
    """(05/12, choix n° 9) archives de travail effacées après 30 jours, Releases orphelines supprimées."""

    def test_ce_qui_est_supprime(self):
        import datetime
        from robot import sante
        from robot.commun import maintenant
        vieux = (maintenant() - datetime.timedelta(days=40)).isoformat()
        recent = (maintenant() - datetime.timedelta(days=3)).isoformat()
        videos = [dict(id="a", tag="v-a", statut="publiee", publiee_le=vieux),
                  dict(id="b", tag="v-b", statut="publiee", publiee_le=recent),
                  dict(id="c", tag="v-c", statut="ecartee", cree_le=vieux),
                  dict(id="d", tag="v-d", statut="a_verifier", cree_le=vieux),
                  dict(id="e", tag="v-e", statut="publiee", publiee_le=vieux, archive_effacee_le=recent)]
        releases = [dict(tagName="v-a", createdAt=vieux), dict(tagName="v-zz", createdAt=vieux),
                    dict(tagName="v-neuve", createdAt=maintenant().isoformat()),
                    dict(tagName="rendu-123", createdAt=vieux), dict(tagName="dictionnaires", createdAt=vieux)]
        tags, archives = sante.a_menager(videos, releases)
        self.assertEqual(sorted(tags), ["rendu-123", "v-zz"])
        self.assertEqual(archives, [("v-a", "a"), ("v-c", "c")])
