"""Plan « tout intégrer » (06/12) : bases publiques de bon sens, tailles réelles, territoires disputés, lois physiques et
déontologie, contrôles de la vidéo finie (IRIS, ffmpeg, sous-titres), validateur officiel des modèles 3D, tests au hasard.
Aucun appel réseau ni IA."""
import copy
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from robot import bon_sens as BS
from robot import liste_controle as LC
from robot import physique as P
from robot import qualite_video as QV

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..")


def scene_3d(objets, actions=(), decor="route", **kw):
    return dict(type="3d", decor=decor, phrases=[0, 1, 2], objets=list(objets), actions=list(actions), **kw)


def script_avec(scenes, phrases=("Un fait.", "Un autre fait.", "Et toi, qu'en penses-tu ?")):
    return dict(phrases=[dict(ecrit=p, duree=3.0) for p in phrases], animation=dict(scenes=list(scenes)))


class TestBonSens(unittest.TestCase):
    """ConceptNet + ATOMIC : seulement des avis (l'insolite est fait de l'inhabituel)."""

    def test_lieux_inhabituels(self):
        self.assertTrue(BS.inhabituel("bateau", "desert"))
        self.assertTrue(BS.inhabituel("voiture", "mer"))
        self.assertFalse(BS.inhabituel("camion", "usine"))          # décor voisin de la ville
        self.assertFalse(BS.inhabituel("voiture", "ville"))         # décor « partout »
        self.assertFalse(BS.inhabituel("personne", "desert"))       # une personne va partout : jamais jugée
        self.assertFalse(BS.inhabituel("avion", "mer"))             # ce qui vole passe au-dessus de tout

    def test_actions_impossibles(self):
        self.assertTrue(BS.ne_peut_pas("cochon", "voler"))
        self.assertFalse(BS.ne_peut_pas("oiseau", "voler"))

    def test_aucune_contradiction_avec_le_code_de_la_reconstitution(self):
        """Ce que nos règles PERMETTENT ne doit jamais être déclaré impossible par les bases (sinon avis faux à chaque vidéo)."""
        contradictions = [(t, a) for a, peut in P.PEUT.items() for t in P.TAILLE if peut(t) and BS.ne_peut_pas(t, a)]
        self.assertEqual(contradictions, [])

    def test_tailles_des_modeles_reelles(self):
        """Chaque modèle 3D chargé (scenes3d.js, MODELES) a une taille réelle (Wikipédia, tailles_reelles.json)."""
        with open(os.path.join(RACINE, "robot", "rendu", "scenes3d.js"), encoding="utf-8") as f:
            js = f.read()
        bloc = js[js.index("const MODELES = {"): js.index("};", js.index("const MODELES = {"))]
        fautes = []
        for t, taille, mesure in re.findall(r"^\s*(\w+):\s*\[[^\]]*\[[^\]]*\],\s*([\d.]+),\s*\"([lh])\"", bloc, re.M):
            msg = BS.taille_fausse(t, float(taille))
            if msg and BS.taille_reelle(t):
                fautes.append(msg)
        self.assertEqual(fautes, [])
        self.assertTrue(BS.taille_fausse("voiture", 12))
        self.assertIsNone(BS.taille_fausse("voiture", 4.5))


