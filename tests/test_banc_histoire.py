"""BANC D'ESSAI des vidéos d'histoire (15/12, propositions A à H acceptées par l'auteur) : les VRAIS textes des Mongols (13/12)
et de Rome (15/12, version complète avec Actium, Auguste et Marc Aurèle) passent par tous les nettoyages et toutes les règles
SANS IA ni réseau. Aucune phrase du récit (date, chiffre, nom propre) ne doit disparaître : avant le 15/12, un contrôle qui se
trompait retirait de bonnes phrases. Toute modification doit garder ce banc au vert."""
import copy
import gzip
import json
import os
import re
import tempfile
import unittest
from datetime import datetime
from unittest import mock
from zoneinfo import ZoneInfo

from robot import (chronologie as CH, coherence, credits, ecrire, liste_controle, protection, regles, squelette as SQ,
                   texte_propre, voix)

ICI = os.path.join(os.path.dirname(__file__), "donnees")
from tests.test_rome import PHRASES as ROME  # noqa: E402


def _rome():
    ph = [dict(ecrit=e, voix=e, uid=k) for k, e in enumerate(ROME)]
    return dict(titre="De la cité à l'Empire romain", format="histoire", phrases=ph, question=ROME[-1])


def _mongols():
    d = json.load(gzip.open(os.path.join(ICI, "rejeu_mongols_plans", "donnees.json.gz"), "rt", encoding="utf-8"))
    s = copy.deepcopy(d["script"])
    for k, p in enumerate(s["phrases"]):
        p.setdefault("voix", p["ecrit"]); p.setdefault("uid", k)
    s["format"] = "histoire"
    return s


def _articles_rome():
    return json.load(gzip.open(os.path.join(ICI, "rejeu_rome", "articles.json.gz"), "rt", encoding="utf-8"))


def _sans_ia(*a, **k):
    raise RuntimeError("pas d'IA pendant les tests")


def _annees(script):
    return sorted(set(re.findall(r"\b\d{2,4}\b", " ".join(p["ecrit"] for p in script["phrases"]))))


class _SansReseau(unittest.TestCase):
    def setUp(self):
        self.p = [mock.patch("robot.ia.demander_json", side_effect=_sans_ia),
                  mock.patch("robot.ia.regarder_json", side_effect=_sans_ia),
                  mock.patch("robot.langue.verifier_texte", return_value=[])]
        for x in self.p:
            x.start()
        d = tempfile.mkdtemp()
        self.f = mock.patch.object(protection, "FICHIER", os.path.join(d, "fausses_alertes.json"))
        self.f.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.f.stop()


class TestBancDEssai(_SansReseau):
    """Les vrais textes passent par tout le nettoyage et toutes les règles : aucune phrase du récit perdue."""

    def _tout(self, s, articles):
        journal = lambda *a: None
        CH.retirer_meta(s, journal)
        coherence.sans_markdown(s, journal)
        coherence.decouper(s, journal)
        CH.remettre_dans_l_ordre(s, journal)
        liste_controle.nettoyer(s, articles, journal)
        coherence.corriger_texte(s, journal, articles=articles)
        texte_propre.sans_redites(s, journal, articles=articles)
        texte_propre.sans_remplissage(s, journal)
        R = {"hashtags": {"fixes": []}, "video": {}}
        for _ in range(2):
            pbs = regles.verifier(s, articles, ["#histoire", "#rome", "#apprendresurtiktok"], 66.0, "description", s.get("question"))
            if not pbs:
                break
            try:
                regles.reparer(s, pbs, articles, R, journal)
            except Exception:
                pass
        return s

    def test_rome_aucune_phrase_du_recit_perdue(self):
        s = _rome()
        avant = {p["ecrit"] for p in s["phrases"] if protection.protegee(s, s["phrases"].index(p))}
        self.assertGreaterEqual(len(avant), 9)
        s = self._tout(s, _articles_rome())
        apres = " ".join(p["ecrit"] for p in s["phrases"])
        for mot in ("Actium", "Auguste", "Marc Aurèle", "Trajan", "César", "1453", "367"):
            self.assertIn(mot, apres, mot)

    def test_mongols_aucune_phrase_du_recit_perdue(self):
        s = _mongols()
        annees = _annees(s)
        n = len(s["phrases"])
        s = self._tout(s, [])
        self.assertEqual(_annees(s), annees)
        self.assertGreaterEqual(len(s["phrases"]), n - 1)
        apres = " ".join(p["ecrit"] for p in s["phrases"])
        for mot in ("Temüjin", "Djebé", "Kubilaï"):
            self.assertIn(mot, apres, mot)


