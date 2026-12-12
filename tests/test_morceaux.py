"""UNE PHRASE = UN MORCEAU (12/12/2026, idée de l'auteur) : une phrase corrigée est redessinée seule, les autres morceaux
sont repris tels quels, même s'ils ont glissé dans le temps. Sans navigateur : les « dessins » sont de fausses vidéos ffmpeg
dont la couleur dépend du storyboard, et les « images de contrôle » sont des images unies de la même couleur."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from PIL import Image

from robot import morceaux as M
from robot import realisateur as R

IPS = M.IPS


def couleur(sb, t):
    """Couleur du « dessin » à l'instant t : celle de la phrase en cours (par son uid), décidée par sb["couleurs"]."""
    debuts = [0] + sb["coupes_images"]
    k = max(i for i, a in enumerate(debuts) if a <= round(t * IPS))
    return sb["couleurs"][sb["uids"][k]]


def faux_rendu(fichier, plages, dossier, journal=None):
    sb = json.load(open(fichier, encoding="utf-8"))
    out = []
    for n, (a, b) in enumerate(plages):
        parts = []
        ia, ib = int(round(a * IPS)), int(round(b * IPS))
        debuts = [0] + sb["coupes_images"] + [10 ** 9]
        coupes = sorted({ia, ib, *[c for c in debuts if ia < c < ib]})
        for x, y in zip(coupes[:-1], coupes[1:]):
            f = os.path.join(dossier, f"p{n}-{x}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            f"color=c={couleur(sb, x / IPS)}:s=64x64:r={IPS}", "-frames:v", str(y - x),
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", f], check=True)
            parts.append(f)
        f = os.path.join(dossier, f"plage-{n}.mp4")
        M.recoller(parts, f)
        out.append(f)
    return out


def faux_apercus(sb, temps, dossier):
    os.makedirs(dossier, exist_ok=True)
    out = []
    for k, t in enumerate(temps):
        f = os.path.join(dossier, f"img{k:02d}.png")
        Image.new("RGB", (8, 8), couleur(sb, t)).save(f)
        out.append(f)
    return out


def storyboard(durees, couleurs):
    debuts, t = [], 0
    for d in durees:
        debuts.append(t); t += d
    return dict(duree=t / IPS, coupes_images=debuts[1:], uids=list(couleurs), couleurs=couleurs)


class TestMorceaux(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.video = os.path.join(self.d, "anime.mp4")
        self.json = self.video + ".json"

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def _premier(self, sb):
        tmp = os.path.join(self.d, "t"); os.makedirs(tmp, exist_ok=True)
        M.recoller(faux_rendu(self._ecrire(sb), [(0, sb["duree"])], tmp), self.video)
        self.assertEqual(M.decouper(self.video, sb, journal=lambda *a: None), len(sb["uids"]))

    def _ecrire(self, sb):
        with open(self.json, "w", encoding="utf-8") as f:
            json.dump(sb, f)
        return self.json

    def _corriger(self, sb):
        redessine = []

        def rendre(f, plages, d):
            redessine.extend(plages)
            return faux_rendu(f, plages, d)
        r = M.corriger(self.json, sb, self.video, rendre, faux_apercus, R.image_changee, journal=lambda *a: None)
        self.assertEqual(r, self.video)
        self._ecrire(sb)
        return redessine

    def test_seule_la_phrase_changee_est_redessinee(self):
        sb = storyboard([60, 45, 75], {"a": "red", "b": "green", "c": "blue"})
        self._premier(sb)
        sb2 = storyboard([60, 45, 75], {"a": "red", "b": "yellow", "c": "blue"})
        self.assertEqual(self._corriger(sb2), [(2.0, 3.5)])
        self.assertEqual(M._nb_images(self.video), 180)

    def test_phrase_allongee_les_suivantes_reprises(self):
        sb = storyboard([60, 45, 75], {"a": "red", "b": "green", "c": "blue"})
        self._premier(sb)
        sb2 = storyboard([60, 63, 75], {"a": "red", "b": "green", "c": "blue"})    # phrase 2 plus longue de 0,6 s
        self.assertEqual(self._corriger(sb2), [(2.0, 4.1)])                        # la 3e a glissé mais est reprise
        self.assertEqual(M._nb_images(self.video), 198)
        index = json.load(open(os.path.join(M.dossier_de(self.video), M.INDEX)))
        self.assertEqual([(e["uid"], e["a"], e["b"]) for e in index], [("a", 0, 60), ("b", 60, 123), ("c", 123, 198)])

    def test_phrase_retiree(self):
        sb = storyboard([60, 45, 75], {"a": "red", "b": "green", "c": "blue"})
        self._premier(sb)
        sb2 = storyboard([60, 75], {"a": "red", "c": "blue"})
        self.assertEqual(self._corriger(sb2), [])                                  # rien à redessiner
        self.assertEqual(M._nb_images(self.video), 135)

    def test_rien_ne_change(self):
        sb = storyboard([60, 45], {"a": "red", "b": "green"})
        self._premier(sb)
        self.assertEqual(self._corriger(dict(sb)), [])

    def test_sans_morceaux_rendu_complet(self):
        sb = storyboard([60, 45], {"a": "red", "b": "green"})
        self._ecrire(sb)
        self.assertIsNone(M.corriger(self.json, sb, self.video, faux_rendu, faux_apercus, R.image_changee, journal=lambda *a: None))


class TestCalage(unittest.TestCase):
    def test_phrases_sur_des_images_entieres(self):
        ph = [dict(duree=2.0137, _pause=0.18), dict(duree=3.333, _pause=0.2), dict(duree=1.01, _pause=0.18)]
        M.aligner(ph)
        t = 0
        for p in ph:
            self.assertGreaterEqual(p["_pause"], 0.18 - 1e-9)
            t += p["duree"] + p["_pause"]
            self.assertAlmostEqual(t * IPS, round(t * IPS), places=3)

    def test_images_cles_aux_phrases(self):
        moteur = open(os.path.join(R.RACINE, "robot", "rendu", "rendre.mjs"), encoding="utf-8").read()
        self.assertIn("coupes_images", moteur)

    def test_derive_de_la_carte_sans_duree(self):
        moteur = open(os.path.join(R.RACINE, "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        self.assertNotIn("0.05 * prog(t, 0, duree)", moteur)


if __name__ == "__main__":
    unittest.main()
