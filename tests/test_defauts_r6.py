"""(06/12) Rejeu de la vidéo Nvidia r6 (vraies données, `tests/donnees/rejeu_nvidia_r6`), sans réseau ni IA.

L'auteur : « pour une erreur corrigée, 3 erreurs viennent s'ajouter ». Ce rejeu vérifie les 4 remèdes :
A. « corriger » garde la vidéo : seules les phrases fautives changent ;
B. la liste des défauts déjà vus (`defauts.CATALOGUE`) les trouve tous sur la r6 ;
C. une correction ne crée AUCUN défaut nouveau (sinon l'ancienne phrase revient) ;
D. une retouche automatique qui invente un mot (« partisan ielle ») est refusée."""
import copy
import importlib
import json
import os
import re
import unittest
from unittest import mock

ICI = os.path.join(os.path.dirname(__file__), "donnees", "rejeu_nvidia_r6")


class _Module:
    def __init__(self, nom):
        self.nom = nom

    def __getattr__(self, k):
        return getattr(importlib.import_module(f"robot.{self.nom}"), k)


defauts, explication, controle, refaire, TP, prononciation, ia = (_Module(n) for n in (
    "defauts", "explication", "controle", "refaire", "texte_propre", "prononciation", "ia"))
TAGS = ["#nvidia", "#jensenhuang", "#senat", "#actu"]


def donnees():
    with open(os.path.join(ICI, "script.json"), encoding="utf-8") as f:
        s = json.load(f)
    with open(os.path.join(ICI, "articles.json"), encoding="utf-8") as f:
        a = json.load(f)
    return s, a


def faux_dico(s, a):
    """Dictionnaire de test : tous les mots du texte et des articles, sauf les mots inventés (« ielle »), + du remplissage."""
    t = " ".join(p["ecrit"] for p in s["phrases"]) + " " + " ".join(x.get("texte") or "" for x in a)
    mots = {w.lower() for w in re.findall(r"[a-zà-ÿœæ]+", t.lower())} - {"ielle", "partisanielle"}
    return mots | {f"mot{k}" for k in range(60000)}


class _Base(unittest.TestCase):
    def setUp(self):
        self.s, self.a = donnees()
        dico = faux_dico(self.s, self.a)
        self.p = [mock.patch.object(importlib.import_module("robot.defauts"), "_dico", return_value=dico),
                  mock.patch.object(importlib.import_module("robot.defauts"), "_anglais_connu", side_effect=lambda w: w == "hashtags"),
                  mock.patch.object(importlib.import_module("robot.ia"), "demander_json", side_effect=RuntimeError("pas d'IA")),
                  mock.patch.object(importlib.import_module("robot.ia"), "regarder_json", side_effect=RuntimeError("pas d'IA"))]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()


class TestDefautsTrouves(_Base):
    def test_tous_les_defauts_de_la_r6(self):
        r = {p["regle"] for p in defauts.examiner(self.s, self.a, TAGS)}
        attendus = {"redite", "titre_accusateur", "mot_inconnu", "contexte", "planche_citation", "planche_chiffre",
                    "planche_role", "planches_identiques"}
        self.assertTrue(attendus <= r, attendus - r)

    def test_catalogue_complet(self):
        regles_cat = {c[0] if isinstance(c, (list, tuple)) else c.get("regle") for c in defauts.CATALOGUE}
        for x in ("titre_accusateur", "mot_inconnu", "contexte", "planche_citation", "planches_identiques"):
            self.assertIn(x, regles_cat)


class TestCorrectionCiblee(_Base):
    def test_rien_de_nouveau_et_le_reste_intact(self):
        avant = [p["cle"] for p in defauts.examiner(self.s, self.a, TAGS)]
        vieux = {p["uid"]: p["ecrit"] for p in self.s["phrases"]}
        defauts.corriger(self.s, self.a, {"video": {}}, lambda *_: None, None, TAGS)
        self.assertEqual(defauts.nouveaux(avant, self.s, self.a, TAGS), [])
        reste = {p["regle"] for p in defauts.examiner(self.s, self.a, TAGS)}
        self.assertFalse(reste & {"redite", "titre_accusateur", "mot_inconnu", "planche_citation", "planche_chiffre",
                                  "planche_role", "planches_identiques"}, reste)
        changees = [u for u, t in vieux.items() if any(p["uid"] == u and p["ecrit"] != t for p in self.s["phrases"])]
        self.assertLessEqual(len(changees), 1, changees)               # seule la phrase « partisan ielle » change
        self.assertFalse(defauts.titre_accusateur(self.s["titre"]))
        self.assertNotIn("ielle", " ".join(p["ecrit"] for p in self.s["phrases"]))

    def test_revenir_a_l_ancienne_phrase(self):
        photo = defauts.photo(self.s)
        p = self.s["phrases"][3]
        ancien = p["ecrit"]
        p["ecrit"] = "Une phrase changée qui casse tout."
        remis = defauts.revenir(self.s, [dict(regle="x", ecran=3, message="nouveau défaut")], photo, lambda *_: None)
        self.assertEqual(remis, {3})
        self.assertEqual(self.s["phrases"][3]["ecrit"], ancien)

    def test_cle_stable_par_phrase(self):
        pb = dict(regle="contexte", ecran=9)
        k1 = defauts.cle(pb, self.s)
        self.s["phrases"][9]["ecrit"] = "Autre texte."
        self.assertEqual(k1, defauts.cle(pb, self.s))


