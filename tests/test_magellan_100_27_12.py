"""(27/12) 2e Magellan : 100/100, mais « flotte quitte Sanlúcar », Tenerife raconté après décembre, ni détroit ni Pacifique, 18 puis 35
survivants, et un texte relu par l'IA qui l'avait écrit. Chaque défaut avec ses vraies phrases."""
import unittest
from unittest import mock

from robot import chronologie as C, faits as F, ia, recit, voix


def muet(*_):
    pass


DOSSIER = dict(chronologie=[dict(quand="10 août 1519", fait="Départ de la flotte de Séville."), dict(quand="21 octobre 1520", fait="Découverte du détroit de Magellan."),
                            dict(quand="27 avril 1521", fait="Mort de Magellan aux Philippines."), dict(quand="6 septembre 1522", fait="Retour du Victoria à Séville.")],
               points=[dict(fait="Magellan trouve le passage entre l'Atlantique et le Pacifique.", importance=9)])
SUJET = "Magellan : le premier tour du monde"


def fait(n, annee, texte, importance=7):
    return dict(n=n, annee=annee, fait=texte, preuve=texte, contexte=texte, importance=importance, lieu="", page="")


FAITS = [fait(1, 1519, "L'expédition de Magellan quitte Sanlúcar de Barrameda le 20 septembre 1519.", 8),
         fait(2, 1521, "Fernand de Magellan meurt au combat sur l'île de Mactan en avril 1521.", 8),
         fait(3, 1522, "Juan Sebastián Elcano ramène le navire Victoria en Espagne le 6 septembre 1522.", 8)]
DETROIT = fait(4, 1520, "La flotte découvre le détroit de Magellan le 21 octobre 1520.")
TEXTE = ["Deux cent trente-sept hommes partent, seuls dix-huit reviennent.", "Le 20 septembre 1519, la flotte quitte Sanlúcar avec cinq navires.",
         "Le 31 mars 1520, ils trouvent refuge au port de San Julián.", "Mais en avril 1521, Magellan meurt au combat sur l’île de Mactan.",
         "En 1522, seuls 18 hommes reviennent à bord de la Victoria.", "Et toi, serais-tu parti ?"]


def script(faits_, textes=TEXTE):
    return dict(format="histoire", titre=SUJET, _dossier=dict(DOSSIER, faits=[dict(f) for f in faits_]), phrases=[dict(ecrit=t, voix=t) for t in textes])


class TestRelecture(unittest.TestCase):
    def _demande(self, libres, auteur):
        def modeles(f, vision=False):
            return libres.get(f, ())
        vus = []

        def demander(consigne, texte, exclure=(), **_):
            for f, ms in libres.items():
                for m in ms:
                    if f not in exclure and f"{f}:{m}" not in exclure:
                        vus.append(f"{f}:{m}")
                        return dict(problemes=[], note=8, remarques=[]), f"{f}:{m}"
            raise ia.AucuneIA("saturées")
        s = dict(script(FAITS), _recit=dict(auteur=auteur))
        with mock.patch.object(ia, "modeles", modeles), mock.patch.object(ia, "disponibles", lambda: list(libres)), mock.patch.object(ia, "demander_json", demander):
            return recit.examiner(s, [], muet), vus

    def test_l_auteur_ne_se_relit_jamais(self):
        (qui, _, _), vus = self._demande({"groq": ("openai/gpt-oss-120b",), "sambanova": ("gpt-oss-120b",)}, "groq:openai/gpt-oss-120b")
        self.assertIsNone(qui)                       # → recit.complet est faux : la création attend une IA libre
        self.assertEqual(vus, [])

    def test_un_autre_modele_convient(self):
        (qui, _, _), _ = self._demande({"groq": ("openai/gpt-oss-120b", "qwen/qwen3-32b")}, "groq:openai/gpt-oss-120b")
        self.assertEqual(qui, "groq:qwen/qwen3-32b")


