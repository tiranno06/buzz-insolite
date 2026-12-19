"""Analyse des 3 vidéos refaites dans la nuit du 18 au 19/12 (« Pourquoi Rome est tombée », « Et si le supervolcan de
Yellowstone se réveillait ? », « Comment Rome est devenue un empire ») : chaque défaut vu devient une règle, testée ici avec
l'exemple réel. Sans réseau ni IA."""
import json
import os
import subprocess
import unittest

from robot import chronologie as CH, cinema, coherence, explication as EX, histoire as H, plans_histoire as P, preuves, regles
from robot.texte_niche import bien_bornee
from robot.wikidata import dates_fausses

ICI = os.path.dirname(__file__)
RACINE = os.path.dirname(ICI)


class TestAnneesEtChiffres(unittest.TestCase):
    def test_un_nombre_suivi_d_un_nom_n_est_pas_une_annee(self):
        # frise « 210 – 535 » et horloge « 210 » pendant « plus de 210 théories »
        self.assertEqual(H.annees_dites("L'historien Alexander Demandt a recensé plus de 210 théories sur cette chute."), [])
        self.assertEqual(H.annees_dites("il envoie 300 cavaliers"), [])
        for t, a in (("En 376, des Goths fuyant les Huns", [376]), ("Le 4 septembre 476, le roi Odoacre", [476]),
                     ("Entre 405 et 406, près de 100 000 barbares", [405, 406]), ("L'assassinat de Commode en 192 plonge", [192]),
                     ("1789 marque la fin", [1789]), ("Gengis Khan meurt en 1227 pendant", [1227])):
            self.assertEqual(H.annees_dites(t), a, t)

    def test_date_annee_et_duree_jamais_en_gros_compteur(self):
        # « 4 SEPTEMBRE », « 18 JUILLET », « 192 PLONGE », « 2 SIÈCLES » en très grand
        for t in ("Le 4 septembre 476, le roi Odoacre dépose Romulus Augustule.",
                  "Le 18 juillet 390 av. J.-C., une horde gauloise menée par Brennus écrase l'armée romaine.",
                  "L'assassinat de Commode en 192 plonge l'État dans une interminable crise.",
                  "Les deux premiers siècles connaissent une stabilité inédite appelée la Pax Romana."):
            self.assertEqual(P.nombre_dit(t), "", t)
        self.assertEqual(P.nombre_dit("Ses quatre royaumes rivaux se partagent l'empire."), "4 ROYAUMES")

    def test_annee_du_regne_quand_aucune_annee_n_est_dite(self):
        # carte et horloge restées à « 27 av. J.-C. » pendant Trajan et Hadrien
        self.assertEqual(H.annee_implicite("Sous le règne de Trajan, l'Empire atteint sa plus grande extension territoriale."), 117)
        self.assertEqual(H.annee_implicite("L'empereur Hadrien fait ensuite bâtir de puissants limes."), 117)
        self.assertIsNone(H.annee_implicite("Le Sénat accorde à Octave le titre d'Auguste."))
        self.assertIsNone(H.annee_implicite("En 535, Justinien lance des campagnes."))
        ans = P.annees_des_phrases([{"ecrit": "En 27 av. J.-C., Octave devient Auguste."},
                                    {"ecrit": "Sous le règne de Trajan, l'Empire atteint sa plus grande extension."}])
        self.assertEqual(ans, [-27, 117])

    def test_accroche_sur_l_apogee_reelle(self):
        # « À son apogée, l'Empire romain allait… » montrait l'empire déjà coupé en deux (395)
        self.assertEqual(H.apogee_dite("À son apogée, l'Empire romain allait de l'Arménie à l'océan Atlantique.",
                                       {"cles": ["Western Roman Empire", "Hun"]}), 117)
        self.assertIsNone(H.apogee_dite("En 376, des Goths fuyant les Huns entrent dans l'Empire.", {"cles": ["Roman Empire"]}))