class TestPasDeFauxMotInconnu(_Base):
    def test_mot_anglais_courant_jamais_invente(self):
        dico = faux_dico(self.s, self.a) | {"description", "prêts", "sont", "les"}
        self.assertEqual(defauts.mots_inconnus("La description et les hashtags sont prêts.", dico=dico), [])
        self.assertEqual(defauts.mots_inconnus("Une fracture partisan ielle.", dico=dico), ["ielle"])


class TestMarkdownR7(_Base):
    def test_asterisques_retires(self):
        self.s["phrases"][9]["ecrit"] = "Donald Trump détenait **53 millions de dollars** en actions Nvidia."
        pbs = [p for p in defauts.examiner(self.s, self.a, TAGS) if p["regle"] == "markdown"]
        self.assertEqual(len(pbs), 1)
        importlib.import_module("robot.regles").reparer(self.s, pbs, self.a, {"video": {}}, lambda *_: None)
        self.assertEqual(self.s["phrases"][9]["ecrit"], "Donald Trump détenait 53 millions de dollars en actions Nvidia.")


class TestPremierDuMois(unittest.TestCase):
    def test_1er_decembre(self):
        sb = dict(lieu_date="Washington · 1 décembre", scenes=[])
        importlib.import_module("robot.affichage").nettoyer(sb, lambda *_: None)
        self.assertEqual(sb["lieu_date"], "Washington · 1er décembre")


class TestRetouchesVerifiees(_Base):
    def test_mot_invente_refuse(self):
        self.assertFalse(defauts.retouche_sure("créant une fracture partisane.", "créant une fracture partisan ielle.", self.a))
        self.assertTrue(defauts.retouche_sure("Huang a reconu les faits.", "Huang a reconnu les faits.", self.a))
        self.assertFalse(defauts.retouche_sure("Il y a eu 3 morts.", "Il y a eu 30 morts.", []))


class TestPlanchesSures(_Base):
    def test_secours_sans_planches_identiques_de_suite(self):
        pl = explication.secours(self.s)
        for x, y in zip(pl, pl[1:]):
            self.assertFalse(explication.identique(x, y), (x, y))

    def test_fausse_citation_et_ancien_retires(self):
        pl = dict(forme="personne", nom="Donald Trump", role="ex-président", citation="défend la réintégration de Huang", phrases=[9], camp="pour")
        self.assertIsNone(explication.raison_refus(pl, self.s))
        self.assertNotIn("citation", pl)
        self.assertEqual(pl.get("role"), "")
        inventee = dict(forme="personne", nom="Donald Trump", citation="Je soutiens Huang à fond", phrases=[9])
        self.assertTrue(explication.raison_refus(inventee, self.s))     # citation même pas dans la phrase : refusée


class TestMotionPasJugeEn3D(unittest.TestCase):
    def test_controle_motion(self):
        s, _ = donnees()
        self.assertTrue(controle.est_motion(s))
        with mock.patch.object(importlib.import_module("robot.explication"), "refaire_planches") as rp:
            self.assertEqual(controle.corriger_anime(s, {4: ("texte coupé", "anime")}, 0, lambda *_: None), 1)
            rp.assert_called_once()

    def test_refaire_corrige_une_video_animee(self):
        self.assertEqual(refaire.etape_auto(dict(style="anime", controles={"lignes": [dict(niveau="texte", probleme="x")]})), "corriger")
        self.assertIn("corriger", refaire.ETAPES_REFAIRE)


class TestCitationEntiere(unittest.TestCase):
    def test_citation_completee(self):
        a = [dict(texte='Scott said: "Either you are the coverup or the cover-up crew," during the hearing.')]
        self.assertEqual(TP.citation_complete("Either you are the coverup", a), "Either you are the coverup or the cover-up crew")
        self.assertEqual(TP.citation_complete("absent de tout", a), "absent de tout")


class TestPhonetiqueLisible(unittest.TestCase):
    def test_ecriture_lisible(self):
        self.assertTrue(prononciation._lisible("titeur"))
        self.assertTrue(prononciation._lisible("djènnseunne ouang"))
        self.assertFalse(prononciation._lisible("Mastò"))
        self.assertFalse(prononciation._lisible("A-"))

    def test_nom_propre_cherche_avec_sa_majuscule(self):
        from robot import phonetique
        d = {"teter": "tete", "Paris": "pari"}
        self.assertEqual(phonetique._cherche(d, "Teter"), "")
        self.assertEqual(phonetique._cherche(d, "Paris"), "pari")

    def test_cmudict_vers_francais(self):
        from robot import phonetique
        self.assertEqual(phonetique.arpabet_vers_francais("T IY1 T ER0".split(), "Teter"), "titeur")
        self.assertIn(phonetique.arpabet_vers_francais("S K AA1 T".split(), "Scott"), ("skote", "skotte"))


if __name__ == "__main__":
    unittest.main()
