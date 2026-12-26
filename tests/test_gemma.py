"""(26/12) Gemma 4 relève les faits sur des machines à part ; si elle manque, les autres IA font comme avant."""
import json
import os
import types
import unittest
from unittest import mock

from robot import faits as F, gemma as G, realisateur as R
from tests.test_faits_26_12 import ARTICLES, BRUTS, MUET, SUJET, panne

REPONSE = json.dumps({"faits": [dict(fait=f, preuve=p, annee=a, lieu="", importance=5) for f, p, a in BRUTS]}, ensure_ascii=False)


class TestGemma(unittest.TestCase):
    def setUp(self):
        G._DEJA.clear()

    def _gh(self, reponse, appels):
        def gh(*a, **k):
            appels.append(a[:2])
            if a[:2] == ("release", "download"):
                if reponse is None:
                    return types.SimpleNamespace(returncode=1, stderr="")
                k_ = a[a.index("--pattern") + 1]
                with open(os.path.join(a[a.index("--dir") + 1], k_), "w", encoding="utf-8") as fh:
                    json.dump(reponse, fh)
            return types.SimpleNamespace(returncode=0, stderr="")
        return gh

    def _preparer(self, reponse, demander=panne, places=9):
        appels, heure = [], [0.0]

        def dort(n):
            heure[0] += n
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "GH_TOKEN": "x", "SIMULATION": "0"}), \
             mock.patch.object(R, "_gh", self._gh(reponse, appels)), mock.patch.object(R, "places_libres", lambda: places), \
             mock.patch("time.sleep", dort), mock.patch("time.time", lambda: heure[0]), \
             mock.patch.object(F, "elargir", lambda *a: 0), mock.patch.object(F.ia, "demander_json", demander):
            return F.preparer(SUJET, [dict(ARTICLES[0])], "histoire", MUET), appels

    def test_faits_de_gemma_gardes_meme_sans_autre_ia(self):
        faits, appels = self._preparer([REPONSE])
        self.assertEqual(len(faits), len(BRUTS))
        self.assertIn(("release", "delete"), appels)                 # rien ne reste derrière elle

    def test_preuve_inventee_par_gemma_refusee(self):
        faux = json.dumps({"faits": [dict(fait="Magellan rapporte beaucoup d'or en Espagne.", preuve="Il rapporta de l'or.")]})
        self.assertEqual(len(self._preparer([REPONSE + faux])[0]), len(BRUTS))

    def test_gemma_absente_les_autres_ia_font_tout(self):
        for reponse, places in ((None, 9), ([], 9), ([REPONSE], 0)):
            G._DEJA.clear()
            faits, _ = self._preparer(reponse, lambda consigne, *a, **k: (json.loads(REPONSE) if consigne == F.CONSIGNE else {}, "a:b"), places)
            self.assertEqual(len(faits), len(BRUTS))

    def test_jamais_relancee_pour_le_meme_sujet(self):
        self._preparer([REPONSE])
        self.assertEqual(self._preparer([REPONSE])[1], [])

    def test_reponse_coupee(self):
        self.assertEqual(len(G.objets("Voici :\n```json\n" + REPONSE[:-60])), len(BRUTS) - 1)

    def test_rien_hors_de_github(self):
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(G.relever(SUJET, ARTICLES, set(), MUET), [])


if __name__ == "__main__":
    unittest.main()
