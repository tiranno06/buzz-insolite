"""Les 5 vidéos du 16-17/12 (Rome, Lune, Yellowstone, Chute de Rome, Alexandre) analysées une à une : chaque défaut vu
devient une règle pour toutes les vidéos à venir. Sans réseau ni IA.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from robot import histoire as H  # noqa: E402
from robot import plans_histoire as P  # noqa: E402
from robot import explication as EX  # noqa: E402
from robot import coherence  # noqa: E402
from robot import texte_niche as T  # noqa: E402
from robot import couverture  # noqa: E402
from robot import recit  # noqa: E402
from robot import ia  # noqa: E402

RACINE = os.path.join(os.path.dirname(__file__), "..")

# vrai texte de la Chute de Rome (17/12)
CHUTE = ["Un empire s’étend sur trois continents avant de s’effondrer.",
         "Et tout commence avec un jeune empereur chassé.",
         "En 250, l’Empire endure de multiples guerres civiles sanglantes.",
         "En 306, Constantin le Grand réunit brièvement l’Empire romain.",
         "En 313, il proclame la tolérance officielle du christianisme.",
         "En 337, les impôts s’effondrent, les provinces se rebellent.",
         "En 350, les pirates désertent, les villas d’Armorique sont vides.",
         "En 376, les Goths franchissent le Danube, fuyant les Huns.",
         "En 395, Théodose meurt, l’Empire se divise en deux.",
         "En 405, des milliers de barbares traversent le Rhin, envahissent la Gaule.",
         "En 410, Alaric pille Rome, la ville pleure son sang.",
         "En 450, le petit âge glaciaire refroidit les récoltes, affaiblissant Rome.",
         "En 468, la bataille du cap Bon échoue, les Romains reculent.",
         "En 4 septembre 476, Odoacre dépose Romulus Augustule, renvoie les insignes.",
         "En 535, Justinien lance la reconquête, rêvant de restaurer l’Occident.",
         "La chute fut-elle brutale ou transformation lente ? Dis-le en commentaire !"]

# vrai texte d'Alexandre (17/12)
ALEXANDRE = ["Un adolescent macédonien conquiert l’Empire perse en onze ans.",
             "Et tout commence quand il hérite du trône de son père.",
             "En 356 av. J.-C., Alexandre naît à Pella, fils de Philippe.",
             "En été 336 av. J.-C., il succède à Philippe et devient roi.",
             "En 334 av. J.-C., il franchit l’Hellespont et bat les satrapes au Granique.",
             "En 333 av. J.-C., il défait Darius à Issos, ouvrant la Perse.",
             "En 332 av. J.-C., il siège Tyr, se rend en Égypte et devient pharaon.",
             "En 331 av. J.-C., il fonde Alexandrie, porte-feuille de la culture hellénistique.",
             "En 331 av. J.-C., il écrase Darius à Gaugamèles, conquérant tout l’empire perse.",
             "En 330 av. J.-C., il entre triomphalement à Babylone, puis brûle Persépolis.",
             "En 326 av. J.-C., il bat Porus à l’Hydaspe, mais ses troupes refusent d’avancer.",
             "En 324 av. J.-C., il célèbre les noces de Suse, mariant Grecs et Asiatiques.",
             "En 323 av. J.-C., il meurt à Babylone, laissant un empire sans successeur.",
             "En 322 av. J.-C., les diadoques s’affrontent, déchirant l’empire.",
             "Quel héritage cet empire fugace a-t-il laissé sur le monde ? Dis-le en commentaire !"]


def _script(phrases):
    return {"phrases": [{"ecrit": t} for t in phrases]}


def _noms(annee):
    """Frontières de test : l'empire romain jusqu'en 394, puis les deux moitiés et les royaumes barbares."""
    if annee < 395:
        return ["Roman Empire", "Sasanian Empire", "Huns"]
    if annee < 476:
        return ["Western Roman Empire", "Eastern Roman Empire", "Visigoths", "Vandals"]
    return ["Eastern Roman Empire", "Ostrogoths", "Visigoths", "Franks"]


class TestCarteJamaisPerimee(unittest.TestCase):
    """Chute de Rome : la carte de 380 restait à l'écran de 395 à 535 (l'empire ne rétrécissait jamais) ; carte de
    323 av. J.-C. dans un récit de 250 à 535."""

    def setUp(self):
        self.p = [mock.patch.object(H.F, "annee_proche", side_effect=lambda a: a),
                  mock.patch.object(H.F, "noms", side_effect=_noms)]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_carte_avancee_a_l_annee_dite(self):
        sujet = {"cles": ["Western Roman Empire", "Eastern Roman Empire", "Visigoth", "Vandal"]}
        cartes = [dict(phrases=[8, 9, 10, 11, 12, 13, 14], annee=380, carte=380, villes=[], fleches=[], etiquette="",
                       territoires=[dict(nom="Roman Empire", couleur="rouge", etiquette="Empire romain")])]
        out = H.pas_de_passe(cartes, _script(CHUTE), sujet, journal=lambda *a: None)
        annees = [c["annee"] for c in out]
        self.assertEqual(annees, [395, 405, 410, 450, 468, 476, 535])
        self.assertNotIn("Roman Empire", [t["nom"] for t in out[-1]["territoires"]])
        self.assertIn("Visigoths", [t["nom"] for t in out[-1]["territoires"]])
        self.assertEqual(sorted(k for c in out for k in c["phrases"]), [8, 9, 10, 11, 12, 13, 14])

    def test_carte_hors_periode(self):
        cartes = [dict(phrases=[1], annee=-323, carte=-323, villes=[], fleches=[], etiquette="", territoires=[]),
                  dict(phrases=[2], annee=250, carte=250, villes=[], fleches=[], etiquette="",
                       territoires=[dict(nom="Roman Empire", couleur="rouge", etiquette="")])]
        out = H.pas_de_passe(cartes, _script(CHUTE), {}, journal=lambda *a: None)
        self.assertEqual(out[0]["annee"], 250)

    def test_carte_juste_intacte(self):
        cartes = [dict(phrases=[2], annee=250, carte=250, villes=[], fleches=[], etiquette="x",
                       territoires=[dict(nom="Roman Empire", couleur="rouge", etiquette="")])]
        out = H.pas_de_passe(cartes, _script(CHUTE), {}, journal=lambda *a: None)
        self.assertEqual(out, cartes)

    def test_branchee(self):
        src = open(os.path.join(RACINE, "robot", "histoire.py"), encoding="utf-8").read()
        self.assertIn("cartes = pas_de_passe(cartes, script, sujet, journal)", src)


class TestQuiEstLeSujet(unittest.TestCase):
    """Alexandre : « il succède à Philippe » faisait de Philippe le chef, puis « il siège Tyr », « il meurt à Babylone »
    sur un médaillon PHILIPPE ; Rome : « AUGUSTE — couronne Octave du titre suprême »."""

    def test_saison_avant_la_date(self):
        self.assertEqual(P.sans_debut("En été 336 av. J.-C., il succède à Philippe et devient roi."),
                         "il succède à Philippe et devient roi.")
        self.assertEqual(P.sans_debut("Le 4 septembre 476, Odoacre dépose Romulus Augustule."),
                         "Odoacre dépose Romulus Augustule.")
        self.assertEqual(P.sujet("En 1206, le jeune Gengis Khan devient khan."), "Gengis Khan")

    def test_alexandre_jamais_philippe(self):
        n = len(ALEXANDRE)
        anim = {"scenes": [{"type": "carte", "phrases": [k]} for k in range(n)]}
        annees = [None, None] + [H.annees_dites(t)[0] if H.annees_dites(t) else None for t in ALEXANDRE[2:]]
        a = P.poser_planches(anim, _script(ALEXANDRE), annees, journal=lambda *x: None)
        noms = [pl.get("nom") for s in a["scenes"] if s["type"] == "calque" for pl in s["planches"] if pl.get("nom")]
        self.assertNotIn("Philippe", noms)

    def test_titre_recu_du_senat(self):
        ph = ["Une cité a conquis le monde.", "En 31 av. J.-C., Octave écrase la flotte de Marc Antoine à Actium.",
              "En 27 av. J.-C., le Sénat couronne Octave du titre suprême d'Auguste.", "Rien.", "Question ?"]
        anim = {"scenes": [{"type": "carte", "phrases": [k]} for k in range(len(ph))]}
        a = P.poser_planches(anim, _script(ph), [None, -31, -27, None, None], journal=lambda *x: None)
        pls = [pl for s in a["scenes"] if s["type"] == "calque" for pl in s["planches"] if pl["phrases"] == [2]]
        self.assertTrue(pls)
        self.assertEqual(pls[0]["nom"], "Octave")
        self.assertIn("Auguste", pls[0]["role"])


class TestPlanchesDHistoire(unittest.TestCase):
    def test_annee_seulement_si_dite(self):
        """Rome : « 272 AV. » sur la planche de Carthage (phrase sans date)."""
        pl = P.planche_de(5, "Puis les Romains rasent leur rivale Carthage et dominent le bassin occidental.", "siege", -272,
                          "", "Carthage")
        if pl:
            self.assertFalse(any("272" in str(c.get("grand")) for c in pl.get("cartes") or []))

    def test_legende_qui_commence_par_de(self):
        """« DE BRENNUS PILLENT », « DU CAP BON ÉCHOUE » : morceau coupé retiré."""
        pl = P.planche_de(12, "En 468, la bataille du cap Bon échoue, les Romains reculent.", "bataille", 468, "", "")
        if pl:
            for c in pl.get("cartes") or []:
                self.assertNotRegex(c.get("petit") or "", r"^(?:de|du|des)\b")

    def test_annee_entiere_sur_la_planche(self):
        js = open(os.path.join(RACINE, "robot", "rendu", "explication.js"), encoding="utf-8").read()
        self.assertIn('an = /J\\.-C/.test(g)', js)


class TestPlanchesEtSi(unittest.TestCase):
    def test_quand_jamais_un_minutage(self):
        """Yellowstone « 2.46 », Lune « 1.34 » : le minutage de la voix écrit à l'écran."""
        pl = {"forme": "contraste", "lignes": [{"quand": "", "quoi": "Plans d'évacuation préparés", "ok": True},
                                                {"quand": "", "quoi": "Aucune alerte n'est prévue", "ok": False}]}
        mots = [{"m": w, "d": 0.3 * i} for i, w in enumerate("Si les signes augmentaient les autorités prépareraient des plans "
                                                            "d’évacuation mais aucune alerte n’est prévue".split())]
        EX.caler(pl, mots, 7.0)
        self.assertTrue(all(not isinstance(l["quand"], float) for l in pl["lignes"]))
        pl = {"forme": "chronologie", "etapes": [{"quand": "Semaines", "quoi": "dérive de l'axe"}]}
        EX.caler(pl, [{"m": "dérive", "d": 1.3}], 6.0)
        self.assertEqual(pl["etapes"][0]["quand"], "Semaines")

    def test_premier_element_tout_de_suite(self):
        pl = {"forme": "mot", "mots": ["CHAMBRE", "MAGMATIQUE"], "sous": "pourrait rompre la croûte"}
        mots = [{"m": w, "d": 0.4 * i} for i, w in enumerate("Un mois plus tard la chambre magmatique pourrait rompre la croûte".split())]
        EX.caler(pl, mots, 6.0)
        self.assertLessEqual(min(pl["a"].values()), EX.PREMIER_MAX)

    def test_mots_en_grand(self):
        """« SECONDE OCÉANIQUES », « MINUTES STATIONS », « ENVIRON MÈTRE », « RACCOURCIT SECONDES »."""
        cas = {"Une seconde plus tard, les marées océaniques s'effondrent presque instantanément.": ["marées", "océaniques"],
               "Quelques minutes après, les stations côtières enregistrent un marnage nul.": ["stations", "côtières"],
               "Un mois plus tard, la chambre magmatique pourrait rompre la croûte.": ["chambre", "magmatique"]}
        for t, attendu in cas.items():
            self.assertEqual(EX.planche_mot(t)["mots"], attendu, t)
        for t in ("Au bout d'un mois, la durée du jour se raccourcit de quelques secondes.",
                  "Dans un jour, le sol gonflerait d’environ un mètre, comme observé entre 1923 et 1985."):
            mots = {EX._plat(m) for m in EX.planche_mot(t)["mots"]}
            self.assertFalse(mots & EX.CREUX_MOT, t)
            self.assertFalse(mots & {"raccourcit", "gonflerait", "dans"}, t)

    def test_mots_de_l_ia_cote_a_cote(self):
        self.assertTrue(EX._cote_a_cote(["CHAMBRE", "MAGMATIQUE"], "la chambre magmatique pourrait rompre"))
        self.assertFalse(EX._cote_a_cote(["SECONDE", "OCÉANIQUES"], "Une seconde plus tard, les marées océaniques"))

    def test_chiffre_entier(self):
        js = open(os.path.join(RACINE, "robot", "rendu", "motion.js"), encoding="utf-8").read()
        self.assertIn("(?:[\\s\\u00a0\\u202f]\\d{3})*", js)              # « 1 000 km³ », jamais « 1 / 000 KM³ »


