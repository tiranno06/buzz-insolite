"""Tests du robot (aucun appel réseau ni IA) : python -m unittest discover -s tests"""
import datetime
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
TMP = tempfile.mkdtemp()
os.environ.update(ROBOT_DOCS=os.path.join(TMP, "docs"), ROBOT_SORTIE=os.path.join(TMP, "sortie"), ROBOT_CACHE=os.path.join(TMP, "cache"))
shutil.copytree(os.path.join(RACINE, "docs"), os.environ["ROBOT_DOCS"])

from robot import commande, ecrire, publication_auto, voix  # noqa: E402
from robot.commun import PARIS, lire, reglages  # noqa: E402
import robot.commun as _commun  # noqa: E402


def reglages_actualite():
    """(12/12) La chaîne est passée à ses niches : les tests de l'ACTUALITÉ (buzz, séries, reprises) gardent les réglages
    d'avant (réglages par défaut du code), quel que soit le fichier reglages.json du site."""
    vrai = _commun.lire
    return mock.patch.object(_commun, "lire", lambda nom: {} if nom == "reglages.json" else vrai(nom))


class TestCalage(unittest.TestCase):
    def test_nombre_en_chiffres(self):
        aff = voix.mots_affiches("378 jours, sans sortir.")
        ent = [("Trois", 0.0, 0.2), ("cent", 0.2, 0.4), ("soixante-dix-huit", 0.4, 1.0), ("jours,", 1.0, 1.3),
               ("sans", 1.4, 1.6), ("sortir.", 1.6, 2.0)]
        t = voix.caler(aff, ent, 2.0)
        self.assertAlmostEqual(t[0][0], 0.0); self.assertAlmostEqual(t[0][1], 1.0)
        self.assertAlmostEqual(t[1][0], 1.0); self.assertAlmostEqual(t[3][1], 2.0)

    def test_ponctuation_collee(self):
        self.assertEqual(voix.mots_affiches("Et James : quatre ?"), ["Et", "James :", "quatre ?"])

    def test_mot_absent(self):
        t = voix.caler(["un", "deux", "trois"], [("un", 0, 0.3), ("trois", 0.6, 0.9)], 1.0)
        self.assertTrue(t[0][1] <= t[1][0] <= t[2][0])


class TestTextes(unittest.TestCase):
    def test_hashtags(self):
        R = reglages()
        h = ecrire.hashtags({"hashtags": ["NASA", "mars planète"]}, {"hashtags_viraux": ["fyp", "espace"], "hashtags": []}, R)
        self.assertEqual(h[:3], ["#nasa", "#marsplanète", "#espace"])
        self.assertIn("#apprendresurtiktok", h)
        self.assertLessEqual(len(h), R["hashtags"]["nombre"])

    def test_reponse_en_liste(self):
        """Bug du 25/11 : l'IA répondait par une liste et le contrôle des images plantait."""
        from robot import ia
        self.assertEqual(ia._objet([{"n": 1}])["images"], [{"n": 1}])
        self.assertEqual(ia._objet({"images": []}), {"images": []})

    def test_json_entoure(self):
        from robot import ia
        self.assertEqual(ia.lire_json('Voici : ```json\n{"a": {"b": 1}}\n``` voilà'), {"a": {"b": 1}})


class TestPublication(unittest.TestCase):
    def test_creneaux(self):
        now = datetime.datetime(2026, 11, 24, 13, 0, tzinfo=PARIS)
        self.assertEqual(publication_auto.creneaux_dus(["12:30", "19:00"], [], now), ["12:30"])
        self.assertEqual(publication_auto.creneaux_dus(["12:30"], ["12:30"], now), [])
        self.assertEqual(publication_auto.creneaux_dus(["08:00"], [], now), [])      # plus de 3 h : trop tard

    def test_ordre_de_coche(self):
        f = {"videos": [{"id": "a", "statut": "a_publier", "coche_le": "2026-11-24T10:00"},
                        {"id": "b", "statut": "a_publier", "coche_le": "2026-11-24T09:00"},
                        {"id": "c", "statut": "a_publier", "coche_le": "2026-11-24T08:00", "essai": True}]}
        self.assertEqual(publication_auto.prochaine(f)["id"], "b")

    def test_reglages_bornes(self):
        commande.appliquer_reglages({"video": {"vitesse": 5, "carte_style": "parchemin"},
                                     "publication": {"heures": ["12:30", "nimp"], "mode": "auto"}})
        R = reglages()
        self.assertEqual(R["video"]["carte_style"], "parchemin")            # (22/12) choix du site qui n'était jamais enregistré
        self.assertEqual(R["video"]["vitesse"], 1.1); self.assertEqual(R["publication"]["heures"], ["12:30"])


class TestNouveautes(unittest.TestCase):
    def test_bruitages(self):
        from robot import sons
        ph = [{"ecran": "TITRE"}, {"ecran": "378 JOURS", "media": None}, {"ecran": "", "media": {"type": "video"}},
              {"ecran": "3… 2… 1…"}, {"ecran": "", "reponse": "faux"}]
        b = sons.bruitages(ph, [0, 2, 4, 6, 8])
        noms = [x[0] for x in b]
        self.assertNotIn("woosh.wav", noms)                                    # coupé par défaut (choix de l'auteur)
        self.assertIn("woosh.wav", [x[0] for x in sons.bruitages(ph, [0, 2, 4, 6, 8], transitions=True)])
        self.assertEqual(noms.count("dun_dun.wav"), 1)
        self.assertIn("ding.wav", noms)


    def test_musique_existe(self):
        from robot import sons
        for h in sons.HUMEURS:
            self.assertTrue(sons.musique(h), h)


    def test_stats(self):
        from robot import stats
        now = datetime.datetime(2026, 12, 10, 12, 0, tzinfo=PARIS)
        vids = []
        for i, (h, vues) in enumerate([(12, 1000), (12, 3000), (19, 9000), (19, 7000), (8, 500)]):
            vids.append({"id": str(i), "titre": f"v{i}", "statut": "publiee", "format": "vrai_faux" if vues > 5000 else "buzz",
                         "hashtags": ["#insolite"], "publiee_le": datetime.datetime(2026, 12, 1, h, 0, tzinfo=PARIS).isoformat(),
                         "stats": {"vues": vues, "jaime": 1, "commentaires": 1, "partages": 0}})
        S = stats.analyser(vids, now)
        self.assertEqual(S["meilleures_heures"], ["12:00", "19:00"])
        self.assertEqual(S["formats"][0]["nom"], "vrai_faux")
        tiktok = [{"id": "99", "date": datetime.datetime(2026, 12, 1, 19, 5, tzinfo=PARIS).timestamp(), "texte": "fausse base martienne #insolite"}]
        nos = [{"id": "a", "statut": "publiee", "publiee_le": datetime.datetime(2026, 12, 1, 19, 0, tzinfo=PARIS).isoformat(),
                "description": "Ils ont vécu dans une fausse base martienne", "hashtags": ["#insolite"]}]
        self.assertEqual(stats.rapprocher(nos, tiktok)["a"]["id"], "99")


