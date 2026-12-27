"""(27/12) Nouvelle vidéo de Magellan (49/100) : chaque défaut vu à l'écran ou dans le journal, avec ses vraies phrases."""
import json
import unittest
from unittest import mock

from robot import cinema, couverture, equipe, faits, histoire, lieux, phonetique, plans_histoire, prononciation, regles

WIKI = ("la flotte lève l’ancre de séville le 10 août 1519, mais doit attendre le 20 septembre pour hisser les voiles. "
        "le 31 mars 1520, la flotte trouve donc refuge dans un estuaire. des équipages se soulèvent le 1er avril sous la conduite de juan. "
        "finally they set sail on 21 october 1520 and left. en 1525, une autre flotte part. le 3 mai, elle revient.")


def muet(*_):
    pass


class TestDates(unittest.TestCase):
    def test_dates_vraies(self):
        for p in ("Le 20 septembre 1519, cinq navires quittent l'Espagne avec 237 hommes.",
                  "Le 1er avril 1520, des équipages déclenchent une mutinerie dans le sud.", "Le 21 octobre 1520, la flotte repart."):
            self.assertEqual(regles.dates_douteuses(p, WIKI), [], p)

    def test_dates_fausses(self):
        for p in ("Le 20 septembre 1521, il part.", "Le 3 mai 1520, elle revient.", "Le 2 avril 1520, il part.", "Le 21 octobre 1519, il part."):
            self.assertEqual(len(regles.dates_douteuses(p, WIKI)), 1, p)


class TestPrononciation(unittest.TestCase):
    def test_san_julian(self):
        with mock.patch.object(phonetique, "_NOMS_MONDE", {"san julian": ("es", "ˌsan xuˈljan")}), \
                mock.patch.object(phonetique, "api_fr", lambda m: "da.ma.ʁa" if m == "San" else ""), \
                mock.patch.object(phonetique, "cmu_phonemes", lambda m: ["JH", "UW1", "L", "Y", "AH0", "N"]):
            d = prononciation.nom_par_dictionnaire("San Julián").lower()
            self.assertNotIn("damara", d)
            self.assertNotIn("dj", d)
            self.assertTrue(d.startswith("sann"), d)
            self.assertIn("rou", d)
            self.assertNotIn("damara", (prononciation.nom_par_dictionnaire("San Antonio", secours=True) or "").lower())


def carte(phrases, villes, **x):
    return dict(phrases=phrases, annee=1520, villes=villes, _geo=[], _cadre=None, **x)


class TestLieux(unittest.TestCase):
    PAGES = {"San Julián": dict(pageprops=dict(disambiguation="")), "Puerto San Julián": dict(coordinates=[dict(lat=-49.3065, lon=-67.7267, type="city", dim="10000")]),
             "Philippines": dict(coordinates=[dict(lat=13, lon=122, type="landmark", dim="200000")]),
             "Détroit de Magellan": dict(coordinates=[dict(lat=-53.48, lon=-70.78, type="waterbody", dim="100000")])}

    def lire(self, url):
        import urllib.parse
        t = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["titles"][0].split("|")
        return json.dumps(dict(query=dict(pages={str(i): dict(self.PAGES.get(n, {}), title=n) for i, n in enumerate(t)})))

    def test_places_de_l_ia_et_pays(self):
        ph = [("Cinq navires partent.", ""), ("Le 31 mars 1520, les navires trouvent refuge dans le port de San Julián.", "Puerto San Julián"),
              ("En octobre 1520, la flotte découvre enfin le passage vers l'ouest, le détroit de Magellan.", "Détroit de Magellan"),
              ("En mars 1521, les navires atteignent l'archipel des Philippines après la traversée du Pacifique.", "Philippines"), ("Et toi ?", "")]
        cartes = [carte([0], []), carte([1], [dict(nom="San Julián", lat=-52.75, lon=-68.0, _ia=True), dict(nom="Villinventée", lat=0, lon=0, _ia=True)]),
                  carte([2, 3], [dict(nom="Philippines", lat=13.0, lon=122.0, _ia=True)])]
        with mock.patch.dict(lieux._CACHE, {}, clear=True):
            lieux.poser(cartes, dict(phrases=[dict(ecrit=a, entite=b) for a, b in ph]), journal=muet, lire=self.lire)
        self.assertEqual([v["nom"] for v in cartes[1]["villes"]], ["San Julián"])
        self.assertAlmostEqual(cartes[1]["villes"][0]["lat"], -49.306, places=2)
        self.assertNotIn("Philippines", [v["nom"] for c in cartes for v in c["villes"]])

    def test_hors_du_cadre(self):
        v = [dict(nom="Détroit de Magellan", lat=-52.5, lon=-73.0), dict(nom="Mactan", lat=10.3, lon=123.9)]
        self.assertEqual([x["nom"] for x in histoire.dans_le_cadre(v, [114.0, 7.24, 130.0, 18.76])], ["Mactan"])
        self.assertEqual(len(histoire.dans_le_cadre(v, None)), 2)


