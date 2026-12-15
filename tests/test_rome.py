"""Vidéo « De la cité à l'Empire romain » (15/12, 62 s, 80/100, 2 h 23 de fabrication) : défauts vus et règles pour toutes
les vidéos (sans réseau ni IA)."""
import unittest
from unittest import mock

from robot import controle, nombres, noms_fr, plans_histoire as P, regles, voix

PHRASES = ["Une petite cité d'Italie a soumis tout le monde méditerranéen.",
           "Et tout commence par une république de paysans obstinés.",
           "Dès 367 av. J.-C., les plébéiens arrachent l'accès au consulat suprême à Rome.",
           "Mais des généraux trop puissants déchirent la République par des guerres civiles sanglantes.",
           "En 44 av. J.-C., Jules César se proclame dictateur à vie avant d'être assassiné.",
           "En 31 av. J.-C., Octave écrase Marc Antoine et Cléopâtre à Actium.",
           "En 27 av. J.-C., le Sénat offre à Octave le titre d'Auguste.",
           "Le nouveau maître instaure alors le principat et confisque la totalité du pouvoir réel.",
           "En 117, sous Trajan, les légions romaines étendent l'Empire jusqu'au golfe Persique.",
           "Au IIe siècle, la fameuse Pax Romana protège environ 80 millions d'habitants.",
           "Rome devient une mégapole d'un million de résidents nourrie par tout le bassin méditerranéen.",
           "Pourtant, en 180, la mort de Marc Aurèle clôt brutalement cet âge d'or.",
           "L'Empire survivra en Orient pendant plus d'un millénaire avant de tomber en 1453.",
           "Rome aurait-elle pu rester une république sans ses généraux ambitieux ?"]


def _mots(t):
    return [(m, 0, 0) for m in t.split()]


class TestDatesBienComprises(unittest.TestCase):
    """« Dès 367 av. J.-C. » entendu « 367 avant J.-C. » : jugé mal prononcé → 3 phrases datées retirées."""

    def test_date_entendue_autrement(self):
        ecrit = PHRASES[2]
        p = {"ecrit": ecrit, "voix": nombres.dire_les_nombres(ecrit)}
        for entendu in ("Dès 367 avant J.-C., les plébéiens arrachent l'accès au consulat suprême à Rome.",
                        "Dès -367, les plébéiens arrachent l'accès au consulat suprême à Rome.",
                        "Dès 367 avant Jésus-Christ, les plébéiens arrachent l'accès au consulat suprême à Rome."):
            self.assertGreaterEqual(voix.compris(p, _mots(entendu)), voix.SEUIL_COMPRIS, entendu)

    def test_vraie_erreur_toujours_vue(self):
        p = {"ecrit": PHRASES[2], "voix": nombres.dire_les_nombres(PHRASES[2])}
        self.assertLess(voix.compris(p, _mots("Dès 367, des pommes vertes mangent un chat.")), voix.SEUIL_COMPRIS)

    def test_phrase_datee_jamais_retiree_pour_la_voix(self):
        self.assertTrue(controle.porte_le_recit({"format": "histoire"}, PHRASES[5]))
        self.assertTrue(controle.porte_le_recit({"format": "histoire"}, "Le Sénat offre le titre à Octave."))
        self.assertFalse(controle.porte_le_recit({"format": "histoire"}, "Et tout commence par une république."))
        self.assertFalse(controle.porte_le_recit({"format": "buzz"}, PHRASES[5]))


class TestAccroche(unittest.TestCase):
    def test_nom_propre_en_minuscules_pas_une_faute(self):
        faute = [{"offset": 0, "length": 4, "replacements": [{"value": "Rome"}, {"value": "Comme"}],
                  "rule": {"category": {"id": "TYPOS"}}}]
        with mock.patch("robot.langue.verifier_texte", return_value=faute):
            self.assertFalse(regles._accroche_fautive("ROME CONQUIERT LE MONDE", "De la cité à l'Empire romain"))
        vraie = [{"offset": 13, "length": 6, "replacements": [{"value": "côte"}], "rule": {"category": {"id": "TYPOS"}}}]
        with mock.patch("robot.langue.verifier_texte", return_value=vraie):
            self.assertTrue(regles._accroche_fautive("VAGUES MORTELLES EN COASTE"))

    def test_accroche_de_secours_jamais_coupee(self):
        self.assertEqual(regles.accroche_de_secours("De la cité à l'Empire romain"), "DE LA CITÉ À L'EMPIRE ROMAIN")
        longue = regles.accroche_de_secours("Comment une simple cité italienne a fini par dominer le monde")
        self.assertFalse(longue.endswith((" À", " DE", " LA", " LE")))
        self.assertLessEqual(len(longue), 30)