class TestControleQualite(unittest.TestCase):
    def script(self, n=14, mots=16):
        ph = [dict(voix=" ".join(["mot"] * mots) + ".", ecrit=" ".join(["mot"] * mots) + f" {k}.", ecran="", image="x")
              for k in range(n)]
        ph[-1]["ecrit"] += " Et toi ?"; ph[0]["voix"] = "Accroche courte et choc."
        return {"phrases": ph}

    def test_nombres_en_lettres(self):
        from robot.nombres import dire_les_nombres, en_lettres
        self.assertEqual(en_lettres(378), "trois cent soixante-dix-huit")
        self.assertEqual(en_lettres(2027), "deux mille vingt-sept")
        self.assertEqual(en_lettres(80), "quatre-vingts")
        self.assertEqual(dire_les_nombres("16 000 km"), "seize mille kilomètres")


    def test_note(self):
        from robot import controle
        B = controle.Bulletin()
        B.ouvrir("images", "hors sujet", 2); B.ouvrir("images", "toujours hors sujet", 2)   # même passage : un 2e essai
        self.assertEqual(len(B.ouverts()), 1); self.assertEqual(B.ouverts()[0]["essais"], 2)
        self.assertEqual(B.note(), 90)
        B.fermer("images", 2, "écran de texte")
        self.assertEqual(B.note(), 100); self.assertEqual(B.resume()["graves_restants"], 0)
        B.saute("regard de l'IA")
        self.assertEqual(B.resume()["graves_restants"], 1)                                 # contrôle non fait : pas publiée seule


    def test_avant_publication(self):
        from robot import controle
        v = {"duree": 70, "description": "ok", "hashtags": ["#a", "#b", "#c"], "url": "file:///x", "controles": {"graves_restants": 1}}
        pb = controle.avant_publication(v, {"publication": {"compte": "buzz.insolite"}})
        self.assertTrue(any("grave" in p for p in pb)); self.assertTrue(any("adresse" in p for p in pb))
        self.assertFalse(any("grave" in p for p in controle.avant_publication(v, {"publication": {"compte": "x"}}, forcer=True)))


class TestAnalyseDesErreurs(unittest.TestCase):
    def test_journal_garde_les_erreurs(self):
        from robot import commun
        commun.noter("⚠️ « Sujet » abandonné : essai", "erreur")
        commun.ecrire("journal.json", {"evenements": []})          # comme un retour à la version en ligne
        commun.rejouer_journal()
        self.assertIn("abandonné", lire("journal.json")["evenements"][0]["texte"])
        commun.A_ENVOYER.clear()

    def test_verification_seulement_phrases_nouvelles(self):
        from robot import ia
        vu = {}
        def fausse_ia(consigne, texte, **k):
            vu["texte"] = texte
            return {"problemes": [{"phrase": 0, "correction": ""}, {"phrase": 2, "correction": "Il y a 3 chats."}]}, "test:modele"
        garde, ia.demander_json = ia.demander_json, fausse_ia
        try:
            s = {"phrases": [dict(voix="a", ecrit="Accroche."), dict(voix="b", ecrit="Fait vérifié."),
                             dict(voix="c", ecrit="Nouvelle phrase."), dict(voix="d", ecrit="Question ?")]}
            ecrire.verifier(s, [], seulement=[2])
        finally:
            ia.demander_json = garde
        self.assertIn("[À JUGER] Nouvelle", vu["texte"]); self.assertNotIn("[À JUGER] Accroche", vu["texte"])
        self.assertEqual(len(s["phrases"]), 4)                                  # la phrase 0 (non jugée) reste
        self.assertEqual(s["phrases"][2]["voix"], "Il y a trois chats.")        # corrigée, nombres en lettres

    def test_modele_retire_oublie(self):
        from robot import ia
        ia._mort("groq", "vieux-modele", 404, '{"message": "The model does not exist"}')
        self.assertIn(("groq", "vieux-modele"), ia._MORTS)


class TestJamaisAbandonnee(unittest.TestCase):
    def test_reprise_sur_le_meme_sujet(self):
        from robot import principal
        appels = []
        def fausse_fabrique(s, R, n, total, journal, format_, secours=False, etat=None, attendre=None):
            appels.append(secours)
            if len(appels) < 3:
                raise RuntimeError("panne passagère")
            return dict(id="v1", titre="t", duree=70, ecrans_illustres=5, statut="nouvelle")
        garde, principal.fabriquer = principal.fabriquer, fausse_fabrique
        dort, principal.time.sleep = principal.time.sleep, lambda s: None
        try:
            faites = principal.creer(1, libre="Un sujet libre")
        finally:
            principal.fabriquer = garde; principal.time.sleep = dort
        self.assertEqual(len(faites), 1); self.assertEqual(appels, [False, False, False])   # même sujet, 3e essai réussi
        self.assertEqual(lire("file.json")["videos"][0]["id"], "v1")                        # et sur le site

    def test_etape_ratee_reprise_seule(self):
        """Une étape qui plante recommence seule : les étapes d'avant ne sont jamais refaites."""
        from robot import principal, montage
        os.environ["SIMULATION"] = "1"
        comptes = {"ecrire": 0, "monter": 0}
        vrai_script = principal.script_simulation
        def script(s):
            comptes["ecrire"] += 1; return vrai_script(s)
        def monter(*a, **k):
            if k.get("dessiner") is False:                # vérification avant le dessin (22/12) : rien n'est dessiné
                return 70.0
            comptes["monter"] += 1
            if comptes["monter"] <= 4:                    # 3 essais dans l'étape + 1 dans la 1re reprise : puis ça passe
                raise RuntimeError("montage planté")
            return 70.0
        vrai_anime = montage.monter_anime
        principal.script_simulation, montage.monter_anime = script, monter
        dort, principal.time.sleep = principal.time.sleep, lambda s: None
        verif = principal.controle.controle_video
        principal.controle.controle_video = lambda *a, **k: {}
        mini, principal.montage.miniature = principal.montage.miniature, lambda *a: None
        try:
            faites = principal.creer(1, libre="Un sujet qui plante au montage")
        finally:
            principal.script_simulation, principal.time.sleep = vrai_script, dort
            montage.monter_anime = vrai_anime
            principal.controle.controle_video, principal.montage.miniature = verif, mini
            os.environ.pop("SIMULATION", None)
        self.assertEqual(len(faites), 1)
        self.assertEqual(comptes["ecrire"], 1)            # le texte n'a été écrit qu'une fois
        self.assertEqual(comptes["monter"], 5)
        self.assertEqual(faites[0]["reprises"], 1)


class TestQualite(unittest.TestCase):
    def test_coupes_sur_le_rythme(self):
        from robot import sons
        temps = sons.battements(sorted(glob.glob(os.path.join(RACINE, "sons", "musique", "neutre_*.mp3")))[0])
        self.assertGreater(len(temps), 20)
        ph = [dict(duree=2.37), dict(duree=3.11), dict(duree=1.9)]
        sons.caler_pauses(ph, temps)
        t = 0.0
        for p in ph[:-1]:
            t += p["duree"] + p["_pause"]
            self.assertTrue(0.08 <= p["_pause"] <= 0.45)
            self.assertLess(min(abs(b - t) for b in temps), 0.002)                 # l'écran suivant tombe sur un temps

    def test_zones_libres_tiktok(self):
        from robot import montage
        x, y = montage.LOGO_XY
        self.assertGreaterEqual(y, montage.ZONE_HAUT)                               # sous la loupe et « Pour toi »


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
class TestVideoComplete(unittest.TestCase):
    def test_essai_sans_reseau(self):
        env = dict(os.environ, SIMULATION="1")
        env.pop("GITHUB_ACTIONS", None)                  # sur GitHub aussi : ni Release, ni envoi dans le dépôt
        # (06/12) le robot lancé ici écrit dans le dossier de test de CE fichier (env ROBOT_DOCS) ; dans la série complète,
        # `lire` peut viser un autre dossier (robot.commun chargé avant par un autre fichier de tests) : on lit donc le fichier
        # directement, et on prend la vidéo NOUVELLE (d'autres tests laissent les leurs dans la file)
        file_json = os.path.join(env["ROBOT_DOCS"], "donnees", "file.json")

        def videos():
            try:
                with open(file_json, encoding="utf-8") as f:
                    return json.load(f).get("videos") or []
            except (OSError, ValueError):
                return []
        avant = {x.get("id") for x in videos()}
        r = subprocess.run([sys.executable, "-m", "robot.principal", "--libre", "Essai"], cwd=RACINE, env=env,
                           capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        v = next(x for x in videos() if x.get("id") not in avant)
        self.assertTrue(v["essai"]); self.assertGreater(v["duree"], 15)
        mp4 = glob.glob(os.path.join(TMP, "sortie", v["id"], "*.mp4"))
        self.assertTrue(mp4)
        dims = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                        "-of", "csv=p=0", mp4[0]], text=True).strip()
        self.assertEqual(dims, "1080,1920")


