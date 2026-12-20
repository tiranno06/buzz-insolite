"""(20/12) Les « 3 portes » contre les erreurs vues sur les 3 vidéos refaites du 19/12 (Chute de Rome 0/100, Yellowstone
30/100, Rome empire 45/100) : texte verrouillé avant les images, story-board vérifié sans IA avant le dessin, contrôle final
sur des images finies. Vrais textes dans tests/donnees/rejeu_refaites_20_12. Sans réseau ni IA."""
import json
import os
import unittest
from unittest import mock

from robot import chronologie as CH, commun, controle, explication as EX, ia, recit, regles, verif_storyboard as VS

ICI = os.path.dirname(__file__)
with open(os.path.join(ICI, "donnees", "rejeu_refaites_20_12", "textes.json"), encoding="utf-8") as f:
    TEXTES = json.load(f)
CHUTE, YELLOW, EMPIRE = (TEXTES[k] for k in ("20261217-204820-1-r2", "20261217-191043-1-r2", "20261216-132912-1-r2"))


def script_de(v):
    return dict(format=v["format"], titre=v["titre"], question=v["question"],
                phrases=[dict(ecrit=t, voix=t) for t in v["texte"]])


class TestPhraseInsereeDecaleLeStoryboard(unittest.TestCase):
    def test_inserer_decale_les_scenes(self):
        # Chute de Rome / Yellowstone : phrases ajoutées après la réalisation, images décalées d'une phrase sur la voix
        s = script_de(EMPIRE)
        s["animation"] = dict(style="histoire", scenes=[dict(type="carte", phrases=[0, 1]), dict(type="carte", phrases=[2, 3]),
                                                        dict(type="calque", phrases=[3]), dict(type="question", phrases=[13])],
                              cadres={"3": "large"})
        commun.inserer_phrase(s, 2, dict(ecrit="Nouveau fait.", voix="Nouveau fait."))
        sc = s["animation"]["scenes"]
        self.assertEqual(sc[0]["phrases"], [0, 1, 2])          # la phrase nouvelle garde l'image d'avant
        self.assertEqual(sc[1]["phrases"], [3, 4])
        self.assertEqual(sc[2]["phrases"], [4])
        self.assertEqual(sc[3]["phrases"], [14])               # la question reste sur la question
        self.assertEqual(s["animation"]["cadres"], {"4": "large"})

    def test_ajout_de_faits_au_controle_final_decale_aussi(self):
        s = script_de(CHUTE)
        n = len(s["phrases"])
        s["animation"] = dict(style="histoire", scenes=[dict(type="carte", phrases=list(range(n))),
                                                        dict(type="question", phrases=[n - 1])])
        rep = {"ajouts": [{"voix": "Les Vandales pillent Rome en quatre cent cinquante-cinq.",
                           "ecrit": "Les Vandales pillent Rome en 455 sans rencontrer de résistance.", "apres": 7}]}
        with mock.patch.object(ia, "demander_json", return_value=(rep, "essai:grand")):
            controle.controle_texte_ajout(s, [], lambda *a: None)
        self.assertEqual(len(s["phrases"]), n + 1)
        self.assertEqual(s["animation"]["scenes"][1]["phrases"], [n])
        self.assertIn("?", s["phrases"][-1]["ecrit"])
        self.assertEqual(VS.problemes(s["animation"], s), [])


class TestQuestionFinale(unittest.TestCase):
    def test_question_jamais_collee_a_un_fait(self):
        # Rome empire : « …s'effondre en 476 à la suite de crises internes ? Dis-le en commentaire ! »
        s = script_de(EMPIRE)
        self.assertTrue(commun.question_a_la_fin(s))
        self.assertEqual(s["phrases"][-2]["ecrit"], "L'Empire romain d'Occident s'effondre en 476 à la suite de crises internes.")
        self.assertEqual(s["phrases"][-1]["ecrit"], "Selon toi, quel empereur romain a marqué l'Histoire ?")

    def test_vraie_question_gardee(self):
        for v in (CHUTE, YELLOW):
            s = script_de(v)
            self.assertFalse(commun.question_a_la_fin(s))
            self.assertEqual(s["phrases"][-1]["ecrit"], v["texte"][-1])

    def test_reparation_de_la_regle_ajoute_la_question(self):
        s = script_de(EMPIRE)
        s["phrases"][-1] = dict(ecrit="L'Empire romain d'Occident s'effondre en 476.", voix="x")
        s["animation"] = dict(style="histoire", scenes=[dict(type="carte", phrases=list(range(14))),
                                                        dict(type="question", phrases=[13])])
        pb = [x for x in regles.verifier(s, []) if x["regle"] == "question_finale"]
        self.assertTrue(pb)
        regles.reparer(s, pb, [], controle.Bulletin(), lambda *a: None)
        self.assertEqual(s["phrases"][-1]["ecrit"], EMPIRE["question"])
        self.assertTrue(s["phrases"][-2]["ecrit"].endswith("476."))
        self.assertEqual(s["animation"]["scenes"][1]["phrases"], [14])


