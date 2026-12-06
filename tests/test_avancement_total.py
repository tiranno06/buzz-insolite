"""(06/12) L'auteur : « dans la barre de progression, le pourcentage de fin de la création TOTALE de la vidéo, et non pas
le pourcentage de la fin de l'étape »."""
import time
import unittest
from unittest import mock

from robot import avancement as A


class TestAvancementTotal(unittest.TestCase):
    def setUp(self):
        self.p = [mock.patch.object(A, "_envoyer"), mock.patch.object(A, "_lancer_battement"),
                  mock.patch.object(A, "poids", return_value=dict(A.POIDS_DEFAUT))]
        for x in self.p:
            x.start()
        A.demarrer("essai", "video", "Essai")

    def tearDown(self):
        for x in self.p:
            x.stop()
        A._etat.clear()

    def faire(self, *noms):
        for n in noms:
            A.etape(n, nom=n)
            A.etape_finie(n)

    def test_part_du_temps_total(self):
        self.faire("articles", "ecriture", "texte", "voix", "images", "controle_images", "montage")
        p = A.calculer()
        self.assertLess(p, 40)                       # le contrôle final (le plus long) reste à faire
        A.etape("contrôle", nom="controle_final")
        A.progres_etape("controle_final", 0.5)
        self.assertGreater(A.calculer(), p + 20)     # la moitié du contrôle final = une grosse part de la vidéo

    def test_toujours_croissant_et_jamais_100_avant_la_fin(self):
        vus = []
        for n in A.ORDRE:
            A.etape(n, nom=n)
            A.progres_etape(n, 0.5)
            vus.append(A.contenu()["pourcent"])
            A.etape_finie(n)
            vus.append(A.contenu()["pourcent"])
        self.assertEqual(vus, sorted(vus))
        self.assertLessEqual(max(vus), 99)
        A.finir(True, "fini")
        self.assertEqual(A.contenu()["pourcent"], 100)

    def test_etape_longue_avance_avec_le_temps(self):
        self.faire("articles", "ecriture", "texte", "voix", "images", "controle_images", "montage")
        A.etape("contrôle", nom="controle_final")
        avant = A.calculer()
        A._etat["_etapes"]["controle_final"]["debut"] = time.time() - 1500      # 25 min passées dedans
        self.assertGreater(A.calculer(), avant + 15)

    def test_reprise_ne_compte_pas_le_deja_fait(self):
        for n in ("articles", "ecriture", "texte"):
            A.etape_finie(n, deja=True)
        A.etape("voix", nom="voix")
        self.assertLess(A.calculer(), 3)             # la vidéo corrigée repart de 0 % de SON travail

    def test_pas_de_champ_interne_pour_le_site(self):
        self.faire("articles")
        self.assertFalse([k for k in A.contenu() if k.startswith("_")])


if __name__ == "__main__":
    unittest.main()