class TestHorsSujetNiches(unittest.TestCase):
    ARTICLES = [{"media": "Wikipédia", "titre": "Empire romain",
                 "texte": "Rome fonde un empire. Octave, Auguste, Trajan, la Pax Romana, le Sénat, la République, Actium. " * 20}]

    def test_marc_aurele_pas_hors_sujet(self):
        ph = [{"ecrit": t} for t in PHRASES]
        script = {"format": "histoire", "titre": "De la cité à l'Empire romain"}
        self.assertNotIn(11, regles.hors_sujet(ph, self.ARTICLES, script))

    def test_vraie_phrase_hors_sujet_toujours_vue(self):
        ph = [{"ecrit": t} for t in PHRASES]
        ph.insert(5, {"ecrit": "En 2025, une éclipse totale du soleil sera visible depuis la Bretagne."})
        self.assertIn(5, regles.hors_sujet(ph, self.ARTICLES, {"format": "histoire"}))


class TestNomsDesTerritoires(unittest.TestCase):
    def test_nature_gardee(self):
        self.assertFalse(noms_fr.meme_nature("Kingdom of Numidia", "Jugurtha"))
        self.assertFalse(noms_fr.meme_nature("Greek City-States", "Polis"))
        self.assertTrue(noms_fr.meme_nature("Mongol Empire", "Empire mongol"))
        noms_fr._CACHE.clear()
        out = noms_fr.traduire(["Kingdom of Numidia", "Greek City-States"], avec_ia=False)
        self.assertEqual(out, {"Kingdom of Numidia": "Royaume de Numidie", "Greek City-States": "Cités grecques"})


class TestPlanchesDeRome(unittest.TestCase):
    """1 seule planche pour 14 phrases : « En 44 av. J.-C., » et « Au IIe siècle, » cachaient le sujet de la phrase."""

    def test_sujets(self):
        self.assertEqual(P.sujet(PHRASES[4]), "Jules César")
        self.assertEqual(P.sujet(PHRASES[5]), "Octave")
        self.assertEqual(P.sujet(PHRASES[11]), "Marc Aurèle")
        self.assertEqual(P.sujet(PHRASES[7], "Octave"), "Octave")
        self.assertEqual(P.sans_debut(PHRASES[9]), "la fameuse Pax Romana protège environ 80 millions d'habitants.")

    def test_plans(self):
        n = len(PHRASES)
        self.assertEqual(P.plan_de(PHRASES[6], 6, n), "couronnement")
        self.assertEqual(P.plan_de(PHRASES[8], 8, n), "apogee")
        self.assertEqual(P.plan_de(PHRASES[12], 12, n), "chute")

    def test_planches(self):
        anim = {"scenes": [dict(type="carte", phrases=[k]) for k in range(len(PHRASES))]}
        P.poser_planches(anim, {"phrases": [{"ecrit": t} for t in PHRASES]}, [None] * len(PHRASES), journal=lambda *a: None)
        pl = {s["phrases"][0]: s["planches"][0] for s in anim["scenes"] if s["type"] == "calque"}
        self.assertGreaterEqual(len(pl), 4)
        self.assertEqual(pl[4]["nom"], "Jules César")
        self.assertEqual(pl[4]["role"], "se proclame dictateur à vie")      # jamais « …avant d'être »
        self.assertEqual((pl[6]["nom"], pl[6]["role"]), ("Octave", "reçoit le titre d’Auguste"))
        self.assertEqual(pl[8]["titre"], "golfe Persique")

    def test_lieu_de_la_bataille(self):
        pl = P.planche_de(5, PHRASES[5], "bataille", -31, "Octave", "Marc Antoine")
        self.assertEqual(pl["titre"], "Actium")

    def test_million(self):
        self.assertEqual(P.nombre_dit(PHRASES[10]), "1 MILLION DE RÉSIDENTS")


if __name__ == "__main__":
    unittest.main()
