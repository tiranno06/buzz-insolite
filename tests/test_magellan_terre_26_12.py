"""(26/12) « Magellan » et « Et si la Terre arrêtait de tourner ? » (49/100 toutes les deux) : chaque défaut vu, avec ses vraies phrases."""
import unittest
from unittest import mock

from robot import chronologie, cinema, controle, explication, fiche, histoire, langue, noms_fr, plans_histoire, preuves, schemas, spectacle

REBELLE = "Alors Magellan exécute le chef rebelle et impose l’ordre, forçant l’équipage à poursuivre."
NIE = "Magellan ne fait pas exécuter le chef rebelle, mais il réprime la mutinerie et maintient l’ordre, forçant l’équipage à poursuivre"
DETROIT = "Le 21 octobre 1520, la flotte découvre enfin le détroit qui relie l’Atlantique au Pacifique."
CAP = "Le 21 octobre 1520, la flotte aperçoit le cap Virgenes, marquant le début de la découverte du détroit de Magellan"
SOURCES = [dict(titre="Magellan", media="Wikipédia", texte=(
    "La clémence de Magellan ne doit pas surprendre, il avait besoin de tout son équipage pour poursuivre et maintenir l'ordre. "
    "Magellan impose son autorité à l'équipage et doit poursuivre le voyage avec les hommes restés fidèles. "
    "L'hiver est rude dans la baie et les vivres viennent à manquer. Les navires sont réparés sur la plage. "
    "Mendoza est tué par surprise par le prévôt, Quesada est exécuté après jugement, Juan de Cartagena est abandonné sur le rivage. "
    "Le 21 octobre 1520, la flotte aperçoit le cap Virgenes, et découvre l'entrée du détroit de Magellan."))]

TERRE = ["Et si la Terre arrêtait de tourner ?",
         "À l'équateur, le sol file à près de 1 670 km/h, et tu ne sens rien.",
         "En moins d’une seconde, la force centrifuge disparaît, donc la gravité effective augmente d’environ 0,034 m/s² aux anciens équateurs.",
         "Dans les heures qui suivent, le côté tourné vers le Soleil chauffe jusqu’à +70 °C tandis que l’autre côté chute à -180 °C.",
         "Le pendule de Foucault ne décrirait plus de rotation, indiquant l’arrêt du mouvement terrestre.",
         "Après deux jours, les océans commencent à s’écouler lentement vers les pôles, créant d’immenses calottes d’eau aux anciennes régions polaires.",
         "Au fil des jours, l'absence de mouvement de rotation modifierait profondément la circulation atmosphérique mondiale.",
         "Penses-tu que l’humanité pourrait s’adapter à un tel jour de 365 jours ? Dis-le en commentaire !"]


def muet(*_):
    pass


def script(phrases, format_="et_si"):
    return dict(format=format_, titre=phrases[0], phrases=[dict(ecrit=p, voix=p) for p in phrases])


class TestPreuves(unittest.TestCase):
    def juger(self, reponses):
        s = script(["Cinq navires partent.", REBELLE, DETROIT, "Et toi ?"], "histoire")
        preuves.verifier(s, SOURCES, muet, demander=lambda *a, **k: (dict(phrases=reponses), "x"))
        return s

    def test_un_fait_non_mentionne_n_est_pas_nie(self):
        s = self.juger([dict(n=1, verdict="contredite", correction=NIE, raison="aucune source ne mentionne une exécution du chef rebelle")])
        self.assertEqual(s["phrases"][1]["ecrit"], REBELLE)
        self.assertEqual(s["_preuves"], [])                         # ni niée, ni retirée : signalée
        self.assertIn("écran 2", s["_avis_texte"][0])

    def test_une_negation_n_est_jamais_posee_seule(self):
        s = self.juger([dict(n=1, verdict="contredite", correction=NIE, raison="le chef a été gracié")])
        self.assertEqual((s["phrases"][1]["ecrit"], len(s["_preuves"])), (REBELLE, 1))
        self.assertFalse(preuves.nie("Il ne part pas.", "Il ne part jamais."))

    def test_la_correction_garde_son_point(self):
        s = self.juger([dict(n=2, verdict="contredite", correction=CAP, raison="les sources indiquent seulement l’observation du cap Virgenes")])
        self.assertEqual(s["phrases"][2]["ecrit"], CAP + ".")

    def test_le_passage_du_mot_rare_est_donne(self):
        pas = [dict(texte=t, media="") for t in SOURCES[0]["texte"].split(". ")]
        self.assertTrue(any("exécuté après jugement" in p["texte"] for p in preuves.meilleurs(REBELLE, pas)))


