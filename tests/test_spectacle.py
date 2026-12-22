"""(22/12) Grandes scènes plein écran : une scène n'est posée que si la phrase la nomme, avec les vraies phrases des vidéos."""
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from robot import spectacle as S
from robot.realisateur import sons_histoire

FILE = os.path.join(os.path.dirname(__file__), "..", "robot", "rendu", "spectacle.js")
ROME = ["La république la plus puissante s'est sabordée de l'intérieur.", "Et cette cité détruite par les Gaulois va bâtir un empire géant.",
        "Le 18 juillet 390 av. J.-C., des guerriers gaulois écrasent l'armée romaine et incendient Rome.",
        "En 343 av. J.-C., les légions attaquent les Samnites pour conquérir l'Italie centrale.",
        "Dès 214 av. J.-C., Rome affronte Carthage et lance les guerres de Macédoine.",
        "Le 2 septembre 31 av. J.-C., son héritier Octave triomphe de Marc Antoine à Actium.",
        "En 69, une violente guerre civile oppose quatre empereurs successifs.",
        "Rome a-t-elle péri par ses ennemis ou par ses divisions ?"]
MONGOLS = ["Un orphelin de la steppe a bâti le plus grand empire.", "Ses conquêtes successives vont redessiner la carte de l'Eurasie.",
           "En 1206, Temüjin unifie les clans nomades et devient Gengis Khan.", "En 1219, Gengis Khan écrase l'armée du Khwarezm.",
           "En 1241, les armées mongoles déferlent en Europe.", "Cet empire a-t-il succombé à ses querelles ?"]


def histoire(titre, phrases):
    return S.choisir(dict(style="histoire", scenes=[dict(type="carte", espace="espace")]), dict(titre=titre, phrases=[dict(ecrit=p) for p in phrases]))


def et_si(titre, phrases):
    return S.choisir(dict(style="explication", scenes=[]), dict(titre=titre, phrases=[dict(ecrit=p) for p in phrases + ["Et toi ?"]]))


class ChoixHistoire(unittest.TestCase):
    def test_vraie_video_de_rome(self):
        c = histoire("De la bourgade à l'Empire romain", ROME)
        self.assertEqual(sorted(c), [2, 4])              # ni Actium (bataille navale), ni la guerre civile, ni la question
        self.assertEqual({x["style"] for x in c.values()}, {"bataille"})
        self.assertEqual(c[2]["boucliers"], "longs")
        self.assertTrue(c[2]["egales"])                  # le texte ne dit pas qui est le plus nombreux
        self.assertNotEqual(c[2]["plan"], c[4]["plan"])  # jamais deux fois la même caméra

    def test_jamais_de_fantassins_chez_les_cavaliers(self):
        self.assertEqual(histoire("La conquête de l'Empire mongol", MONGOLS), {})

    def test_encerclement_seulement_si_la_phrase_le_dit(self):
        ph = ["Une armée va disparaître en un jour.", "Rome est sûre de gagner.", "En 216 av. J.-C., Hannibal affronte les légions à Cannes.",
              "Ses ailes se referment et encerclent les Romains.", "Et toi ?"]
        c = histoire("La bataille de Cannes", ph)
        self.assertEqual([c[2]["phase"], c[3]["phase"]], ["face", "piege"])
        self.assertFalse(c[2].get("egales"))

    def test_pompei(self):
        ph = ["Une ville romaine va disparaître en une journée.", "Et personne ne se méfie de la montagne.", "En 79, Pompéi compte environ 11 000 habitants.",
              "Soudain, le Vésuve entre en éruption.", "Un nuage de cendres monte à plus de 30 kilomètres.", "Et toi ?"]
        c = histoire("Pompéi : le jour où tout bascule", ph)
        self.assertEqual([c[k]["phase"] for k in (1, 2, 3, 4)], ["calme", "calme", "explosion", "cendres"])
        self.assertFalse(any(x.get("sans_ville") for x in c.values()))

    def test_nombre_de_navires_dit(self):
        ph = ["Un seul navire va faire le tour du monde.", "Personne ne sait ce qui l'attend.", "En 1519, cinq navires quittent l'Espagne.",
              "L'océan Pacifique semble sans fin.", "En 1522, un seul navire rentre avec 18 survivants à bord.", "Et toi ?"]
        c = histoire("Le tour du monde de Magellan", ph)
        self.assertEqual([c[k]["navires"] for k in (0, 2, 3, 4)], [[1, 1], [5, 5], [5, 5], [5, 1]])
        vikings = histoire("Les Vikings", ["Ils arrivent par la mer.", "Personne ne les attend.", "En 793, leurs navires attaquent Lindisfarne.", "Ils traversent l'océan.", "Et toi ?"])
        self.assertEqual(vikings, {})                    # des trois-mâts en 793 : non

    def test_colisee_jamais_avant_80(self):
        ph = ["Un village va devenir la plus grande ville du monde.", "Tout commence sur une colline.", "En 509 av. J.-C., la ville grandit.",
              "En 110, Rome dépasse 1 million d'habitants.", "En 550, la cité se vide.", "Et toi ?"]
        c = histoire("Rome : la ville qui pousse", ph)
        self.assertFalse(c[2].get("colisee"))
        self.assertTrue(c[3]["colisee"])
        self.assertIn("abandon", c[4]["etat"])

    def test_anciennes_cartes_inchangees(self):
        self.assertEqual(S.choisir(dict(style="histoire", scenes=[dict(type="carte")]), dict(titre="Rome", phrases=[dict(ecrit=p) for p in ROME])), {})

    def test_duel_seulement_avec_deux_camps(self):
        deux, un = [[dict(couleur="rouge"), dict(couleur="bleu")]], [[dict(couleur="rouge")]]
        self.assertEqual(S.carte("Carthage contre Rome : les guerres puniques", deux), "duel")
        self.assertEqual(S.carte("Carthage contre Rome : les guerres puniques", un), "espace")
        self.assertEqual(S.carte("L'Empire ottoman", deux), "espace")