class TestQuestionEtSi(unittest.TestCase):
    def test_question_du_format(self):
        """Lune 49/100, Yellowstone 15/100 : « Et si… ? » comptée comme 2e question."""
        t = ["Et si la Lune disparaissait d'un coup ?", "Les marées s'effondrent.", "Et toi, qu'en penses-tu ?"]
        self.assertEqual(coherence.questions_au_public(t), [2])
        self.assertTrue(coherence.questions_ok(t))
        self.assertFalse(coherence.questions_ok(["Accroche.", "Une question au milieu ?", "Et toi ?"]))


class TestTexteNiche(unittest.TestCase):
    def test_tutoiement(self):
        self.assertEqual(T.tutoyer("Pensez-vous que le monde pourrait survivre ?"), "Penses-tu que le monde pourrait survivre ?")
        self.assertEqual(T.tutoyer("Imaginez une Terre sans marées…"), "Imagine une Terre sans marées…")
        self.assertEqual(T.tutoyer("Saviez-vous que vous pourriez le voir ?"), "Savais-tu que tu pourrais le voir ?")
        self.assertEqual(T.tutoyer("Elle dit « merci pour votre soutien »."), "Elle dit « merci pour votre soutien ».")

    def test_attribution_vague(self):
        self.assertEqual(T.sans_attribution_vague("Les étés raccourcissent, selon les scientifiques."), "Les étés raccourcissent.")
        self.assertEqual(T.sans_attribution_vague("Le jour raccourcit, d'après les modèles de Newton."), "Le jour raccourcit.")
        self.assertEqual(T.sans_attribution_vague("La pression monte, selon l'USGS."), "La pression monte, selon l'USGS.")

    def test_date_complete(self):
        self.assertEqual(T.date_avec_le("En 4 septembre 476, Odoacre dépose Romulus."), "Le 4 septembre 476, Odoacre dépose Romulus.")
        self.assertEqual(T.date_avec_le("En 476, Odoacre dépose Romulus."), "En 476, Odoacre dépose Romulus.")

    def test_description(self):
        d = ("Imagine le supervolcan de Yellowstone. Cette vidéo explore les scénarios. Le tout en motion-design, en 70-85 "
             "secondes, pour comprendre les risques.")
        self.assertEqual(T.description_propre(d), "Imagine le supervolcan de Yellowstone.")

    def test_monotone(self):
        self.assertGreater(T.debut_monotone(CHUTE), 0)
        self.assertEqual(T.debut_monotone(["Accroche.", "Puis ceci.", "En 1206, cela.", "Ensuite ça.", "Question ?"]), 0)

    def test_nettoyer_le_script(self):
        s = {"phrases": [{"ecrit": "Et si le supervolcan se réveillait ?"},
                         {"ecrit": "Après un an, les récoltes chuteraient, selon les scientifiques.", "voix": "x"},
                         {"ecrit": "Pensez-vous que le monde survivrait ? Dis-le en commentaire !"}],
             "question": "Pensez-vous que le monde survivrait ?", "accroche": "Imaginez une Terre sans marées",
             "description": "Imaginez le volcan. Le tout en motion-design, en 70-85 secondes."}
        T.nettoyer(s, journal=lambda *a: None)
        self.assertEqual(s["phrases"][1]["ecrit"], "Après un an, les récoltes chuteraient.")
        self.assertNotIn("voix", s["phrases"][1])
        self.assertTrue(s["question"].startswith("Penses-tu"))
        self.assertTrue(s["accroche"].startswith("Imagine "))
        self.assertEqual(s["description"], "Imagine le volcan.")

    def test_branche(self):
        src = open(os.path.join(RACINE, "robot", "principal.py"), encoding="utf-8").read()
        self.assertIn("texte_niche.nettoyer(script, journal)", src)


