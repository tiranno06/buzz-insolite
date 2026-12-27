"""(26/12) Les faits d'abord, le texte ensuite ; jamais d'abandon : une phrase non prouvée devient un fait prouvé, même sans IA."""
import unittest
from unittest import mock

from robot import controle, faits as F, ia, preuves, principal, recit

PAGE = ("Fernand de Magellan est un navigateur portugais. Le 20 septembre 1519, la flotte de cinq navires quitte Sanlúcar de Barrameda avec 237 hommes. "
        "Le 1er avril 1520, une mutinerie éclate à Puerto San Julián contre Magellan. Gaspar de Quesada est exécuté après jugement. "
        "Le 21 octobre 1520, la flotte découvre le détroit qui porte aujourd'hui le nom de Magellan. "
        "La traversée du Pacifique dure trois mois et vingt jours sans nourriture fraîche. "
        "Magellan est tué le 27 avril 1521 à la bataille de Mactan. "
        "Le 6 septembre 1522, la Victoria revient à Sanlúcar avec 18 hommes à bord.")
ARTICLES = [dict(media="Wikipédia", titre="Fernand de Magellan", texte=PAGE)]
SUJET = dict(titre="Magellan : le premier tour du monde", cles=["Magellan"], debut=1519, fin=1522)
BRUTS = [("Cinq navires quittent Sanlúcar de Barrameda avec 237 hommes.", "Le 20 septembre 1519, la flotte de cinq navires quitte Sanlúcar de Barrameda avec 237 hommes.", 1519),
         ("Une mutinerie éclate contre Magellan à Puerto San Julián.", "Le 1er avril 1520, une mutinerie éclate à Puerto San Julián contre Magellan.", 1520),
         ("Gaspar de Quesada est exécuté après son jugement.", "Gaspar de Quesada est exécuté après jugement.", 1520),
         ("Magellan est tué à la bataille de Mactan le 27 avril 1521.", "Magellan est tué le 27 avril 1521 à la bataille de Mactan.", 1521),
         ("La Victoria revient à Sanlúcar avec 18 hommes.", "Le 6 septembre 1522, la Victoria revient à Sanlúcar avec 18 hommes à bord.", 1522)]
MUET = lambda *a: None                                     # noqa: E731


def liste():
    out = []
    for n, (f, p, a) in enumerate(BRUTS, 1):
        x, raison = F._valable(dict(fait=f, preuve=p, annee=a, lieu="", importance=5), ARTICLES)
        assert x, raison
        out.append(dict(x, n=n))
    return out


def script(*phrases, format_="histoire"):
    return dict(format=format_, titre="Magellan", _dossier=dict(faits=liste()),
                phrases=[dict(ecrit=e, voix=e, temps=1, annee=a) for e, a in phrases])


def panne(*a, **k):
    raise ia.AucuneIA("saturées")


