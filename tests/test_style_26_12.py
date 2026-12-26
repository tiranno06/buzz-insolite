"""(26/12) Dix améliorations, vérifiées sur les vrais textes des 5 vidéos : textes sous les boutons, couverture, point final, textes finis,
nombres qui se contredisent, vidéos qui se ressemblent, mots savants, idée redite, vitesse de la voix, relief du son."""
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from robot import affichage, chevauchements as CH, couverture, faits, regles, sons, style_recit as SR, voix

TERRE = """Et si la Terre arrêtait de tourner ?
À l'équateur, le sol file à près de 1 670 km/h, et tu ne sens rien.
En moins d’une seconde, la force centrifuge disparaît, donc la gravité effective augmente d’environ 0,034 m/s² aux anciens équateurs.
Sans la force de rotation, la déviation des flux d'air générée par l'effet Coriolis cesserait immédiatement.
Les masses d'air ne subiraient plus cette déviation inertielle caractéristique de la rotation.
Après quelques minutes, l’atmosphère cesse d’être déviée, les vents cycloniques s’éteignent et l’air se répartit uniformément.
Sous l'effet de la plasticité terrestre, la planète s'ajusterait lentement pour retrouver une forme presque sphérique.
Sur plusieurs siècles, la Terre redevient presque sphérique : le renflement équatorial de 21 km s’efface progressivement.
Penses-tu que l’humanité pourrait s’adapter ? Dis-le en commentaire !""".split("\n")
LUNE = """Et si la Lune disparaissait d'un coup ?
Sans elle, les marées océaniques diminueraient fortement et l'axe terrestre perdrait son stabilisateur.
En quelques secondes, l'obscurité nocturne deviendrait bien plus profonde sans son reflet lumineux.
L'attraction gravitationnelle lunaire s'éteindrait instantanément, coupant net la principale force des marées.
Dès les jours suivants, le Soleil générerait seul de faibles marées réduites à environ 40 % de leur amplitude.
Sans le freinage principal de la Lune, le ralentissement de la rotation terrestre s'atténuerait fortement.
Au fil des siècles, la durée de nos journées n'augmenterait presque plus.
Sur des millions d'années, l'inclinaison de l'axe terrestre de 23,44° commencerait à dériver lentement.
Cette instabilité géante de l'axe terrestre déréglerait le rythme habituel des saisons sur notre planète.
Penses-tu qu'on pourrait survivre ? Dis-le en commentaire !""".split("\n")
CANNES = """L'armée la plus nombreuse tombe dans un piège mortel.
Et tout commence par la traversée audacieuse des Alpes.
En 218 av. J.-C., Hannibal écrase les Romains à la Trébie.
En 217 av. J.-C., il piège une seconde armée au lac Trasimène.
Le 2 août 216 av. J.-C., les Romains déploient environ 86 000 hommes à Cannes.
Mais Hannibal prépare une double enveloppe qui va renverser le cours.
Sauf que la cavalerie carthaginoise frappe les flancs, écrasant la résistance.
En quelques heures, près de 70 000 légionnaires périssent, un carnage sans précédent.
Pourtant Rome panique, consulte les Livres sibyllins et sacrifie des victimes.
Alors les Romains réforment leurs légions.
Alors Scipion l'Africain bat Carthage à Zama, clôturant la guerre.
La stratégie de Cannes est-elle toujours pertinente aujourd’hui ?""".split("\n")


def script(textes, format_, **plus):
    return dict(format=format_, phrases=[dict(ecrit=t) for t in textes], **plus)