class TestStoryboardVerifie(unittest.TestCase):
    def test_question_posee_sur_un_fait_reparee(self):
        # Rome empire : la carte de la question couvrait la phrase « …s'effondre en 476 »
        s = script_de(EMPIRE)
        commun.question_a_la_fin(s)
        n = len(s["phrases"])
        anim = dict(style="histoire", scenes=[dict(type="carte", phrases=list(range(n - 1))),
                                              dict(type="question", phrases=[n - 2, n - 1]), dict(type="calque", phrases=[30])])
        self.assertTrue(VS.problemes(anim, s))
        self.assertEqual(VS.reparer(anim, s, lambda *a: None), [])
        self.assertEqual(next(sc for sc in anim["scenes"] if sc["type"] == "question")["phrases"], [n - 1])
        self.assertFalse(any(sc["type"] == "calque" for sc in anim["scenes"]))   # scène qui visait une phrase disparue

    def test_phrase_sans_image_rejoint_la_precedente(self):
        s = script_de(YELLOW)
        n = len(s["phrases"])
        anim = dict(style="explication", scenes=[dict(type="explication", phrases=list(range(0, 5)) + list(range(6, n))),
                                                 dict(type="question", phrases=[n - 1])])
        VS.reparer(anim, s, lambda *a: None)
        self.assertEqual(anim["scenes"][0]["phrases"], list(range(n - 1)))   # phrase 5 rattrapée, la question retirée
        self.assertEqual(VS.problemes(anim, s), [])

    def test_regle_storyboard_bloquante(self):
        s = script_de(CHUTE)
        s["_storyboard_restant"] = ["phrase(s) [3] sans image de fond"]
        self.assertTrue([x for x in regles.verifier(s, []) if x["regle"] == "storyboard"])


class TestTexteVerrouille(unittest.TestCase):
    def test_recit_complet_exige_lecteur_et_verificateur(self):
        self.assertFalse(recit.complet({"_recit": {"verifie_par": "a", "lecture": None}}))
        self.assertFalse(recit.complet({"_recit": {"verifie_par": None, "lecture": {"note": 8}}}))
        self.assertFalse(recit.complet({"_recit": {"verifie_par": "a", "lecture": {"note": 8}, "reecriture_manquee": True}}))
        self.assertTrue(recit.complet({"_recit": {"verifie_par": "a", "lecture": {"note": 7}}}))

    def test_message_sans_ia_ne_parle_plus_de_cle_manquante(self):
        with mock.patch.object(ia, "ordre_des_essais", return_value=[]):
            with self.assertRaises(ia.AucuneIA) as e:
                ia.demander_json("c", "t", journal=lambda *a: None)
        self.assertIn("limites atteintes", str(e.exception))

    def test_verrou_remet_l_histoire_dans_l_ordre(self):
        # Chute de Rome : « En 376 … » puis « En 284, Dioclétien… »
        from robot import principal
        s = script_de(CHUTE)
        with mock.patch.object(controle, "controle_texte_ajout") as ajout:
            principal.verrouiller_texte(s, [], "histoire", lambda *a: None)
        ajout.assert_not_called()                               # assez long : rien à ajouter
        self.assertFalse([p for p in CH.problemes(s, [], "histoire") if p["code"] == "annee_recule"])
        self.assertIn("?", s["phrases"][-1]["ecrit"])
        self.assertTrue(s["_texte_gele"])

    def test_verrou_allonge_un_texte_trop_court_avant_les_images(self):
        from robot import principal
        s = script_de(EMPIRE)
        s["phrases"] = s["phrases"][:9]
        with mock.patch.object(controle, "controle_texte_ajout",
                               side_effect=lambda sc, a, j: sc["phrases"].insert(3, dict(ecrit="Un fait de plus " * 6, voix="x " * 18))):
            principal.verrouiller_texte(s, [], "histoire", lambda *a: None)
        self.assertGreaterEqual(controle.duree_estimee(s["phrases"]), 40)
        self.assertEqual(s["phrases"][-1]["ecrit"], EMPIRE["question"])

    def test_refaire_une_niche_passe_par_le_recit(self):
        # les 3 vidéos refaites du 19/12 : texte écrit par l'ancien chemin de l'actualité, avec gemini-flash-lite
        import inspect
        from robot import refaire
        code = inspect.getsource(refaire)
        self.assertIn("recit.est_niche(fmt)", code)
        self.assertIn("recit.ecrire(sujet", code)