class TestFichiers(unittest.TestCase):
    def test_workflows_lisibles(self):
        import yaml
        for f in glob.glob(os.path.join(RACINE, ".github", "workflows", "*.yml")):
            with open(f, encoding="utf-8") as fh:
                d = yaml.safe_load(fh)
            self.assertIn("jobs", d, f); self.assertTrue(d.get("name"), f)

    def test_donnees_valides(self):
        for f in glob.glob(os.path.join(RACINE, "docs", "donnees", "*.json")):
            json.load(open(f, encoding="utf-8"))


from robot import depot  # noqa: E402
from robot.commun import ecrire as ecrire_donnees  # noqa: E402


# (04/12) créations coupées par GitHub (machine arrêtée pendant la voix, mémoire pleine) : reprises par la garde
class TestReprisesDesCreationsCoupees(unittest.TestCase):
    FICHIERS = ("garde.json", "journal.json", "file.json")

    def setUp(self):
        # les données du site sont communes à tous les tests : remises telles quelles à la fin
        self.sauve = {f: lire(f) for f in self.FICHIERS}
        self.anciens = depot.en_ligne, depot.enregistrer, publication_auto.creations_coupees, publication_auto.noter
        self.notes = []
        publication_auto.noter = lambda texte, *a, **k: self.notes.append(texte)       # rien dans le journal commun des tests
        depot.en_ligne = lambda: True
        depot.enregistrer = lambda f, m, **k: f()
        ecrire_donnees("garde.json", {"en_attente": []})
        ecrire_donnees("file.json", {"videos": []})
        self.actu = reglages_actualite(); self.actu.start()

    def tearDown(self):
        self.actu.stop()
        depot.en_ligne, depot.enregistrer, publication_auto.creations_coupees, publication_auto.noter = self.anciens
        for f, d in self.sauve.items():
            if d is not None:
                ecrire_donnees(f, d)

    def test_demande_retrouvee(self):
        self.assertEqual(publication_auto.demande_de("Créer 1 vidéo(s) buzz site", "creer (1, nv,b2)")["sujet"], "nv,b2")
        self.assertEqual(publication_auto.demande_de("Refaire v-1 (images)", "creer (1, )"), {"refaire": "v-1", "etape": "images", "origine": "reprise"})
        self.assertIsNone(publication_auto.demande_de("Créer 1 vidéo(s) buzz site", "creer (1, )"))     # sujet écrit à la main : inconnu

    def test_remise_en_file_une_fois_puis_arret(self):
        d = {"nombre": "1", "sujet": "nv", "format": "histoire", "origine": "reprise"}
        # 3 coupures du même sujet d'un coup : UNE seule création remise dans la file
        publication_auto.creations_coupees = lambda depuis: [(str(r), "creer (1, nv)", dict(d)) for r in (1, 2, 3)]
        E = lire("garde.json"); publication_auto.reprendre_coupees(E)
        G = lire("garde.json")
        self.assertEqual([x["inputs"] for x in G["en_attente"]], [d])
        publication_auto.reprendre_coupees(lire("garde.json"))                                         # passage suivant : rien de nouveau
        self.assertEqual(len(lire("garde.json")["en_attente"]), 1)
        # la reprise est partie (file vidée) puis coupée encore : 2e reprise, puis plus rien
        for run, attendu in (("4", 1), ("5", 0)):
            G = lire("garde.json"); G["en_attente"] = []; ecrire_donnees("garde.json", G)
            publication_auto.creations_coupees = lambda depuis, run=run: [(run, "creer (1, nv)", dict(d))]
            publication_auto.reprendre_coupees(lire("garde.json"))
            self.assertEqual(len(lire("garde.json")["en_attente"]), attendu)
        self.assertIn("Plus de reprise", self.notes[-1])


    def test_sujet_deja_fait_pas_repris(self):
        ecrire_donnees("file.json", {"videos": [{"id": "v", "titre": "Les Mongols", "sujet_id": "nv", "statut": "nouvelle"}]})
        publication_auto.creations_coupees = lambda depuis: [("9", "creer (1, nv)", {"nombre": "1", "sujet": "nv", "format": "histoire", "origine": "reprise"})]
        publication_auto.reprendre_coupees(lire("garde.json"))
        self.assertEqual(lire("garde.json")["en_attente"], [])


class TestFileDAttente(unittest.TestCase):
    def test_une_creation_par_place_libre(self):
        A = [{"inputs": {"sujet": "a"}}, {"inputs": {"refaire": "v1"}}, {"inputs": {"refaire": "v1"}}, {"inputs": {"sujet": "b"}}]
        self.assertEqual(publication_auto.a_lancer(A, 2), A[:2])
        self.assertEqual(publication_auto.a_lancer(A, 3), [A[0], A[1], A[3]])          # jamais deux fois la même vidéo
        self.assertEqual(publication_auto.a_lancer(A, 0), A[:1])


class TestVoixSelonLaMemoire(unittest.TestCase):
    def test_moins_de_calculs_si_peu_de_memoire(self):
        ancien = voix._memoire_dispo_go
        try:
            voix._memoire_dispo_go = lambda: 30
            self.assertEqual(voix.processus_voix(10, moteur="qwen", coeurs=4), 2)
            voix._memoire_dispo_go = lambda: 5
            self.assertEqual(voix.processus_voix(10, moteur="qwen", coeurs=4), 1)
            self.assertEqual(voix.processus_voix(1, moteur="qwen", coeurs=4), 1)
        finally:
            voix._memoire_dispo_go = ancien


if __name__ == "__main__":
    unittest.main()


class TestAuditCAN(unittest.TestCase):
    def test_hashtags_en_chaine(self):
        from robot import ecrire
        self.assertEqual(ecrire.liste_hashtags("#can2025 #senegal"), ["can2025", "senegal"])
        self.assertEqual(ecrire.liste_hashtags(["", "c", "a", "can2025"]), ["can2025"])


class TestVoixParallele(unittest.TestCase):
    def test_emotion_et_processus(self):
        from robot import voix
        self.assertEqual(voix.emotion("Imagine un titre volé.", premiere=True), 0.72)
        self.assertEqual(voix.emotion("Et toi, tu en penses quoi ?"), 0.65)
        self.assertEqual(voix.emotion("Le TAS a rendu sa décision."), 0.55)
        os.environ["CHATTERBOX_PROCESSUS"] = "3"
        try:
            self.assertEqual(voix.processus_voix(2), 2)
            self.assertEqual(voix.processus_voix(10), 3)
        finally:
            del os.environ["CHATTERBOX_PROCESSUS"]


class TestAudienceSecurite(unittest.TestCase):
    def test_niches_a_tour_de_role(self):
        from robot import publication_auto as P
        vrai = P.lire
        try:
            for n, attendu in ((0, "histoire"), (1, "et_si"), (2, "histoire")):
                P.lire = lambda nom, n=n: {"creation": {"2026-12-20": ["09:15"] * n}}
                self.assertEqual(P.format_auto({"creation": {"niches": ["histoire", "et_si"]}}), attendu)
                self.assertEqual(P.format_auto({"creation": {"niches": ["buzz"]}}), attendu)      # ancien thème : jamais
        finally:
            P.lire = vrai


class TestPhraseAbsurde(unittest.TestCase):
    def test_simplification_et_regle(self):
        from robot import controle, regles
        self.assertTrue(controle.phrase_absurde("18 7 18"))
        self.assertFalse(controle.phrase_absurde("Le Maroc peut encore faire appel."))
        avant = "Le Maroc peut encore saisir le Tribunal fédéral suisse pour contester le verdict."
        self.assertFalse(controle.simplification_valable(avant, "18 7 18"))
        self.assertFalse(controle.simplification_valable(avant, "Il fait beau aujourd'hui à Paris."))
        self.assertTrue(controle.simplification_valable(avant, "Le Maroc peut encore contester ce verdict en Suisse."))
        script = {"phrases": [dict(ecrit="Le titre revient au Sénégal !", media={"type": "photo"}),
                              dict(ecrit="18 7 18", media={"type": "photo"}),
                              dict(ecrit="Et toi, tu en penses quoi ? Dis-le en commentaire !")]}
        pbs = regles.verifier(script, [], None, None, "desc", "Et toi ?")
        self.assertIn("phrase_absurde", {p["regle"] for p in pbs})
        regles.reparer(script, [p for p in pbs if p["regle"] == "phrase_absurde"], [], {}, journal=lambda *_: None)
        self.assertEqual(len(script["phrases"]), 2)
        self.assertNotIn("phrase_absurde", {p["regle"] for p in regles.verifier(script, [], None, None, "desc", "Et toi ?")})