class TestPhrasesProtegees(_SansReseau):
    """A + B : une phrase du récit ne part qu'avec une 2e preuve."""

    def test_protegee(self):
        s = _rome()
        self.assertTrue(protection.protegee(s, 5))                 # Actium
        self.assertFalse(protection.protegee(s, 1))                # « Et tout commence par une république… »
        self.assertFalse(protection.protegee(dict(s, format="buzz"), 5))

    def test_sans_ia_gardee_et_signalee(self):
        s = _rome()
        self.assertFalse(protection.retirer(s, 11, "hors_sujet", "nom absent", journal=lambda *a: None))
        self.assertEqual(len(s["phrases"]), len(ROME))
        self.assertTrue(s["_protections"])

    def test_2e_avis_garder_rend_le_probleme_muet(self):
        s = _rome()
        with mock.patch("robot.ia.demander_json", return_value=({"retirer": False, "pourquoi": "phrase juste"}, "gemini:pro")):
            self.assertFalse(protection.peut_retirer(s, 11, "hors_sujet", "nom absent", journal=lambda *a: None))
        self.assertEqual(s["_fausses_alertes"][0]["code"], "hors_sujet")
        pbs, avis = protection.filtrer(s, [dict(regle="hors_sujet", ecran=11, message="hors sujet")])
        self.assertEqual(pbs, [])
        self.assertTrue(avis[0].startswith("(signalé seulement)"))

    def test_2e_avis_retirer(self):
        s = _rome()
        with mock.patch("robot.ia.demander_json", return_value=({"retirer": True, "pourquoi": "faux"}, "gemini:pro")):
            self.assertTrue(protection.retirer(s, 11, "hors_sujet", "", journal=lambda *a: None))
        self.assertEqual(len(s["phrases"]), len(ROME) - 1)

    def test_vraie_redite_sans_ia(self):
        s = _rome()
        s["phrases"].insert(6, dict(ecrit="À Actium, Octave écrase Marc Antoine et Cléopâtre en 31 av. J.-C.", uid=99))
        self.assertTrue(protection.peut_retirer(s, 6, "redite", "même fait"))     # rien de nouveau : retirable
        self.assertFalse(protection.n_apporte_rien(s, 12))                          # « en 180, la mort de Marc Aurèle »

    def test_retraits_legaux_toujours_permis(self):
        s = _rome()
        self.assertTrue(protection.peut_retirer(s, 5, "vie_privee"))
        self.assertTrue(protection.peut_retirer(s, 5, "phrase_absurde"))


class TestFaussesAlertes(_SansReseau):
    """H : un contrôle qui se trompe 3 fois en 30 jours ne fait plus que signaler ; l'auteur peut le remettre."""

    def test_compte_et_desactive(self):
        d = {}
        for k in range(3):
            protection.ajouter(d, "hors_sujet", video=f"v{k}", phrase="p")
        self.assertFalse(protection.ajouter(d, "hors_sujet", video="v0", phrase="p"))   # pas de doublon
        self.assertTrue(protection.desactive("hors_sujet", d))
        self.assertFalse(protection.desactive("vie_privee", d | {"alertes": d["alertes"] + [dict(code="vie_privee", le=d["alertes"][0]["le"])] * 3}))
        self.assertEqual(protection.en_avis(d), {"hors_sujet": 3})
        protection.remettre(d, "hors_sujet", le="2999-01-01T00:00:00")
        self.assertFalse(protection.desactive("hors_sujet", d))

    def test_vieilles_alertes_oubliees(self):
        d = {"alertes": [dict(code="redite", video=f"v{k}", le="2020-01-01T00:00:00") for k in range(5)]}
        self.assertFalse(protection.desactive("redite", d))

    def test_controle_desactive_ne_retire_plus(self):
        d = {}
        for k in range(3):
            protection.ajouter(d, "remplissage", video=f"v{k}")
        protection.ecrire(d)
        s = _rome()
        self.assertFalse(protection.peut_retirer(s, 1, "remplissage", "", journal=lambda *a: None))

    def test_sante_rassemble_les_fausses_alertes(self):
        from robot import sante
        fa = sante.compter_fausses_alertes({}, [dict(id="v1", cree_le="2026-12-15T10:00:00+01:00",
                                                     fausses_alertes=[dict(code="hors_sujet", phrase="Marc Aurèle")])])
        self.assertEqual(fa["alertes"][0]["code"], "hors_sujet")

    def test_code_du_message(self):
        self.assertEqual(protection.code_de_message("écran 10 : phrase HORS SUJET (« … »)"), "hors_sujet")


class TestWhisperIndice(unittest.TestCase):
    """C : les noms propres et les dates sont donnés à Whisper, jamais la phrase entière."""

    def test_vocabulaire(self):
        v = voix.vocabulaire("En 31 av. J.-C., Octave écrase Marc Antoine à Actium.")
        for mot in ("Octave", "Marc Antoine", "Actium", "31 av. J.-C"):
            self.assertIn(mot, v)
        self.assertNotIn("écrase", v)
        self.assertEqual(voix.vocabulaire("Et toi, quel empire aurais-tu voulu voir ?"), "")
        self.assertIn("Gengis Khan", voix.vocabulaire("Gengis Khan meurt en 1227."))


