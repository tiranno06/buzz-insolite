"""Écriture « comme une discussion » et règles du récit des niches (12/12/2026, après la 1re vidéo des Mongols : 100/100
mais récit dans le désordre, phrase cassée, « Wikipédia rappelle », « MONGOL EMPIRE », période à l'envers, ancien logo).

Rejeu : le vrai texte de la vidéo (tests/donnees/rejeu_mongols) doit être REFUSÉ par les règles, puis la version écrite par la
méthode nouvelle (grande IA simulée) doit passer. Aucun appel réseau ni IA. **Toute modification doit garder ce rejeu au vert.**"""
import json
import os
import unittest
from unittest import mock

from robot import chronologie as CH
from robot import noms_fr, recit, regles, sons, wikidata

ICI = os.path.dirname(__file__)
VRAI = json.load(open(os.path.join(ICI, "donnees", "rejeu_mongols", "texte.json"), encoding="utf-8"))


def script_de(textes, fmt="histoire"):
    return {"format": fmt, "titre": VRAI["titre"], "phrases": [{"ecrit": t, "voix": t} for t in textes]}


BON = ["Un berger de la steppe bâtit le plus grand empire.",
       "Vers 1162, Temüjin naît en Mongolie, au milieu de clans rivaux.",
       "En 1206, une assemblée de chefs le proclame Gengis Khan.",
       "En 1215, ses cavaliers prennent Pékin, au nord de la Chine.",
       "En 1219, il dévaste l'Empire khwarezmien, en Asie centrale.",
       "Gengis Khan meurt en 1227, à la tête d'un empire immense.",
       "En 1260, ses petits-fils Kubilaï et Ariq Böke se disputent le trône.",
       "En 1271, Kubilaï fonde la dynastie Yuan, avec Dadu pour capitale.",
       "En 1368, la dynastie Yuan s'effondre face aux Ming.",
       "Selon toi, quel empire était encore plus redoutable ? Dis-le en commentaire !"]


class TestRejeuMongols(unittest.TestCase):
    def test_le_vrai_texte_est_refuse(self):
        codes = {f["code"] for f in CH.problemes(script_de(VRAI["texte"]), [], "histoire") if f["grave"]}
        for c in ("annee_recule", "parle_des_sources", "evenement_double", "accroche_datee"):
            self.assertIn(c, codes)

    def test_les_regles_de_publication_le_bloquent(self):
        pb = {x["regle"] for x in regles.regles_du_recit(script_de(VRAI["texte"]))}
        self.assertTrue({"annee_recule", "parle_des_sources"} <= pb)

    def test_la_bonne_version_passe(self):
        graves = [f for f in CH.problemes(script_de(BON), [], "histoire") if f["grave"]]
        self.assertEqual(graves, [], graves)
        self.assertEqual(regles.regles_du_recit(script_de(BON)), [])

    def test_remise_dans_l_ordre(self):
        sc = script_de(VRAI["texte"])
        CH.remettre_dans_l_ordre(sc)
        ans = [recit.annee_de(p) for p in sc["phrases"][1:]]      # l'accroche reste en tête
        vus = [a for a in ans if a]
        self.assertEqual(vus, sorted(vus))
        self.assertIn("commentaire", sc["phrases"][-1]["ecrit"])   # la question reste à la fin

    def test_les_sources_ne_sont_plus_citees(self):
        sc = script_de(VRAI["texte"])
        CH.retirer_meta(sc)
        self.assertFalse(any("Wikipédia" in p["ecrit"] for p in sc["phrases"]))

    def test_actualite_jamais_concernee(self):
        self.assertEqual(regles.regles_du_recit(script_de(VRAI["texte"], fmt="buzz")), [])