class TestProblemeDePhraseRetiree(unittest.TestCase):
    def test_probleme_clos_quand_la_phrase_est_retiree(self):
        """Une vidéo en simulation dont une phrase absurde est retirée par les règles : son problème de voix est clos."""
        from robot import principal, controle
        os.environ["SIMULATION"] = "1"
        vrai = principal.script_simulation
        def script(s):
            d = vrai(s)
            d["phrases"].insert(5, dict(voix="18 7 18", ecrit="18 7 18", ecran="", image=""))
            return d
        verif = controle.controle_video
        def faux_controle(fichier, sc, dossier, B, *a, **k):     # la voix de la phrase absurde est jugée mauvaise
            i = next((n for n, p in enumerate(sc["phrases"]) if p["ecrit"] == "18 7 18"), None)
            if i is not None:
                B.ouvrir("voix", "voix et sous-titres ne correspondent pas (0%)", controle.uid(sc, i))
            return {}
        principal.script_simulation, controle.controle_video = script, faux_controle
        try:
            faites = principal.creer(1, libre="Sujet avec une phrase absurde")
        finally:
            principal.script_simulation, controle.controle_video = vrai, verif
            os.environ.pop("SIMULATION", None)
        v = faites[0]
        self.assertNotIn("18 7 18", v["texte"])
        self.assertFalse([l for l in v["controles"]["lignes"] if not l["corrige"] and "0%" in l["probleme"]])


class TestCreditsIA(unittest.TestCase):
    def _avec(self, reponses):
        """reponses : {fournisseur: exception ou None (= répond)}"""
        from robot import credits, ia
        import urllib.error, io
        def appel(fourn, modele, messages, t, m, timeout=180, json_libre=False):
            e = reponses.get(fourn)
            if e:
                raise urllib.error.HTTPError("u", e[0], "x", {}, io.BytesIO(e[1].encode()))
            return '{"ok": true}'
        ancien, env = ia._appel, dict(os.environ)
        ia._appel = appel
        for f in ia.ORDRE:
            if ia.FOURNISSEURS[f]["cle"]:            # OVH : appelé sans clé
                os.environ[ia.FOURNISSEURS[f]["cle"]] = "x"
        avant_or = ia._modeles_openrouter
        ia._modeles_openrouter = lambda vision=False: ("m:free",)
        try:
            return credits.verifier(1, 0, journal=lambda *_: None)
        finally:
            ia._appel, ia._modeles_openrouter = ancien, avant_or
            os.environ.clear(); os.environ.update(env)

    def test_saturees_mise_en_attente(self):
        ok, resume, detail = self._avec({"mistral": (402, "You need a subscription"), "groq": (429, "Rate limit (RPD) per day"),
                                         "gemini": (429, "quota per day"), "openrouter": (429, "free-models-per-day"),
                                         "github": (429, "UserByModelByDay"), "cerebras": (429, "tokens per day"),
                                         "cloudflare": (429, "daily neurons"), "zai": (429, "quota")})
        self.assertFalse(ok)
        self.assertIn("abonnement", detail["mistral"]["raison"])
        self.assertIn("limite du jour", detail["openrouter"]["raison"])

    def test_assez_d_ia(self):
        ok, resume, detail = self._avec({"mistral": (402, "You need a subscription")})
        self.assertTrue(ok, resume)

    def test_places(self):
        from robot import credits
        self.assertEqual(credits.places(0), credits.MAX_EN_MEME_TEMPS)
        self.assertEqual(credits.places(5), 0)

    def test_fournisseur_sans_abonnement_plus_essaye(self):
        from robot import ia
        ia._SAUTES.discard("mistral")
        ia._mort("mistral", "m", 402, '{"message":"You need a subscription to access this API."}')
        self.assertIn("mistral", ia._SAUTES)
        ia._SAUTES.discard("mistral")


class TestPrononciation(unittest.TestCase):
    def test_mise_en_forme_et_sigles(self):
        from robot import prononciation as P
        d = {"Ferguson": "Feurgueusonne"}
        t = P.pour_voix("Bob Ferguson accuse l'ICE et la FIFA, à 18h30, n° 3, Louis XIV, 50 %.", d)
        self.assertIn("Feurgueusonne", t)
        self.assertIn("i cé eu", t)
        self.assertIn("fifa", t)
        self.assertIn("dix-huit heures trente", t)
        self.assertIn("numéro trois", t)
        self.assertIn("Louis quatorze", t)          # (12/12) chiffres romains lus
        self.assertIn("pour cent", t)
        self.assertEqual(P.pour_voix("le 1er et la 2e", {}), "le premier et la deuxième")

    def test_candidats_et_espeak(self):
        from robot import prononciation as P
        entendus = [(m, 0, 0) for m in "Le gouverneur Bob a parlé".split()]
        self.assertEqual(P.candidats("Le gouverneur Bob Ferguson a parlé.", entendus), ["Ferguson"])
        self.assertEqual(P.candidats("Le gouverneur a parlé longuement.", [(m, 0, 0) for m in "Le gouverneur a parlé".split()]), [])
        francais = P.ipa_vers_francais(P.ipa("Ferguson"))
        if francais:                                  # eSpeak-NG présent (installé avec Kokoro)
            self.assertTrue(francais.startswith("f"))

    def test_l_auteur_passe_avant_le_robot(self):
        from robot import prononciation as P, commun
        vrai = commun.lire
        commun.lire = lambda n: {"mots": {"Gueye": {"dire": "Gaille", "source": "robot"}, "Newsom": {"dire": "Niouzeum", "source": "auteur"}}}
        try:
            P._DICO["charge"] = None
            d = P.charger()
        finally:
            commun.lire = vrai; P._DICO["charge"] = None
        self.assertEqual(d["Gueye"], "Gaille"); self.assertEqual(d["Newsom"], "Niouzeum")


class TestModelesDeSecours(unittest.TestCase):
    def test_retires_sautes_et_secours_ajoutes(self):
        from robot import ia
        ancien = dict(ia._EN_LIGNE)
        ia._EN_LIGNE.update({
            "groq": {"openai/gpt-oss-120b": {"context_window": 131072}, "qwen/qwen3.8-27b": {},
                     "meta-llama/llama-4-nouveau": {"context_window": 131072}, "whisper-large-v3": {},
                     "playai-tts": {}, "nouveau-modele": {"context_window": 32000}},
            "mistral": {"mistral-small-latest": {"capabilities": {"vision": True}},
                        "pixtral-large-latest": {"capabilities": {"vision": True, "completion_chat": True}},
                        "mistral-embed": {"capabilities": {}}},
            "gemini": {"gemini-flash-latest": {}, "gemini-3-flash": {}, "gemini-2.5-flash-preview-tts": {},
                       "gemini-2.5-flash-image": {}, "gemini-3.1-flash-lite-image": {},
                       "text-embedding-004": {}}})
        try:
            g = ia.modeles("groq")
            self.assertEqual(g[0], "openai/gpt-oss-120b")                  # préféré encore publié, en tête
            self.assertNotIn("openai/gpt-oss-20b", g)                      # préféré retiré : sauté
            self.assertIn("nouveau-modele", g)                             # secours ajouté
            self.assertFalse({"whisper-large-v3", "playai-tts"} & set(g))
            gv = ia.modeles("groq", vision=True)
            self.assertEqual(gv[0], "qwen/qwen3.8-27b")
            self.assertIn("meta-llama/llama-4-nouveau", gv)
            self.assertNotIn("nouveau-modele", gv)
            mv = ia.modeles("mistral", vision=True)
            self.assertEqual(mv, ("mistral-small-latest", "pixtral-large-latest"))
            gm = ia.modeles("gemini", vision=True)
            self.assertEqual(gm, ("gemini-flash-latest", "gemini-3-flash"))
        finally:
            ia._EN_LIGNE.clear(); ia._EN_LIGNE.update(ancien)

    def test_liste_inconnue_garde_les_preferes(self):
        from robot import ia
        ancien = dict(ia._EN_LIGNE)
        ia._EN_LIGNE["groq"] = None
        try:
            self.assertEqual(ia.modeles("groq"), ia.FOURNISSEURS["groq"]["modeles"])
        finally:
            ia._EN_LIGNE.clear(); ia._EN_LIGNE.update(ancien)