class Style(unittest.TestCase):
    def codes(self, s):
        return {(p["phrase"], p["code"]) for p in SR.problemes(s, [])}

    def test_le_moule_est_vu(self):
        self.assertIn((1, "moule"), self.codes(script(CANNES, "histoire", titre="Cannes")))
        self.assertIn((None, "chevilles"), self.codes(script(CANNES, "histoire", titre="Cannes")))

    def test_jamais_bloquant(self):
        for t, f in ((TERRE, "et_si"), (CANNES, "histoire")):
            self.assertFalse([p for p in SR.problemes(script(t, f, titre="x")) if p["grave"]])

    def test_facons_differentes_d_une_video_a_l_autre(self):
        vues = []
        for k in range(6):
            vues.insert(0, dict(facon=SR.choisir_facon(dict(id=f"histoire-{k}"), vues)))
        self.assertEqual(len({v["facon"] for v in vues}), 6)
        self.assertEqual(SR.choisir_facon(dict(id="a"), []), SR.choisir_facon(dict(id="a"), []))

    def test_la_consigne_n_impose_plus_le_moule(self):
        from robot import recit
        self.assertNotIn("Et tout commence par", recit.CONSIGNE_HISTOIRE)

    def test_mots_savants(self):
        c = self.codes(script(TERRE, "et_si", titre=TERRE[0]))
        for i in (2, 4, 6, 7):
            self.assertIn((i, "difficile"), c)
        for simple in (CANNES[2], CANNES[7], LUNE[6], TERRE[1]):
            self.assertEqual(SR.difficile(simple, "histoire"), "", simple)

    def test_idee_redite(self):
        self.assertEqual({i for i, _, _ in SR.idees_redites(script(TERRE, "et_si", titre=TERRE[0]))}, {4, 5, 7})
        self.assertEqual(SR.idees_redites(script(LUNE, "et_si", titre=LUNE[0])), [])
        self.assertEqual(SR.idees_redites(script(CANNES, "histoire", titre="Cannes")), [])

    def test_idee_redite_remplacee_ou_retiree(self):
        s = script(TERRE[:-1] + ["Le jour durerait une année entière.", "Le Soleil resterait fixe dans le ciel.", "La nuit durerait six mois.",
                                 "Les océans glisseraient vers les pôles."] + TERRE[-1:], "et_si", titre=TERRE[0])
        s["_dossier"] = dict(faits=[dict(n=1, fait="Le champ magnétique protège les êtres vivants.", preuve="x", contexte="", annee=None, lieu="", importance=8)])
        with mock.patch("robot.protection.confirmer", return_value=True):
            SR.sans_redite(s, [], lambda *a: None)
        self.assertEqual(SR.idees_redites(s), [])
        self.assertIn("Le champ magnétique protège les êtres vivants.", [p["ecrit"] for p in s["phrases"]])

    def test_simplifier_n_invente_rien(self):
        s = script(TERRE, "et_si", titre=TERRE[0])
        rep = {"phrases": [{"n": 2, "ecrit": "En un instant, ton corps pèserait un tout petit peu plus lourd à l'équateur."},
                           {"n": 4, "ecrit": "Les vents fileraient tout droit à 300 km/h."},               # chiffre inventé
                           {"n": 7, "ecrit": "La bosse de l'équateur s'effacerait peu à peu."}]}            # 21 km perdus
        self.assertEqual(SR.simplifier(s, lambda *a: None, lambda *a, **k: (rep, "x:y")), 1)
        self.assertIn("ton corps pèserait", s["phrases"][2]["ecrit"])
        self.assertEqual(s["phrases"][4]["ecrit"], TERRE[4])

    def test_cheville_repetee_retiree(self):
        s = script(CANNES, "histoire", titre="Cannes")
        SR.alleger(s, lambda *a: None)
        self.assertEqual(s["phrases"][9]["ecrit"], CANNES[9])
        self.assertTrue(s["phrases"][10]["ecrit"].startswith("Scipion l'Africain bat"))


class Nombres(unittest.TestCase):
    F = [dict(fait="Seuls 35 hommes parviennent à boucler le tour du monde.", annee=1522, importance=6),
         dict(fait="Dix-huit survivants rentrent à Séville.", annee=1522, importance=4),
         dict(fait="18 survivants rentrent à Séville avec la Victoria.", annee=1522, importance=9),
         dict(fait="237 hommes quittent Séville.", annee=1519, importance=8)]

    def test_un_seul_nombre_de_survivants(self):
        def en_panne(*a, **k):
            raise RuntimeError("aucune IA")
        g = faits.accorder([self.F[0], self.F[2], self.F[3]], lambda *a: None, en_panne)
        self.assertEqual([f["fait"] for f in g], [self.F[2]["fait"], self.F[3]["fait"]])

    def test_l_ia_peut_dire_que_ca_va(self):
        g = faits.accorder([self.F[0], self.F[2]], lambda *a: None, lambda *a, **k: ({"paires": [{"n": 0, "contradiction": False}]}, "x"))
        self.assertEqual(len(g), 2)

    def test_deux_batailles_deux_bilans(self):
        self.assertEqual(faits.desaccords([dict(fait="30 000 soldats sont tués à la Trébie.", annee=-218),
                                           dict(fait="70 000 légionnaires meurent à Cannes.", annee=-216)]), [])


class Couverture(unittest.TestCase):
    def test_vraies_videos(self):
        def c(**k):
            return couverture.titre_couverture(k)
        self.assertEqual(c(accroche="POMPÉI : LE JOUR OÙ TOUT", titre="Pompéi : le jour où tout bascule", format="histoire"), "Pompéi : le jour où tout bascule")
        self.assertEqual(c(accroche=LUNE[1], titre=LUNE[0], format="et_si"), LUNE[0])
        self.assertEqual(c(accroche="CINQ NAVIRES PARTENT, UN SEUL REVIENT", titre="Le premier tour du monde de Magellan", format="histoire"),
                         "CINQ NAVIRES PARTENT, UN SEUL REVIENT")
        self.assertEqual(regles.accroche_de_secours("Pompéi : le jour où tout bascule"), "POMPÉI : LE JOUR OÙ TOUT BASCULE")