class TestTexte(unittest.TestCase):
    def test_la_duree_compte_le_texte_lu(self):
        s = script(TERRE)
        vrai = controle.duree_estimee(s["phrases"])
        for p in s["phrases"]:
            p["voix"] = "court"
        self.assertEqual(controle.duree_estimee(s["phrases"]), vrai)

    def test_l_ajout_s_arrete_quand_c_est_assez_long(self):
        s = script(TERRE + TERRE[1:6] + TERRE[-1:])
        n = len(s["phrases"])
        self.assertGreater(controle.duree_estimee(s["phrases"]), controle.DUREE_ASSEZ)
        rep = dict(ajouts=[dict(ecrit="Sans rotation, les vents changeraient totalement de direction.", apres=3)])
        with mock.patch("robot.ia.demander_json", return_value=(rep, "x")):
            controle.controle_texte_ajout(s, [], muet)
        self.assertEqual(len(s["phrases"]), n)

    def test_un_texte_trop_long_est_a_raccourcir(self):
        long_ = script(TERRE[:-1] + TERRE[1:-1] + TERRE[1:3] + TERRE[-1:])
        self.assertIn("texte_long", {f["code"] for f in chronologie.problemes(long_, [], "et_si")})
        self.assertNotIn("texte_long", {f["code"] for f in chronologie.problemes(script(TERRE), [], "et_si")})
        self.assertIn("texte_long", chronologie.POUR_LA_REECRITURE)   # à réécrire, jamais bloquant

    def test_un_chiffre_doit_avoir_la_meme_unite(self):
        src = [dict(titre="Rotation", texte="Une rotation de 180°/π vaut 70 unités ; 0 à l'équateur, 1 670 km/h à la surface. " * 5)]
        f = fiche.construire(script(TERRE), src)
        self.assertEqual(f[1]["non_sources"], [])
        self.assertEqual(len(f[2]["non_sources"]), 1)
        self.assertEqual(len(f[3]["non_sources"]), 2)

    def test_un_mot_juste_et_court_n_est_pas_change(self):
        self.assertIsNone(langue.meilleure_suggestion("gyres", ["gares", "gérés"]))


class TestImages(unittest.TestCase):
    def test_noms_francais(self):
        self.assertEqual(noms_fr.par_regles("Kingdom of Spain"), "Royaume d'Espagne")
        recit = ["Mais la mutinerie éclate à Saint-Julien."]
        self.assertEqual([noms_fr.ville(v, recit) for v in ("Seville", "Cape Virgenes", "Cape of Good Hope", "San Julian", "San Francisco", "Cebu")],
                         ["Séville", "Cap Virgenes", "Cap de Bonne-Espérance", "Saint-Julien", "San Francisco", "Cebu"])

    def test_affronter_la_mer_n_est_pas_une_bataille(self):
        eaux = "Sauf que la Victoria affronte les eaux portugaises du cap de Bonne-Espérance sans escale, un risque mortel."
        self.assertNotEqual(plans_histoire.plan_de(eaux, 9, 13), "bataille")
        self.assertFalse(spectacle.BATAILLE.search(cinema.plat(eaux)))
        self.assertEqual(plans_histoire.plan_de("Hannibal affronte les légions romaines.", 3, 13), "bataille")
        self.assertTrue(spectacle.BATAILLE.search(cinema.plat("Hannibal affronte les légions romaines.")))

    def test_une_flotte_n_est_pas_un_cheval(self):
        ph = [dict(ecrit=CAP), dict(ecrit="Les légions marchent vers Rome.")]
        self.assertEqual((histoire.en_mer(ph, [0]), histoire.en_mer(ph, [1])), (True, False))

    def test_la_fleche_suit_le_nom_francais(self):
        brut = dict(cartes=[dict(phrases=[1], annee=1522, territoires=[], fleches=[{"de": "Cape of Good Hope", "vers": "Seville"}],
                                 villes=[dict(nom="Cape of Good Hope", lat=-34.36, lon=18.47), dict(nom="Seville", lat=37.38, lon=-5.97)])])
        s = script(["Cinq navires partent.", "Les cavaliers vont du Cape of Good Hope à Séville (Seville).", "Et toi ?"], "histoire")
        with mock.patch("robot.carte._geonames", return_value=None), mock.patch("robot.ohm.lieu", return_value=None):
            c = histoire.valider(brut, s, dict(cles=[]), [], muet)
            self.assertEqual([v["nom"] for v in c[0]["villes"]], ["Cap de Bonne-Espérance", "Séville"])
            self.assertEqual(len(c[0]["fleches"]), 1)
            s["phrases"][1]["ecrit"] = "Enfin la Victoria rentre à Séville (Seville) par le Cape of Good Hope."
            self.assertEqual(histoire.valider(brut, s, dict(cles=[]), [], muet)[0]["fleches"], [])   # en mer : jamais une route devinée

    def test_jamais_un_petit_mot_en_geant(self):
        geants = [" ".join(explication.planche_mot(p)["mots"]).upper() for p in TERRE[1:-1]]
        for mot in ("À", "CHAUFFE", "TERRESTRE"):
            self.assertNotIn(mot, geants)

    def test_un_chiffre_ecrit_avec_des_espaces_fines_est_montre(self):
        s = script([TERRE[0], "À l'équateur, le sol file à près de 1\u202f670\u202fkm/h, et tu ne sens rien.", TERRE[-1]])
        pl = explication.couvrir([], s)[1]
        self.assertEqual((pl["forme"], pl["infos"][0]["valeur"].replace("\u202f", " ")), ("chiffres", "1 670 km/h"))

    def test_pas_de_silhouette_pour_les_oceans(self):
        s = script(TERRE)
        pl = dict(forme="duree", nom="Océans", role="Écoulement vers les pôles", valeur="2 jours", texte="", mention="", phrases=[5])
        explication.raison_refus(pl, s)
        self.assertEqual((pl["nom"], pl["role"]), ("", ""))
        chrono = dict(forme="chronologie", phrases=[6], etapes=[dict(quand="Au fil", quoi="Absence de mouvement de rotation"),
                                                              dict(quand="Ensuite", quoi="Circulation atmosphérique mondiale")])
        self.assertTrue(explication.raison_refus(chrono, s))

    def test_la_force_centrifuge_n_est_pas_la_lune(self):
        pl = schemas.planche(TERRE[2], 2)
        self.assertEqual((pl["scene"], pl["etat"]), ("rotation", "arret"))
        self.assertIn("m/s²", pl["valeur"])


if __name__ == "__main__":
    unittest.main()