class ChoixEtSi(unittest.TestCase):
    def test_lune_qui_disparait(self):                   # vraie vidéo du 18/12
        c = et_si("Et si la Lune disparaissait d'un coup ?", [
            "Et si la Lune disparaissait d'un coup ?", "Aussitôt, la Terre perdrait son principal réflecteur nocturne et plongerait dans des nuits particulièrement sombres.",
            "L'attraction gravitationnelle exercée sur les océans s'arrêterait en une seconde.", "Dès les premières heures, les marées océaniques perdraient leur force motrice.",
            "Seules subsisteraient les marées causées par le Soleil.", "Notre planète deviendrait un monde plus rude."])
        self.assertEqual(sorted(c), [0, 1])
        self.assertEqual(c[0]["etat"]["absente"], [0, 1])

    def test_lune_dechiree_jamais_recollee(self):
        c = et_si("Et si la Lune se rapprochait ?", ["Et si la Lune se rapprochait ?", "Sous la limite de Roche, elle se déchirerait.", "Ses débris formeraient des anneaux.",
                                                  "Les marées deviendraient folles.", "La mer se calmerait.", "Le ciel changerait."])
        self.assertNotIn(3, c)
        self.assertEqual(c[1]["etat"]["dechire"], [0, 1])

    def test_descente(self):
        self.assertEqual(S.metres("Le fond est à 10 935 mètres."), 10935)
        self.assertEqual(S.metres("À 3,8 kilomètres repose le Titanic."), 3800)
        self.assertIsNone(S.metres("Plus de 1 000 km³ de cendres."))
        self.assertIsNone(S.metres("En 1912, le navire coule."))
        c = et_si("Et si on descendait au fond de l'océan ?", ["Et si on descendait au fond de l'océan ?", "À 200 mètres, la lumière disparaît presque.",
                                                            "À 3 800 mètres repose le Titanic.", "Le corps humain ne suivrait pas.", "Rien ne bouge."])
        self.assertEqual(c[2]["etat"]["profondeur"], [200, 3800])
        self.assertFalse(c[0].get("mesure"))             # aucun chiffre à l'écran tant que la voix n'en dit pas

    def test_supervolcan_garde_ses_schemas(self):        # ce n'est pas une montagne en cône
        self.assertEqual(et_si("Et si le supervolcan de Yellowstone se réveillait ?", ["Et si le supervolcan se réveillait ?", "Le volcan explose.", "Un nuage.", "Des cendres."]), {})

    def test_la_moitie_au_plus(self):
        ph = ["Et si le Soleil s'éteignait ?"] + [f"Le froid gagnerait la planète au jour {i}." for i in range(12)]
        self.assertLessEqual(len(et_si("Et si le Soleil s'éteignait ?", ph)), 7)