class TestTerritoiresDisputes(unittest.TestCase):
    def test_possession_signalee(self):
        self.assertEqual(LC.territoire_possede("La Crimée, territoire russe depuis 2014, a été frappée.")[0], "Crimée")
        self.assertEqual(LC.territoire_possede("Le Sahara occidental appartient au Maroc.")[0], "Sahara occidental")
        self.assertTrue(LC.territoire_possede("Taïwan fait partie de la Chine, selon Pékin."))
        self.assertTrue(LC.territoire_possede("Gibraltar, territoire britannique, ferme sa frontière."))

    def test_formulation_neutre_jamais_signalee(self):
        for t in ("La Crimée, annexée par la Russie en 2014.", "Un accident en Crimée.", "Ce camion appartient à une société de Kiev.",
                  "La Cisjordanie, occupée par Israël, selon l'ONU.", "Un séisme frappe Taïwan."):
            self.assertIsNone(LC.territoire_possede(t), t)

    def test_pays_entiers_jamais_pris_pour_un_territoire(self):
        noms = {n for n, _, _ in LC.territoires()}
        for pays in ("spain", "india", "china", "russia", "ukraine", "israel", "morocco"):
            self.assertNotIn(pays, noms)

    def test_consignes_des_ia(self):
        from robot import ecrire
        self.assertIn("contrôlé par", ecrire.CONSIGNE)
        self.assertIn("revendiqué par", ecrire.CONSIGNE_VERIF)


class TestListesDeReference(unittest.TestCase):
    def test_lois_et_deontologie_donnees_aux_ia(self):
        from robot import controle, equipe
        from robot.listes_de_reference import DEONTOLOGIE, LOIS
        self.assertGreaterEqual(len(LOIS), 10)
        self.assertIn("gravité", controle.CONSIGNE_3D)
        self.assertIn("Reconstitution", equipe.CONSIGNE_REALISATEUR)
        self.assertTrue(all(r in equipe.CONSIGNE_CHEF for _, r in DEONTOLOGIE))


class TestControlesALEssai(unittest.TestCase):
    """Les nouveaux contrôles SIGNALENT seulement, sauf si l'auteur les a validés (Réglages → controles.valides)."""

    def essais(self, script):
        return {x["regle"]: x for x in LC.verifier(script, []) if x["regle"] in LC.EN_ESSAI}

    def test_chaque_essai_a_son_exemple(self):
        sur_mesure = dict(id="b", type="sur_mesure", nom="voiture ancienne", pieces=[dict(forme="boite", taille=[40, 1, 2], pos=[0, 0.5, 0])])
        s = script_avec([scene_3d([dict(id="v", type="bateau")], decor="desert", mention="Images : NASA"),
                         scene_3d([dict(id="c", type="cochon")], [dict(objet="c", faire="voler", phrase=1)], decor="ferme"),
                         scene_3d([sur_mesure], decor="route")],
                        phrases=("Le bateau s'échoue.", "La Crimée, territoire russe, est touchée.", "Et toi, qu'en penses-tu ?"))
        # aucune action PERMISE par nos règles n'est déclarée impossible par les bases (voir TestBonSens) : on simule le cas
        vrai = BS.ne_peut_pas
        with mock.patch.object(BS, "ne_peut_pas", lambda t, a: (t, a) == ("voiture", "avancer") or vrai(t, a)):
            s["animation"]["scenes"].append(scene_3d([dict(id="v", type="voiture")], [dict(objet="v", faire="avancer", phrase=0)]))
            trouves = self.essais(s)
        self.assertEqual(set(trouves) | {"epilepsie", "ecran_noir", "lecture_rapide", "fin_de_ligne", "grammalecte", "texte_chevauche"}, LC.EN_ESSAI)
        self.assertFalse(any(x["bloquant"] for x in trouves.values()))
        self.assertTrue(all("à l'essai" in x["message"] for x in trouves.values()))

    def test_scene_normale_sans_avis(self):
        s = script_avec([scene_3d([dict(id="v", type="voiture"), dict(id="c", type="camion")],
                                  [dict(objet="v", faire="heurter", cible="c", phrase=1)], decor="autoroute",
                                  mention="Reconstitution · plan simplifié · positions approximatives")])
        self.assertEqual(self.essais(s), {})

    def test_regles_ne_bloquent_pas_mais_gardent_l_avis(self):
        from robot import regles
        s = script_avec([scene_3d([dict(id="v", type="bateau")], decor="desert")])
        pbs = regles.verifier(s, [])
        self.assertFalse(any(p["regle"] in LC.EN_ESSAI for p in pbs))
        self.assertTrue(any("bateau" in a for a in s["_avis"]))

    def test_controle_valide_par_l_auteur_devient_bloquant(self):
        s = script_avec([scene_3d([dict(id="v", type="bateau")], decor="desert")])
        with mock.patch("robot.commun.reglages", return_value={"controles": {"valides": ["bon_sens_lieu", "inconnu"]}}):
            self.assertEqual(LC.valides(), {"bon_sens_lieu"})
            self.assertTrue(self.essais(s)["bon_sens_lieu"]["bloquant"])
        self.assertFalse(self.essais(s)["bon_sens_lieu"]["bloquant"])


