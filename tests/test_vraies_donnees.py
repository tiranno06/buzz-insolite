"""Tests des nouveautés du 05/12 (choix 1, 2, 3, 4 et 8 de l'auteur), sans réseau :
alertes officielles comme sujets, vraies données sur la carte, avant / après satellite, vrai relief, couverture dessinée."""
import os
import tempfile
import time
import unittest

import numpy as np
from PIL import Image

from robot import couverture, relief, satellite


def seisme_usgs(mag=6.8, place="12 km SW of Hualien City, Taiwan", heures=3, prof=15, now=None, **p):
    now = now or time.time()
    props = dict(mag=mag, place=place, time=(now - heures * 3600) * 1000, type="earthquake", url="https://earthquake.usgs.gov/x",
                 detail="https://earthquake.usgs.gov/d", code="abc")
    props.update(p)
    return dict(id="us123", properties=props, geometry=dict(coordinates=[121.6, 23.9, prof]))






class TestAvantApresSatellite(unittest.TestCase):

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