class TestReleve(unittest.TestCase):
    def test_preuve_inventee_refusee(self):
        x, r = F._valable(dict(fait="Magellan rapporte 26 tonnes d'épices en Espagne.", preuve="Il rapporta vingt-six tonnes de clous de girofle à la cour."), ARTICLES)
        self.assertIsNone(x)
        self.assertIn("introuvable", r)

    def test_chiffre_change_refuse(self):
        x, r = F._valable(dict(fait="La Victoria revient à Sanlúcar avec 30 hommes.", preuve=BRUTS[4][1]), ARTICLES)
        self.assertIsNone(x)
        self.assertIn("30", r)

    def test_phrase_jamais_coupee_a_av_jc(self):
        """(essai sur la vraie page « Rotation de la Terre » : la phrase s'arrêtait à « av. »)"""
        p = F._phrases("Il a été énoncé par l'astronome Philolaos, au Ve siècle av. J.-C. dans un livre. Ce mouvement ne doit pas être confondu avec un autre.")
        self.assertEqual(len(p), 2)
        self.assertIn("J.-C.", p[0])

    def test_preuve_presque_exacte_remplacee_par_la_vraie(self):
        x, _ = F._valable(dict(fait=BRUTS[3][0], preuve="Magellan est tué le 27 avril 1521 lors de la bataille de Mactan"), ARTICLES)
        self.assertEqual(x["preuve"], BRUTS[3][1])

    def test_trop_peu_de_faits_autres_pages_lues_jamais_d_abandon(self):
        articles, autres = [dict(ARTICLES[0])], dict(media="Wikipédia", titre="Bataille de Mactan", texte="Lapu-Lapu combat Magellan à Mactan avec 1 500 guerriers. " * 3)

        def repond(consigne, texte, **k):
            if consigne == F.CONSIGNE_PAGES:
                return dict(pages=[dict(titre="Bataille de Mactan", langue="fr")]), "a:b"
            if consigne == F.CONSIGNE_JUGER:
                return dict(faits=[]), "c:d"
            if "Lapu-Lapu" in texte:
                return dict(faits=[dict(fait="Lapu-Lapu combat Magellan avec 1 500 guerriers.", preuve="Lapu-Lapu combat Magellan à Mactan avec 1 500 guerriers.", annee=1521)]), "a:b"
            return dict(faits=[dict(fait=f, preuve=p, annee=a) for f, p, a in BRUTS]), "a:b"
        with mock.patch("robot.sources.article_wikipedia", return_value=autres):
            out = F.preparer(SUJET, articles, "histoire", MUET, repond)
        self.assertEqual(len(articles), 2)
        self.assertEqual(len(out), 6)
        dates = [f["annee"] for f in out]                # (27/12) « 1521 », absent de cette autre page, était deviné : fait gardé sans date, à la fin
        self.assertIsNone(dates[-1])
        self.assertEqual(dates[:-1], sorted(dates[:-1]))

    def test_aucune_ia_attend_au_lieu_d_inventer(self):
        with mock.patch.object(F, "elargir"), self.assertRaises(ia.AucuneIA):
            F.preparer(SUJET, ARTICLES, "histoire", MUET, panne)

    def test_juge_qui_refuse_tout_ignore(self):
        L = liste()
        self.assertEqual(len(F.juger(L, MUET, demander=lambda *a, **k: (dict(faits=[dict(n=i, fidele=False) for i in range(5)]), "x:y"))), 5)
        self.assertEqual(len(F.juger(L, MUET, demander=lambda *a, **k: (dict(faits=[dict(n=1, fidele=False)]), "x:y"))), 4)


class TestEcriture(unittest.TestCase):
    def test_l_ia_ecrit_avec_les_faits_seulement(self):
        L = [dict(f, n=k * 5 + f["n"]) for k in range(3) for f in liste()]
        t = recit._entree(dict(SUJET), ARTICLES, dict(faits=L))
        self.assertIn("FAITS PROUVÉS", t)
        self.assertNotIn("sans nourriture fraîche", t.split("FAITS PROUVÉS :")[1])
        self.assertIn("sans nourriture fraîche", recit._entree(dict(SUJET), ARTICLES, dict(faits=liste())))     # trop peu : pages aussi


