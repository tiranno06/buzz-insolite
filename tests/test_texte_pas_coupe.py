"""(22/12, Rome empire) Une demande trop longue coupait le TEXTE à juger au lieu des sources : note 0/10 et « 0 faute »
données par une IA qui n'avait rien lu."""
import unittest
from unittest import mock

from robot import ia, recit

PHRASES = [dict(ecrit="Un village du Tibre va avaler toute la Méditerranée.", temps=1),
           dict(ecrit="En 146 av. J.-C., les Romains rasent Carthage et s'emparent de la Grèce.", temps=2, annee=-146),
           dict(ecrit="Rome a-t-elle péri par ses ennemis ou par ses divisions ? Dis-le en commentaire !", temps=5)]
REMPLISSAGE = "\n".join(f"Le climat de la région numéro {i} est doux et les collines y sont nombreuses." for i in range(400))
SOURCES = REMPLISSAGE + "\nEn 146 av. J.-C., Scipion Émilien rase Carthage ; la Grèce devient province romaine."
REFUS = "request too large: limit 8000, requested 14000"
AVEUGLE = {"problemes": [], "note": 0, "a_ameliorer": [
    {"phrase": None, "remarque": "Le texte de la vidéo n'a pas été fourni, impossible d'évaluer le contenu."}]}
BON = {"problemes": [], "note": 9, "a_ameliorer": [], "promesse_tenue": True}


def _script():
    return {"phrases": [dict(p) for p in PHRASES], "_recit": {"auteur": "gemini:x"}}


class TestTexteGarde(unittest.TestCase):
    def _coupe(self, contenu, refus=REFUS):
        return ia.texte_trop_long(413, refus, [{"role": "system", "content": "c" * 5000}, {"role": "user", "content": contenu}])

    def test_le_texte_a_juger_reste_entier(self):
        texte = recit._texte_numerote(_script())
        out = self._coupe(f"SOURCES :\n{SOURCES}\n\nTEXTE :\n{texte}\n\nAccroches possibles :\n0. A\n1. B")[-1]["content"]
        self.assertIn(texte, out)
        self.assertTrue(out.endswith("1. B"))
        self.assertLess(len(out), 0.6 * len(SOURCES))
        self.assertIn("Scipion Émilien rase Carthage", out)        # le passage utile, pourtant tout à la fin des sources
        self.assertIn("extraits des sources", out)

    def test_reecriture_garde_version_et_remarques(self):
        out = self._coupe(f"SUJET : Rome\n\nSOURCES :\n{SOURCES}\n\nTA VERSION PRÉCÉDENTE :\n{{}}\n\nREMARQUES :\n- phrase 1 : redite")
        self.assertTrue(out[-1]["content"].startswith("SUJET : Rome"))
        self.assertTrue(out[-1]["content"].endswith("- phrase 1 : redite"))

    def test_deux_coupes_de_suite(self):
        texte = recit._texte_numerote(_script())
        un = self._coupe(f"SOURCES :\n{SOURCES}\n\nTEXTE :\n{texte}")
        deux = ia.texte_trop_long(413, "request too large: limit 8000, requested 9500", un)
        self.assertIn(texte, deux[-1]["content"])
        self.assertLess(len(deux[-1]["content"]), len(un[-1]["content"]))

    def test_modele_trop_petit(self):
        self.assertIsNone(self._coupe("SOURCES :\n" + "a " * 4000 + "\n\nTEXTE :\n" + "b " * 9000))


class TestReponseAveugle(unittest.TestCase):
    def test_vraie_reponse_reconnue(self):
        self.assertTrue(recit.texte_pas_recu(AVEUGLE))
        self.assertFalse(recit.texte_pas_recu(BON))
        self.assertFalse(recit.texte_pas_recu({"a_ameliorer": [
            {"phrase": 3, "remarque": "le contexte manquant rend le texte flou"}, {"phrase": None, "remarque": "Texte trop scolaire."}]}))

    def test_une_autre_ia_est_demandee(self):
        rep = [(AVEUGLE, "groq:a"), (BON, "openrouter:b")]
        with mock.patch.object(ia, "demander_json", side_effect=rep) as d:
            qui, fautes, lecture = recit.examiner(_script(), [], lambda *a: None)
        self.assertEqual((qui, lecture["note"]), ("openrouter:b", 9.0))
        self.assertIn("groq:a", d.call_args_list[1].kwargs["exclure"])

    def test_lecteur_aveugle_pas_de_note(self):
        with mock.patch.object(ia, "demander_json", return_value=(AVEUGLE, "groq:a")):
            self.assertIsNone(recit.lire(_script(), lambda *a: None))


class TestPlageAvantJC(unittest.TestCase):
    def test_deux_annees_avant_jc(self):
        from robot.histoire import annees_dites
        self.assertEqual(annees_dites("Entre 149 et 146 av. J.-C., la Ligue achéenne se révolte aussi."), [-149, -146])
        self.assertEqual(annees_dites("De 264 à 146 avant J.-C."), [-264, -146])
        self.assertEqual(annees_dites("En 149-146 av. J.-C."), [-149, -146])
        self.assertEqual(annees_dites("Entre 96 et 192, les Antonins règnent."), annees_dites("Entre 96 et 192 , les Antonins règnent."))
        self.assertEqual(annees_dites("En 117, puis en 192"), [117, 192])


class TestRemarqueDeLAuteur(unittest.TestCase):
    def test_gardee_a_la_reprise(self):
        from robot import credits, depot, principal
        with mock.patch.object(principal, "simulation", return_value=False), mock.patch.object(depot, "en_ligne", return_value=True), \
                mock.patch.object(ia, "epuisees_pour_la_journee", return_value=False), mock.patch.object(credits, "mettre_en_attente") as m:
            principal.remettre_apres_remise({}, [], refaire="v1", etape="texte", remarque="Babylone : 331, pas 330")
        self.assertEqual(m.call_args.args[0]["remarque"], "Babylone : 331, pas 330")

    def test_rappelee_a_chaque_reecriture(self):
        s = _script(); s["_recit"]["remarque_auteur"] = "Babylone : 331, pas 330"
        with mock.patch.object(ia, "demander_json", side_effect=ia.AucuneIA("saturées")) as d:
            self.assertIsNone(recit.reecrire(s, {"titre": "Rome"}, [], [dict(phrase=1, texte="mou")], "histoire", lambda *a: None))
        self.assertIn("Babylone : 331, pas 330", d.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