class TestQualiteVideo(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def ffmpeg(self, nom, *args):
        f = os.path.join(self.dossier, nom)
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, f], check=True)
        return f

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
    def test_ecran_noir(self):
        f = self.ffmpeg("noir.mp4", "-f", "lavfi", "-i", "color=c=blue:s=160x90:d=2:r=30", "-f", "lavfi", "-i",
                        "color=c=black:s=160x90:d=2:r=30", "-f", "lavfi", "-i", "color=c=blue:s=160x90:d=2:r=30",
                        "-filter_complex", "[0][1][2]concat=n=3:v=1")
        self.assertEqual(QV.noirs(f), [(2.0, 4.0)])
        f2 = self.ffmpeg("bleu.mp4", "-f", "lavfi", "-i", "color=c=blue:s=160x90:d=3:r=30")
        self.assertEqual(QV.noirs(f2), [])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
    def test_flashs_dangereux(self):
        try:
            import iris_pse_detection  # noqa: F401
        except Exception:
            self.skipTest("IRIS absent (installé seulement sur les machines de création)")
        flash = self.ffmpeg("flash.mp4", "-f", "lavfi", "-i",
                            "color=c=black:s=320x180:d=3:r=30,geq=lum='if(lt(mod(N\\,4)\\,2)\\,255\\,0)':cb=128:cr=128")
        calme = self.ffmpeg("calme.mp4", "-f", "lavfi", "-i", "color=c=blue:s=320x180:d=3:r=30")
        self.assertEqual(QV.epilepsie(flash)[0][0], "epilepsie")
        self.assertEqual(QV.epilepsie(calme), [])

    def test_iris_absent_ou_video_illisible(self):
        self.assertEqual(QV.epilepsie(os.path.join(self.dossier, "rien.mp4")), [])

    def test_sous_titres(self):
        self.assertTrue(QV.fin_de_ligne("ACCIDENT SUR LE"))
        self.assertTrue(QV.fin_de_ligne("Le procès de"))
        self.assertFalse(QV.fin_de_ligne("31 MORTS"))
        self.assertFalse(QV.fin_de_ligne("LE"))
        lent = dict(ecrit="Un camion se renverse.", duree=2.0)
        rapide = dict(ecrit="Une très longue phrase écrite avec beaucoup trop de mots pour le temps donné à l'écran.", duree=1.0)
        self.assertEqual([i for i, _ in QV.lecture_rapide([lent, rapide])], [1])
        s = script_avec([dict(type="chiffre", titre="ACCIDENT SUR LE", phrases=[0])])
        self.assertEqual([x["regle"] for x in QV.textes(s)], ["fin_de_ligne"])

    def test_grammalecte(self):
        from robot import grammalecte_fr as GR
        if not GR.correcteur():
            self.skipTest("Grammalecte absent (installé seulement sur les machines de création)")
        self.assertTrue(GR.remarques("Les secours sont arrivé sur place."))
        self.assertTrue(GR.remarques("Le camion se renverse a Gizeh."))
        self.assertTrue(GR.remarques("Les ventes ont augmenté de 2,7% en un an."))
        for bon in ("Un homme âgé de 56 ans.", "Le 1er décembre, à 21 h 30.", "Il n'a rien vu.", "« Je n'ai rien vu », dit-il."):
            self.assertEqual(GR.remarques(bon), [], bon)

    def test_rejeux_sans_trop_d_avis(self):
        """Sur les vraies vidéos déjà faites, les contrôles à l'essai restent rares (sinon ils seraient du bruit)."""
        for nom in ("rejeu_nvidia_r6", "rejeu_fort_hood", "rejeu_gizeh"):
            with open(os.path.join(ICI, "donnees", nom, "script.json"), encoding="utf-8") as f:
                s = json.load(f)
            avis = [x for x in LC.verifier(s, []) if x["regle"] in LC.EN_ESSAI] + QV.textes(s)
            self.assertLessEqual(len(avis), 3, f"{nom} : {[x['message'] for x in avis]}")