class TestEtSi(unittest.TestCase):
    def test_reperes_de_temps_inventes_alleges(self):
        # Yellowstone : 11 phrases « Une seconde plus tard… Au bout d'un mois… Après 1 an… »
        s = script_de(YELLOW)
        n = CH.alleger_reperes(s, [dict(texte="The last major eruption was 640,000 years ago.")], lambda *a: None)
        self.assertGreaterEqual(n, 5)
        restants = sum(1 for p in s["phrases"][1:-1] if CH.DEBUT_REPERE.match(p["ecrit"]))
        self.assertLessEqual(restants, CH.REPERES_GARDES)
        self.assertFalse([p for p in s["phrases"] if p["ecrit"][0].islower()])

    def test_petit_texte_jamais_coupe(self):
        self.assertEqual(EX.sous_complet("majeure remonte à 640 000", "Rassure-toi, la dernière éruption majeure remonte à 640 000 ans."),
                         "majeure remonte à 640 000 ans")
        self.assertEqual(EX.sous_complet("sous la caldeira ferait monter",
                                         "Une seconde plus tard, la roche fondue sous la caldeira ferait monter la pression magmatique de tout le parc national."), "")

    def test_chiffre_toujours_avec_ce_qu_il_compte(self):
        t = "En 2 jours, une superéruption de niveau 8 expulserait du matériel dans le ciel."
        self.assertEqual([x["valeur"] for x in EX.infos_propres([dict(valeur="2 jours"), dict(valeur="8 expulserait")], t)],
                         ["2 jours"])
        t = "Après 1 heure, les capteurs enregistreraient plus de 2 000 tremblements de terre."
        self.assertEqual([x["valeur"] for x in EX.infos_propres([dict(valeur="1 heure"), dict(valeur="2 000")], t)],
                         ["1 heure", "2 000 tremblements"])

    def test_compteur_fini_avant_la_fin_de_sa_planche(self):
        js = open(os.path.join(ICI, "..", "robot", "rendu", "explication.js"), encoding="utf-8").read()
        self.assertIn("finCompte(pl, av", js)
        js = open(os.path.join(ICI, "..", "robot", "rendu", "motion.js"), encoding="utf-8").read()
        self.assertIn("finC(sc, a1 + 0.1", js)


class TestControleFinal(unittest.TestCase):
    def test_image_prise_en_fin_de_phrase(self):
        import inspect
        self.assertIn("float(ph[i][\"duree\"]) - 0.35) if anime", inspect.getsource(controle.controle_video))

    def test_voix_des_niches_deux_prises_au_plus(self):
        s = script_de(EMPIRE)
        for p in s["phrases"]:
            p["duree"] = 4.0
        B = controle.Bulletin()
        l = B.ouvrir("voix", "mots mal prononcés", controle.uid(s, 5), "grave")
        l["prises"] = 2
        controle.corriger_ecrans(s, {5: ("mots mal prononcés", "voix")}, "/tmp", B, lambda *a: None)
        self.assertEqual(l["prises"], 2)                         # aucune 3e prise
        self.assertEqual(l["gravite"], "moyen")                  # signalé, pas bloquant


if __name__ == "__main__":
    unittest.main()


