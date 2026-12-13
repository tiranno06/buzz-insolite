"""Réglages de voix repris de Voicebox (04/12) : clonage complet, voix inventées, ta propre voix chiffrée."""
import json
import os
import subprocess
import tempfile
import unittest

from robot import voix


class TestVoixVoicebox(unittest.TestCase):
    def test_references_et_textes(self):
        for nom in ("qwen-bernard", "qwen-narrateur", "qwen-narratrice", "qwen-epique"):
            chemin, texte = voix.reference(nom, lambda *a: None)
            self.assertTrue(os.path.exists(chemin), chemin)
            self.assertGreater(len(texte.split()), 10)        # le texte dit : indispensable au clonage complet

    def test_ta_voix_sans_cle_devient_le_narrateur(self):
        ancien = os.environ.pop("VOIX_CLE", None)
        try:
            chemin, _ = voix.reference("qwen-auteur", lambda *a: None)
            self.assertTrue(chemin.endswith("narrateur.wav"))
        finally:
            if ancien is not None:
                os.environ["VOIX_CLE"] = ancien

    def test_ta_voix_chiffree_puis_dechiffree(self):
        from robot import voix_auteur
        os.environ["VOIX_CLE"] = "une-cle-d-essai-assez-longue"
        try:
            with tempfile.TemporaryDirectory() as d:
                wav = os.path.join(d, "a.wav")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=1", wav], check=True)
                enc = os.path.join(d, "auteur.enc")
                voix_auteur.chiffrer(wav, "bonjour", enc)
                self.assertNotIn(b"RIFF", open(enc, "rb").read())     # jamais le son en clair dans le dépôt
                sortie, texte = voix_auteur.dechiffrer(enc)
                self.assertEqual(open(sortie, "rb").read(), open(wav, "rb").read())
                self.assertEqual(texte, "bonjour")
                os.environ["VOIX_CLE"] = "une-autre-cle-fausse-xxx"
                with self.assertRaises(Exception):
                    voix_auteur.dechiffrer(enc)
        finally:
            os.environ.pop("VOIX_CLE", None)

    def test_profil_voicebox(self):
        import zipfile
        from robot import voix_auteur
        with tempfile.TemporaryDirectory() as d:
            for i in (1, 2):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f={200 * i}:d=1", os.path.join(d, f"s{i}.wav")], check=True)
            z = os.path.join(d, "profil.zip")
            with zipfile.ZipFile(z, "w") as zf:
                zf.write(os.path.join(d, "s1.wav"), "samples/s1.wav"); zf.write(os.path.join(d, "s2.wav"), "samples/s2.wav")
                zf.writestr("samples.json", json.dumps({"s1.wav": "Premier morceau.", "s2.wav": "Deuxième morceau."}))
            os.makedirs(os.path.join(d, "x"))
            wav, texte = voix_auteur.depuis_voicebox(z, os.path.join(d, "x"))
            self.assertEqual(texte, "Premier morceau. Deuxième morceau.")
            self.assertTrue(os.path.getsize(wav) > 1000)

    def test_voix_de_femme_garde_une_femme(self):
        self.assertIn("qwen-narratrice", voix.FEMMES)
        self.assertIn("qwen-narratrice", voix.QWEN)
        self.assertEqual(voix.QWEN_MODELES["1.7B"], "Qwen/Qwen3-TTS-12Hz-1.7B-Base")


class TestValidationScenario(unittest.TestCase):
    """(04/12, proposition E) pause facultative avant le dessin 3D : jamais bloquante hors des machines GitHub."""

    def test_sans_github_pas_de_pause(self):
        from robot import avancement
        self.assertIsNone(avancement.attendre_validation(15, lambda *a: None))

    def test_reglage_borne(self):
        from unittest import mock
        from robot import commande
        with mock.patch.object(commande, "ecrire") as e, mock.patch.object(commande, "noter"):
            commande.appliquer_reglages({"video": {"valider_scenario": 999}})
            self.assertEqual(e.call_args[0][1]["video"]["valider_scenario"], 60)

    def test_ordre_refuse_un_nom_bizarre(self):
        from unittest import mock
        from robot import avancement, commande
        with mock.patch.object(avancement, "repondre_validation") as r, \
                mock.patch.dict(os.environ, {"ACTION": "valider_scenario", "ID": "../main", "TEXTE": '{"ok": true}'}):
            commande.main()
            r.assert_not_called()
        with mock.patch.object(avancement, "repondre_validation") as r, \
                mock.patch.dict(os.environ, {"ACTION": "valider_scenario", "ID": "av-123-1.json", "TEXTE": '{"ok": false, "remarque": "plus large"}'}):
            commande.main()
            r.assert_called_once_with("av-123-1.json", False, "plus large", None, None)


if __name__ == "__main__":
    unittest.main()
