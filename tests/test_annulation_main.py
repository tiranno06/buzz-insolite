"""19/12 : une vidéo annulée à la main n'est jamais relancée ; une phrase sans « voix » ne fait plus planter l'estimation."""
import unittest
from unittest import mock

from robot import controle, publication_auto as PA


class TestAnnuleeALaMain(unittest.TestCase):
    def test_annotation_humaine(self):
        self.assertTrue(PA.annulation_humaine([{"message": "The run was canceled by @tiranno06."}]))
        self.assertFalse(PA.annulation_humaine([{"message": "The runner has received a shutdown signal."}]))
        self.assertFalse(PA.annulation_humaine([{"message": "The operation was canceled."}]))
        self.assertFalse(PA.annulation_humaine(None))

    def test_jamais_reprise(self):
        import json
        runs = {"workflow_runs": [{"id": 1, "status": "completed", "conclusion": "cancelled", "updated_at": "2026-12-19T01:00:00Z",
                                   "created_at": "2026-12-19T00:00:00Z", "display_title": "Refaire 20261217-191043-1 (tout)"}]}
        jobs = {"jobs": [{"id": 9, "name": "creer (1)", "conclusion": "cancelled"}]}

        def faux(cmd, **k):
            url = cmd[2]
            if "annotations" in url:
                sortie = json.dumps([{"message": "The run was canceled by @tiranno06."}])
            elif url.endswith("/jobs"):
                sortie = json.dumps(jobs)
            else:
                sortie = json.dumps(runs)
            return mock.Mock(stdout=sortie)
        with mock.patch.object(PA.subprocess, "run", side_effect=faux):
            self.assertEqual(PA.creations_coupees("2026-12-18T00:00:00Z"), [])

        def coupee(cmd, **k):
            r = faux(cmd, **k)
            if "annotations" in cmd[2]:
                r.stdout = json.dumps([{"message": "The runner has received a shutdown signal."}])
            return r
        with mock.patch.object(PA.subprocess, "run", side_effect=coupee):
            self.assertEqual(len(PA.creations_coupees("2026-12-18T00:00:00Z")), 1)


class TestPhraseSansVoix(unittest.TestCase):
    def test_duree_sans_voix(self):
        phrases = [{"ecrit": "Le volcan se réveille sous Yellowstone."}, {"voix": "un deux trois", "ecrit": "1 2 3"}]
        self.assertGreater(controle.duree_estimee(phrases), 2)


if __name__ == "__main__":
    unittest.main()