class TextesFinis(unittest.TestCase):
    def test_finir(self):
        for t, voulu in (("prépare une double enveloppe qui va", "prépare une double enveloppe"), ("Plus rien ne la freine", "Plus rien ne la freine"),
                         ("Il y en a", "Il y en a"), ("s'éteindrait instantanément", "s'éteindrait instantanément"), ("bat Carthage à", "bat Carthage")):
            self.assertEqual(affichage.finir(t), voulu)

    def test_bouts_de_phrase(self):
        for cle, t, voulu in (("texte", "Création d'immenses", ""), ("sous", "de fusionner", ""), ("sous", "de 21 km s’efface progressivement", ""),
                              ("role", "fonde un empire plus grand", "fonde un empire plus grand"), ("texte", "La plus grande", "La plus grande"),
                              ("texte", "C'est le premier", "C'est le premier"), ("sous", "de la masse terrestre", "de la masse terrestre"),
                              ("role", "rêve de conquérir le monde", "rêve de conquérir le monde"), ("nom", "Louis le", "Louis le"),
                              ("sous", "varie à très long", "")):
            self.assertEqual(affichage._texte(cle, t), voulu, t)

    def test_storyboard(self):
        sb = dict(scenes=[dict(type="calque", planches=[dict(forme="personne", nom="Hannibal", role="prépare une double enveloppe qui va")])])
        affichage.nettoyer(sb, lambda *a: None)
        self.assertEqual(sb["scenes"][0]["planches"][0]["role"], "prépare une double enveloppe")


class Boutons(unittest.TestCase):
    def sb(self):
        return dict(duree=20, scenes=[dict(type="explication", debut=10.0, fin=16.0, planches=[dict(forme="mot", debut=2.0, fin=6.0)])])

    def test_planche_resserree(self):
        sb = self.sb()
        rel = [dict(t=15.0, boites=[dict(t="GRAVITATIONNELLE", x1=150, x2=960, y1=800, y2=900, p=1)])]
        self.assertEqual(CH.resserrer(sb, rel), 1)
        r = sb["scenes"][0]["planches"][0]["serre"]
        droite, gauche = 540 + r["k"] * (960 - 540) + r["dx"], 540 + r["k"] * (150 - 540) + r["dx"]
        self.assertLessEqual(droite, CH.ZONE_BOUTONS[0] + 1)
        self.assertGreaterEqual(gauche, 40)

    def test_rien_si_tout_va_bien(self):
        sb = self.sb()
        self.assertEqual(CH.resserrer(sb, [dict(t=15.0, boites=[dict(t="LUNE", x1=300, x2=780, y1=800, y2=900, p=1)])]), 0)
        self.assertEqual(CH.resserrer(sb, [dict(t=15.0, boites=[dict(t="ROME", x1=850, x2=990, y1=800, y2=900)])]), 0)     # carte, pas planche
        self.assertNotIn("serre", sb["scenes"][0]["planches"][0])


class Son(unittest.TestCase):
    def test_vitesse_egalisee(self):
        k, voulu = voix.facteurs_de_debit([6, 6.1, 5.9, 6, 4.8, 7.8, 0])
        self.assertEqual(k[:4] + k[6:], [1.0] * 5)
        self.assertGreater(k[4], 1.1)
        self.assertLess(k[5], 0.9)
        self.assertEqual(voix.facteurs_de_debit([6, 9])[0], [1.0, 1.0])          # trop peu de phrases pour savoir
        self.assertLess(voix.facteurs_de_debit([9], 6)[0][0], 1)                 # une phrase refaite seule suit la vidéo

    def test_les_mots_suivent_la_voix(self):
        with tempfile.TemporaryDirectory() as d:
            ph = []
            for i, t in enumerate([2.0] * 8 + [3.2]):
                f = os.path.join(d, f"{i}.wav")
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=300:r=44100:d={t}", "-c:a", "pcm_s16le", f], check=True)
                ph.append(dict(son=f, ecrit="Les rues de la ville romaine sont pleines de marchands", duree=t, mots=[("Les", 0.0, 0.2), ("marchands", t - 0.4, t)]))
            self.assertEqual(voix.regler_debit(ph, lambda *a: None, os.path.join(d, "m")), 1)
            self.assertLess(ph[8]["duree"], 2.8)
            self.assertAlmostEqual(ph[8]["mots"][1][2], ph[8]["duree"], delta=0.03)
            self.assertTrue(os.path.exists(os.path.join(d, "m", "debit.txt")))

    def test_moment_fort(self):
        ph = [dict(ecrit=t, duree=3.0) for t in CANNES]
        self.assertEqual(sons.moments_forts(ph), [7])
        sons.caler_pauses(ph, [])
        self.assertEqual(ph[6]["_pause"], sons.SILENCE_FORT)
        monte, appuie = sons._relief(ph, [i * 3.6 for i in range(len(ph))])
        self.assertIn("clip", monte)
        self.assertIn("clip", appuie)
        self.assertEqual(sons._relief([dict(ecrit="Le vent souffle.")] * 6, [0] * 6), ("", ""))


if __name__ == "__main__":
    unittest.main()