class Pose(unittest.TestCase):
    def sb(self):
        debuts = [i * 4.0 for i in range(len(ROME))]
        scenes = [dict(type="carte", espace="espace", histoire=True, debut=a, fin=a + 4, formes=[dict(couleur="rouge"), dict(couleur="bleu")]) for a in debuts]
        scenes.append(dict(type="calque", debut=8.0, fin=12.0, planches=[{}]))
        scenes.append(dict(type="question", debut=debuts[-1], fin=32.0))
        return dict(duree=32.0, scenes=scenes, chrono=[dict(a=4.0, heure="390"), dict(a=12.0, heure="343")]), debuts

    def poser(self, reglage=True):
        sb, debuts = self.sb()
        anim = dict(style="histoire", scenes=sb["scenes"])
        with mock.patch("robot.commun.reglages", return_value={"video": {"spectacle": reglage}}):
            S.appliquer(sb, anim, dict(titre="De la bourgade à l'Empire romain", phrases=[dict(ecrit=p) for p in ROME]), debuts, 32.0, lambda *_: None)
        return sb

    def test_scenes_posees(self):
        sb = self.poser()
        sp = [s for s in sb["scenes"] if s["type"] == "spectacle"]
        self.assertEqual([(s["style"], s["debut"], s["fin"]) for s in sp], [("temps", 5.2, 8.0), ("bataille", 8.0, 12.0), ("bataille", 16.0, 20.0)])
        self.assertEqual(sp[0]["arrivee"], -390)
        self.assertFalse([s for s in sb["scenes"] if s["type"] == "calque"])   # la planche cachée est retirée
        self.assertEqual(sb["chrono"][0]["a"], 8.0)      # jamais deux années à l'écran
        self.assertEqual(len(sp[1]["couleurs"]), 2)
        self.assertEqual([s["debut"] for s in sb["scenes"]], sorted(s["debut"] for s in sb["scenes"]))
        self.assertTrue(any(e["son"] == "tambours" for e in sons_histoire(sb)))

    def test_reglage_coupe(self):
        self.assertFalse([s for s in self.poser(False)["scenes"] if s["type"] == "spectacle"])


class Moteur(unittest.TestCase):
    def test_styles_connus_du_dessin(self):
        js = Path(FILE).read_text(encoding="utf-8")
        for st in ("bataille", "ville", "volcan", "ocean", "temps", "lune", "soleil", "descente"):
            self.assertIn(f"\n  {st}(t, d, sc)", js)
        self.assertFalse("Math.random" in js)             # l'image ne dépend que du temps
        self.assertNotIn("Date.now", js)

    def test_moteur_copie_pour_l_apercu(self):
        sh = (Path(__file__).parent.parent / "outils" / "copier_moteur.sh").read_text(encoding="utf-8")
        self.assertIn("spectacle.js", sh)
        self.assertIn("shaders.js", sh)

    def test_reglage_du_site(self):
        from robot import commande
        with mock.patch("robot.commande.ecrire") as e, mock.patch("robot.commande.journal", create=True), mock.patch("robot.commun.ecrire"):
            commande.appliquer_reglages({"video": {"carte_style": "espace", "spectacle": False}})
        R = json.loads(json.dumps(e.call_args[0][1]))
        self.assertEqual((R["video"]["carte_style"], R["video"]["spectacle"]), ("espace", False))


if __name__ == "__main__":
    unittest.main()
