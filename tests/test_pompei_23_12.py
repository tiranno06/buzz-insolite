"""(23/12) Première vraie vidéo aux grandes scènes, « Pompéi » : défauts vus, rejoués avec le vrai texte."""
import unittest

from robot import chronologie, histoire as H, nombres, principal, recit, spectacle

TEXTE = ["En 79, Pompéi, ville romaine prospère, disparaît sous les cendres du Vésuve.",
         "Et tout commence avec une petite cité née au carrefour des Grecs et des Étrusques.",
         "Vers 425 av. J.-C., les Samnites s’emparent de Pompei, comme le prouvent les inscriptions.",
         "En 80 av. J.-C., Pompéi devient une colonie romaine.",
         "En 62, un séisme majeur brise thermes et aqueducs, affaiblissant la ville.",
         "Sauf que les habitants ne réparent jamais complètement les structures endommagées.",
         "Sous Auguste, vers le Ier siècle av. J.-C., le temple de Jupiter se dresse, mesurant cent quarante-deux mètres.",
         "Le 24 octobre 79, le Vésuve projette une colonne plinienne gigantesque.",
         "Alors la nuée s’abat, déversant des cendres et des ponces sur Pompei.",
         "Au VIe s. av. J.-C., les Étrusques s'emparent de la cité.",
         "Mais la cendre s’accumule, atteignant deux virgule huit mètres, ensevelissant tout.",
         "Environ trois mille habitants périssent, dont Pline l’Ancien qui tente de sauver des victimes.",
         "Pourtant, le Vésuve n’est pas le volcan le plus violent jamais enregistré.",
         "Il atteint un indice VEI de cinq, inférieur au VEI six de l’éruption de 1700 av. J.-C.",
         "La ville a-t-elle péri en un jour ou en deux ?"]


def script():
    return dict(titre="Pompei : l’éruption qui fige le temps", format="histoire", phrases=[dict(ecrit=t, voix=t) for t in TEXTE])


class Pompei(unittest.TestCase):
    def test_annees(self):
        self.assertEqual(H.annees_dites(TEXTE[7]), [79])                  # « 24 octobre 79 »
        self.assertEqual(H.annees_dites(TEXTE[13]), [])                   # l'éruption à laquelle on compare
        self.assertEqual(H.siecle_dit(TEXTE[9]), (-600, -501))
        self.assertEqual(H.siecle_dit("Au IIe siècle, Rome domine."), (101, 200))
        self.assertIsNone(H.siecle_dit("Louis XIV et ses soldats."))

    def test_recit_dans_l_ordre(self):
        s = script()
        for k in (6, 9):
            s["phrases"][k]["ajout"] = True               # « texte trop court : 2 phrases de faits ajoutées »
        chronologie.remettre_dans_l_ordre(s, lambda *a: None)
        dits = [p["ecrit"] for p in s["phrases"]]
        rang = [dits.index(TEXTE[k]) for k in (9, 2, 3, 6, 4, 5, 7, 8, 10, 11)]  # Étrusques, Samnites, Rome, Auguste, séisme, éruption
        self.assertEqual(rang, sorted(rang))
        self.assertEqual(recit.annee_de(dict(ecrit=TEXTE[9], annee=79)), -551)

    def test_nombres_en_chiffres(self):
        self.assertIn("142 mètres", nombres.en_chiffres(TEXTE[6]))
        self.assertIn("2,8 mètres", nombres.en_chiffres(TEXTE[10]))
        self.assertIn("3 000 habitants", nombres.en_chiffres(TEXTE[11]))
        self.assertEqual(nombres.en_chiffres("En quatre-vingts avant Jésus-Christ"), "En 80 avant Jésus-Christ")
        self.assertEqual(nombres.en_chiffres("en mille neuf cent quatorze"), "en 1914")
        for t in ("Les mille et une nuits", "cinq navires partent", "cinq six personnes", "l'un des deux", "un cent mètres", TEXTE[14]):
            self.assertEqual(nombres.en_chiffres(t), t)
        for n in (17, 71, 99, 142, 200, 1914, 25000, 300000, 123456):     # aller et retour
            self.assertEqual(nombres.en_chiffres("Il y a " + nombres.en_lettres(n)).replace(" ", "").replace("\u202f", ""), f"Ilya{n}")

    def test_etiquette_d_un_territoire(self):
        t = dict(nom="Roman Empire", fr="Empire romain")
        for faux in ("CENDRES", "ÉRUPTION", "LE VÉSUVE"):
            self.assertEqual(H.etiquette_juste(dict(t, etiquette=faux), None, 79).upper(), "EMPIRE ROMAIN")
        for bon in ("ROME", "EMPIRE ROMAIN", "EMPIRE D'OCCIDENT"):
            self.assertEqual(H.etiquette_juste(dict(t, etiquette=bon), None, 79), bon)

    def test_volcan(self):
        c = spectacle.choisir(dict(style="histoire", scenes=[dict(type="carte", espace="espace")]), script())
        self.assertEqual(c[7]["phase"], "explosion")                      # il explose quand la voix le dit
        self.assertEqual(c[10]["phase"], "cendres")
        self.assertNotIn(5, c)                                            # une ville abîmée ne « pousse » pas
        self.assertNotEqual(c.get(11, {}).get("style"), "ville")

    def test_un_seul_nom(self):
        s = script()
        principal.noms_accentues(s, [dict(media="Wikipédia", titre="Pompéi"), dict(media="Wikipedia (en)", titre="Pompeii")])
        self.assertNotIn("Pompei", s["titre"] + " ".join(p["ecrit"] + p["voix"] for p in s["phrases"]))


if __name__ == "__main__":
    unittest.main()