class TestLimiteDuJour(unittest.TestCase):
    def test_gemini_seul_le_modele_ecarte(self):
        from robot import ia
        ia._mort("gemini", "gemini-flash-latest", 429, '{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}')
        self.assertIn(("gemini", "gemini-flash-latest"), ia._MORTS)
        self.assertNotIn("gemini", ia._SAUTES)
        ia._mort("gemini", "gemini-2.5-flash", 429, "You exceeded your current quota, please check your plan and billing details.")
        self.assertIn(("gemini", "gemini-2.5-flash"), ia._MORTS)
        self.assertNotIn("gemini", ia._SAUTES)
        ia._MORTS.discard(("gemini", "gemini-2.5-flash"))
        ia._mort("mistral", "m", 402, '{"message": "You need a subscription"}')
        self.assertIn("mistral", ia._SAUTES); ia._SAUTES.discard("mistral")
        ia._mort("openrouter", "x:free", 429, "Rate limit exceeded: free-models-per-day")
        self.assertIn("openrouter", ia._SAUTES)
        ia._MORTS.discard(("gemini", "gemini-flash-latest")); ia._SAUTES.discard("openrouter")


class TestPublierAVerifier(unittest.TestCase):
    def test_description_vide_remplacee(self):
        from robot.controle import description_secours
        v = {"titre": "Bois de l'Arche", "description": "  ", "question": "Tu y crois ?"}
        self.assertEqual(description_secours(v), "Bois de l'Arche 👀\nTu y crois ?")
        self.assertEqual(description_secours({"titre": "x", "description": "déjà là"}), "déjà là")

    def test_a_verifier_cochee_puis_retiree(self):
        from robot import commande
        file = {"videos": [{"id": "v1", "titre": "T", "statut": "a_verifier"}]}
        anciens = commande.lire, commande.ecrire, commande.noter, commande.publier.mettre_a_jour
        commande.lire = lambda n: file; commande.ecrire = lambda n, d: None; commande.noter = lambda *a, **k: None
        commande.publier.mettre_a_jour = lambda f: f
        try:
            commande.appliquer("a_publier", "v1", "")
            self.assertEqual(file["videos"][0]["statut"], "a_publier"); self.assertTrue(file["videos"][0]["force"])
            commande.appliquer("retirer", "v1", "")
            self.assertEqual(file["videos"][0]["statut"], "a_verifier"); self.assertNotIn("force", file["videos"][0])
        finally:
            commande.lire, commande.ecrire, commande.noter, commande.publier.mettre_a_jour = anciens


class TestAuditComplet(unittest.TestCase):

    def test_buffer_sans_reponse_jamais_renvoye(self):
        from robot import publier
        appels = []
        anciens = publier._gql, publier.compte
        publier.compte = lambda R: {"id": "c", "nom": "n"}
        def gql(req):
            appels.append(req)
            raise publier.ErreurBuffer("Buffer injoignable : timed out")
        publier._gql = gql
        try:
            with self.assertRaises(publier.ErreurBuffer):
                publier.envoyer({"url": "https://x/v.mp4", "description": "d", "hashtags": []}, {})
            self.assertEqual(len(appels), 1)                  # UN seul envoi : jamais de double publication
        finally:
            publier._gql, publier.compte = anciens


class TestTousLesFichiers(unittest.TestCase):
    def test_chaque_fichier_du_robot_se_charge(self):
        """25/11 : sante.py cassé (commentaire au milieu d'une ligne) sans qu'aucun test ne le voie."""
        import importlib, pkgutil, robot
        for m in pkgutil.iter_modules(robot.__path__):
            if m.name != "chatterbox_voix":                   # tourne dans son propre espace Python
                importlib.import_module(f"robot.{m.name}")


class TestIADeSecours(unittest.TestCase):
    def test_github_models_et_cles_facultatives(self):
        from robot import ia
        ancien, env = dict(ia._EN_LIGNE), dict(os.environ)
        ia._EN_LIGNE["github"] = {"openai/gpt-4.1-mini": {"supported_input_modalities": ["text", "image"]},
                                  "openai/gpt-4o-mini": {"supported_input_modalities": ["text", "image"]},
                                  "deepseek/deepseek-r1": {"supported_input_modalities": ["text"], "rate_limit_tier": "custom"},
                                  "openai/text-embedding-3-small": {"supported_input_modalities": ["text"], "rate_limit_tier": "embeddings"}}
        try:
            self.assertEqual(ia.modeles("github", vision=True)[:2], ("openai/gpt-4.1-mini", "openai/gpt-4o-mini"))
            self.assertNotIn("deepseek/deepseek-r1", ia.modeles("github", vision=True))      # ne voit pas les images
            self.assertNotIn("openai/text-embedding-3-small", ia.modeles("github"))
            os.environ.pop("CLOUDFLARE_ACCOUNT_ID", None); os.environ["CLOUDFLARE_API_TOKEN"] = "x"
            self.assertFalse(ia.a_cle("cloudflare"))                                         # il faut aussi le n° de compte
            os.environ["CLOUDFLARE_ACCOUNT_ID"] = "abc"
            self.assertTrue(ia.a_cle("cloudflare"))
            self.assertIn("abc", ia.FOURNISSEURS["cloudflare"]["url"].format(**os.environ))
            self.assertNotIn("github", ia.VISION_ORDRE)          # GitHub Models fermé le 30/07/2026
            self.assertNotIn("github", ia.ORDRE)
            self.assertNotIn("github", [f for f, _ in ia.GRANDS])
        finally:
            ia._EN_LIGNE.clear(); ia._EN_LIGNE.update(ancien); os.environ.clear(); os.environ.update(env)


class TestPhonetiqueEtBruitages(unittest.TestCase):
    """27/11 : prononciation française de référence (WikiPron), mots courants (Lexique) ; bruitages des reconstitutions."""

    def test_api_vers_ecrit(self):
        from robot import phonetique
        self.assertEqual(phonetique.api_fr_vers_ecrit("w a ʃ i ŋ t ɔ n"), "ouachingtonne")
        self.assertEqual(phonetique.api_fr_vers_ecrit("ʒ ɑ̃"), "jan")
        self.assertEqual(phonetique.api_fr_vers_ecrit("s j a t œ l"), "syateule")

    def test_hors_ligne_sans_plantage(self):
        from robot import phonetique
        anciens = phonetique._PRON, phonetique._MOTS
        try:
            phonetique._PRON, phonetique._MOTS = {"Seattle": ["sjatœl"]}, {"camion"}
            phonetique._COMPLET["fr"] = {}
            self.assertEqual(phonetique.api_fr("Seattle"), "sjatœl")
            self.assertEqual(phonetique.api_fr("Inconnu"), "")
            self.assertTrue(phonetique.mot_courant("Camion"))
        finally:
            phonetique._PRON, phonetique._MOTS = anciens
            phonetique._COMPLET.pop("fr", None)


    def test_nombres_accordes(self):
        from robot import nombres, phonetique
        anciens = dict(phonetique.GENRES)
        try:
            phonetique.GENRES.update({"victimes": "f", "victime": "f", "morts": "m", "mort": "m"})
            self.assertEqual(nombres.dire_les_nombres("31 victimes"), "trente-et-une victimes")
            self.assertEqual(nombres.dire_les_nombres("31 morts"), "trente-et-un morts")
        finally:
            phonetique.GENRES.clear(); phonetique.GENRES.update(anciens)


    def test_noms_etrangers_avant_la_voix(self):
        """27/11 : « Ring Road » mal prononcé → noms étrangers (toutes langues) préparés avant la 1re prise."""
        from unittest import mock
        from robot import prononciation as P, ia
        P.APPRIS.clear()
        rep = ({"mots": [{"mot": "Ring Road", "langue": "en", "dire": "Rinng Rôde"},
                         {"mot": "Mostafa Madbouly", "langue": "ar", "dire": "Moustafa Madbouli"}]}, "essai")
        with mock.patch.object(ia, "demander_json", return_value=rep):
            P.preparer_etrangers(["Incendie sur le Ring Road, a dit Mostafa Madbouly."], journal=lambda *_: None)
        self.assertIn("Rinng Rôde", P.pour_voix("Incendie sur le Ring Road."))
        self.assertIn("Moustafa Madbouli", P.pour_voix("Mostafa Madbouly a parlé."))
        P.APPRIS.clear()