class TestFaitsToujoursVerifies(unittest.TestCase):
    """Lune, Alexandre, Chute : « vérification des faits impossible » puis « récit juste et agréable »."""

    def test_non_verifie(self):
        s = {"format": "et_si", "phrases": [{"ecrit": "Et si la Lune disparaissait ?"}, {"ecrit": "Les marées baissent."},
                                             {"ecrit": "Et toi ?"}]}
        with mock.patch.object(ia, "demander_json", side_effect=ia.AucuneIA("rien")), \
                mock.patch.object(recit, "_dates", lambda *a, **k: None):
            out = recit.ameliorer(s, {"titre": "Lune"}, [], "et_si", journal=lambda *a: None, tours=1)
        self.assertIs(out.get("verifie"), False)

    def test_verifie(self):
        s = {"format": "et_si", "phrases": [{"ecrit": "Et si la Lune disparaissait ?"}, {"ecrit": "Les marées baissent."},
                                             {"ecrit": "Et toi ?"}]}

        def rep(consigne, *a, **k):
            return ({"problemes": []}, "groq:x") if "VÉRIFICATEUR" in consigne else ({"note": 9}, "gemini:y")
        with mock.patch.object(ia, "demander_json", side_effect=rep), mock.patch.object(recit, "_dates", lambda *a, **k: None):
            out = recit.ameliorer(s, {"titre": "Lune"}, [], "et_si", journal=lambda *a: None, tours=1)
        self.assertIs(out.get("verifie"), True)

    def test_consignes(self):
        self.assertIn("JAMAIS « selon les scientifiques »", recit.CONSIGNE_ET_SI)
        self.assertIn("12 à 14 phrases", recit.CONSIGNE_ET_SI)
        self.assertIn('"invente"', recit.CONSIGNE_RELIRE)
        self.assertIn("Le 4 septembre 476", recit.CONSIGNE_HISTOIRE)


class TestCouvertureEtSi(unittest.TestCase):
    def test_planche_qui_dessine(self):
        sb = {"scenes": [{"type": "explication", "debut": 0, "fin": 30, "planches": [
            {"forme": "objet", "emoji": "🌋", "debut": 0, "fin": 3},
            {"forme": "mot", "mots": ["SECONDE"], "debut": 3, "fin": 8},
            {"forme": "chiffres", "debut": 8, "fin": 14}]}]}
        t = couverture.instant_fort(sb)
        self.assertTrue(8 <= t <= 14, t)


if __name__ == "__main__":
    unittest.main()
