"""Vidéo de Rome du 16/12 (90 s, 49/100) : chaque défaut vu devient une règle pour toutes les vidéos d'histoire.

Sans réseau ni IA.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from robot import histoire as H  # noqa: E402
from robot import chronologie as CH  # noqa: E402
from robot import regles as R  # noqa: E402
from robot import plans_histoire as P  # noqa: E402
from robot import squelette as SQ  # noqa: E402
from robot import ia  # noqa: E402
from robot import familles as FA  # noqa: E402


class TestAnneesNegatives(unittest.TestCase):
    def test_lecture(self):
        self.assertEqual(H.annees_dites("En -390, le chef gaulois Brennus pille Rome."), [-390])
        self.assertEqual(H.annees_dites("Pourtant, en -32, des guerres civiles éclatent."), [-32])
        self.assertEqual(H.annees_dites("En 14, Auguste laisse un empire pacifié."), [14])
        self.assertEqual(H.annees_dites("En 31 av. J.-C., Octave écrase la flotte."), [-31])
        self.assertEqual(H.annees_dites("Il a 14 ans et 2 millions d'esclaves."), [])

    def test_mise_en_clair(self):
        self.assertEqual(H.annees_negatives_en_clair("En -390, Brennus pille Rome."), "En 390 av. J.-C., Brennus pille Rome.")
        self.assertEqual(H.annees_negatives_en_clair("Dès -264, les Romains défient Carthage."),
                         "Dès 264 av. J.-C., les Romains défient Carthage.")
        self.assertEqual(H.annees_negatives_en_clair("Il fait -20 °C."), "Il fait -20 °C.")

    def test_regle_annee_negative(self):
        script = {"format": "histoire", "phrases": [{"ecrit": "Une cité a conquis le monde."}, {"ecrit": "En -272, Rome prend Tarente."},
                              {"ecrit": "Et toi ?"}]}
        codes = {p["regle"] for p in R.regles_du_recit(script)}
        self.assertIn("annee_negative", codes)


class TestVerbeHorsLexique(unittest.TestCase):
    def test_pronominal_inconnu(self):
        self.assertTrue(CH.a_un_verbe("Mais les légionnaires citoyens se ressaisissent face aux montagnards samnites."))
        self.assertFalse(CH.a_un_verbe("Un délai suspect après l'audition."))


class TestFamilleDesNiches(unittest.TestCase):
    def test_histoire_jamais_incendie(self):
        d = {"format": "histoire", "phrases": [{"ecrit": "Brennus pille et brûle Rome sous les flammes."}]}
        self.assertEqual(FA.famille_verifiee("incendie_explosion", d), "histoire")


class TestFourchettes(unittest.TestCase):
    def test_haut_de_fourchette(self):
        art = [{"texte": "Roman Italy had one to two millions slaves in the first century."}]
        self.assertTrue(CH.fourchettes("Auguste laisse un empire comptant 2 millions d'esclaves.", art))
        self.assertFalse(CH.fourchettes("Rome compte 1 million d'habitants.", art))


class TestSquelette(unittest.TestCase):
    def test_dossier_majeur(self):
        d = {"chronologie": [{"quand": "264 av. J.-C.", "fait": "Début des guerres puniques"},
                             {"quand": "44 av. J.-C.", "fait": "Assassinat de César"}, {"quand": "", "fait": "rien"}]}
        ev = SQ.depuis_dossier(d, -400, 200)
        self.assertEqual([e["annee"] for e in ev], [-264, -44])
        self.assertTrue(all(e["majeur"] for e in ev))

    def test_trou_majeur_est_grave_pour_la_reecriture(self):
        self.assertIn("trou_majeur", CH.POUR_LA_REECRITURE)


class TestFriseEtHorloge(unittest.TestCase):
    def test_frise_et_annee(self):
        script = {"phrases": [{"ecrit": "Une cité a conquis le monde."}, {"ecrit": "En 390 av. J.-C., Brennus pille Rome."},
                              {"ecrit": "En 32 av. J.-C., la guerre civile éclate."}, {"ecrit": "En 117, Trajan règne."},
                              {"ecrit": "Et toi ?"}],
                  "animation": {"frise": {"debut": -390, "fin": 390, "debut_txt": "390 av. J.-C.", "fin_txt": "390"},
                                "chrono": [{"phrase": 2, "heure": "31 av. J.-C."}]}}
        codes = [p["regle"] for p in R.frise_et_horloge(script)]
        self.assertIn("frise_fausse", codes)
        self.assertIn("annee_affichee", codes)


class TestPlanches(unittest.TestCase):
    def test_empereur_pas_un_peuple(self):
        self.assertFalse(P.GROUPE.search("Hadrien") if hasattr(P, "GROUPE") else False)

    def test_personne(self):
        t = "Dès 122, l'empereur Hadrien stoppe l'expansion."
        self.assertTrue(P.est_personne("Hadrien", t))
        self.assertFalse(P.est_personne("Pourtant ville", t))


class TestEtiquettesDeCarte(unittest.TestCase):
    PH = [{"ecrit": "Pourtant, en 32 av. J.-C., des guerres civiles déchirent la République."},
          {"ecrit": "En 27 av. J.-C., Octave reçoit le titre d'Auguste et fonde l'Empire."}]

    def test_bonne_phrase(self):
        self.assertEqual(H.phrase_de_l_etiquette("LA FONDATION DE L'EMPIRE", [0, 1], self.PH), 1)
        self.assertIsNone(H.phrase_de_l_etiquette("LA FONDATION DE L'EMPIRE", [0], self.PH))

    def test_pas_de_doublon(self):
        formes = H.sans_doublon_de_nom([{"etiquette": "ROME"}, {"etiquette": "CARTHAGE"}], [{"nom": "Rome"}])
        self.assertEqual([f["etiquette"] for f in formes], ["", "CARTHAGE"])

    def test_pas_de_carte_du_futur(self):
        script = {"phrases": self.PH + [{"ecrit": "Et toi ?"}]}
        cartes = [dict(phrases=[0, 1], annee=-27, carte=-27, territoires=[{"nom": "Empire romain"}], villes=[],
                       fleches=[], etiquette="X")]
        with mock.patch.object(H.F, "annee_proche", side_effect=lambda a: a), \
                mock.patch.object(H.F, "noms", return_value=["République romaine"]):
            out = H.pas_d_avenir(cartes, script, journal=lambda *a: None)
        self.assertEqual([c["phrases"] for c in out], [[0], [1]])
        self.assertEqual(out[0]["annee"], -32)
        self.assertEqual(out[0]["territoires"], [])
        self.assertEqual(out[1]["annee"], -27)


class TestIA(unittest.TestCase):
    def test_texte_trop_long(self):
        msgs = [{"role": "system", "content": "consigne"}, {"role": "user", "content": "x" * 30000}]
        out = ia.texte_trop_long(413, "request too large: limit 8000, requested 12000", msgs)
        self.assertIsNotNone(out)
        self.assertLess(len(out[-1]["content"]), 30000)
        self.assertIsNone(ia.texte_trop_long(429, "rate limit reached, retry in 3s", msgs))

    def test_epuisees_seulement_si_limite_du_jour(self):
        avant = set(ia.JOUR_VU)
        try:
            ia.JOUR_VU.clear()
            with mock.patch.object(ia, "a_cle", return_value=True), mock.patch.object(ia, "_SAUTES", set()):
                self.assertFalse(ia.epuisees_pour_la_journee())
                ia.JOUR_VU.update(ia.ORDRE)
                self.assertTrue(ia.epuisees_pour_la_journee())
        finally:
            ia.JOUR_VU.clear()
            ia.JOUR_VU.update(avant)


class TestAccents(unittest.TestCase):
    def test_accents(self):
        from robot import phonetique
        txt = phonetique.avec_accents("L'APOGEE")
        if txt == "L'APOGEE":
            self.skipTest("Lexique absent")
        self.assertEqual(txt, "L'APOGÉE")


if __name__ == "__main__":
    unittest.main()
