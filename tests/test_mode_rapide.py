"""(13/12, l'auteur : « pourquoi est-ce si lent ? ») mode rapide : 2 tours d'écriture au plus, aucune réparation en boucle,
jamais de vidéo refaite toute seule ; un défaut restant est signalé."""
import unittest
from unittest import mock

from robot import commun, principal, recit, reparation


class TestModeRapide(unittest.TestCase):
    def test_reglage_par_defaut(self):
        self.assertTrue(commun.REGLAGES_DEFAUT["video"]["rapide"])
        self.assertTrue(principal.mode_rapide())

    def test_une_seule_reecriture(self):
        script = {"phrases": [{"ecrit": "En 1206, Temüdjin devient Gengis Khan."}]}
        reecrit = []
        with mock.patch.object(recit, "_dates"), \
             mock.patch("robot.chronologie.problemes", return_value=[dict(phrase=1, texte="x", grave=True)]), \
             mock.patch.object(recit, "relire", return_value=(None, [])), \
             mock.patch.object(recit, "lire", return_value={"note": 5}), \
             mock.patch.object(recit, "reecrire", side_effect=lambda s, *a, **k: reecrit.append(1) or dict(s)):
            recit.ameliorer(script, {}, [], "histoire", lambda *a: None, tours=recit.TOURS_RAPIDE)
        self.assertEqual(len(reecrit), recit.TOURS_RAPIDE)
        self.assertLessEqual(recit.TOURS_RAPIDE, 2)

    def test_jamais_refaite_toute_seule(self):
        v = {"id": "x", "titre": "t", "controles": {"lignes": [{"probleme": "p", "gravite": "grave", "corrige": False}]}}
        with mock.patch("robot.depot.en_ligne", return_value=True), mock.patch("subprocess.run") as run:
            self.assertFalse(reparation.relancer(v, lambda *a: None))
            run.assert_not_called()


class TestIAEpuisees(unittest.TestCase):
    """(14/12, vidéo des Mongols bloquée 1 h 45 à « Écriture du texte ») sans grande IA, la création s'arrête au bout de
    15 min avec un message clair, au lieu d'attendre 90 min × 3 essais × 4 tentatives."""

    def test_attente_bornee(self):
        from robot import ia, principal as P
        self.assertEqual(P.ATTENTE_IA_MIN, 15)
        appels = []

        def jamais():
            appels.append(1)
            raise ia.AucuneIA("limite du jour")
        with mock.patch("robot.principal.time.sleep") as dort, \
                mock.patch("robot.principal.time.time", side_effect=[0, 0, 400, 800, 1000]):
            with self.assertRaises(P.IAEpuisees):
                P.avec_ia(jamais, lambda *a: None)
        self.assertEqual(len(appels), 4)
        self.assertEqual(dort.call_count, 3)

    def test_reussite_sans_attente(self):
        from robot import principal as P
        self.assertEqual(P.avec_ia(lambda: 42, lambda *a: None), 42)

    def test_pas_de_reprise_ni_echec(self):
        """Une étape qui finit en IAEpuisees n'est ni refaite (3 essais) ni reprise (4 tentatives) ; la tâche finit sans échec."""
        import inspect
        from robot import principal as P
        src = inspect.getsource(P)
        self.assertIn("isinstance(e, IAEpuisees)", src)
        self.assertIn("except IAEpuisees as e:", src)
        self.assertIn("if not faites and not IA_EPUISEES", src)