class TestAuHasard(unittest.TestCase):
    """2 000 scènes 3D tirées au hasard : le code de la reconstitution ne plante jamais, ne laisse aucune action impossible,
    et se stabilise (un 4e passage ne change plus rien). A trouvé le 06/12 : bulldozer « près de l'épave » … de lui-même."""

    def test_code_de_la_reconstitution(self):
        h = random.Random(6)
        types = list(P.TAILLE)
        for n in range(2000):
            objs = [dict(id=f"o{i}", type=h.choice(types), voie=h.choice([0, 1, 2, None])) for i in range(h.randint(1, 8))]
            acts = [dict(objet=h.choice(objs)["id"], faire=h.choice(list(P.PEUT)), phrase=h.randint(0, 8), t=h.random() * 20,
                         cible=h.choice(objs)["id"]) for _ in range(h.randint(0, 12))]
            sc = dict(type="3d", decor=h.choice(["route", "ville", "autoroute", "port", "usine"]), objets=objs, actions=acts,
                      phrases=list(range(9)))
            for _ in range(3):
                P.appliquer(sc, journal=lambda *a: None)
            avant = copy.deepcopy(sc)
            self.assertEqual(P.appliquer(sc, journal=lambda *a: None), [], f"scène {n} ne se stabilise pas")
            self.assertEqual(sc, avant)
            types_ = {o["id"]: o["type"] for o in sc["objets"]}
            for a in sc["actions"]:
                if a.get("objet") in types_ and a["faire"] in P.PEUT:
                    self.assertTrue(P.PEUT[a["faire"]](types_[a["objet"]]), f"scène {n} : {types_[a['objet']]} {a['faire']}")
            for o in sc["objets"]:
                if o["type"] == "bulldozer":
                    self.assertNotIn(f"près de l'épave {o['id']} ", json.dumps(sc))

    def test_nettoyage_de_la_liste_sur_textes_au_hasard(self):
        """La réparation de la liste de contrôle ne plante jamais et ne change plus rien au 2e passage."""
        h = random.Random(12)
        mots = ["Le", "camion", "se", "renverse", "à", "Gizeh", "le", "6", "décembre", "2026", "31", "morts", "📌", "juge",
                "SAMEDI", "October", "fusillade", "pour", "éviter", "un", "scandale", "Et", "toi", "?"]
        for n in range(300):
            ph = [" ".join(h.choice(mots) for _ in range(h.randint(3, 12))) + "." for _ in range(h.randint(3, 8))]
            sc = [dict(type="motion", forme="objet", titre=" ".join(h.choice(mots) for _ in range(3)).upper(),
                       emoji=h.choice(["📌", "🚒", "⚖️", ""]), phrases=[h.randrange(len(ph))]) for _ in range(h.randint(0, 4))]
            s = dict(phrases=[dict(ecrit=p) for p in ph], animation=dict(scenes=sc, lieu_date="GIZEH · SAMEDI 6 DÉCEMBRE 202"))
            LC.nettoyer(s, [], lambda *a: None)
            avant = copy.deepcopy(s)
            LC.nettoyer(s, [], lambda *a: None)
            self.assertEqual(s, avant, f"texte {n}")