class TestDiscussion(unittest.TestCase):
    """Une grande IA écrit tout, une autre signale, un lecteur note, la grande IA réécrit TOUT le texte."""

    def _faux_ia(self, reponses):
        appels = []

        def demander(consigne, texte, **kw):
            appels.append((consigne, kw))
            return reponses.pop(0), "grande-ia"
        return demander, appels

    def test_reecriture_jusqu_a_un_texte_juste(self):
        bon = {"titre": VRAI["titre"], "phrases": [{"ecrit": t, "temps": min(5, 1 + i // 2)} for i, t in enumerate(BON)]}
        # (22/12) vérification et lecture en UNE question
        reponses = [{"problemes": [], "note": 5, "remarques": [{"phrase": 0, "remarque": "accroche confuse"}]},          # tour 1
                    bon,                                                                                              # réécrit
                    {"problemes": [], "note": 9, "remarques": []}]                                                   # tour 2
        demander, appels = self._faux_ia(reponses)
        sc = script_de(VRAI["texte"])
        with mock.patch.object(recit.ia, "demander_json", demander), mock.patch.object(wikidata, "actif", lambda: False):
            fin = recit.ameliorer(sc, {"titre": VRAI["titre"]}, [], "histoire", journal=lambda *a: None)
        self.assertEqual([p["ecrit"] for p in fin["phrases"]], BON)
        # la réécriture est demandée aux GRANDS modèles seulement
        self.assertTrue(any(kw.get("seulement_grands") for _, kw in appels))


class TestNomsEtDates(unittest.TestCase):
    def test_noms_en_francais(self):
        fr = noms_fr.traduire(["MONGOL EMPIRE", "Golden Horde", "Kingdom of Georgia"], avec_ia=False, journal=lambda *a: None)
        self.assertEqual(fr["MONGOL EMPIRE"], "Empire mongol")
        self.assertEqual(fr["Kingdom of Georgia"], "Royaume de Géorgie")
        self.assertTrue(noms_fr.anglais("MONGOL EMPIRE"))
        self.assertFalse(noms_fr.anglais("Empire mongol"))

    def test_date_fausse_corrigee(self):
        sc = script_de(["Un berger va bâtir un empire.", "Gengis Khan meurt en 1230, au sommet de sa puissance.",
                        "Et toi, qu'en penses-tu ?"])
        sc["_dates_fausses"] = [dict(phrase=1, juste=1227, dite=1230, texte="mort")]
        self.assertEqual(wikidata.corriger(sc, journal=lambda *a: None), 1)
        self.assertIn("1227", sc["phrases"][1]["ecrit"])


class TestSon(unittest.TestCase):
    def test_pause_de_chapitre(self):
        ph = [dict(duree=2, temps=1), dict(duree=2, temps=1), dict(duree=2, temps=2), dict(duree=2)]
        sons.caler_pauses(ph, [])
        self.assertEqual(ph[0]["_pause"], 0.12)
        self.assertEqual(ph[1]["_pause"], sons.PAUSE_CHAPITRE)

    def test_tambours_sur_une_bataille(self):
        from robot import realisateur
        sb = {"duree": 30, "scenes": [dict(type="carte", histoire=True, debut=0, fin=8, points=[dict(nom="⚔️ Mohi", bataille=True)]),
                                      dict(type="carte", histoire=True, debut=8, fin=16, fleches=[dict(a=1.0)])]}
        sons_ = [e["son"] for e in realisateur.sons_histoire(sb)]
        self.assertEqual(sons_, ["tambours", "cheval"])
        self.assertTrue(os.path.exists(os.path.join(sons.SONS, "reconstitution", "tambours.mp3")))


class TestApprentissageDeLaVoix(unittest.TestCase):
    def test_jamais_un_mot_courant(self):
        from robot import prononciation as P
        with mock.patch.object(P, "mots_rates", lambda t, e: ["Empire", "L'Ilkhanat"]):
            c = P.candidats("Il fonde l'Empire mongol et L'Ilkhanat.", "")
        self.assertNotIn("Empire", c)
        self.assertNotIn("L'Ilkhanat", c)


class TestLogoDeLaChaine(unittest.TestCase):
    def test_logo_des_reglages(self):
        from robot import montage
        self.assertTrue(montage.logo_de_la_chaine().endswith("logo-curieuse-terre.png"))


if __name__ == "__main__":
    unittest.main()


class TestMongolsR2(unittest.TestCase):
    """2e fabrication des Mongols (12/12) : la voix plantait sur « Hongrie → ^((haspiré))\\ongri », « ulus » devenu « plus »."""

    def test_prononciation_illisible_ignoree(self):
        from robot import prononciation as P
        t = P.pour_voix("La Hongrie est envahie en 1241.", {"Hongrie": "^((haspiré))\\ongri"})
        self.assertIn("Hongrie", t)
        self.assertEqual(P.pour_voix("Il prend Zhongdu.", {"Zhongdu": "Djong-dou"}), "Il prend Djong-dou.")

    def test_mot_des_sources_jamais_corrige(self):
        from robot import langue
        sc = script_de(["En 1260, l'empire se divise en quatre ulus."])
        faute = {"offset": sc["phrases"][0]["ecrit"].index("ulus"), "length": 4, "message": "faute",
                 "rule": {"category": {"id": "TYPOS"}}, "replacements": [{"value": "plus"}]}
        with mock.patch.object(langue, "verifier_texte", lambda t: [faute]):
            n = langue.corriger(sc, lambda *a: None, [{"texte": "Les quatre ulus de l'empire mongol."}])
        self.assertEqual(n, 0)
        self.assertIn("ulus", sc["phrases"][0]["ecrit"])

    def test_wikidata_sans_normalize(self):
        vus = []
        wikidata._lire(["Gengis Khan", "Kubilai Khan"], lire=lambda u: vus.append(u) or {"entities": {}})
        self.assertNotIn("normalize", vus[0])
        with self.assertRaises(RuntimeError):
            wikidata._lire(["A", "B"], lire=lambda u: {"error": {"info": "erreur"}})


class TestMongolsR3(unittest.TestCase):
    """3e fabrication des Mongols (12/12, 49/100) : un texte juste bloqué par trois règles qui se trompaient."""

    def test_a_suivi_d_un_participe_est_un_verbe(self):
        self.assertTrue(CH.a_un_verbe("Un berger mongol a bâti l'empire le plus vaste."))

    def test_deux_khans_differents_ne_sont_pas_une_redite(self):
        sc = script_de(["Un berger a bâti un empire.", "En 1206, le qurultay proclame Temüjin, rebaptisé Gengis Khan.",
                        "En 1227, Gengis Khan meurt lors d'une campagne.", "En 1271, Kubilai Khan proclame la dynastie Yuan.",
                        "En 1294, la mort de Kubilai Khan accélère la désintégration.", "Et toi, qu'en penses-tu ?"])
        self.assertFalse([f for f in CH.problemes(sc) if f["code"] == "evenement_double"])
        sc = script_de(["Un berger a bâti un empire.", "En 1227, Gengis Khan meurt en campagne.",
                        "En 1230, la mort de Gengis Khan change tout.", "Et toi ?"])
        self.assertTrue([f for f in CH.problemes(sc) if f["code"] == "evenement_double"])

    def test_retirer_un_mot_ne_casse_jamais_la_phrase(self):
        sc = script_de(["En 1270, sous Kubilai Khan, la Pax Mongolica sécurisx les routes, stimulant le commerce.", "Et toi ?"])
        self.assertIsNone(regles._sans_mot_inconnu(sc, 0, ["sécurisx"], [], lambda *a: None))

    def test_accroche_sans_date_montre_l_empire_a_son_plus_grand(self):
        from robot import histoire
        sc = script_de(["Un berger a bâti l'empire le plus vaste.", "En 1162, Temüjin naît.", "En 1279, l'empire est immense.",
                        "Et toi ?"])
        cartes = [dict(phrases=[0, 1], annee=1162, territoires=[], villes=[], fleches=[], etiquette=""),
                  dict(phrases=[2], annee=1279, territoires=[{"nom": "Empire mongol"}, {"nom": "Horde d'or"}], villes=[],
                       fleches=[], etiquette="")]
        out = histoire.remplir_vides(cartes, sc, {}, lambda *a: None)
        self.assertEqual(out[0]["phrases"], [0])
        self.assertEqual(out[0]["annee"], 1279)
        self.assertEqual(out[1]["phrases"], [1])

    def test_frise_sans_repere_par_carte(self):
        js = open(os.path.join(os.path.dirname(__file__), "..", "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        self.assertNotIn("marques.map(m => `<i", js)


class TestPasDeDoublon(unittest.TestCase):
    """(12/12, l'auteur : « des doubles ») une nouvelle vidéo d'un sujet remplace toutes les anciennes non publiées."""

    def test_meme_sujet_autre_identifiant(self):
        from robot import principal, sante
        F = {"videos": [dict(id="20261212-185534-1", sujet_id="histoire-x", statut="a_verifier", cree_le="2026-12-12T19"),
                        dict(id="20261212-142528-1", sujet_id="histoire-x", statut="nouvelle", cree_le="2026-12-12T14"),
                        dict(id="20261201-1", sujet_id="histoire-x", statut="publiee", cree_le="2026-12-01"),
                        dict(id="20261210-1", sujet_id="et_si-y", statut="nouvelle", cree_le="2026-12-10")]}
        nv = dict(id="20261212-185534-1-r1", sujet_id="histoire-x")
        vieilles = [x["id"] for x in principal.versions_remplacees(F, nv, "20261212-185534-1")]
        self.assertEqual(sorted(vieilles), ["20261212-142528-1", "20261212-185534-1"])
        trop = [x["id"] for x in sante.doublons(F["videos"])]
        self.assertEqual(trop, ["20261212-142528-1"])
