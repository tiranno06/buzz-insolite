"""Vidéo des Mongols du 15/12 (95 s, 40/100) analysée le 18/12 : défauts que le code produisait encore, et leurs règles.
Vraies données : tests/donnees/rejeu_mongols_15_12 (texte et animation de la vidéo)."""
import copy
import json
import os
import unittest

from robot import histoire as H
from robot import plans_histoire as P
from robot import tout_montre as TM

ICI = os.path.join(os.path.dirname(__file__), "donnees", "rejeu_mongols_15_12", "script.json")


def _script():
    with open(ICI, encoding="utf-8") as f:
        return json.load(f)


class TestMongols1512(unittest.TestCase):
    def setUp(self):
        self.s = _script()
        self.ph = [p["ecrit"] for p in self.s["phrases"]]
        self.annees = P.annees_des_phrases(self.s["phrases"])
        self.anim = copy.deepcopy(self.s["animation"])
        P.poser_planches(self.anim, self.s, self.annees, journal=lambda *a: None)
        self.planches = {k: pl for sc in self.anim["scenes"] if sc.get("type") == "calque"
                         for pl in sc.get("planches") or [] for k in pl.get("phrases") or []}

    def test_personne_jamais_ecrite_comme_un_lieu(self):
        pl = P.planche_de(2, self.ph[2], "bataille", 1203, "Temüjin", "", "steppe")
        self.assertIsNotNone(pl)
        self.assertEqual(pl["forme"], "personne")
        self.assertEqual(pl["nom"], "Temüjin")

    def test_pas_de_petit_mot_qui_pend(self):
        for pl in self.planches.values():
            for c in pl.get("cartes") or []:
                self.assertNotRegex(c.get("petit") or "", r"\b(parmi|de|du|des|les|la|le|et|à|en)$")
            self.assertNotRegex(pl.get("role") or "", r"\b(parmi|de|du|des|les|la|le|et|à|en)$")

    def test_plus_de_chateau_de_conte(self):
        self.assertEqual(P.emoji_du_plan("siege", self.ph[5]), "🔥")          # « assiègent et PILLENT Pékin »
        self.assertEqual(P.emoji_du_plan("siege", "Les Romains assiègent Carthage."), "⚔️")
        self.assertNotIn("🏰", json.dumps(self.planches, ensure_ascii=False))

    def test_couronne_seulement_pour_les_peuples_couronnes(self):
        self.assertEqual(P.emoji_du_plan("couronnement", self.ph[3], "steppe"), "")
        self.assertEqual(P.emoji_du_plan("couronnement", "Charlemagne est sacré empereur.", "europe_medievale"), "👑")
        pl = P.planche_de(3, self.ph[3], "couronnement", 1206, "Gengis Khan", "", "steppe")
        self.assertNotIn("emoji", pl or {})

    def test_jamais_deux_fois_la_meme_planche(self):
        signes = [P._signature_planche(pl) for pl in self.planches.values()]
        self.assertEqual(len(signes), len(set(signes)))

    def test_carte_vide_allume_la_region_dite(self):
        self.assertEqual(H.region_dite(self.ph[1])["iso"], "MNG")
        self.assertIsNone(H.region_dite("Il prend le pouvoir."))
        cartes = [dict(phrases=[1, 2], annee=1203, territoires=[], villes=[], fleches=[])]
        H.remplir_vides(cartes, self.s, {}, journal=lambda *a: None)
        self.assertEqual(cartes[0]["pays"][0]["iso"], "MNG")
        self.assertFalse(H._vide(cartes[0]))

    def test_carte_avec_region_compte_comme_montree(self):
        s = dict(self.s, animation=dict(style="histoire", scenes=[
            dict(type="carte", phrases=list(range(len(self.ph))), pays=[dict(iso="MNG")])]))
        self.assertEqual(TM.non_montrees(s), [])

    def test_portrait_seulement_si_la_personne_est_nommee(self):
        self.assertFalse(H.nomme_dans("Hülegü", self.ph[9]))         # « les Mongols rasent Bagdad »
        self.assertTrue(H.nomme_dans("Gengis Khan", self.ph[6]))
        self.assertTrue(H.nomme_dans("Kubilai Khan", "À la mort de Kubilaï en 1294"))


if __name__ == "__main__":
    unittest.main()