class TestModeles3DOfficiels(unittest.TestCase):
    """Validateur officiel du Khronos Group (gltf-validator) sur chacun de nos modèles .glb / .gltf."""

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_aucun_modele_en_erreur(self):
        r = subprocess.run(["node", os.path.join(RACINE, "outils", "valider_modeles.mjs")], capture_output=True, text=True, timeout=600)
        lignes = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        if lignes and lignes[0].get("absent"):
            self.skipTest("gltf-validator absent (npm install --prefix robot/rendu)")
        fautes = [x for x in lignes if x.get("erreurs")]
        self.assertEqual(fautes, [])
        self.assertGreaterEqual(len(lignes), 100)


class TestImagesDeReference3D(unittest.TestCase):
    """IMAGES DE RÉFÉRENCE du moteur (méthode des « tests de rendu » des grands moteurs 3D) : une vraie reconstitution figée
    (tests/donnees/references_3d/storyboard.json : 3D, encadré « échelle », sous-titres, habillage, sans carte ni réseau) est
    dessinée à 8 instants et comparée aux images enregistrées. Une modification du moteur qui change le dessin sans le vouloir
    est trouvée tout de suite. Changement VOULU : REFAIRE_REFERENCES=1 python -m unittest tests.test_references_publiques
    (puis regarder les nouvelles images avant de les envoyer)."""
    INSTANTS = (5, 10, 15, 20, 25, 30, 45, 51)
    TAILLE = (180, 320)
    # deux mesures (essayées le 06/12) : l'écart MOYEN voit un changement d'ambiance (nuit au lieu de jour : 24) ; la PART de
    # pixels nettement différents (> 48 sur 255) voit un petit détail (sous-titres disparus : 1,1 à 1,8 %). Une image
    # réduite et recompressée comme sur une autre machine donne 0 % : les seuils laissent de la marge.
    ECART_MAX = 6.0
    PART_MAX = 0.6

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_le_moteur_dessine_comme_avant(self):
        from PIL import Image, ImageChops, ImageStat
        dossier = os.path.join(ICI, "donnees", "references_3d")
        sortie = tempfile.mkdtemp()
        try:
            r = subprocess.run(["node", os.path.join(RACINE, "robot", "rendu", "rendre.mjs"), os.path.join(dossier, "storyboard.json"),
                                sortie, "--images", ",".join(str(t) for t in self.INSTANTS)], capture_output=True, text=True, timeout=600)
            if r.returncode:
                if re.search(r"Executable doesn't exist|Cannot find module|playwright", r.stderr + r.stdout, re.I):
                    self.skipTest("navigateur du moteur absent (npm install --prefix robot/rendu)")
                self.fail(r.stderr[-500:])
            ecarts = []
            for k, t in enumerate(self.INSTANTS):
                image = Image.open(os.path.join(sortie, f"img{k:02d}.jpg")).convert("RGB").resize(self.TAILLE)
                ref = os.path.join(dossier, f"ref_{t:02d}s.png")
                if os.environ.get("REFAIRE_REFERENCES") or not os.path.exists(ref):
                    image.save(ref, optimize=True)
                    continue
                diff = ImageChops.difference(image, Image.open(ref).convert("RGB"))
                h = diff.convert("L").histogram()
                ecarts.append((t, round(sum(ImageStat.Stat(diff).mean) / 3, 2), round(100 * sum(h[48:]) / sum(h), 2)))
            trop = [(t, e, pct) for t, e, pct in ecarts if e > self.ECART_MAX or pct > self.PART_MAX]
            self.assertEqual(trop, [], f"le dessin a changé à ces instants (s, écart moyen, % de pixels) : {trop}")
        finally:
            shutil.rmtree(sortie, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
