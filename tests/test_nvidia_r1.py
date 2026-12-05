"""Vidéo Nvidia r1 (05/12) : phrase sur l'éclipse au milieu du sujet, 75/100 malgré un défaut grave, 3D figée 70 s.
Tests sans réseau ni IA."""
import importlib
import unittest


def _r(nom):
    """Le robot est chargé à l'intérieur des tests (comme test_coherence) : test_robot doit d'abord régler le dossier des
    données (ROBOT_DOCS), sinon l'essai complet écrit dans les vraies données du site."""
    return importlib.import_module(f"robot.{nom}")


def script_de(textes, objets=None, scenes=None):
    s = dict(phrases=[dict(ecrit=t, voix=t) for t in textes], titre="Nvidia devant le Sénat")
    if objets is not None:
        s["animation"] = dict(scenes=scenes or [dict(type="3d", phrases=[1], objets=objets, actions=[])])
    return s


class TestPasDeFragment(unittest.TestCase):
    def test_mois_abrege_ecrit_en_entier(self):
        s = script_de(["Huang a été convoqué en nov. 2025 par le Sénat.", "Et toi ?"])
        _r("coherence").mois_en_entier(s, lambda *_: None)
        self.assertIn("novembre 2025", s["phrases"][0]["ecrit"])

    def test_decouper_ne_laisse_pas_2025_seul(self):
        s = script_de(["Jensen Huang a témoigné devant le Sénat en nov. 2025.", "Les sénateurs l'ont interrogé longuement.", "Et toi ?"])
        _r("coherence").decouper(s, lambda *_: None)
        for p in s["phrases"]:
            self.assertFalse(_r("coherence").fragment(p["ecrit"]), p["ecrit"])

    def test_fragment(self):
        self.assertTrue(_r("coherence").fragment("2025."))
        self.assertFalse(_r("coherence").fragment("Huang répond aux sénateurs."))


class TestSimplificationValable(unittest.TestCase):
    ECLIPSE = ("Le 12 août 2026, une éclipse solaire totale sera visible en Espagne. La Lune cachera le Soleil. "
               "Des millions de personnes la regarderont.")

    def test_refuse_un_autre_sujet(self):
        self.assertFalse(_r("controle").simplification_valable("2025.", self.ECLIPSE))
        self.assertFalse(_r("controle").simplification_valable("Le PDG de Nvidia répond aux sénateurs américains.", self.ECLIPSE))

    def test_accepte_une_vraie_simplification(self):
        self.assertTrue(_r("controle").simplification_valable("Le PDG de Nvidia répond longuement aux questions des sénateurs américains.",
                                                        "Le PDG de Nvidia répond aux sénateurs."))


class TestHorsSujet(unittest.TestCase):
    ARTICLES = [dict(texte="Jensen Huang, PDG de Nvidia, a été entendu par le Sénat américain. La sénatrice Elizabeth Warren "
                           "l'accuse d'avoir vendu des puces à la Chine. Tim Scott, sénateur républicain, prévient Nvidia. "
                           "Les actions de Nvidia ont progressé en bourse après l'audition.")]

    def test_eclipse_reperee(self):
        ph = [dict(ecrit=t) for t in ("Jensen Huang face au Sénat.", "Elizabeth Warren accuse Nvidia de vendre des puces à la Chine.",
                                      "Le 12 août, une éclipse totale du Soleil sera visible depuis Madrid et Bilbao.", "Et toi ?")]
        self.assertEqual(_r("regles").hors_sujet(ph, self.ARTICLES), [2])

    def test_rien_sans_articles(self):
        ph = [dict(ecrit="Le 12 août, une éclipse totale du Soleil sera visible depuis Madrid.")]
        self.assertEqual(_r("regles").hors_sujet(ph, []), [])


class TestNoteAvecDefautGrave(unittest.TestCase):
    def test_grave_jamais_au_dessus_de_49(self):
        b = _r("controle").Bulletin()
        b.ouvrir("chef", "phrase hors sujet", gravite="grave")
        self.assertLessEqual(b.note(), 49)


class TestChaquePhraseJouee(unittest.TestCase):
    OBJETS = [dict(id="huang", type="personne", nom="Jensen Huang", role="PDG Nvidia"),
              dict(id="warren", type="personne", nom="Elizabeth Warren", role="sénatrice"),
              dict(id="scott", type="personne", nom="Tim Scott", role="sénateur")]
    TEXTES = ["Nvidia devant le Sénat.", "Jensen Huang entre dans la salle d'audience.",
              "Elizabeth Warren a accusé Nvidia de vendre des puces à la Chine.",
              "Brian Mast a qualifié la réponse de Huang de honteuse.",
              "Nvidia a créé deux postes pour surveiller les exportations.",
              "Tim Scott prévient : la sécurité nationale passe avant tout.", "Et toi, qu'en penses-tu ?"]

    def _jouer(self, scenes_en_plus=()):
        sc = dict(type="3d", phrases=[1], objets=[dict(o) for o in self.OBJETS], actions=[])
        s = script_de(self.TEXTES, objets=[], scenes=[sc, *scenes_en_plus])
        _r("mise_en_scene").jouer_chaque_phrase(s, lambda *_: None)
        return s, sc

    def test_la_personne_citee_parle(self):
        _, sc = self._jouer()
        parle = {a["phrase"]: a["objet"] for a in sc["actions"] if a["faire"] == "parler"}
        self.assertEqual(parle.get(2), "warren")
        self.assertEqual(parle.get(5), "scott")
        self.assertNotIn(3, parle)          # Brian Mast parle, pas Huang
        self.assertNotIn(4, parle)          # « Nvidia a créé » ne fait pas parler le PDG
        self.assertEqual(sc["suivis"]["2"], "warren")

    def test_noms_affiches_seulement_a_leur_phrase(self):
        _, sc = self._jouer()
        warren = next(r for r in sc["reperes"] if r["objet"] == "warren")
        self.assertEqual(warren["jusqu_a"], 3)

    def test_pictogramme_retire_pendant_la_parole(self):
        ico = dict(type="icone", phrases=[2], valeur="WARREN")
        self._jouer([ico])
        self.assertEqual(ico["type"], "suite")

    def test_physique_parler(self):
        self.assertTrue(_r("physique").PEUT["parler"]("personne"))
        self.assertFalse(_r("physique").PEUT["parler"]("voiture"))


if __name__ == "__main__":
    unittest.main()
