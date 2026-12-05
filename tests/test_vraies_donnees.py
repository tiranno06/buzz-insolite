"""Tests des nouveautés du 05/12 (choix 1, 2, 3, 4 et 8 de l'auteur), sans réseau :
alertes officielles comme sujets, vraies données sur la carte, avant / après satellite, vrai relief, couverture dessinée."""
import os
import tempfile
import time
import unittest

import numpy as np
from PIL import Image

from robot import alertes, couverture, donnees_reelles, relief, satellite


def seisme_usgs(mag=6.8, place="12 km SW of Hualien City, Taiwan", heures=3, prof=15, now=None, **p):
    now = now or time.time()
    props = dict(mag=mag, place=place, time=(now - heures * 3600) * 1000, type="earthquake", url="https://earthquake.usgs.gov/x",
                 detail="https://earthquake.usgs.gov/d", code="abc")
    props.update(p)
    return dict(id="us123", properties=props, geometry=dict(coordinates=[121.6, 23.9, prof]))


class TestAlertesOfficielles(unittest.TestCase):
    def test_seisme_fort_devient_sujet(self):
        s = alertes.sujet_seisme(seisme_usgs())
        self.assertIsNotNone(s)
        self.assertIn("magnitude 6,8", s["titre"])
        self.assertIn("Taïwan", s["titre"] + s["resume"]) if "Taïwan" in alertes.PAYS.values() else None
        self.assertEqual(s["alerte"]["source"], "USGS")
        self.assertEqual(s["categorie"], "catastrophe")
        self.assertTrue(s["id"].startswith("al-"))

    def test_trop_faible_trop_vieux_ou_trop_loin(self):
        self.assertIsNone(alertes.sujet_seisme(seisme_usgs(mag=5.2)))
        self.assertIsNone(alertes.sujet_seisme(seisme_usgs(heures=60)))
        self.assertIsNone(alertes.sujet_seisme(seisme_usgs(mag=6.3, place="southern East Pacific Rise")))
        self.assertIsNotNone(alertes.sujet_seisme(seisme_usgs(mag=6.3, place="southern East Pacific Rise", tsunami=1)))

    def test_ressenti_par_beaucoup(self):
        self.assertIsNotNone(alertes.sujet_seisme(seisme_usgs(mag=4.6, felt=5000, place="5 km W of Manhattan Beach, CA")))

    def test_sujet_du_buzz_prend_l_alerte(self):
        a = alertes.sujet_seisme(seisme_usgs())
        buzz = dict(id="b1", titre="Un séisme secoue Taïwan", resume="Hualien touchée", mots_cles=["Hualien"], score=10)
        sujets = [buzz]
        nouvelles = alertes.ajouter(sujets, [a])
        self.assertEqual(nouvelles, [])
        self.assertEqual(len(sujets), 1)
        self.assertEqual(buzz["alerte"]["id"], a["alerte"]["id"])
        # une 2e fois : rien en double
        alertes.ajouter(sujets, [alertes.sujet_seisme(seisme_usgs())])
        self.assertEqual(len(sujets), 1)

    def test_alerte_seule_ajoutee_une_fois(self):
        sujets = []
        self.assertEqual(len(alertes.ajouter(sujets, [alertes.sujet_seisme(seisme_usgs())])), 1)
        self.assertEqual(len(alertes.ajouter(sujets, [alertes.sujet_seisme(seisme_usgs())])), 0)
        self.assertEqual(len(sujets), 1)

    def test_article_officiel(self):
        a = alertes.sujet_seisme(seisme_usgs())
        art = alertes.article(a["alerte"], a["resume"])
        self.assertTrue(art["media"].startswith("Alerte officielle"))


class TestDonneesSurLaCarte(unittest.TestCase):
    def test_simplifier(self):
        ligne = [[i * 0.001, 0.0] for i in range(400)]
        s = donnees_reelles.simplifier(ligne)
        self.assertLess(len(s), 60)
        self.assertEqual(s[-1], [0.399, 0.0])

    def test_appliquer_sur_la_carte(self):
        sb = dict(scenes=[dict(type="carte", debut=0, fin=5, depart_zoom=6, plan=True), dict(type="3d", debut=5, fin=9)])
        anim = dict(donnees_reelles=dict(type="seisme", epicentre=[0, 0], contours=[], boite=[0, 0, 1, 1]))
        self.assertTrue(donnees_reelles.appliquer(sb, anim))
        c = sb["scenes"][0]
        self.assertFalse(c["plan"])
        self.assertLessEqual(c["depart_zoom"], 4)
        self.assertIn("USGS", c["mention"])
        self.assertTrue(any(e["texte"] == "INTENSITÉ RESSENTIE" for e in c["etiquettes"]))
        donnees_reelles.appliquer(sb, anim)                       # 2e passage : rien en double
        self.assertEqual(sum(e["texte"] == "INTENSITÉ RESSENTIE" for e in c["etiquettes"]), 1)

    def test_rien_sans_donnees(self):
        sb = dict(scenes=[dict(type="carte", debut=0, fin=5)])
        self.assertFalse(donnees_reelles.appliquer(sb, {}))
        self.assertNotIn("donnees", sb["scenes"][0])

    def test_pas_de_reseau_sans_lieu(self):
        self.assertIsNone(donnees_reelles.chercher(dict(phrases=[dict(ecrit="Un séisme.")]), None))


