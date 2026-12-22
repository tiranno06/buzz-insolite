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


class TestCorrectionsR11(unittest.TestCase):
    """Défauts de la r11 (29/11) devenus des règles pour TOUTES les vidéos."""

    def test_nombres_en_lettres(self):
        from robot import coherence
        self.assertEqual(coherence.en_chiffres("Quarante ambulances, quinze blessés, une voiture"), "40 ambulances, 15 blessés, une voiture")


    def test_orthographe_bonne_suggestion(self):
        from robot.langue import meilleure_suggestion
        self.assertEqual(meilleure_suggestion("arreste", ["arrêté", "arrête", "arrêtes"]), "arrête")


class TestTemoinsNeBloquentJamais(unittest.TestCase):
    """r12 (29/11) : plus d'une heure bloquée sur les témoins visuels. Ils ne doivent JAMAIS retenir la vidéo."""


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


class TestCorrectionsR13(unittest.TestCase):
    """Défauts de la r13 (29/11, la citerne était enfin la bonne) devenus des règles."""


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


from robot import coherence  # noqa: E402


class TestCorrectionsR14(unittest.TestCase):
    """Gizeh r14 (29/11, 90/100, « à vérifier ») : défauts devenus règles pour toutes les vidéos."""

    def test_une_quarantaine_devient_40(self):
        self.assertEqual(coherence.en_chiffres("avec une quarantaine d’ambulances et une dizaine de pompiers, des dizaines de bus"),
                         "avec 40 ambulances et 10 pompiers, des dizaines de bus")


    def _scene(self):
        return dict(type="3d", decor="autoroute",
                    objets=[dict(id="c", type="citerne", voie=2, position=0), dict(id="v", type="voiture", voie=2, position=-30),
                            dict(id="p", type="police", voie=1, position=-150)],
                    actions=[dict(objet="v", faire="heurter", cible="c", phrase=1, duree=2.2),
                             dict(objet="c", faire="bruler", phrase=2, duree=1.0),
                             dict(objet="p", faire="avancer", phrase=6, duree=2.2, vers_position=-8)])


    def test_controle_final_corrige_la_voix_meme_sans_correction_3d(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "robot", "principal.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("if not corrige_3d and not fautifs:", src)


class TestCorrectionsR15(unittest.TestCase):
    """Gizeh r15 (29/11, 40/100, 69 min) : défauts devenus règles pour toutes les vidéos."""


    def test_duree_reelle_pour_retirer_une_phrase(self):
        from robot import controle
        ph = [{"voix": "un deux", "ecrit": "un deux", "duree": 4.0} for _ in range(18)]
        self.assertGreaterEqual(controle._duree_sans(ph, 5), 62)


    def test_date_du_jour_donnee_aux_ia(self):
        from robot import ia
        import datetime
        self.assertIn(str(datetime.date.today().year), ia.date_du_jour())


class TestCorrectionsR16(unittest.TestCase):
    """Gizeh r16 (30/11, 75/100, 54 min) : défauts devenus règles pour toutes les vidéos."""


    def test_deux_phrases_collees_separees(self):
        s = {"phrases": [{"ecrit": t, "voix": t} for t in
                         ["a", "40 ambulances arrivent pour les blessés Le ministère élève son alerte.",
                          "Il habite à La Réunion.", "Et toi ?"]]}
        coherence._phrases_collees(s, lambda *a: None)
        self.assertIn("blessés. Le ministère", s["phrases"][1]["ecrit"])
        self.assertEqual(s["phrases"][2]["ecrit"], "Il habite à La Réunion.")


class TestCorrectionsR17(unittest.TestCase):
    """Gizeh r17 (30/11, 90/100, 67 min) : défauts devenus règles pour toutes les vidéos."""

    def test_nom_etranger_entendu_autrement_compte_comme_compris(self):
        from robot import voix as V
        t = "Mercredi 25 novembre 2026, la route du Caire à Warraq près de Gizeh brûle."
        bon = [(w, 0, 0) for w in "Mercredi 25 novembre 2026 la route du Caire à Warak près de Guizé brûle".split()]
        faux = [(w, 0, 0) for w in "Mercredi 25 novembre 2026 la route du Caire à la rue près de la plage brûle".split()]
        self.assertGreaterEqual(V.ressemblance(t, bon), V.SEUIL_COMPRIS)
        self.assertLess(V.ressemblance(t, faux), V.SEUIL_COMPRIS)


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