class TestEcran(unittest.TestCase):
    def test_etiquettes_entieres(self):
        for t, v in (("Cinq navires, course", "CINQ NAVIRES"), ("Retour du Victoria, seuls 18 survivants", "RETOUR DU VICTORIA"),
                     ("La prise de Pékin", "LA PRISE DE PÉKIN")):
            self.assertEqual(histoire.etiquette_entiere(t), v)

    def test_role_entier(self):
        self.assertEqual(plans_histoire.role_entier("meurt lors d'un combat aux îles Philippines"), "meurt lors d'un combat")

    def test_pas_de_bateau_moderne(self):
        for p, chef in (("En octobre 1520, la flotte découvre enfin le passage vers l'ouest, le détroit de Magellan.", "Magellan"),
                        ("Le 6 septembre 1522, le capitaine Elcano ramène enfin le navire Victoria.", "Victoria")):
            self.assertIsNone(plans_histoire.planche_de(3, p, "flotte", 1520, chef, ""))

    def test_revolte_en_preparation(self):
        lieu = dict(nom="Séville", lat=37.4, lon=-6.0)
        t = "Sauf que plusieurs capitaines préparent secrètement une rébellion contre le commandant."
        self.assertIsNone(cinema.evenement("revolte", t, "", "", lieu, 1519))
        self.assertIsNone(cinema.evenement("bataille", t, "", "", lieu, 1519))

    def test_couverture_hors_du_tunnel(self):
        sb = dict(scenes=[dict(type="carte", formes=[1, 2], debut=2.4, fin=6.3), dict(type="carte", formes=[1], debut=6.3, fin=10),
                          dict(type="spectacle", style="temps", debut=3.5, fin=6.3)])
        t = couverture.instant_fort(sb)
        self.assertFalse(3.3 <= t <= 6.4, t)
        sb["scenes"].append(dict(type="spectacle", style="ocean", debut=0, fin=2.4))
        self.assertLess(couverture.instant_fort(sb), 2.4)