class TestCiternePercutee(unittest.TestCase):
    """27/11 : une citerne percutée se déchire et perd son carburant juste après l'impact (toutes les vidéos)."""

    def test_moteur_dechire_la_citerne(self):
        js = open(os.path.join(os.path.dirname(__file__), "..", "robot", "rendu", "scenes3d.js"), encoding="utf-8").read()
        self.assertIn("function dechirer(", js)
        self.assertIn("MASSES", js)
        self.assertIn("Raycaster(depart", js)       # le trou est posé SUR la tôle, jamais dans le vide


class TestGizehR4(unittest.TestCase):
    """28/11 : défauts de la vidéo de Gizeh r4 (accroche sans feu, feu qui cachait le renversement, « renverse » sans
    « se », feux jamais éteints, voiture accidentée qui repartait)."""
    def test_verbes_pronominaux(self):
        from robot.langue import pronominaux as P
        self.assertEqual(P("un camion-citerne chargé de carburant renverse sur le périphérique"),
                         "un camion-citerne chargé de carburant se renverse sur le périphérique")
        self.assertEqual(P("L'avion écrase dans un champ"), "L'avion s'écrase dans un champ")
        for juste in ("Le camion se renverse sur la route", "le policier la renverse sur le sol",
                      "il renverse un piéton sur le trottoir", "Le feu s'est propagé aux maisons"):
            self.assertEqual(P(juste), juste)

    def _scene(self):
        return dict(type="3d", decor="autoroute",
                    objets=[dict(id="c", type="citerne", voie=2, position=0), dict(id="v", type="voiture", voie=2, position=-30),
                            dict(id="b", type="bus", voie=1, position=20)],
                    actions=[dict(objet="v", faire="heurter", cible="c", phrase=2, duree=2.2),
                             dict(objet="c", faire="se_coucher", phrase=2, duree=1.0, retard=2.5),
                             dict(objet="c", faire="bruler", phrase=2, duree=1.0, retard=2.5),
                             dict(objet="b", faire="bruler", phrase=4, duree=1.0),
                             dict(objet="v", faire="avancer", phrase=8, duree=2.0, vers_position=0)])


class TestGizehR5(unittest.TestCase):
    """28/11 : défauts de la vidéo de Gizeh r5 (foule sur l'autoroute dès la 1re seconde, caméra dans le brasier, bulldozer
    jamais montré, épaves restées après la réouverture, « BUZZ INSOLITE » pour 31 morts, même fait raconté deux fois)."""
    PHRASES = ["Flammes géantes.", "Un camion-citerne se renverse à Warraq.", "La voiture percute la citerne.", "Le feu prend.",
               "Les bus brûlent.", "31 morts.", "21 blessés.", "40 ambulances arrivent.",
               "Un bulldozer dégage la carcasse devant la foule rassemblée.", "Le conducteur est arrêté.",
               "Après plusieurs heures, la route est rouverte à la circulation.", "Le ministre se rend sur place.", "Et toi ?"]

    def _scene(self, accroche=False):
        return dict(type="3d", decor="autoroute", accroche=accroche,
                    objets=[dict(id="c", type="citerne", voie=2, position=0), dict(id="v", type="voiture", voie=2, position=-30),
                            dict(id="b", type="bus", voie=1, position=-160), dict(id="foule", type="foule", voie=3, position=-5),
                            dict(id="amb", type="ambulance", voie=1, position=-200), dict(id="bull", type="bulldozer", voie=1, position=-10),
                            dict(id="auto", type="voiture", voie=1, position=-140)],
                    actions=[dict(objet="c", faire="avancer", phrase=2, duree=3, vers_position=0),
                             dict(objet="v", faire="heurter", cible="c", phrase=2, duree=2.2),
                             dict(objet="c", faire="bruler", phrase=3, duree=1.0),
                             dict(objet="b", faire="avancer", phrase=2, duree=3, vers_position=-20),
                             dict(objet="b", faire="bruler", phrase=4, duree=1.0),
                             dict(objet="amb", faire="avancer", phrase=7, duree=3, vers_position=-22),
                             dict(objet="bull", faire="avancer", phrase=8, duree=2, vers_position=0),
                             dict(objet="auto", faire="avancer", phrase=10, duree=3, vers_position=80)])


    def test_meme_fait_raconte_deux_fois(self):
        from robot import regles
        ph = [{"ecrit": x} for x in ("Flammes géantes.", "Mercredi, un camion-citerne se renverse à Warraq.",
                                     "Le camion se renverse directement sur cette voie rapide.", "Une explosion secoue le quartier.",
                                     "Une deuxième explosion suit.", "Et toi ?")]
        self.assertEqual(regles.repetitions(ph), [(2, 1)])

    def test_phrase_retiree_aussi_du_storyboard(self):
        from robot import commun
        s = {"phrases": [{"ecrit": str(k)} for k in range(5)],
             "animation": {"cles": {"0": ["a"], "3": ["c"]},
                           "scenes": [{"phrases": [0]}, {"phrases": [2], "actions": [{"phrase": 2}]},
                                      {"phrases": [1, 3], "rouvert": 3, "cadres": {"3": "large", "1": "face"}}, {"phrases": [4]}]}}
        commun.retirer_phrase(s, 2)
        a = s["animation"]
        self.assertEqual(len(s["phrases"]), 4)
        self.assertEqual([x["phrases"] for x in a["scenes"]], [[0], [1, 2], [3]])
        self.assertEqual(a["scenes"][1], {"phrases": [1, 2], "rouvert": 2, "cadres": {"2": "large", "1": "face"}})
        self.assertEqual(a["cles"], {"0": ["a"], "2": ["c"]})