class TestAvantApresSatellite(unittest.TestCase):
    def test_changement(self):
        a = np.random.RandomState(1).randint(0, 255, (3, 60, 40)).astype("uint8")
        self.assertLess(satellite.changement(a, a), 0.001)
        b = a.copy(); b[:, :30] = 255 - b[:, :30]
        self.assertGreater(satellite.changement(a, b), satellite.CHANGEMENT_MIN)

    def test_scene_sur_la_phrase_des_degats(self):
        phrases = [dict(ecrit=x) for x in ("Accroche.", "La rivière déborde.", "Les quartiers sont inondés.", "Et toi ?")]
        sb = dict(scenes=[dict(type="carte", debut=0, fin=4), dict(type="3d", debut=4, fin=20)])
        anim = dict(satellite=dict(avant="data:a", apres="data:b", date_avant="2026-11-01", date_apres="2026-11-20", credit="c"))
        self.assertTrue(satellite.appliquer(sb, anim, dict(phrases=phrases), [0, 4, 8, 14], 20))
        s = next(x for x in sb["scenes"] if x["type"] == "satellite")
        self.assertEqual(s["debut"], 4)                          # « déborde » : 1re phrase de dégâts, jamais l'accroche
        self.assertLessEqual(s["fin"] - s["debut"], 7)

    def test_jamais_sur_un_encadre(self):
        phrases = [dict(ecrit=x) for x in ("Accroche.", "Les quartiers sont inondés.", "Et toi ?")]
        sb = dict(scenes=[dict(type="chiffre", debut=3, fin=9)])
        anim = dict(satellite=dict(avant="a", apres="b", date_avant="x", date_apres="y", credit="c"))
        self.assertFalse(satellite.appliquer(sb, anim, dict(phrases=phrases), [0, 4, 9], 14))

    def test_pas_de_catastrophe_pas_de_recherche(self):
        self.assertIsNone(satellite.chercher(dict(phrases=[dict(ecrit="Un chat élu maire.")]), dict(lat=1, lon=2)))


class TestVraiRelief(unittest.TestCase):
    def test_terrarium(self):
        self.assertEqual(relief.hauteur_terrarium(128, 0, 0), 0)
        self.assertEqual(relief.hauteur_terrarium(128, 100, 128), 100.5)

    def _lire(self, pente):
        def lire(z, x, y):
            class P:
                def __getitem__(self, uv):
                    h = 1000 + pente * uv[0]
                    return (int(h + 32768) // 256, int(h + 32768) % 256, 0)
            return P()
        return lire

    def test_grille_et_preparer(self):
        h = relief.grille(45.9, 6.86, self._lire(2.0))
        self.assertEqual(len(h), relief.N)
        r = relief.preparer(h)
        self.assertIsNotNone(r)
        self.assertEqual(r["h"][(relief.N // 2) * relief.N + relief.N // 2], 0)   # l'action est à 0 m
        self.assertEqual(len(r["h"]), relief.N * relief.N)

    def test_terrain_plat_ignore(self):
        self.assertIsNone(relief.preparer(relief.grille(48.8, 2.3, self._lire(0.0))))

    def test_appliquer_seulement_nature(self):
        sb = dict(scenes=[dict(type="3d", decor="montagne"), dict(type="3d", decor="ville"), dict(type="carte")])
        self.assertEqual(relief.appliquer(sb, dict(relief=dict(h=[0], n=1, taille=1))), 1)
        self.assertIn("relief", sb["scenes"][0])
        self.assertNotIn("relief", sb["scenes"][1])
        self.assertIn("Terrain Tiles", sb["scenes"][0]["mention"])


class TestCouvertureDessinee(unittest.TestCase):
    def test_titre_sur_trois_lignes_au_plus(self):
        from PIL import ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        t, lignes = couverture.lignes_du_titre(d, "Une citerne explose sur le périphérique du Caire", 820)
        self.assertLessEqual(len(lignes), 3)
        self.assertGreaterEqual(t, 70)

    def test_dessiner(self):
        with tempfile.TemporaryDirectory() as dos:
            fond = os.path.join(dos, "f.jpg")
            Image.new("RGB", (540, 960), (40, 90, 160)).save(fond)
            png = couverture.dessiner(fond, "LA TERRE TREMBLE", "ACTUALITÉ", os.path.join(dos, "c.png"))
            im = Image.open(png)
            self.assertEqual(im.size, (1080, 1920))
            a = np.asarray(im.convert("RGB").resize((108, 192))).reshape(-1, 3)
            jaunes = int(((a[:, 0] > 200) & (a[:, 1] > 170) & (a[:, 2] < 80)).sum())
            self.assertGreater(jaunes, 20)                       # le gros titre jaune est bien là

    def test_instant_fort(self):
        sb = dict(scenes=[dict(type="carte", debut=0, fin=3), dict(type="3d", debut=0.0, fin=3.0, accroche=True),
                          dict(type="3d", debut=5, fin=20)])
        self.assertAlmostEqual(couverture.instant_fort(sb), 1.3)
        self.assertAlmostEqual(couverture.instant_fort(dict(scenes=[dict(type="3d", debut=5, fin=20)])), 7.5)


if __name__ == "__main__":
    unittest.main()
