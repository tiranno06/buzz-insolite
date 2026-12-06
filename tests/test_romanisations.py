"""(06/12) L'auteur après la vidéo Nvidia : « il ne faut plus jamais ce problème de phonétique » (noms chinois mal dits),
« un paquet complet d'absolument tout pour tout ce qui est phonétique de tous les mots et noms »."""
import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from robot import phonetique, romanisations as R

CHINE = "Des puces Nvidia en Chine : Alice Huang, Xu Zheng, Cao Deng et Xi Jinping, à Pékin."


class TestNomsAsiatiques(unittest.TestCase):
    def test_chinois_en_pinyin(self):
        attendu = {"Zheng": "Djeung", "Xu": "Chu", "Cao": "Tsao", "Deng": "Deung", "Xiaoping": "Chiao-pinng",
                   "Huang": "Ouang", "Zhang": "Djang", "Liu": "Liou"}
        for mot, dire in attendu.items():
            self.assertEqual(R.transcrire(mot, CHINE, connu=True), dire, mot)

    def test_jamais_un_nom_occidental(self):
        for mot in ("Alice", "Jensen", "Trump", "Megaspeed", "Nvidia", "Tim", "Scott", "Teter", "Masto"):
            self.assertEqual(R.transcrire(mot, CHINE, connu=True), "", mot)
        self.assertEqual(R.transcrire("Zheng", "Un texte sans rapport avec l'Asie."), "Djeung")   # nom chinois courant

    def test_coree_et_japon(self):
        self.assertEqual(R.transcrire("Jong-un", "Kim Jong-un, en Corée du Nord"), "Djong-oun")
        self.assertEqual(R.transcrire("Lee", "Lee en Corée du Sud", connu=True), "Li")
        self.assertEqual(R.transcrire("Fukushima", "La centrale de Fukushima au Japon", connu=True), "Foukouchima")
        self.assertEqual(R.transcrire("Lü", CHINE), "Lu")

    def test_branche_avant_l_anglais(self):
        with mock.patch.object(phonetique, "monde", return_value={}), mock.patch.object(phonetique, "api_fr", return_value=""):
            self.assertEqual(phonetique.nom_en_francais("Zheng", CHINE), "Djeung")    # plus « zèng » de CMUdict
            self.assertEqual(phonetique.nom_en_francais("Xu", CHINE), "Chu")          # plus « zou »


class TestNomsDuMonde(unittest.TestCase):
    def test_prononciation_etrangere_lisible(self):
        from robot.prononciation import _lisible
        for api, attendu in [("ɛrdoˈan", "èrdoanne"), ("ˈxɑrkiu̯", "karkiou"), ("mʊˈhæmməd", "mouammede")]:
            d = phonetique.ipa_monde_vers_ecrit(api)
            self.assertEqual(d, attendu)
            self.assertTrue(_lisible(d), d)

    def test_nom_trouve_dans_toutes_les_langues(self):
        with mock.patch.object(phonetique, "_NOMS_MONDE", {"walesa": ("pl", "vaˈwɛ̃sa")}), \
                mock.patch.object(phonetique, "monde", return_value={}), \
                mock.patch.object(phonetique, "api_fr", return_value=""), \
                mock.patch.object(phonetique, "anglais_vers_francais", return_value=""), \
                mock.patch.object(phonetique, "complet", return_value={}):
            self.assertTrue(phonetique.nom_en_francais("Wałęsa"))

    def test_fabrication_du_paquet(self):
        pages = [
            {"word": "Харків", "lang_code": "uk", "pos": "name", "sounds": [{"ipa": "[ˈxɑrkiu̯]"}],
             "forms": [{"form": "Xarkiv", "tags": ["romanization"]}]},
            {"word": "Wałęsa", "lang_code": "pl", "pos": "name", "sounds": [{"ipa": "/vaˈwɛ̃.sa/"}]},
            {"word": "chat", "lang_code": "fr", "pos": "noun", "sounds": [{"ipa": "\\ʃa\\"}]},
            {"word": "Alice", "lang_code": "en", "pos": "name", "sounds": [{"ipa": "/ˈælɪs/"}]},
        ]
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "pages.jsonl.gz")
            with gzip.open(src, "wt", encoding="utf-8") as f:
                for p in pages * 60:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")
            sortie = os.path.join(d, "sortie")
            subprocess.run([sys.executable, "outils/dictionnaires_phonetiques.py", sortie, src], check=True,
                           capture_output=True)
            with gzip.open(os.path.join(sortie, "noms_monde.tsv.gz"), "rt", encoding="utf-8") as f:
                cles = {ligne.split("\t")[0] for ligne in f}
            self.assertEqual(cles, {"xarkiv", "walesa"})          # l'anglais est déjà dans CMUdict
            self.assertEqual(json.load(open(os.path.join(sortie, "resume.json")))["noms_monde"], 2)


if __name__ == "__main__":
    unittest.main()
