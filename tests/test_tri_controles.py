"""(22/12, n° 9) Contrôles triés en deux familles : FOND (fait faux, texte illisible, vidéo trop courte : la vidéo attend l'auteur)
et AVIS (présentation, contrôle qui s'est déjà trompé : signalé, ne bloque jamais). Fausses alertes réelles rejouées."""
import unittest
from unittest import mock

from robot import controle, defauts, regles


class TestTriDesControles(unittest.TestCase):
    def test_fausses_alertes_reelles_ne_bloquent_plus(self):
        # Yellowstone, Rome, Mongols, Chute de Rome (16 au 20/12) : vidéos justes marquées « à vérifier » par ces contrôles
        for code in ("sans_verbe", "evenement_double", "non_montre", "accroche_longue", "accroche_datee", "emoji_repete", "repetition"):
            self.assertFalse(regles.bloque({"regle": code}), code)

    def test_les_vraies_fautes_bloquent_toujours(self):
        for code in ("fait_contredit", "texte_non_verifie", "date_fausse", "annee_recule", "annee_affichee", "duree", "hors_sujet",
                     "phrase_absurde", "storyboard", "tutoiement", "question_finale"):
            self.assertTrue(regles.bloque({"regle": code}), code)

    def test_chaque_avis_est_un_controle_connu(self):
        connus = {c[0] for c in defauts.CATALOGUE} | {"non_montre", "ecran_fige", "mot_inconnu_titre", "accroche"}
        self.assertEqual(regles.AVIS - connus, set())

    def test_seuls_les_defauts_graves_mettent_a_verifier(self):
        B = controle.Bulletin()
        B.ouvrir("voix", "voix à écouter", 3, "moyen")
        r = B.resume()
        self.assertEqual(r["graves_restants"], 0)
        self.assertLess(r["note"], 100)                        # signalé : la note baisse, la vidéo n'est pas bloquée
        B.ouvrir("regles", "fait contredit par les sources", 4, "grave")
        r = B.resume()
        self.assertEqual(r["graves_restants"], 1)
        self.assertLess(r["note"], 50)

    def test_publication_forcee(self):
        v = dict(duree=70, description="x", hashtags=["#a", "#b", "#c"], url="https://x", texte=["Un fait.", "Et toi ?"],
                 regles_non_respectees=["hashtags incorrects : #x"])
        with mock.patch.object(controle, "lien_en_ligne", return_value=True):
            self.assertFalse([p for p in controle.avant_publication(v, {}, forcer=True) if "hashtag" in p])
            v["regles_non_respectees"] = ["écran 3 : fait contredit par les sources"]
            self.assertTrue([p for p in controle.avant_publication(v, {}, forcer=True) if "contredit" in p])


class TestStatistiques(unittest.TestCase):
    def test_refus_de_tiktok_ne_plante_pas(self):
        """(22/12) sans déguisement en navigateur, TikTok peut refuser : yt-dlp écrit « null » et la tâche plantait."""
        from robot import stats
        for sortie in ("null\n", "", "{}", "pas du json"):
            with mock.patch.object(stats.subprocess, "run", return_value=mock.Mock(stdout=sortie, stderr="ERROR: refus")):
                self.assertEqual(stats.videos_du_compte("x"), [])


if __name__ == "__main__":
    unittest.main()
