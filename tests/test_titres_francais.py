"""(06/12) L'auteur : « dans les sujets à traiter sur le site, les titres sont en anglais au lieu de français »."""
import unittest
from unittest import mock

from robot import buzz as B, ia

ANGLAIS = "JUST IN: The U.S. Supreme Court just rejected Fort Hood shooter Nidal Hasan’s final last-d"


class TestTitresEnFrancais(unittest.TestCase):
    def test_repere_les_titres_anglais(self):
        self.assertTrue(B.etranger(ANGLAIS))
        self.assertTrue(B.etranger("Her reaction is everything 😭❤️ A delivery driver couldn’t hide her excitement"))
        for t in ("Spotify Wrapped : site pour trouver ses Audio Twins", "Nvidia : audition sénatoriale sur espionnage chinois",
                  "Vietnam : ami sauve motorcycliste des rails", "Mort par méthanol dans limoncello au Vietnam"):
            self.assertFalse(B.etranger(t), t)

    def test_sans_ia_les_titres_sont_retitres(self):
        s = {"titre": ANGLAIS, "resume": ANGLAIS, "statut": "nouveau"}
        rep = {"sujets": [{"n": 0, "titre": "Fort Hood : la Cour suprême rejette le dernier recours",
                           "resume": "La Cour suprême a rejeté le dernier recours de Nidal Hasan."}]}
        with mock.patch.object(ia, "demander_json", return_value=(rep, "essai")):
            self.assertEqual(B.titres_en_francais([s], lambda *_: None), 1)
        self.assertEqual(s["titre"], "Fort Hood : la Cour suprême rejette le dernier recours")
        self.assertNotIn("titre_brut", s)

    def test_ia_en_panne_titre_nettoye_et_retente(self):
        s = {"titre": ANGLAIS, "statut": "nouveau"}
        with mock.patch.object(ia, "demander_json", side_effect=RuntimeError("pas d'IA")):
            B.titres_en_francais([s], lambda *_: None)
        self.assertFalse(s["titre"].startswith("JUST IN"))
        self.assertTrue(s["titre_brut"])

    def test_un_ancien_titre_brut_est_remplace(self):
        vieux = {"id": "x1", "titre": ANGLAIS, "titre_brut": True, "statut": "nouveau", "score": 1, "derniere_vue": 9e9}
        neuf = {"id": "x1", "titre": "Fort Hood : dernier recours rejeté", "score": 2, "videos": []}
        out = B.fusionner([vieux], [neuf])
        self.assertEqual(out[0]["titre"], "Fort Hood : dernier recours rejeté")


if __name__ == "__main__":
    unittest.main()