class TestCartes(unittest.TestCase):
    def test_orbis_sans_lieu_a_zero_ni_ile_inversee(self):
        # éventail de lignes de navigation vers le golfe de Guinée (lieux à 0,0) et îles grecques en plein désert d'Arabie
        d = json.load(open(os.path.join(RACINE, "robot", "donnees", "orbis.json"), encoding="utf-8"))
        for nom, lon, lat in d["lieux"].values():
            self.assertFalse(abs(lon) < 0.01 and abs(lat) < 0.01, nom)
            self.assertFalse(33 <= lon <= 41 and 22 <= lat <= 30 and nom in ("Thera", "Naxos", "Icaros", "Andros"), nom)
        ids = set(d["lieux"])
        self.assertTrue(all(a in ids and b in ids for a, b, *_ in d["liaisons"]))

    def test_l_action_est_posee_sur_ce_qu_elle_vise(self):
        # siège « ROME » sur « Rome rase Carthage », « ÉGYPTE » posée en Calabre, « ROME » sur la Gaule
        self.assertEqual(P.cible_du_verbe("Après des guerres acharnées, Rome rase Carthage et domine le bassin occidental."), "Carthage")
        self.assertEqual(P.cible_du_verbe("Sous Auguste, l'Égypte est annexée et l'Empire sécurise le pourtour."), "Égypte")
        self.assertEqual(P.cible_du_verbe("Cette invasion arrache définitivement le contrôle de la Gaule à Rome."), "Gaule")
        sc = {"cadre": [-12, 25, 45, 55], "points": []}
        L = P.lieu_de_phrase(4, "Après des guerres acharnées, Rome rase Carthage et domine le bassin occidental.", sc, -146)
        self.assertEqual(L["nom"], "Carthage")
        self.assertTrue(30 < L["lat"] < 40 and 5 < L["lon"] < 15, L)      # en Tunisie, jamais aux États-Unis
        self.assertEqual(P.lieu_de_phrase(9, "Sous Auguste, l'Égypte est annexée.", sc, -30)["nom"], "Égypte")

    def test_jamais_un_nom_sur_un_endroit_au_hasard(self):
        lieu = {"nom": "", "lat": 39.0, "lon": 17.6, "source": "territoire de la carte"}
        self.assertEqual(cinema._nom_de_ville("Sous Auguste, l'Égypte est annexée.", lieu, "Égypte"), "")

    def test_lieu_trop_loin_de_la_carte_refuse(self):
        self.assertFalse(P._proche({"lat": 41.15, "lon": -81.36}, {"cadre": [-17, 18, 49, 60]}))
        self.assertTrue(P._proche({"lat": 36.85, "lon": 10.32}, {"cadre": [-17, 18, 49, 60]}))

    def test_nom_juste_sur_chaque_territoire(self):
        est = {"type": "Polygon", "coordinates": [[[22, 38], [35, 38], [35, 30], [22, 30], [22, 38]]]}
        ouest = {"type": "Polygon", "coordinates": [[[-5, 45], [10, 45], [10, 38], [-5, 38], [-5, 45]]]}
        self.assertEqual(H.etiquette_juste({"etiquette": "EMPIRE D'OCCIDENT", "nom": "Roman Empire", "fr": "Empire romain"}, est, 476),
                         "EMPIRE D'ORIENT")
        self.assertEqual(H.etiquette_juste({"etiquette": "EMPIRE ROMAIN", "nom": "Roman Empire", "fr": "Empire romain"}, ouest, -50),
                         "RÉPUBLIQUE ROMAINE")
        self.assertEqual(H.etiquette_juste({"etiquette": "BARBARES", "nom": "Hunnic Empire", "fr": "Empire hunnique"}, est, 400),
                         "EMPIRE HUNNIQUE")
        self.assertEqual(H.etiquette_juste({"etiquette": "LES HUNS", "nom": "Hunnic Empire", "fr": "Empire hunnique"}, est, 400),
                         "LES HUNS")

    def test_mot_cle_en_debut_de_mot(self):
        # « Hun » prenait « Tuyuhun » (Tibet) : la carte de 535 s'élargissait jusqu'à la Chine
        import re
        self.assertIsNone(re.search(r"(?<![a-z])hun", "tuyuhun"))
        self.assertTrue(re.search(r"(?<![a-z])hun", "hunnic empire"))

    def test_initiales_sans_numero_de_regne(self):
        self.assertEqual(P.initiales("Théodose Ier"), "T")
        self.assertEqual(P.initiales("Alexandre le Grand"), "AG")
        self.assertEqual(P.initiales("Gengis Khan"), "GK")

    def test_sous_titres_jamais_coupes_dans_av_jc(self):
        mots = [{"m": "En", "d": 0, "f": .2}, {"m": "509", "d": .2, "f": .6}, {"m": "av.", "d": .6, "f": .9},
                {"m": "J.-C.,", "d": 1.6, "f": 2.0}, {"m": "la", "d": 2.0, "f": 2.1}]
        code = open(os.path.join(RACINE, "robot", "rendu", "moteur.js"), encoding="utf-8").read()
        debut = code.index("function groupes(mots)")
        fin = code.index("function soustitres(")
        js = code[debut:fin] + f"\nconsole.log(JSON.stringify(groupes({json.dumps(mots)}).map(g => g.map(m => m.m).join(' '))));"
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30).stdout
        self.assertFalse(any(g.startswith("J.-C.") for g in json.loads(out)), out)


