"""(11/12) Vidéos plus fiables, plus qualitatives, droit au but : 3D réservée aux accidents / incendies / explosions /
catastrophes, recettes fixes du motion design, textes de 13 à 15 phrases, une seule correction automatique, mesure
« publiables du premier coup ». Tests sans réseau ni IA."""
import importlib
import json
import os
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


def script_de(textes, famille="insolite"):
    return {"famille": famille, "titre": "Essai", "phrases": [{"ecrit": t, "voix": t} for t in textes]}


class TestTroisDSeulementPourLesDrames(unittest.TestCase):
    def test_accident_raconte_en_3d(self):
        EX = _r("explication")
        s = script_de(["Un camion percute une voiture sur l'autoroute.", "Le choc est violent.", "Et toi ?"], "accident")
        self.assertFalse(EX.choisir(s))

    def test_autres_familles_en_motion_design(self):
        EX = _r("explication")
        for famille in ("manifestation", "sport", "animal", "insolite", "crime", "sauvetage", "proces", "economie"):
            s = script_de(["Des milliers de personnes marchent dans Paris.", "La police encadre le cortège.", "Et toi ?"], famille)
            self.assertTrue(EX.choisir(s), famille)

    def test_drame_sans_action_racontee_en_motion_design(self):
        EX = _r("explication")
        s = script_de(["L'aide internationale arrive au Népal.", "Les dons dépassent 2 millions d'euros.", "Et toi ?"], "catastrophe")
        self.assertTrue(EX.choisir(s))


class TestRecettes(unittest.TestCase):
    def test_structure_en_quatre_temps(self):
        EX = _r("explication")
        s = script_de([f"Phrase {k} du récit." for k in range(14)] + ["Et toi ?"], "economie")
        rec = EX.recette(s)
        self.assertEqual(len(rec), 14)
        self.assertEqual(rec[0][0], "L'essentiel")
        ordre = [EX.TEMPS.index(c) for c, _ in rec]
        self.assertEqual(ordre, sorted(ordre))              # jamais un retour en arrière dans les chapitres
        self.assertEqual(set(c for c, _ in rec), set(EX.TEMPS))
        self.assertIn("argent", dict((c, f) for c, f in rec)["Les faits"])
        self.assertIn("RECETTE", EX.texte_recette(s))

    def test_menu_et_exceptions(self):
        EX = _r("explication")
        s = script_de(["Il a payé 53 millions de dollars.", "Un contexte.", "Un autre fait.", "Un fait.", "Un fait.",
                       "Un fait.", "Un bilan.", "Et toi ?"], "sport")
        self.assertTrue(EX.forme_permise("argent", 0, s))   # une somme d'argent : toujours sa forme
        self.assertFalse(EX.forme_permise("puce", 3, s))     # une puce dans un match de foot : hors menu
        self.assertTrue(EX.forme_permise("duel", 3, s))

    def test_planche_hors_menu_refusee(self):
        EX = _r("explication")
        s = script_de(["Le Real gagne 3 à 1 contre Arsenal.", "Le match a lieu à Londres.", "Mbappé marque deux fois.",
                       "Les supporters chantent.", "Arsenal tombe.", "Le Real file en finale.", "Et toi ?"], "sport")
        brut = [{"forme": "puce", "phrases": [3], "nom": "Real", "infos": []}]
        self.assertEqual(EX.valider(brut, s, lambda *_: None), [])

    def test_chapitres_imposes(self):
        EX = _r("explication")
        s = script_de([f"Phrase {k}." for k in range(10)] + ["Et toi ?"], "techno")
        pl = EX.appliquer_recette([{"forme": "mot", "phrases": [0], "chapitre": "Inventé"},
                                   {"forme": "mot", "phrases": [5], "chapitre": "Autre"}], s)
        self.assertEqual([p["chapitre"] for p in pl], ["L'essentiel", "Les faits"])


class TestBancDEssai(unittest.TestCase):
    """Les vraies vidéos déjà faites, reconstruites avec les planches sûres et la recette : chaque phrase a sa planche,
    chapitres dans l'ordre, aucune planche identique à sa voisine."""

    def test_rejeux(self):
        EX, DF = _r("explication"), _r("defauts")
        for nom in ("rejeu_nvidia_r6", "rejeu_fort_hood"):
            with open(os.path.join(ICI, "donnees", nom, "script.json"), encoding="utf-8") as f:
                s = json.load(f)
            n = len(s["phrases"])
            planches = EX.numeroter(EX.appliquer_recette(EX.fusionner_identiques(EX.couvrir([], s)), s))
            couvertes = {k for p in planches for k in p["phrases"]}
            self.assertEqual(couvertes, set(range(n - 1)), nom)
            chap = [EX.TEMPS.index(p["chapitre"].split(" · ", 1)[1]) for p in planches]
            self.assertEqual(chap, sorted(chap), nom)
            s2 = dict(s, animation={"style": "explication", "scenes": [{"type": "explication", "planches": planches}]})
            self.assertFalse([f for f in DF.planches_fautives(s2) if f[0] == "planches_identiques"], nom)


class TestDroitAuBut(unittest.TestCase):
    def test_consignes(self):
        E, D = _r("ecrire"), _r("dossier")
        self.assertIn("13 à 15 phrases", E.CONSIGNE)
        self.assertIn("8 mots au plus", E.CONSIGNE)
        self.assertIn("DROIT AU BUT", E.CONSIGNE)
        self.assertLessEqual(D.PHRASES_MAX, 16)
        self.assertNotIn("18 à 24", D.consigne({"points": [{"texte": "x"}] * 12, "personnes": [{}] * 6}))


class TestMoinsDeCouches(unittest.TestCase):
    def test_une_seule_correction_automatique(self):
        self.assertEqual(_r("reparation").VERSIONS_MAX, 1)
        self.assertEqual(_r("sante").REPARATIONS_PAR_VIDEO, 1)

    def test_mesure_premier_coup(self):
        S = _r("sante")
        now = S.maintenant().isoformat()
        videos = [{"id": "a", "cree_le": now, "controles": {"note": 100}},
                  {"id": "b", "cree_le": now, "controles": {"note": 49}},
                  {"id": "c-r1", "cree_le": now, "controles": {"note": 100}, "refaite_de": "c"}]
        m = S.premier_coup(videos)
        self.assertEqual((m["videos"], m["bonnes"]), (3, 1))
        self.assertIn("1/3", m["texte"])


if __name__ == "__main__":
    unittest.main()