class TestDictionnairesPhonetiques(unittest.TestCase):
    """28/11 : « Caire » appris « Kaïr » par erreur → dictionnaire mondial écrit à la main + Wiktionnaire français COMPLET."""

    def setUp(self):
        from robot import phonetique, prononciation
        self.F, self.P = phonetique, prononciation
        self.ancien = dict(phonetique._COMPLET)
        phonetique._COMPLET.update({"fr": {"Caire": "kɛʁ", "Pyongyang": "pjɔ̃ɡjɑ̃ɡ", "Netanyahou": "netanyau"}, "en": {}})
        prononciation._DICO["charge"] = None

    def tearDown(self):
        self.F._COMPLET.clear(); self.F._COMPLET.update(self.ancien)
        self.P._DICO["charge"] = None

    def test_dictionnaire_mondial(self):
        m = self.F.monde()
        self.assertGreater(len(m), 300)
        self.assertEqual(m["Caire"], "Caire")                        # protégé : lu tel quel
        self.assertEqual(m["Shenzhen"], "Chènne-djène")

    def test_erreur_apprise_corrigee(self):
        from unittest import mock
        with mock.patch("robot.commun.lire", return_value={"mots": {"Caire": {"dire": "Kaïr", "source": "robot"},
                                                                    "Bidule": {"dire": "Bidoul", "source": "auteur"}}}):
            d = self.P.charger()
        self.assertNotIn("Caire", d)                                 # l'erreur du robot est retirée
        self.assertEqual(d["Bidule"], "Bidoul")                      # l'auteur garde toujours le dernier mot
        t = self.P.pour_voix("Un camion s'est renversé au Caire, près du square, à Shenzhen.", d)
        self.assertIn("Caire", t); self.assertIn("square", t); self.assertIn("Chènne-djène", t)

    def test_wiktionnaire_complet_et_conversion(self):
        self.assertEqual(self.F.api_fr("Caire"), "kɛʁ")
        self.assertEqual(self.F.api_fr_vers_ecrit(self.F.api_fr("Pyongyang")), "pyong-yang")
        self.assertEqual(self.F.api_fr_vers_ecrit(self.F.api_fr("Netanyahou")), "nétanyaou")
        self.assertEqual(self.F.references("Caire")[0], ("fr", "kɛʁ"))

    def test_rien_appris_sur_un_nom_du_dictionnaire(self):
        from unittest import mock
        ecrit = {}
        with mock.patch("robot.commun.lire", return_value={"mots": {}}), \
                mock.patch("robot.commun.ecrire", side_effect=lambda nom, f: ecrit.update(f)), \
                mock.patch("robot.depot.enregistrer", side_effect=lambda f, msg: f()):
            self.P.enregistrer_appris({"Caire": "Kaïr", "Zorglub": "Zorgloub"}, journal=lambda *a: None)
        self.assertNotIn("Caire", ecrit["mots"]); self.assertIn("Zorglub", ecrit["mots"])


class TestVoixQwenParDefaut(unittest.TestCase):
    """28/11 : l'auteur préfère Qwen3 → voix d'homme par défaut ; panne = Chatterbox (homme), puis Kokoro (femme)."""

    def test_defaut(self):
        import json
        from robot import commun
        # (04/12) choix de l'auteur après écoute : le narrateur inventé (Qwen3-TTS, clonage complet)
        self.assertIn('"voix": "qwen-epique"', open(commun.__file__, encoding="utf-8").read())
        self.assertEqual(json.load(open("docs/donnees/reglages.json", encoding="utf-8"))["video"]["voix"], "qwen-epique")

    def test_ordre_des_secours(self):
        from unittest import mock
        from robot import voix
        essais = []

        def panne(textes, bruts, emotions=None, moteur="chatterbox", journal=print, **_):
            essais.append(moteur); raise RuntimeError("panne")
        with mock.patch.object(voix, "_chatterbox", side_effect=panne), \
                mock.patch.object(voix, "_dire_kokoro", side_effect=RuntimeError("stop")):
            with self.assertRaises(RuntimeError):
                voix._preparer([{"voix": "Bonjour à tous.", "son": "/tmp/x.wav"}], "qwen-bernard", 0.8, journal=lambda *a: None)
        self.assertEqual(essais, ["qwen", "chatterbox"])


class TestControle3DAvantRendu(unittest.TestCase):
    """28/11 (« la construction met une éternité ») : la 3D est regardée sur des images fixes AVANT le rendu, une seule fois."""

    def test_images_seulement_du_motion_design(self):
        from unittest import mock
        from robot import controle
        script = {"animation": {"style": "explication"}, "phrases": [{"ecrit": "Carte.", "duree": 3}, {"ecrit": "Le choc.", "duree": 3}, {"ecrit": "Le feu.", "duree": 3}]}
        sb = {"scenes": [{"type": "carte", "debut": 0}, {"type": "3d", "debut": 3}, {"type": "chiffre", "debut": 6}]}
        vus = {}

        def apercus(sb_, temps, dossier, journal=print):
            vus["temps"] = temps
            return [os.path.join(dossier, f"img{k:02d}.jpg") for k in range(len(temps))]
        B = mock.Mock()
        with mock.patch("robot.realisateur.apercus", side_effect=apercus), \
                mock.patch("os.path.exists", return_value=True), mock.patch("os.path.getsize", return_value=10), \
                mock.patch.object(controle, "_regarder_anime", return_value={1: ("motion design : vide", "anime")}):
            f = controle.regarder_3d_avant_rendu(script, sb, [0, 3, 6], "/tmp", B, journal=lambda *a: None)
        self.assertEqual(len(vus["temps"]), 2)                       # toutes sauf la question finale
        self.assertEqual(f, {1: ("motion design : vide", "anime")})
        self.assertEqual(controle.regarder_3d_avant_rendu(script, sb, [0, 3, 6], "/tmp", B, sans_ia=True), {})

    def test_machines_selon_les_places_libres(self):
        from unittest import mock
        from robot import realisateur
        en_cours = json.dumps([{"workflowName": "Créer des vidéos"}, {"workflowName": "Métronome"}])
        rep = lambda *a, **k: mock.Mock(returncode=0, stdout=en_cours if "in_progress" in a else "[]")
        with mock.patch.object(realisateur, "_gh", side_effect=rep):
            self.assertEqual(realisateur.places_libres(), 20 - 2 - 3)          # création = 2, métronome = 1
        with mock.patch.object(realisateur, "_gh", return_value=mock.Mock(returncode=1, stdout="")):
            self.assertIsNone(realisateur.places_libres())


class TestRedessinPartiel(unittest.TestCase):
    """28/11 (idée de l'auteur) : contrôle final sur la vidéo finie + seuls les passages corrigés redessinés."""

    def test_image_changee(self):
        import tempfile
        from PIL import Image, ImageDraw
        from robot import realisateur
        d = tempfile.mkdtemp()
        a, b, c = (os.path.join(d, n) for n in ("a.png", "b.png", "c.png"))
        Image.new("RGB", (270, 480), (30, 40, 60)).save(a)
        Image.new("RGB", (270, 480), (30, 40, 60)).save(b)
        im = Image.new("RGB", (270, 480), (30, 40, 60)); ImageDraw.Draw(im).rectangle((20, 40, 120, 60), fill=(220, 30, 30)); im.save(c)
        self.assertFalse(realisateur.image_changee(a, b))
        self.assertTrue(realisateur.image_changee(a, c))              # une étiquette changée se voit


    def test_duree_changee_rendu_complet(self):
        import tempfile
        from robot import realisateur
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "a.json"), "w") as f:
            json.dump({"duree": 30}, f)
        self.assertIsNone(realisateur.rendre_partiel(os.path.join(d, "a.json"), {"duree": 31}, "x.mp4", os.path.join(d, "y.mp4")))


class TestCorrectionsGizehR8(unittest.TestCase):
    """28/11, Gizeh r8 : carte sans épingle (« Le Caire » introuvable), étiquette coupée, plan rapproché sur le bulldozer."""

    def test_lieu_hors_ligne_verifie_le_pays(self):
        from robot import carte
        ancien = carte._VILLES
        try:
            carte._VILLES = {"caire": [(30.06, 31.25, 9e6, {"egypte", "egypt", "eg", "le caire"})],
                             "middletown": [(40.39, -74.12, 66000, {"new jersey", "etats-unis", "united states", "us"})]}
            self.assertEqual(carte._geonames("Le Caire, Égypte")["lat"], 30.06)
            self.assertIsNone(carte._geonames("Middletown, Iowa"))           # jamais une autre ville du même nom
        finally:
            carte._VILLES = ancien