class TestGarantir(unittest.TestCase):
    TEXTE = (("Cinq navires partent, un seul reviendra.", None), ("Cinq navires quittent Sanlúcar de Barrameda avec 237 hommes.", 1519),
             ("Magellan ne fait pas exécuter le chef rebelle Quesada.", 1520), ("Magellan est tué à la bataille de Mactan le 27 avril 1521.", 1521),
             ("Aurais-tu embarqué ? Dis-le en commentaire !", None))

    def test_phrase_fausse_remplacee_sans_ia_dans_l_ordre(self):
        s = script(*self.TEXTE)
        s["_preuves"] = [dict(phrase=2, texte=self.TEXTE[2][0], raison="Quesada est exécuté")]
        s["_avis_texte"] = [f"écran 3 : pas retrouvé dans les sources (à relire) : « {self.TEXTE[2][0]} »", "autre avis"]
        self.assertEqual(F.garantir(s, ARTICLES, MUET, panne), 1)
        self.assertEqual(len(s["phrases"]), 5)
        self.assertEqual(s["phrases"][2]["annee"], 1520)
        self.assertIn(s["phrases"][2]["ecrit"], [b[0] for b in BRUTS])
        self.assertEqual(s["_avis_texte"], ["autre avis"])

    def test_reecriture_avec_un_chiffre_invente_refusee(self):
        s = script(*self.TEXTE)
        s["_preuves"] = [dict(phrase=2, texte=self.TEXTE[2][0], raison="x")]
        F.garantir(s, ARTICLES, MUET, lambda *a, **k: (dict(phrases=[dict(n=2, fait=2, ecrit="Une mutinerie de 40 marins éclate contre Magellan.")]), "a:b"))
        self.assertNotIn("40", s["phrases"][2]["ecrit"])

    def test_bonne_reecriture_gardee(self):
        s = script(*self.TEXTE)
        s["_preuves"] = [dict(phrase=2, texte=self.TEXTE[2][0], raison="x")]
        bonne = "Mais à Puerto San Julián, une mutinerie éclate contre Magellan."
        F.garantir(s, ARTICLES, MUET, lambda *a, **k: (dict(phrases=[dict(n=2, fait="F2", ecrit=bonne)]), "a:b"))
        self.assertEqual(s["phrases"][2]["ecrit"], bonne)

    def test_texte_prouve_intact(self):
        s = script(self.TEXTE[0], self.TEXTE[1], self.TEXTE[3], self.TEXTE[4])
        avant = [p["ecrit"] for p in s["phrases"]]
        self.assertEqual(F.garantir(s, ARTICLES, MUET, panne), 0)
        self.assertEqual([p["ecrit"] for p in s["phrases"]], avant)

    def test_liaison_sans_fait_permise(self):
        self.assertFalse(F.concrete("Mais personne ne voit venir la suite."))

    def test_trop_court_allonge_sans_ia_dans_l_ordre(self):
        s = script(self.TEXTE[0], self.TEXTE[1], self.TEXTE[3], self.TEXTE[4])
        n = F.allonger(s, controle.duree_estimee, 60, MUET)
        self.assertGreaterEqual(n, 1)
        a = [p["annee"] for p in s["phrases"] if p["annee"]]
        self.assertEqual(a, sorted(a))
        self.assertTrue(s["phrases"][-1]["ecrit"].endswith("commentaire !"))

    def test_prouver_va_au_bout_meme_sans_ia(self):
        s = script(*self.TEXTE)
        s["_fautes"] = [dict(texte=self.TEXTE[2][0], type="faux", explication="Quesada est exécuté")]
        with mock.patch.object(ia, "demander_json", side_effect=panne):
            principal.prouver(s, ARTICLES, MUET)
        self.assertIn(s["phrases"][2]["ecrit"], [b[0] for b in BRUTS])


class TestVerificateur(unittest.TestCase):
    def test_reproche_sans_preuve_ignore(self):
        s = script(*TestGarantir.TEXTE)
        s["phrases"][2]["ecrit"] = "Gaspar de Quesada est exécuté après son jugement."
        preuves.verifier(s, ARTICLES, MUET, lambda *a, **k: (dict(phrases=[dict(
            n=2, verdict="contredite", raison="faux", correction="Quesada est gracié.", extrait="Quesada fut gracié par le capitaine")]), "a:b"))
        self.assertEqual(s["phrases"][2]["ecrit"], "Gaspar de Quesada est exécuté après son jugement.")
        self.assertEqual(s["_preuves"], [])


if __name__ == "__main__":
    unittest.main()
