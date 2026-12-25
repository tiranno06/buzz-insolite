"""(23/12) Première vraie vidéo aux grandes scènes, « Pompéi » : défauts vus, rejoués avec le vrai texte."""
import unittest
from unittest import mock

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

    def test_deuxieme_version(self):
        """Le vrai texte de la 2e vidéo : exemple de la consigne recopié, fait contredit gardé, ville calme 5 fois."""
        ph = ["Une ville romaine disparaît sous les cendres du Vésuve.", "Et tout commence par un enfant chassé de sa propre tribu.",
              "Au VIIIe siècle av. J.-C., des colons osques fondent Pompéi sur la côte tyrrhénienne.",
              "En 425 av. J.-C., les Samnites conquièrent Pompéi, renforçant son rôle stratégique.",
              "Sauf que, en 290 av. J.-C., Rome intègre le territoire et Pompéi devient une colonie romaine.",
              "Puis, le 5 février 62, un séisme dévaste la ville, fragilisant ses bâtiments.",
              "Mais personne ne voit venir le coup suivant : le Vésuve s’éveille le 24 octobre 79.",
              "Le 24 octobre 79, une colonne plinienne projette 1,5 million de tonnes de matière par seconde.",
              "La chute fut-elle brutale ou lente ? Dis-le en commentaire !"]
        s = dict(titre="Pompéi : le jour où tout bascule", format="histoire", phrases=[dict(ecrit=t, voix=t) for t in ph],
                 _preuves=[dict(phrase=4, texte=ph[4], raison="pas encore une colonie")])
        self.assertIn(("exemple_recopie", 1), [(f["code"], f["phrase"]) for f in chronologie.problemes(s) if f["grave"]])
        self.assertEqual(recit.exemple_recopie(ph[1], "La conquête de l'Empire mongol"), "")
        for t in TEXTE[:-1] + ph[2:6]:
            self.assertEqual(recit.exemple_recopie(t, s["titre"]), "")
        c = spectacle.choisir(dict(style="histoire", scenes=[dict(type="carte", espace="espace")]), s)
        self.assertFalse({2, 3, 4} & set(c))                              # pas de toits romains avant les Romains
        self.assertEqual(c[6]["phase"], "explosion")                      # « le Vésuve s'éveille »
        with mock.patch("robot.protection.confirmer", return_value=True):
            principal.retirer_les_fausses(s, [], lambda *a: None)
        self.assertEqual([p["ecrit"] for p in s["phrases"]], [ph[0], ph[2], ph[3]] + ph[5:])

    def test_troisieme_version_ordre_et_images(self):
        ph = ["Une ville romaine disparaît sous les cendres du Vésuve.", "En 80 av. J.-C., le général Sulla crée Pompéi avec 2 000 vétérans.",
              "Le 24 octobre 79, le Vésuve explose, projetant une colonne de trente kilomètres.",
              "Sauf que Plinius le Jeune décrit une nuée en forme d’aiguille.",
              "Sauf que cette couche conserve chaque maison comme un tableau figé.",
              "Aujourd'hui, le site accueille plus de deux millions de visiteurs chaque année.",
              "La ville aurait été fondée bien avant le VIe siècle, probablement au VIIIe siècle av. J.-C., par des colons osques et grecs.",
              "En 1763, une inscription de la porte indique l’emplacement exact.", "Et toi ?"]
        s = dict(titre="Pompéi : l’éruption qui fige le temps", format="histoire", phrases=[dict(ecrit=t, voix=t) for t in ph])
        s["phrases"][5]["ajout"] = s["phrases"][6]["ajout"] = True
        chronologie.remettre_dans_l_ordre(s, lambda *a: None)
        self.assertEqual([p["ecrit"] for p in s["phrases"]], [ph[k] for k in (0, 6, 1, 2, 3, 4, 7, 5, 8)])
        c = spectacle.choisir(dict(style="histoire", scenes=[dict(type="carte", espace="espace")]), s)
        self.assertNotIn("ville", [x["style"] for x in c.values()])        # après l'éruption, la ville ne pousse plus
        from robot import plans_histoire
        self.assertNotIn("Sauf", " ".join([plans_histoire.sujet(ph[3]), *plans_histoire.acteurs(ph[3], "", None)]))
        principal.noms_accentues(s)
        self.assertIn("Pline le Jeune", s["phrases"][4]["ecrit"])
        self.assertEqual(nombres.en_chiffres("Trois mille âmes meurent sous deux mètres huit de cendres."), "3 000 âmes meurent sous 2,8 mètres de cendres.")
        self.assertEqual([f["etiquette"] for f in H.sans_doublon_de_nom([dict(etiquette="SAINT-EMPIRE ROMAIN") for _ in range(2)], [])],
                         ["SAINT-EMPIRE ROMAIN", ""])

    def test_derniere_reecriture_relue(self):
        """100/100 le 24/12 : le texte réécrit au dernier tour gardait le tampon « vérifié » de la version d'avant."""
        texte = lambda mot: dict(format="histoire", phrases=[dict(ecrit=f"{mot} {k} avance vers la ville.", voix="x") for k in range(9)])  # noqa: E731
        faute = [dict(phrase=2, type="faux", explication="contraire aux sources", piste="")]
        note = dict(note=9)

        def essai(avis):
            avis = list(avis)
            with mock.patch.object(recit, "_dates"), mock.patch("robot.chronologie.problemes", return_value=[]), \
                    mock.patch.object(recit, "examiner", side_effect=lambda *a: avis.pop(0)), \
                    mock.patch.object(recit.ia, "demander_json", return_value=(texte("Le nouveau chef"), "groq:g")):
                return recit.ameliorer(texte("Le chef"), {"titre": "x"}, [], "histoire", lambda *a: None, tours=1)
        s = essai([("g:a", faute, note), ("g:b", [], note)])
        self.assertIn("nouveau", s["phrases"][2]["ecrit"])
        self.assertTrue(s["verifie"] and recit.complet(s))
        s = essai([("g:a", faute, note), (None, [], None)])                # personne pour la relire : jamais « vérifiée »
        self.assertFalse(s["verifie"] or recit.complet(s))
        s = essai([("g:a", faute, note), ("g:b", faute + faute, note)])    # pire que la version d'avant
        self.assertNotIn("nouveau", s["phrases"][2]["ecrit"])
        self.assertEqual(s["_fautes"][0]["texte"], s["phrases"][2]["ecrit"])
        with mock.patch("robot.protection.confirmer", return_value=True):
            principal.retirer_les_fausses(s, [], lambda *a: None)
        self.assertEqual(len(s["phrases"]), 8)

    def test_fautes_restantes_montrees(self):
        s = script()
        s["_fautes"] = [dict(phrase=2, type="faux", explication="contraire aux sources", texte=TEXTE[2]),
                        dict(phrase=3, type="faux", explication="x", texte="phrase retirée depuis")]
        principal.fautes_restantes(s, lambda *a: None)
        self.assertEqual(s["_avis_texte"], ["écran 3 : le relecteur doute encore (faux) — contraire aux sources"])

    def test_un_seul_nom(self):
        s = script()
        principal.noms_accentues(s, [dict(media="Wikipédia", titre="Pompéi"), dict(media="Wikipedia (en)", titre="Pompeii")])
        self.assertNotIn("Pompei", s["titre"] + " ".join(p["ecrit"] + p["voix"] for p in s["phrases"]))


if __name__ == "__main__":
    unittest.main()
