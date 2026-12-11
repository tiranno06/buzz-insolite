"""(05/12) MOTION DESIGN PLEIN ÉCRAN comme base des sujets SANS action physique (l'auteur, après l'essai Nvidia : « oui
vas-y ») ; la 3D reste pour les accidents, feux, explosions, catastrophes. Sans réseau ni IA."""
import importlib
import os
import unittest
from unittest import mock


def _r(nom):
    return importlib.import_module(f"robot.{nom}")


T = ["Des ordinateurs contenant des puces Nvidia introduits en contrebande en Chine.",
     "Jensen Huang, le directeur général de Nvidia, a été interrogé pendant 11 heures à huis clos.",
     "Jeudi 3 décembre, il a comparu lors d'une audition publique de 3 heures devant la commission bancaire du Sénat.",
     "Le PDG a admis sous serment que des composants avaient fini en Chine, alors qu'il niait tout en novembre.",
     "Après l'audition, l'action Nvidia a gagné 2,7 % en bourse.",
     "Elizabeth Warren, une sénatrice américaine, a accusé le dirigeant de mensonge et a réclamé des poursuites.",
     "Brian Mast, président de la commission des affaires étrangères, a qualifié la réponse de Huang d'aveuglement volontaire.",
     "Et toi, penses-tu que Jensen Huang savait ?"]


def script_de(textes=T, famille="proces"):
    return dict(titre="Scandale de contrebande chez Nvidia", famille=famille,
                phrases=[dict(ecrit=t, uid=f"u{i}") for i, t in enumerate(textes)])


class TestMotionDesignPleinEcran(unittest.TestCase):
    def test_choisir(self):
        ex = _r("explication")
        self.assertTrue(ex.choisir(script_de(), {"video": {}}))
        self.assertFalse(ex.choisir(script_de(), {"video": {"motion_base": False}}))
        # (11/12, décision de l'auteur) 3D seulement pour un accident / incendie / explosion / catastrophe RACONTÉ
        self.assertTrue(ex.choisir(script_de(famille="accident")))      # famille « accident » mais aucune action racontée
        feu = script_de(["Un camion-citerne se renverse et prend feu.", "Et toi ?"], famille="incendie_explosion")
        self.assertFalse(ex.choisir(feu))                   # un feu raconté : la 3D le montre

    def test_sans_ia_chaque_phrase_a_sa_planche(self):
        s = script_de()
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            a = _r("explication").realiser(s, [], lambda *_: None)
        pls = a["scenes"][0]["planches"]
        self.assertEqual(sorted(k for p in pls for k in p["phrases"]), list(range(len(T) - 1)))
        formes = {p["phrases"][0]: p["forme"] for p in pls}
        self.assertIn(formes[1], ("duree", "audition"))     # (06/12) l'audition montre aussi l'horloge des 11 heures
        if formes[1] == "audition":
            self.assertIn("11", str([p for p in pls if p["phrases"][0] == 1][0].get("valeur")))
        self.assertEqual(formes[4], "bourse")
        self.assertIn(formes[5], ("personne", "audition"))   # (06/12) la sénatrice qui accuse, face au témoin
        self.assertEqual(a["scenes"][-1]["type"], "question")

    def test_rien_d_invente(self):
        s = script_de()
        rep = {"planches": [
            dict(phrases=[4], forme="bourse", nom="Nvidia", variation="+9 %"),                       # chiffre jamais dit
            dict(phrases=[5], forme="personne", nom="Kamala Harris", role="vice-présidente"),         # absente du texte
            dict(phrases=[6], forme="personne", nom="Brian Mast", citation="il faut le mettre en prison"),  # citation inventée
            dict(phrases=[5], forme="personne", nom="Elizabeth Warren", role="sénatrice américaine",
                 points=["Accuse de mensonge"], camp="contre", chapitre="Les réactions")]}
        journal = []
        with mock.patch.object(_r("ia"), "demander_json", return_value=(rep, "essai")):
            a = _r("explication").realiser(s, [], journal.append)
        premier = journal[:next((i for i, j in enumerate(journal) if "recommence" in j), len(journal))]
        self.assertEqual(sum("écartée" in j for j in premier), 3)   # (l'IA recommence ensuite : trop peu de phrases)
        pls = a["scenes"][0]["planches"]
        warren = next(p for p in pls if p["phrases"] == [5])
        self.assertEqual(warren["points"], ["Accuse de mensonge"])
        self.assertTrue(warren["chapitre"].endswith(_r("explication").TEMPS))   # (11/12) chapitre de la RECETTE
        self.assertNotIn("9", _r("explication").textes_affiches(next(p for p in pls if p["phrases"] == [4])))

    def test_bilan_toujours_affiche_et_compte_par_la_coherence(self):
        s = script_de(["Le scandale secoue la banque.", "Au total, 31 victimes ont perdu leurs économies dans la faillite.",
                       "Et toi ?"], famille="economie")
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            s["animation"] = _r("explication").realiser(s, [], lambda *_: None)
        self.assertIn("31", _r("coherence").textes_affiches(s["animation"]["scenes"]))
        self.assertFalse([m for m in _r("coherence").verifier(s) if "31" in m])

    def test_pour_rendu_planches_en_secondes(self):
        s = script_de()
        with mock.patch.object(_r("ia"), "demander_json", side_effect=RuntimeError("pas d'IA")):
            a = _r("explication").realiser(s, [], lambda *_: None)
        debuts = [0, 3.7, 9.6, 14.2, 20.9, 25.2, 30, 36]
        sb = _r("realisateur").pour_rendu(a, s, debuts, [], 40)
        pls = sb["scenes"][0]["planches"]
        self.assertEqual((pls[1]["debut"], pls[1]["fin"]), (3.7, 9.6))
        self.assertEqual(sb["scenes"][1]["type"], "question")

    def test_coupe_au_mot_entier(self):
        self.assertEqual(_r("explication")._court("directeur général de Nvidia", 26), "directeur général")

    def test_branche(self):
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        lire = lambda *p: open(os.path.join(racine, *p), encoding="utf-8").read()
        self.assertIn("explication.choisir", lire("robot", "principal.py"))
        self.assertIn('from "./explication.js"', lire("robot", "rendu", "moteur.js"))
        self.assertIn("explication.js", lire("outils", "copier_moteur.sh"))
        self.assertIn("explication", _r("realisateur").BASES)


class TestDoublonsSupprimes(unittest.TestCase):
    def test_la_nouvelle_version_remplace_toutes_les_autres(self):
        pr = _r("principal")
        nv = dict(id="20261205-1-r3", tag="v-20261205-1-r3")
        F = dict(videos=[dict(id="20261205-1-r2", tag="v-a"), dict(id="20261205-1-r2", tag="v-b"),
                         dict(id="20261205-1-r1", statut="publiee", tag="v-c"), dict(id="20261205-1-r3", tag="v-d"),
                         dict(id="20261204-9", tag="v-e")])
        vieilles = pr.versions_remplacees(F, nv, "20261205-1-r2")
        self.assertEqual([x["tag"] for x in vieilles], ["v-a", "v-b", "v-d"])     # la publiée et l'autre sujet restent

    def test_menage_de_la_nuit(self):
        vs = [dict(id="a-r2", cree_le="1"), dict(id="a-r2", cree_le="2"), dict(id="a-r1", statut="publiee"),
              dict(id="a"), dict(id="b")]
        self.assertEqual([(x["id"], x.get("cree_le")) for x in _r("sante").doublons(vs)], [("a-r2", "1"), ("a", None)])


if __name__ == "__main__":
    unittest.main()