class TestFaussesAlertes(unittest.TestCase):
    def test_chute_de_la_royaute_n_est_pas_celle_de_la_republique(self):
        base = {"République romaine": {"noms": ["République romaine"], "chute": (-27, 9)},
                "Gengis Khan": {"noms": ["Gengis Khan"], "mort": (1227, 9)}}
        ph = lambda t: {"phrases": [{"ecrit": t}, {"ecrit": "?"}]}
        self.assertEqual(dates_fausses(ph("En 509 av. J.-C., la République romaine naît après la chute de la royauté à Rome."), base), [])
        self.assertEqual(len(dates_fausses(ph("En 1230, Gengis Khan meurt pendant le siège."), base)), 1)
        self.assertEqual(len(dates_fausses(ph("En 20 av. J.-C., la République romaine s'effondre."), base)), 1)

    def test_accroche_nominale_permise(self):
        self.assertTrue(CH.accroche_nominale("Du simple village au maître absolu de la Méditerranée."))
        self.assertFalse(CH.accroche_nominale("Berger de la steppe."))
        s = {"format": "histoire", "phrases": [{"ecrit": "Du simple village au maître absolu de la Méditerranée."},
                                              {"ecrit": "En 509 av. J.-C., la République romaine naît."}, {"ecrit": "Et toi ?"}]}
        self.assertNotIn("sans_verbe", [f["code"] for f in CH.problemes(s, [], "histoire")])

    def test_pas_d_incendie_perdu_dans_une_video_d_histoire(self):
        s = {"format": "histoire", "phrases": [{"ecrit": "Rome brûle et l'incendie ravage la ville."}, {"ecrit": "Et toi ?"}]}
        self.assertEqual(coherence.faits_du_texte(s), set())


class TestPlanches(unittest.TestCase):
    def _script(self):
        return {"format": "et_si", "titre": "Et si le supervolcan de Yellowstone se réveillait ?", "phrases": [
            {"ecrit": "Et si le supervolcan de Yellowstone se réveillait ?"},
            {"ecrit": "Cinq ans plus tard, les gaz volcaniques réduiraient durablement la température globale de la planète."},
            {"ecrit": "Aucune éruption de ce type n'est prévue pour l'instant."},
            {"ecrit": "Et toi, tu ferais quoi la première heure ?"}]}

    def test_un_nombre_n_est_jamais_une_personne(self):
        pl = {"forme": "personne", "nom": "Cinq", "points": ["ans plus tard"], "phrases": [1]}
        self.assertIn("personne", EX.raison_refus(pl, self._script()))

    def test_contraste_invente(self):
        pl = {"forme": "contraste", "phrases": [2], "conclusion": "Rassure-toi.",
              "lignes": [{"quand": "Actuellement", "quoi": "Éruption prévue", "ok": False},
                         {"quand": "Réalité", "quoi": "Aucune éruption prévue", "ok": True}]}
        self.assertTrue(EX.raison_refus(pl, self._script()))

    def test_planches_d_une_video_refaite_rejugees(self):
        s = self._script()
        anim = {"scenes": [{"type": "explication", "planches": [
            {"forme": "mot", "mots": ["SUPERVOLCAN"], "phrases": [0], "emoji": ""},
            {"forme": "personne", "nom": "Cinq", "points": ["ans plus tard"], "phrases": [1]},
            {"forme": "chiffres", "titre": "BOUT D'UN MOIS", "infos": [], "phrases": [2]}]}]}
        EX.revalider(anim, s, lambda *a: None)
        pls = anim["scenes"][0]["planches"]
        self.assertFalse(any(p.get("nom") == "Cinq" for p in pls))
        self.assertEqual(pls[0]["emoji"], "🌋")                 # le pictogramme du sujet, plus seulement des mots
        self.assertFalse(any(p.get("titre") == "BOUT D'UN MOIS" for p in pls))
        self.assertTrue({1, 2} <= {k for p in pls for k in p["phrases"]})