class TestRemiseAZeroDesIA(unittest.TestCase):
    """D : une création arrêtée faute d'IA repart après 9 h 05 (heure de Paris)."""

    def test_prochaine_remise(self):
        tz = ZoneInfo("Europe/Paris")
        self.assertEqual(credits.prochaine_remise(datetime(2026, 12, 15, 8, 0, tzinfo=tz))[:16], "2026-12-15T09:05")
        self.assertEqual(credits.prochaine_remise(datetime(2026, 12, 15, 14, 0, tzinfo=tz))[:16], "2026-12-16T09:05")
        self.assertEqual(credits.prochaine_remise(datetime(2026, 7, 1, 23, 0, tzinfo=tz))[:16], "2026-07-02T09:05")

    def test_pret(self):
        tz = ZoneInfo("Europe/Paris")
        x = {"pas_avant": "2026-12-16T09:05+01:00"}
        self.assertFalse(credits.pret(x, datetime(2026, 12, 16, 9, 0, tzinfo=tz)))
        self.assertTrue(credits.pret(x, datetime(2026, 12, 16, 9, 6, tzinfo=tz)))
        self.assertTrue(credits.pret({}))

    def test_limite_du_jour(self):
        self.assertTrue(credits.limite_du_jour({"gemini": {"raison": "limite du jour atteinte"}}))
        self.assertFalse(credits.limite_du_jour({"groq": {"raison": "trop de demandes"}}))

    def test_remise_en_file(self):
        from robot import principal
        mis = []
        with mock.patch.object(principal, "simulation", return_value=False), \
                mock.patch("robot.depot.en_ligne", return_value=True), \
                mock.patch("robot.credits.mettre_en_attente", side_effect=lambda i, r, **k: mis.append((i, k))):
            principal.remettre_apres_remise(dict(format="histoire", origine="site"), ["histoire-41185c989a"])
            self.assertEqual(mis[0][0]["sujet"], "histoire-41185c989a")
            self.assertEqual(mis[0][0]["origine"], "ia_epuisees 1")
            self.assertIn("pas_avant", mis[0][1])
            mis.clear()
            with mock.patch("robot.principal.noter"):
                principal.remettre_apres_remise(dict(format="histoire", origine="ia_epuisees 2"), ["x"])
            self.assertEqual(mis, [])                               # 2 reprises au plus


class TestSqueletteEtPageEntiere(unittest.TestCase):
    """E + F : événements marquants datés, trous dans la chronologie, toute la page Wikipédia lue."""

    def test_squelette_rome(self):
        SQ.CACHE.clear()
        sq = SQ.squelette({"titre": "Rome", "debut": -753, "fin": 476}, _articles_rome())
        annees = [x["annee"] for x in sq]
        self.assertEqual(annees, sorted(annees))
        self.assertTrue(any(x["nom"] == "Bataille d'Actium" for x in sq))
        self.assertTrue(any(a < 0 for a in annees))                  # « av. J.-C. » et « BC » bien lus
        self.assertIn("ÉVÉNEMENTS MARQUANTS", SQ.texte_pour_ia(sq))

    def test_trou_trouve(self):
        s = _rome()
        for p in s["phrases"]:
            from robot.histoire import annees_dites
            a = annees_dites(p["ecrit"])
            p["annee"] = a[0] if a else None
        sq = [dict(annee=-264, nom="Guerres puniques contre Carthage", source="Wikipédia")]
        t = SQ.trous(s, sq)
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0][1:3], (-367, -44))
        fautes = [f for f in CH.problemes(dict(s, _squelette=sq), [], "histoire") if f["code"] == "trou_chronologique"]
        self.assertEqual(len(fautes), 1)
        self.assertFalse(fautes[0]["grave"])                       # jamais bloquant : une remarque pour la réécriture
        s["phrases"].insert(3, dict(ecrit="Rome écrase ensuite Carthage au terme des guerres puniques.", annee=-146))
        self.assertEqual(SQ.trous(s, sq), [])

    def test_extrait_garde_toutes_les_sections(self):
        texte = "Intro. " * 100 + "".join(f"\n\n== Partie {k} ==\n" + f"Texte de la partie {k}. " * 200 for k in range(8))
        e = ecrire.extrait(texte, 6000)
        self.assertLessEqual(len(e), 6000)
        for k in range(8):
            self.assertIn(f"Partie {k}", e)
        self.assertEqual(ecrire.extrait("court", 6000), "court")


if __name__ == "__main__":
    unittest.main()
