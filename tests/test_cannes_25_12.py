"""(25/12) La vidéo de la bataille de Cannes : chaque défaut vu à l'image, avec ses vraies phrases."""
import unittest

from robot import cinema, commun, couverture, histoire, lieux, liste_controle, plans_histoire, recit, spectacle
from tests.test_ameliorations_25_12 import annees, phrases

PH = ["L'armée la plus nombreuse tombe dans un piège mortel.", "Et tout commence par la traversée audacieuse des Alpes.",
      "En 218 av. J.-C., Hannibal écrase les Romains à la Trébie.", "En 217 av. J.-C., il piège une seconde armée au lac Trasimène.",
      "Le 2 août 216 av. J.-C., les Romains déploient environ 86\u202f000 hommes à Cannes.",
      "Mais Hannibal prépare une double enveloppe qui va renverser le cours.",
      "Résultat : le centre romain s’enfonce tandis que ses ailes sont encerclées.",
      "Sauf que la cavalerie carthaginoise frappe les flancs, écrasant la résistance.",
      "En quelques heures, près de 70\u202f000 légionnaires périssent, un carnage sans précédent.",
      "Pourtant Rome panique, consulte les Livres sibyllins et sacrifie des victimes.",
      "Après la défaite, les Romains réforment leurs légions et adoptent de nouvelles tactiques.",
      "En 203 av. J.-C., Hannibal est rappelé en Afrique, marquant la fin de son offensive italienne.",
      "En 202 av. J.-C., Scipion l'Africain bat Carthage à Zama, clôturant la guerre.",
      "Des siècles plus tard, le plan Schlieffen s’inspire du modèle de Cannes, publié en 1913.",
      "La stratégie de Cannes est-elle toujours pertinente aujourd’hui ? Dis-le en commentaire !"]
TITRE = "La bataille de Cannes : le piège d'Hannibal"


def carre(x0, y0, x1, y1):
    return dict(type="Polygon", coordinates=[[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]])


class TestCannes(unittest.TestCase):
    def test_la_question_n_est_dite_qu_une_fois(self):
        s = dict(phrases=phrases(PH), question="La stratégie de Cannes est-elle toujours pertinente aujourd’hui ?")
        self.assertFalse(commun.question_a_la_fin(s))
        self.assertEqual([p["ecrit"] for p in s["phrases"]], PH)
        colle = dict(phrases=phrases(PH[:-1] + ["L'Empire d'Occident s'effondre en 476 ? Dis-le en commentaire !"]), question="Et toi ?")
        self.assertTrue(commun.question_a_la_fin(colle))         # un FAIT collé à la question est toujours réparé

    def test_la_bataille_du_titre_est_montree(self):
        c = spectacle._histoire(PH, TITRE, annees(PH))
        self.assertEqual([k for k, v in c.items() if v["style"] == "bataille"], [2, 5, 6, 7])
        self.assertEqual([c[k]["phase"] for k in (5, 6, 7)], ["piege", "piege", "choc"])
        self.assertNotIn(8, c)                                   # 70 000 morts : le compteur
        self.assertEqual(len({c[k]["plan"] for k in (2, 5, 6, 7)}), 4)       # jamais deux fois la même caméra

    def test_le_nom_d_un_territoire_n_est_pas_une_ville(self):
        rome = histoire.place_du_nom("ROME", carre(7, 37, 18, 45), -216)
        self.assertEqual(rome, dict(place=[12.492, 41.89], ville=True))
        self.assertNotIn("ville", histoire.place_du_nom("EMPIRE ROMAIN", carre(7, 37, 18, 45), 100))
        self.assertNotIn("ville", histoire.place_du_nom("ROME", carre(40, 30, 50, 40), -216))    # Rome n'est pas dedans

    def test_la_camera_reste_sur_place(self):
        lieux._CACHE.clear()
        lieux._CACHE.update({n: None for p in PH for n in lieux.noms(p)})
        A = annees(PH)
        c = [dict(phrases=[k], annee=A[k], villes=[], _geo=[]) for k in range(len(PH) - 1)]
        lieux.poser(c, dict(phrases=phrases(PH)), dict(titre=TITRE), lambda *a: None)
        lieux._CACHE.clear()
        self.assertEqual([[v["nom"] for v in c[k]["villes"]] for k in (3, 4, 5, 6)], [["Trasimène"], ["Cannes"], ["Cannes"], ["Cannes"]])
        self.assertTrue(all(c[k]["_zoom"][0] < 16.1 < c[k]["_zoom"][2] for k in (4, 5, 6, 7)))
        self.assertNotIn("_zoom", c[11])                          # 203 av. J.-C. : l'histoire est ailleurs
        self.assertIn("Rome", lieux.noms(PH[9]))

    def test_les_boucliers_au_vrai_endroit(self):
        def anim(points):
            return dict(scenes=[dict(type="carte", phrases=[4], annee=-216, points=points, formes=[]),
                                dict(type="carte", phrases=[7], annee=-216, points=[], formes=[dict(geometry=carre(-5, 30, 10, 37))])])
        a = cinema.appliquer(anim([dict(nom="Cannes", lat=41.306, lon=16.133)]), dict(phrases=phrases(PH)), lambda *x: None) or {}
        e = a["scenes"][1].get("evenement")
        self.assertEqual((e["lat"], e["lon"]), (41.306, 16.133))
        a = cinema.appliquer(anim([]), dict(phrases=phrases(PH)), lambda *x: None)
        self.assertNotIn("evenement", a["scenes"][1])             # lieu inconnu : rien plutôt qu'au hasard

    def test_apres_la_defaite_pas_de_bataille(self):
        rome = dict(nom="Rome", lat=41.9, lon=12.5)
        self.assertIsNone(cinema.evenement("bataille", PH[10], "", "", rome, -216))
        self.assertIsNotNone(cinema.evenement("bataille", PH[2], "Hannibal", "", rome, -218))

    def test_role_jamais_coupe_au_milieu(self):
        self.assertEqual(plans_histoire.role_entier("prépare une double enveloppe qui va renverser le cours."), "prépare une double enveloppe")
        self.assertEqual(plans_histoire.role_entier("traverse les Alpes"), "traverse les Alpes")

    def test_couverture_et_faux_ami(self):
        self.assertEqual(couverture.titre_couverture(dict(accroche="CHOC", titre="Le piège d'Hannibal à Cannes")), "Le piège d'Hannibal à Cannes")
        self.assertEqual(couverture.titre_couverture(dict(accroche="LE PIÈGE PARFAIT", titre="x")), "LE PIÈGE PARFAIT")
        self.assertTrue(liste_controle.faux_amis(PH[5], "Hannibal's double envelopment of the Roman army"))

    def test_accroche_du_lecteur_retenue(self):
        s = dict(phrases=phrases(PH))
        recit.changer_accroche(s, "Un général encercle une armée deux fois plus nombreuse.", lambda *a: None)
        self.assertEqual(s["_accroche_choisie"], s["phrases"][0]["ecrit"])


if __name__ == "__main__":
    unittest.main()