class TestYellowstoneR3(unittest.TestCase):
    """(20/12) Yellowstone refaite avec les 3 portes : 49/100, 54 s, 5 planches de mots seuls, musique joyeuse."""
    PH = ["Et si le supervolcan de Yellowstone se réveillait ?",
          "Dès les premières secondes, la pression magmatique accumulée fracture violemment la croûte terrestre du Wyoming.",
          "En quelques jours, l'explosion projette plus de 1 000 km³ de cendres et de roches.",
          "Selon le Synchrotron européen de Grenoble, la température mondiale pourrait alors chuter de 10 °C.",
          "Heureusement, l'Institut d'études géologiques des États-Unis ne détecte aucun signe d'une éruption imminente.",
          "Penses-tu que l'humanité pourrait surmonter un tel hiver volcanique ?"]

    def test_chiffres_en_compteur(self):
        from robot import explication as EX
        p = EX.planche_chiffre(self.PH[2])
        self.assertEqual(p["forme"], "chiffres"); self.assertEqual(p["infos"][0]["valeur"], "1 000 km³")
        self.assertEqual(EX.planche_chiffre(self.PH[3])["infos"][0]["valeur"], "-10 °C")
        self.assertIsNone(EX.planche_chiffre("En 1815, Napoléon perd à Waterloo."))
        sc = dict(phrases=[dict(ecrit=p) for p in self.PH], titre=self.PH[0], format="et_si")
        formes = {tuple(pl["phrases"]): pl["forme"] for pl in EX.secours(sc)}
        self.assertEqual(formes[(2,)], "chiffres"); self.assertEqual(formes[(3,)], "chiffres")

    def test_jamais_un_verbe_en_mot_geant(self):
        from robot import explication as EX, phonetique
        if not phonetique.verbes():
            self.skipTest("Lexique absent")
        sc = dict(phrases=[dict(ecrit=p) for p in self.PH], titre=self.PH[0], format="et_si")
        pl = EX._nettoyer(dict(forme="mot", mots=["DÉTECTE", "AUCUN"], sous=""), "mot"); pl["phrases"] = [4]
        self.assertIsNotNone(EX.raison_refus(pl, sc))
        pl = EX._nettoyer(dict(forme="mot", mots=["PROJETTE"], sous=""), "mot"); pl["phrases"] = [2]
        self.assertIsNotNone(EX.raison_refus(pl, sc))

    def test_pas_de_musique_joyeuse_sur_une_catastrophe(self):
        from robot import sons
        ph = [dict(ecrit=p) for p in self.PH]
        segs = sons.plan_musical(ph, [i * 5.0 for i in range(len(ph))], 30.0, "joie", "et_si")
        self.assertNotIn("joie", [s[0] for s in segs])

    def test_sous_titres_jamais_au_milieu_d_un_nombre(self):
        js = open(os.path.join(commun.RACINE, "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        self.assertIn("\\d{1,3}$/.test(m.m) && /^\\d{3}", js)


class TestChuteDeRomeR3(unittest.TestCase):
    """(20/12) Chute de Rome refaite : 49/100 pour une frise juste (Trajan), « GEANT » sans accent, horloge 476 → 460,
    médaillon « L » pour « L'autorité »."""

    def test_frise_compte_les_regnes(self):
        ph = ["Un empire colossal.", "Sous le règne de Trajan au IIe siècle, l'empire atteint sa plus grande extension.",
              "En 376, des Goths franchissent le Danube.", "En 535, Justinien tente une reconquête.", "Et toi ?"]
        sc = dict(phrases=[dict(ecrit=p) for p in ph],
                  animation=dict(frise=dict(debut=100, fin=535, debut_txt="100", fin_txt="535")))
        self.assertEqual(regles.frise_et_horloge(sc), [])

    def test_accroche_accents(self):
        from robot.phonetique import avec_accents, charger
        if not charger()[1]:
            self.skipTest("Lexique absent")
        self.assertEqual(avec_accents("EFFONDREMENT D'UN EMPIRE GEANT"), "EFFONDREMENT D'UN EMPIRE GÉANT")

    def test_la_carte_ne_recule_pas(self):
        from robot import histoire as H
        ph = ["Accroche.", "En 476, Odoacre dépose Romulus Augustule.", "L'autorité centrale s'effondre.", "En 535, Justinien.", "Et toi ?"]
        cartes = [dict(phrases=[1], annee=476, territoires=[]), dict(phrases=[2], annee=460, territoires=[]),
                  dict(phrases=[3], annee=535, territoires=[])]
        with mock.patch.object(H, "_territoires_a", lambda a, t, s: t), mock.patch.object(H.F, "annee_proche", lambda a: a):
            out = H.sans_retour(cartes, dict(phrases=[dict(ecrit=p) for p in ph]), journal=lambda *a: None)
        self.assertEqual([c["annee"] for c in out], [476, 476, 535])

    def test_l_autorite_n_est_pas_une_personne(self):
        from robot import plans_histoire as P
        if not P.nom_commun_elide("L'autorité") and not __import__("robot.chronologie").chronologie._nature("autorité"):
            self.skipTest("Lexique absent")
        self.assertEqual(P.sujet("L'autorité centrale s'effondre face aux royaumes germaniques."), "")
        self.assertEqual(P.sujet("Odoacre dépose le jeune empereur."), "Odoacre")