class TestProfondeurNvidia(unittest.TestCase):
    """(04/12, vidéo Nvidia jugée « assez nulle » par l'auteur) : dossier du sujet, grands modèles, fiches d'explication,
    salle d'audience, phrases coupées, Markdown, familles."""

    def _script(self, phrases):
        return {"phrases": [{"ecrit": t, "voix": t} for t in phrases], "titre": "Nvidia"}

    def test_dossier_nettoye_et_trie(self):
        from robot import dossier as DS
        d = DS.nettoyer({"essentiel": "x", "points": ["petit fait", {"fait": "gros fait", "importance": 9}, {"fait": ""}],
                         "personnes": [{"nom": "Jensen Huang", "qui": "patron de Nvidia"}, {"nom": ""}],
                         "termes": [{"terme": "10-Q", "explication": ""}, {"terme": "puce H20", "explication": "processeur d'IA"}],
                         "citations": [{"texte": "court"}, {"texte": "« Je ne me souviens pas »", "auteur": "J. Huang"}]})
        self.assertEqual([p["fait"] for p in d["points"]], ["gros fait", "petit fait"])
        self.assertEqual(len(d["personnes"]), 1); self.assertEqual(d["personnes"][0]["emoji"], "👤")
        self.assertEqual([t["terme"] for t in d["termes"]], ["puce H20"])
        self.assertEqual(d["citations"][0]["texte"], "Je ne me souviens pas")
        self.assertIn("Jensen Huang", DS.texte_pour_ia(d))


    def test_phrase_coupee_et_date(self):
        from robot import regles
        self.assertTrue(regles.phrase_coupee("Jensen Huang, 63 ans, dirige Nvidia depuis."))
        self.assertTrue(regles.phrase_coupee("Jeudi 3 décembre, il reconnaît :."))
        self.assertFalse(regles.phrase_coupee("Jensen Huang dirige Nvidia depuis 1993."))
        self.assertEqual(regles._sans_date("Il dirige Nvidia depuis 1993.", ["1993"]), "Il dirige Nvidia.")

    def test_vouvoiement_dans_une_citation(self):
        from robot import regles
        self.assertFalse(regles.VOUVOIEMENT.search("Il répond : « Vous savez, je ne sais pas. »"))

    def test_markdown_et_coupe_apres_deux_points(self):
        from robot import coherence
        sc = self._script(["Il répond : **Je ne sais pas** devant le Sénat.", "Et toi ?"])
        coherence.sans_markdown(sc, journal=lambda *a: None)
        self.assertNotIn("*", sc["phrases"][0]["ecrit"])
        mots = "Jeudi le patron de Nvidia reconnaît : les puces ont été vendues et elles sont arrivées en Chine".split()
        k = coherence._point_de_coupe(mots)
        self.assertTrue(k is None or not mots[k - 1].endswith(":"))


    def test_grands_modeles_d_abord(self):
        from robot import ia
        with mock.patch.object(ia, "disponibles", return_value=["mistral", "groq"]), \
             mock.patch.object(ia, "modeles", side_effect=lambda f, vision=False: [f + "-petit"]):
            essais = ia.ordre_des_essais(grand=True)
            self.assertEqual(essais[0], ("groq", "openai/gpt-oss-120b"))
            self.assertEqual(ia.ordre_des_essais(), [("mistral", "mistral-petit"), ("groq", "groq-petit")])

    def test_jamais_de_musique_joyeuse_sur_un_drame(self):
        from robot import familles
        self.assertEqual(familles.humeur("L'éruption fait 3 000 victimes.", "joie"), "tension")
        self.assertEqual(familles.humeur("Un empire naît.", "epique"), "epique")


class TestTexteDaNang(unittest.TestCase):
    """04/12 (sauvetage de Da Nang) : anglicisme, jargon, âge redit, récit dans le désordre, même fait dit deux fois."""
    def _sc(self, phrases):
        return {"phrases": [{"ecrit": p, "voix": p} for p in phrases]}

    def test_style_propre(self):
        from robot.coherence import style_propre
        sc = self._sc(["Une seconde avant le train !", "Than Nhon, 59 ans, le voit et fonce.",
                       "Un passage à niveau, au point kilométrique huit cent soixante-dix-sept, près de Tam Anh, sonne.",
                       "Il rush vers les rails.", "Than Nhon, cinquante-neuf ans, il quitte son scooter.", "Le rush des soldes.", "Et toi ?"])
        style_propre(sc, journal=lambda *a: None)
        e = [p["ecrit"] for p in sc["phrases"]]
        self.assertEqual(e[1], "Than Nhon, 59 ans, le voit et fonce.")
        self.assertEqual(e[2], "Un passage à niveau, près de Tam Anh, sonne.")
        self.assertEqual(e[3], "Il se rue vers les rails.")
        self.assertEqual(e[4], "Than Nhon quitte son scooter.")
        self.assertEqual(e[5], "La ruée des soldes.")
        self.assertEqual(sc["phrases"][3]["voix"], e[3])


    def test_freinage_dit_deux_fois(self):
        from robot.regles import repetitions
        ph = [{"ecrit": t} for t in ["A.", "Le train arrive.", "Son freinage d'urgence évite une catastrophe.",
                                       "Le train freine en urgence, évitant le pire.", "Et toi ?"]]
        self.assertEqual(repetitions(ph), [(3, 2)])


class TestCoupesSuresNvidia(unittest.TestCase):
    """05/12 (vidéo Nvidia bloquée : « écran 17 : vous au lieu de tu ») : une phrase n'est jamais coupée dans une citation,
    avant « qui… », ni au milieu d'un groupe (« commission. / Des Affaires étrangères, a menacé ») ; une fin de citation
    seule n'est pas un vouvoiement."""
    def test_coupes(self):
        from robot import controle, coherence as C
        for t in ["Tim Scott a averti Huang : « Si la sécurité nationale a été compromise, vous pourriez être tenu pour responsable. »",
                  "Brian Mast, président de la commission des Affaires étrangères, a menacé de convoquer le conseil de Nvidia.",
                  "Brian Mast note que Tim Teter maîtrisait les détails, contrairement à Jensen Huang, qui avait répondu « je ne sais pas »."]:
            self.assertIsNone(C._point_de_coupe(t.split()))
            self.assertEqual(len(controle.couper_en_deux({"ecrit": t, "voix": t})), 1)
        t = "Le ministère a levé son niveau d'alerte, le procureur général a ouvert une instruction judiciaire sur les causes."
        self.assertEqual(len(controle.couper_en_deux({"ecrit": t, "voix": t})), 2)

    def test_fin_de_citation(self):
        from robot.regles import VOUVOIEMENT
        self.assertIsNone(VOUVOIEMENT.search("La sécurité a été compromise, vous pourriez être tenu responsable. »"))
        self.assertIsNone(VOUVOIEMENT.search("Elle lance : « Je ne crois aucun mot de ce que vous"))
        self.assertIsNotNone(VOUVOIEMENT.search("Et vous, qu'en pensez-vous ?"))

    def test_subpoena(self):
        from robot.coherence import style_propre
        sc = {"phrases": [{"ecrit": t, "voix": t} for t in ["A.", "Il menace de convoquer sous suborna le conseil.", "Q ?"]]}
        style_propre(sc, journal=lambda *a: None)
        self.assertEqual(sc["phrases"][1]["ecrit"], "Il menace de convoquer par une assignation le conseil.")


class TestMenageAutomatique(unittest.TestCase):
    """(05/12, choix n° 9) archives de travail effacées après 30 jours, Releases orphelines supprimées."""

    def test_ce_qui_est_supprime(self):
        import datetime
        from robot import sante
        from robot.commun import maintenant
        vieux = (maintenant() - datetime.timedelta(days=40)).isoformat()
        recent = (maintenant() - datetime.timedelta(days=3)).isoformat()
        videos = [dict(id="a", tag="v-a", statut="publiee", publiee_le=vieux),
                  dict(id="b", tag="v-b", statut="publiee", publiee_le=recent),
                  dict(id="c", tag="v-c", statut="ecartee", cree_le=vieux),
                  dict(id="d", tag="v-d", statut="a_verifier", cree_le=vieux),
                  dict(id="e", tag="v-e", statut="publiee", publiee_le=vieux, archive_effacee_le=recent)]
        releases = [dict(tagName="v-a", createdAt=vieux), dict(tagName="v-zz", createdAt=vieux),
                    dict(tagName="v-neuve", createdAt=maintenant().isoformat()),
                    dict(tagName="rendu-123", createdAt=vieux), dict(tagName="gemma-1", createdAt=vieux), dict(tagName="dictionnaires", createdAt=vieux)]
        tags, archives = sante.a_menager(videos, releases)
        self.assertEqual(sorted(tags), ["gemma-1", "rendu-123", "v-zz"])
        self.assertEqual(archives, [("v-a", "a"), ("v-c", "c")])