class TestJugeEtAjout(unittest.TestCase):
    S = dict(phrases=[dict(ecrit="Cinq navires partent."), dict(ecrit="Christophe Colomb découvre des îles inconnues."), dict(ecrit="Le 25 mars 1505, Magellan part."),
                      dict(ecrit="En 1518, il parle.")], _storyboard=dict(scenes=[dict(type="spectacle", style="temps", debut=3.5, fin=6.3, arrivee=1505)]))

    def test_annee_du_tunnel(self):
        d = [0, 2.4, 6.3, 10.5]
        x = "L'année affichée en gros sur l'image 1 est 1594, ce qui est incohérent avec la période traitée (1505–1522)"
        self.assertTrue(equipe.annee_du_tunnel(self.S, dict(phrase=1, nature="image", explication=x), d))
        self.assertFalse(equipe.annee_du_tunnel(self.S, dict(phrase=3, nature="image", explication=x), d))
        self.assertFalse(equipe.annee_du_tunnel(self.S, dict(phrase=1, nature="image", explication="image noire"), d))
        self.assertFalse(equipe.annee_du_tunnel(dict(self.S, _storyboard={}), dict(phrase=1, nature="image", explication=x), d))

    def test_ajout_deja_dit(self):
        ph = [dict(ecrit="A", fait=[1]), dict(ecrit="Elcano ramène enfin le navire Victoria.", fait=[16, 17]),
              dict(ecrit="Seul le Victoria revient en Espagne.", fait=[17], ajout=True), dict(ecrit="Neuf.", fait=[20], ajout=True), dict(ecrit="Et toi ?")]
        s = dict(phrases=[dict(p) for p in ph])
        self.assertEqual(faits.sans_ajout_redit(s, lambda p: 10, 60, muet), 0)      # trop court : on garde
        self.assertEqual(faits.sans_ajout_redit(s, lambda p: 70, 60, muet), 1)
        self.assertEqual([p["ecrit"] for p in s["phrases"]][2], "Neuf.")


class TestAnneeApresImages(unittest.TestCase):
    """« Refaire » de Magellan : une phrase remplacée après les images restait sous l'année de l'ancienne (1505 pour 1492)."""
    def _script(self, colomb):
        ph = ["Cinq navires partent, un seul fera le tour du monde.", colomb, "Le 25 mars 1505, Magellan quitte Lisbonne à bord d'une grande armada.",
              "En 1518, il présente un projet audacieux au roi Charles Ier d'Espagne.",
              "Le souverain nomme Magellan capitaine pour trouver les célèbres îles aux Épices.",
              "Le 20 septembre, cinq navires quittent l'Espagne avec 237 hommes.",
              "Cet exploit valait-il le sacrifice de tant d'hommes ? Dis-le en commentaire !"]
        chrono = [dict(phrase=1, heure="1505"), dict(phrase=3, fin_phrase=4, f=0.0, heure="1507"), dict(phrase=3, fin_phrase=4, f=0.3, heure="1518"),
                  dict(phrase=4, heure="1519")]
        frise = dict(debut=1505, fin=1522, debut_txt="1505", fin_txt="1522", marques=[dict(annee=1505, phrase=2), dict(annee=1519, phrase=5)])
        return dict(phrases=[dict(ecrit=t) for t in ph], animation=dict(style="histoire", chrono=chrono, frise=frise, lieu_date="EUROPE · 1505 – 1522"))

    def test_annee_suivie(self):
        s = self._script("Christophe Colomb découvre des îles des Caraïbes en octobre 1492.")
        a = s["animation"]
        self.assertEqual(len(regles.frise_et_horloge(s)), 2)
        self.assertEqual(plans_histoire.accorder_annees(a, s), [1, 2])
        self.assertEqual(regles.frise_et_horloge(s), [])
        self.assertEqual([c["heure"] for c in a["chrono"]], ["1492", "1505", "1507", "1518", "1519"])    # 1519 (deviné) est gardé
        self.assertEqual(a["lieu_date"], "EUROPE · 1492 – 1522")
        self.assertEqual([m["annee"] for m in a["frise"]["marques"]], [1492, 1505, 1519])
        self.assertEqual(plans_histoire.accorder_annees(a, s), [])

    def test_rien_ne_bouge_sans_changement(self):
        s = self._script("Christophe Colomb découvre des îles inconnues et lance la course aux territoires.")
        avant = json.dumps(s, sort_keys=True)
        self.assertEqual(plans_histoire.accorder_annees(s["animation"], s), [])
        self.assertEqual(json.dumps(s, sort_keys=True), avant)


if __name__ == "__main__":
    unittest.main()