class TestEtapes(unittest.TestCase):
    def test_etape_sans_fait(self):
        manque = F.marquer_les_etapes([dict(f) for f in FAITS], DOSSIER, SUJET)
        self.assertEqual(manque[0], (1520, "Découverte du détroit de Magellan."))
        self.assertEqual(F.marquer_les_etapes([dict(f) for f in FAITS + [DETROIT]], dict(DOSSIER, points=[]), SUJET), [])

    def test_etape_oubliee_ajoutee_a_sa_date(self):
        L = [dict(f) for f in FAITS + [DETROIT]]
        F.marquer_les_etapes(L, DOSSIER, SUJET)
        s = script(L)
        self.assertEqual([f["n"] for f in F.etapes_absentes(s)], [4])
        self.assertIn("etape_absente", [p["code"] for p in _avec_minimum(s)])
        self.assertEqual(F.ajouter_les_etapes(s, lambda p: 50, 68, muet), 1)
        self.assertEqual([p["ecrit"] for p in s["phrases"]][3], DETROIT["fait"])
        self.assertEqual(F.etapes_absentes(s), [])
        self.assertEqual(F.ajouter_les_etapes(script(L), lambda p: 70, 68, muet), 0)

    def test_pas_six_fois_le_retour(self):
        L = [fait(i, 1522, f"Fait {i} du retour.", 9) for i in range(9)] + [fait(20 + i, 1500 + i, f"Autre {i}.", 5) for i in range(6)]
        pris = F.choisir(L, 11)
        self.assertEqual(sum(f["annee"] == 1522 for f in pris), 5)

    def test_etape_cherchee_dans_les_sources(self):
        art = [dict(titre="Magellan", texte="Le 21 octobre 1520, la flotte de Magellan découvre enfin l'entrée du détroit après des mois de recherche.")]
        self.assertIn("21 octobre 1520", F.passages_de([(1520, "Découverte du détroit de Magellan.")], art))

    def test_nombres_en_lettres(self):
        self.assertEqual(F._compte("Trente-cinq hommes parviennent à boucler le tour du monde."), {"survivants": 35})
        self.assertEqual(F._compte("Dix-huit survivants reviennent de l'expédition."), {"survivants": 18})
        self.assertEqual(F._compte("Cinq survivants rentrent."), {"survivants": 5})


def _avec_minimum(s):
    with mock.patch.object(F, "MINIMUM", 1):
        return F.problemes(s)


class TestTexte(unittest.TestCase):
    def test_annee_du_jour(self):
        page = "Finally they set sail on 20 September 1519 and left Spain. On 26 September, the fleet stopped at Tenerife in the Canary Islands."
        self.assertEqual(F.annee_du_jour("La flotte s'arrête à Tenerife le 26 septembre.", page, page), 1519)
        self.assertIsNone(F.annee_du_jour("La flotte s'arrête à Tenerife le 27 septembre.", page, page))
        self.assertIsNone(F.annee_du_jour("La flotte s'arrête à Tenerife.", page, page))

    def test_ordre_dans_la_meme_annee(self):
        s = dict(phrases=[dict(ecrit=t, annee=a) for t, a in (("Accroche.", None), ("En 1519, Charles accepte le projet.", 1519), ("Le 20 septembre 1519, la flotte part.", 1519),
                 ("Fin décembre 1519, ils voguent vers le sud.", 1519), ("Le 26 septembre, la flotte s'arrête à Tenerife.", 1519), ("Le 31 mars 1520, ils trouvent refuge.", 1520), ("Et toi ?", None))])
        C.remettre_dans_l_ordre(s, muet)
        self.assertEqual([p["ecrit"][:15] for p in s["phrases"]][1:5], ["En 1519, Charle", "Le 20 septembre", "Le 26 septembre", "Fin décembre 15"])

    def test_article_oublie(self):
        self.assertEqual(C.article_oublie("Le 20 septembre 1519, flotte quitte Sanlúcar avec cinq navires."), "Le 20 septembre 1519, la flotte quitte Sanlúcar avec cinq navires.")
        for juste in ("Le 20 septembre 1519, la flotte quitte Sanlúcar.", "En 1520, personne ne sait.", "En 1519, sept navires partent.",
                      "En 1505, commandant de la flotte, il part.", "En 390, Rome brûle.", "En 1519, il part."):
            self.assertEqual(C.article_oublie(juste), "", juste)

    def test_grand_nombre_en_un_seul_mot(self):
        self.assertEqual(voix.mots_affiches("vingt navires et 1 500 hommes, 237 marins."), ["vingt", "navires", "et", "1\u00a0500", "hommes,", "237", "marins."])
        self.assertEqual(voix.mots_affiches("En 1519 237 hommes"), ["En", "1519", "237", "hommes"])


if __name__ == "__main__":
    unittest.main()