class TestTexte(unittest.TestCase):
    def test_phrase_bien_bornee(self):
        self.assertEqual(bien_bornee("aucune éruption de ce type n'est prévue pour l'instant"),
                         "Aucune éruption de ce type n'est prévue pour l'instant.")
        s = {"phrases": [{"ecrit": "aucune éruption n'est prévue"}, {"ecrit": "Et toi ?"}]}
        self.assertEqual([x["regle"] for x in regles.lisibilite_texte(s)], ["phrase_mal_bornee"])

    def test_et_si_six_reperes_de_temps_au_plus(self):
        reperes = ["Une seconde plus tard", "Au bout d'une heure", "Après un jour", "Dans une semaine", "Au bout d'un mois",
                   "Trois mois plus tard", "Après un an", "Cinq ans plus tard"]
        s = {"format": "et_si", "phrases": [{"ecrit": "Et si le volcan se réveillait ?"}]
             + [{"ecrit": f"{r}, le sol tremblerait sous le parc."} for r in reperes] + [{"ecrit": "Et toi ?"}]}
        f = [x for x in CH.problemes(s, [], "et_si") if x["code"] == "trop_de_reperes"]
        self.assertEqual(len(f), 1)
        self.assertIn("trop_de_reperes", CH.POUR_LA_REECRITURE)       # renvoyé à la réécriture, jamais bloquant seul


ARTICLES = [{"media": "Wikipédia", "texte": (
    "Le 4 septembre 476, Odoacre dépose Romulus Augustule. Il renvoie les insignes impériaux à l'empereur Zénon, à "
    "Constantinople, et se contente du titre de roi. L'échantillon synthétique reproduisant la composition des liquides "
    "magmatiques a été soumis à une pression de 36 000 atmosphères en laboratoire.")}]


class TestPreuves(unittest.TestCase):
    def _script(self):
        return {"phrases": [{"ecrit": "Le 4 septembre 476, le roi Odoacre dépose Romulus Augustule."},
                            {"ecrit": "Les insignes impériaux sont alors envoyés au Sénat de l'Orient."},
                            {"ecrit": "La croûte terrestre céderait face à 36 000 atmosphères de pression."},
                            {"ecrit": "Et toi ?"}]}

    def test_passage_retrouve_sans_ia(self):
        pas = preuves.passages(ARTICLES)
        best = preuves.meilleurs("Les insignes impériaux sont alors envoyés au Sénat de l'Orient.", pas)
        self.assertTrue(best and "Zénon" in best[0]["texte"])

    def test_phrase_contredite_corrigee_ou_signalee(self):
        def ia(consigne, demande, **k):
            self.assertIn("Zénon", demande)
            return {"phrases": [
                {"n": 1, "verdict": "contredite", "raison": "envoyés à l'empereur Zénon",
                 "correction": "Les insignes impériaux sont alors envoyés à l'empereur Zénon, à Constantinople."},
                {"n": 2, "verdict": "contredite", "raison": "pression d'une expérience en laboratoire",
                 "correction": "En laboratoire, du magma de Yellowstone recréé supporte 36 000 atmosphères et 1 700 degrés."}]}, "test"
        s = self._script()
        fautes = preuves.verifier(s, ARTICLES, lambda *a: None, demander=ia)
        self.assertIn("Zénon", s["phrases"][1]["ecrit"])                  # correction sûre : appliquée
        self.assertEqual([f["phrase"] for f in fautes], [2])               # « 1 700 » absent des sources : pas appliquée
        s["format"] = "et_si"
        self.assertIn("fait_contredit", [x["regle"] for x in regles.regles_du_recit(s, [])])

    def test_sans_ia_rien_n_est_juge(self):
        def panne(*a, **k):
            raise RuntimeError("IA saturées")
        s = self._script()
        self.assertEqual(preuves.verifier(s, ARTICLES, lambda *a: None, demander=panne), [])
        self.assertNotIn("_preuves", s)


if __name__ == "__main__":
    unittest.main()
