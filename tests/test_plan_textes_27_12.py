"""(27/12) Le robot fixe le plan, l'IA écrit une phrase par case ; un texte n'est accepté qu'avec 8/10 d'une autre IA."""
import copy
import os
import tempfile
import unittest
from unittest import mock

from robot import ia, plan, textes

MUET = lambda *a, **k: None  # noqa: E731


def fait(n, annee, texte, importance=2):
    return dict(n=n, annee=annee, fait=texte, contexte=texte, importance=importance, lieu="")


# vrais faits de la vidéo de Magellan (27/12)
FAITS = [
    fait(1, 1505, "Magellan quitte Lisbonne avec une armada de vingt navires et 1 500 hommes."),
    fait(2, 1514, "Magellan demande au roi Manuel Ier de financer une expédition vers les Moluques dès 1514."),
    fait(3, 1518, "Magellan présente un projet d'expédition au roi Charles Ier en 1518."),
    fait(4, 1519, "L'expédition de Magellan quitte Sanlúcar de Barrameda le 20 septembre 1519.", 3),
    fait(5, 1519, "La flotte de Magellan atteint Tenerife le 26 septembre 1519."),
    fait(6, 1520, "La flotte de Magellan trouve refuge dans le port de San Julián le 31 mars 1520."),
    fait(7, 1520, "Des équipages déclenchent la mutinerie de Pâques le 1er avril 1520.", 3),
    fait(8, 1520, "La flotte entre dans le détroit le 21 octobre 1520.", 3),
    fait(9, 1521, "Fernand de Magellan meurt au combat sur l'île de Mactan en avril 1521.", 3),
    fait(10, 1522, "Juan Sebastián Elcano ramène le navire Victoria en Espagne le 6 septembre 1522.", 3),
]


def script_de(phrases, dossier):
    ph = [dict(ecrit="Cinq navires partent, un seul revient.", voix="", case=0)]
    ph += [dict(ecrit=e, voix=e, case=k) for k, e in phrases]
    ph += [dict(ecrit="Aurais-tu embarqué ? Dis-le en commentaire !", voix="")]
    return dict(titre="Magellan", format="histoire", phrases=ph, _dossier=dossier, _recit={"auteur": "groq:gros"})


class Plan(unittest.TestCase):
    def setUp(self):
        self.d = dict(faits=copy.deepcopy(FAITS))
        plan.construire(dict(titre="Magellan"), self.d, "histoire", MUET)
        self.L = plan.faits_du_plan(self.d)

    def test_dans_l_ordre_avec_les_etapes(self):
        self.assertEqual([f["annee"] for f in self.L], sorted(f["annee"] for f in self.L))
        self.assertIn(8, self.d["plan"])                          # le détroit, oublié par l'IA dans la vraie vidéo
        self.assertLess(self.d["plan"].index(4), self.d["plan"].index(5))      # 20 puis 26 septembre
        self.assertIn("exactement", plan.consigne(self.d, "histoire"))

    def test_trop_peu_de_faits(self):
        d = dict(faits=FAITS[:4])
        self.assertEqual(plan.construire({}, d, "histoire", MUET), [])
        self.assertEqual(plan.consigne(d, "histoire"), "")

    def test_impose(self):
        bonnes = {k: f["fait"] for k, f in enumerate(self.L, 2)}
        k = self.d["plan"].index(8) + 2
        mal = [(j, e) for j, e in bonnes.items() if j != k]       # le détroit manque
        j = self.d["plan"].index(9) + 2
        mal = [(c, "Magellan meurt à Mactan en 1525." if c == j else e) for c, e in mal]    # mauvaise année
        s = script_de(list(reversed(mal)), self.d)                # et tout est dans le désordre
        demandes = []

        def demander(consigne, texte, **kw):
            demandes.append(texte)
            return dict(phrases=[dict(case=k, ecrit="La flotte se glisse dans le détroit le 21 octobre 1520."),
                                 dict(case=j, ecrit="Magellan meurt au combat à Mactan avec 400 hommes.")]), "x:y"
        self.assertEqual(plan.imposer(s, MUET, demander), 1)      # 400 inventé : la phrase du fait est mise
        self.assertEqual(len(demandes), plan.ESSAIS)
        dits = [p["ecrit"] for p in s["phrases"][1:-1]]
        self.assertEqual([p["annee"] for p in s["phrases"][1:-1]], [f["annee"] for f in self.L])
        self.assertIn("La flotte se glisse dans le détroit le 21 octobre 1520.", dits)
        self.assertIn(FAITS[8]["fait"], dits)

    def test_defauts(self):
        f = FAITS[3]
        self.assertEqual(plan.defaut("Le 20 septembre 1519, l'expédition quitte enfin Sanlúcar.", f), "")
        self.assertTrue(plan.defaut("Le 20 septembre 1519, l'expédition quitte Sanlúcar avec 237 hommes.", f))
        self.assertTrue(plan.defaut("Le départ de Sanlúcar.", f))


class Mongols(unittest.TestCase):
    """Vrais défauts du 1er texte de la réserve."""
    T = "Comment les Mongols ont conquis le plus grand empire de l'histoire"

    def test_siecle_pas_une_annee(self):
        from robot import faits
        t = "Gengis Khan fonde l'Empire mongol au début du XIIIe siècle dans la steppe."
        art = [dict(titre="Empire mongol", media="Wikipédia", texte=t)]
        f, raison = faits._valable(dict(fait=t, preuve=t, annee=1200), art)
        self.assertEqual(raison, "")
        self.assertIsNone(f["annee"])

    def test_troisieme_essai(self):
        """L'IA refusait une demande contradictoire, puis était écartée pour tout le passage."""
        from robot import faits, recit
        for fmt in ("histoire", "et_si"):
            t = recit.consigne(fmt, dict(plan=[1]))
            self.assertNotRegex(t, r"1[23] à 1[45] phrases")
            self.assertIn("PLAN IMPOSÉ", t)
        corps = '{"error": {"message": "Failed to generate JSON.", "failed_generation": "model does not exist, not found, billing"}}'
        with mock.patch.object(ia, "_MORTS", set()), mock.patch.object(ia, "_SAUTES", set()):
            ia._mort("groq", "gros", 400, corps)
            self.assertEqual((ia._MORTS, ia._SAUTES), (set(), set()))
        t = "L'empire est fondé et dirigé au début du XIIIe siècle par Gengis Khan."
        page = [dict(titre="M", media="W", texte="Il meurt en 1227 pendant une campagne. " + t)]
        self.assertIsNone(faits._valable(dict(fait="Gengis Khan fonde l'empire au début du XIIIe siècle.", preuve=t, annee=1227), page)[0]["annee"])
        a = fait(4, 1206, "Temüjin prend le titre de Gengis Khan en 1206.")
        b = fait(5, 1206, "Une assemblée nomme Gengis Khan comme khan universel en 1206.")
        self.assertTrue(plan._meme_evenement(a, b, self.T))

    def test_annee_absente_de_la_source(self):
        from robot import faits
        t = "Ögedeï succède à son père comme khan de l'empire mongol."
        art = [dict(titre="Mongols", media="Wikipédia", texte=t + " Il règne de 1227 à 1241.")]
        self.assertIsNone(faits._valable(dict(fait=t, preuve=t, annee=1241), art)[0]["annee"])
        t = "La superficie de l'empire en 1272 est estimée à environ 23,5 millions de km2."
        f = faits._valable(dict(fait="L'empire atteint 23,5 millions de km2 en 1272.", preuve=t, annee=1272), [dict(titre="E", media="W", texte=t)])[0]
        self.assertEqual(f["fait"], "L'empire atteint environ 23,5 millions de km2 en 1272.")

    def test_nettoyer(self):
        f = fait(5, 1215, "Les Mongols prennent Zhongdu, capitale des Jin, en 1215.")
        e = "En 1215, les Mongols s'emparent de Zhongdu, ouvrant le Nord."
        self.assertEqual(plan.nettoyer(e, 3, f, "histoire"), "Les Mongols s'emparent de Zhongdu.")
        self.assertEqual(plan.nettoyer(e, 4, f, "histoire"), "En 1215, les Mongols s'emparent de Zhongdu.")

    def test_retouche_annulee(self):
        d = dict(faits=copy.deepcopy(FAITS), personnes=[])
        plan.construire(dict(accroche="Cinq navires partent, un seul fera le tour du monde."), d, "histoire", MUET)
        s = script_de([(k, f["fait"]) for k, f in enumerate(plan.faits_du_plan(d), 2)], d)
        plan.imposer(s, MUET)
        self.assertEqual(s["phrases"][0]["ecrit"], "Cinq navires partent, un seul fera le tour du monde.")
        avant = s["phrases"][4]["ecrit"]
        s["phrases"][4]["ecrit"] = "..."
        plan.retablir(s, MUET)
        self.assertEqual(s["phrases"][4]["ecrit"], avant)

    def test_fait_ecarte(self):
        d = dict(faits=copy.deepcopy(FAITS), ecartes=[5])
        self.assertNotIn(5, plan.construire({}, d, "histoire", MUET))

    def test_meme_evenement_a_deux_dates(self):
        a = fait(16, 1260, "L'Empire Mongol se divise en quatre régions en 1260.")
        b = fait(24, 1294, "L'empire se divise en quatre khanats différents à la mort de Kublai Khan en 1294.")
        self.assertTrue(plan._meme_evenement(a, b, self.T))
        self.assertFalse(plan._meme_evenement(FAITS[6], FAITS[7], "Magellan"))

    def test_phrase_ajoutee_corrigee(self):
        f = fait(3, 1203, "Gengis Khan prend la ville de Karakorum en 1203.")
        faux = "En 1203, il s'empare de Karakorum pour en faire sa capitale."
        s = script_de([(None, "Temüjin est chassé."), (None, faux)], dict(faits=[f]))
        with mock.patch.object(ia, "demander_json", side_effect=ia.AucuneIA("saturées")):
            plan.corriger(s, {2: (True, "invente : sa capitale")}, MUET)
        self.assertEqual(s["phrases"][2]["ecrit"], f["fait"])

    def test_personnages_presentes_une_fois(self):
        d = dict(faits=copy.deepcopy(FAITS), personnes=[dict(nom="Juan Sebastián Elcano", qui="marin basque 🧭")])
        plan.construire({}, d, "histoire", MUET)
        self.assertEqual(plan.consigne(d, "histoire").count("marin basque"), 1)


class Porte(unittest.TestCase):
    def setUp(self):
        d = dict(faits=copy.deepcopy(FAITS))
        plan.construire({}, d, "histoire", MUET)
        self.s = script_de([(k, f["fait"]) for k, f in enumerate(plan.faits_du_plan(d), 2)], d)
        plan.imposer(self.s, MUET)
        p = mock.patch("robot.chronologie.problemes", return_value=[])
        p.start(); self.addCleanup(p.stop)

    def juger(self, *avis):
        avis = list(avis)
        return textes.juger(self.s, [], "histoire", MUET, lambda *a: avis.pop(0))

    def test_accepte_et_refuse(self):
        self.assertTrue(self.juger(("a:b", [], dict(note=8, remarques=[])))["ok"])
        self.assertFalse(self.juger(("a:b", [], dict(note=7.5, remarques=[])))["ok"])

    def test_personne_pour_noter(self):
        with self.assertRaises(ia.AucuneIA):
            self.juger((None, [], None))

    def test_phrase_corrigee_puis_rejugee(self):
        self.s["phrases"][3]["ecrit"] = "Magellan convainc le roi en 1518."
        i = 3
        f = plan.FT.numeros(self.s["phrases"][i])[0]
        attendu = next(x["fait"] for x in FAITS if x["n"] == f)
        faux = dict(phrase=i, type="faux", explication="pas dans la source", piste="")
        with mock.patch.object(ia, "demander_json", side_effect=ia.AucuneIA("saturées")):
            j = self.juger(("a:b", [faux], dict(note=6, remarques=[])), ("a:b", [], dict(note=9, remarques=[])))
        self.assertTrue(j["ok"])
        self.assertEqual(j["premiere_note"], 6)
        self.assertEqual(self.s["phrases"][i]["ecrit"], attendu)

    def test_fait_exact_jamais_dit_faux(self):
        faux = dict(phrase=2, type="faux", explication="je ne le retrouve pas", piste="")
        self.assertTrue(self.juger(("a:b", [faux], dict(note=8, remarques=[])))["ok"])


class Reserve(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        p = mock.patch.object(textes, "DOSSIER", os.path.join(t.name, "textes")); p.start(); self.addCleanup(p.stop)

    def test_premier_coup_garde_la_verite(self):
        s, x = dict(id="histoire-1", titre="Essai"), dict(phrases=[dict(ecrit="Un.")])
        textes.ranger(s, "histoire", x, dict(ok=False, note=5, premiere_note=4, premier_coup=False, ecritures=2), {}, MUET)
        self.assertIsNone(textes.pret(s, "histoire"))
        textes.ranger(s, "histoire", x, dict(ok=True, note=9, premiere_note=9, premier_coup=True, ecritures=1), {}, MUET)
        d = textes.pret(s, "histoire")
        self.assertEqual((d["premier_coup"], d["premiere_note"], d["essais"]), (False, 4, 3))
        self.assertEqual(textes.bilan(), dict(prets=1, juges=1, premier_coup=0))
        self.assertEqual(textes.bilan_version(), (0, 0))         # dossier sans plan : rien à compter
        V = str(plan.VERSION)
        textes.ranger(s, "histoire", x, dict(ok=True, note=9, premiere_note=9, premier_coup=True, ecritures=1), dict(plan_v=V), MUET)
        textes.ranger(s, "histoire", x, dict(ok=False, note=5, premiere_note=5, premier_coup=False, ecritures=1), dict(plan_v=V), MUET)
        self.assertEqual(textes.bilan_version(), (1, 1))         # seul le 1er résultat compte
        textes.oublier(s)
        self.assertIsNone(textes.pret(s, "histoire"))

    def test_dix_sujets_des_deux_themes(self):
        L = textes.a_preparer()
        self.assertEqual(len(L), textes.COMMENCES)                # (28/12) jamais dix dossiers ouverts à la fois
        self.assertEqual({f for _, f in L}, {"histoire", "et_si"})

    def test_texte_fini_note_en_premier(self):
        from robot import niches
        a, b = niches.tous("histoire")[-2:]
        textes.ranger(a, "histoire", dict(phrases=[], _texte_gele=True), None, {}, MUET, attente="pas de juge")
        textes.ranger(b, "histoire", dict(phrases=[]), None, {}, MUET, attente="pas d'IA")
        L = [s["id"] for s, _ in textes.a_preparer()]
        self.assertEqual((L[0], L[-1], len(L)), (a["id"], b["id"], textes.COMMENCES))

    def test_refus_reecrit_de_zero(self):
        from robot import principal, recit
        ecrits, notes = [], [dict(ok=False, note=5, premiere_note=5), dict(ok=True, note=8, premiere_note=8)]
        with mock.patch.object(principal, "relever_les_faits"), mock.patch.object(principal, "texte_niche", side_effect=lambda s, *a: s), \
                mock.patch.object(recit, "ecrire", side_effect=lambda *a: ecrits.append(1) or dict(phrases=[])), \
                mock.patch.object(textes, "juger", side_effect=lambda *a: notes.pop(0)):
            _, j, _ = textes.ecrire({}, [], "histoire", None, MUET, dict(faits=[]))
            self.assertEqual((len(ecrits), j["ok"], j["premier_coup"], j["premiere_note"]), (2, True, False, 5))
            notes[:] = [dict(ok=False, note=5, premiere_note=5), dict(ok=False, note=7, premiere_note=7)]
            with self.assertRaises(textes.TexteRefuse):
                textes.ecrire({}, [], "histoire", None, MUET, dict(faits=[]))

    def test_mauvaise_note_jamais_oubliee(self):
        """Vikings, nuit du 27/12 : noté 6/10, puis plus d'IA ; le bilan disait « 0 sujet jugé »."""
        from robot import principal, recit
        s = dict(id="vik", titre="Vikings")

        def juger(*a):
            if not notes:
                raise ia.AucuneIA("plus personne")
            return notes.pop(0)
        notes = [dict(ok=False, note=6, premiere_note=6)]
        with mock.patch.object(principal, "relever_les_faits"), mock.patch.object(principal, "texte_niche", side_effect=lambda s, *a: s), \
                mock.patch.object(recit, "ecrire", side_effect=lambda *a: dict(phrases=[])), mock.patch.object(textes, "juger", side_effect=juger):
            with self.assertRaises(principal.IAEpuisees) as c:
                textes.ecrire(s, [], "histoire", None, MUET, dict(faits=[]), None, 0)
        textes.ranger(s, "histoire", c.exception.script, c.exception.jugement, {}, MUET, attente="plus d'IA")
        self.assertEqual(textes.bilan(), dict(prets=0, juges=1, premier_coup=0))
        self.assertEqual((textes.lire("vik")["premiere_note"], textes.lire("vik")["statut"]), (6, "attente_ia"))

    def test_personne_pour_noter(self):
        from robot import recit
        with mock.patch.object(ia, "demander_json", side_effect=ia.AucuneIA("x")) as d:
            self.assertEqual(recit.examiner(dict(phrases=[], titre="x"), [], MUET, porte=True), (None, [], None))
            self.assertEqual(d.call_count, 3)


class Vikings(unittest.TestCase):
    """Vrais faits du 28/12 : les 8 notes données (4 à 7/10) venaient surtout du choix des faits."""

    def setUp(self):
        import json
        with open(os.path.join(os.path.dirname(__file__), "donnees", "vikings_faits_28_12.json"), encoding="utf-8") as f:
            self.v = json.load(f)
        self.d = dict(faits=self.v["faits"])
        self.f = {x["n"]: x for x in self.v["faits"]}

    def test_hors_recit(self):
        self.assertEqual([plan.hors_recit(self.f[n]) for n in (1, 2, 4)], ["hypothèse", "période trop longue", "parle des historiens"])
        for n in (3, 5, 13, 16, 19, 22, 24):
            self.assertEqual(plan.hors_recit(self.f[n]), "", self.f[n]["fait"])

    def test_la_promesse_est_racontee(self):
        demandes = []

        def demander(c, t, **k):
            demandes.append(t)
            return dict(ordre=[3, 5, 7, 1, 9, 10, 13, 14, 15, 16, 19, 18, 24, 22]), "x:y"
        plan.construire(self.v, self.d, "histoire", MUET, demander)
        P = self.d["plan"]
        self.assertIn("bien avant Christophe Colomb", demandes[0])
        self.assertIn(24, P)                                     # Leif Erikson atteint l'Amérique : prouvé, mais sans date
        self.assertLess(P.index(19), P.index(24))                # après le départ de son père
        self.assertNotIn(18, P)                                  # (01/01) « aurait été occupé » : la source n'en est pas sûre
        self.assertNotIn(1, P)
        self.assertEqual(len({3, 5, 6} & set(P)), 1)             # Lindisfarne une seule fois

    def test_sans_ia_la_reserve_attend(self):
        def personne(*a, **k):
            raise ia.AucuneIA("x")
        with self.assertRaises(ia.AucuneIA):
            plan.construire(self.v, self.d, "histoire", MUET, personne, exiger=True)
        self.assertNotIn("plan", self.d)
        self.assertGreaterEqual(len(plan.construire(self.v, self.d, "histoire", MUET, personne)), plan.CASES_MINI)

    def test_phrases(self):
        self.assertEqual(plan.nettoyer("Sauf que L'Anse aux Meadows est occupée entre 980 et 1020.", 2, self.f[18], "histoire"),
                         "L'Anse aux Meadows est occupée entre 980 et 1020.")
        self.assertIn("hypothèse", plan.defaut("Les Vikings s'installent aux Açores entre 700 et 850.", self.f[1]))
        from robot import style_recit
        t = style_recit.consigne(dict(id="v", facon="personnage"), "histoire", [1, 2])
        self.assertNotIn("on suit ensuite ses choix", t)

    def test_texte_accepte_mais_faux(self):
        """Noté 8/10 le 28/12, mais deux phrases trompaient le spectateur."""
        self.assertEqual(plan.nettoyer("En 1171, Strongbow s'empare de la ville viking de Dublin et achève leur ère.", 14, self.f[23], "histoire"),
                         "En 1171, Strongbow s'empare de la ville viking de Dublin.")
        juste = "Le 8 juin 793, des hommes païens pillent et désacralisent l'église de Lindisfarne."
        self.assertEqual(plan.nettoyer(juste, 2, self.f[5], "histoire"), juste)
        self.assertEqual(plan.nommer("Vers l'an 900, ils fondent deux États dont l'union forme la Russie.", self.f[15], self.f[13]),
                         "Vers l'an 900, les Vikings fondent deux États dont l'union forme la Russie.")
        self.assertEqual(plan.nommer("Ils fondent deux États.", self.f[15], self.f[20]), "Ils fondent deux États.")


class Napoleon(unittest.TestCase):
    """Noté 7 puis 5/10 le 28/12 : Cent-Jours après Waterloo, sacre dit deux fois, phrases brutes ajoutées après l'écriture."""

    def setUp(self):
        import json
        with open(os.path.join(os.path.dirname(__file__), "donnees", "napoleon_faits_28_12.json"), encoding="utf-8") as f:
            self.v = json.load(f)
        self.d, self.f = dict(faits=self.v["faits"]), {x["n"]: x for x in self.v["faits"]}

    def _plan(self, ordre):
        return plan.construire(self.v, self.d, "histoire", MUET, lambda *a, **k: (dict(ordre=ordre), "x:y"))

    def test_ordre_et_sacre(self):
        P = self._plan([2, 3, 4, 6, 8, 9, 12, 13, 14, 16, 21, 15, 17, 20, 18])
        self.assertLess(P.index(20), P.index(18))                # les Cent-Jours avant Waterloo : l'ordre de l'IA dans la même année
        self.assertEqual(len({3, 4, 5} & set(P)), 1)

    def test_completer_a_une_place_sure(self):
        P = self._plan([2, 3, 6, 11, 12, 13, 16, 21, 15, 17, 18])
        self.assertIn(14, P)                                     # 1811 : personne d'autre cette année-là
        self.assertNotIn(20, P)                                  # 1815 est déjà pris par Waterloo
        self.assertNotIn(7, P)                                   # « entre 1805 et 1815 »
        ans = [self.f[n]["annee"] for n in P if self.f[n]["annee"] is not None]
        self.assertEqual(ans, sorted(ans))

    def test_sept_phrases_manquantes_attendent_une_ia(self):
        self._plan([2, 3, 6, 8, 12, 13, 14, 15, 17, 18])

        def personne(*a, **k):
            raise ia.AucuneIA("x")
        with self.assertRaises(ia.AucuneIA):
            plan.imposer(script_de([(2, "Il devient Consul.")], self.d), MUET, personne)

    def test_phrase_d_ambiance_fausse_retiree(self):
        self._plan([2, 3, 6, 8, 12, 13, 14, 15, 17, 18])
        L = plan.faits_du_plan(self.d)
        s = script_de([(1, "Les grandes monarchies règnent en maîtres absolus sur tout le continent.")] + [(k, f["fait"]) for k, f in enumerate(L, 2)], self.d)
        s["phrases"][0]["ecrit"] = self.v["accroche"]
        for p, f in zip(s["phrases"][2:-1], L):
            p.update(fait=[f["n"]], annee=f["annee"])
        tours = []

        def juge(script, articles, journal):
            tours.append([p["ecrit"] for p in script["phrases"]])
            if len(tours) == 1:
                return "a:b", [dict(phrase=0, type="invente", explication="inconnu"), dict(phrase=1, type="faux", explication="non")], dict(note=7, remarques=[])
            return "a:b", [dict(phrase=0, type="invente", explication="inconnu")], dict(note=8, remarques=[])
        j = textes.juger(s, [], "histoire", MUET, juge)
        self.assertEqual(tours[1][0], self.v["accroche"])        # l'accroche préparée n'est jamais réécrite
        self.assertNotIn("monarchies", " ".join(tours[1]))
        self.assertTrue(j["ok"], j)


class Tamerlan(unittest.TestCase):
    """Notés 8/10 le 29/12, mais des dates fausses étaient données au juge comme prouvées."""

    @staticmethod
    def _de(nom):
        import json
        with open(os.path.join(os.path.dirname(__file__), "donnees", f"{nom}_faits_29_12.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_annee_d_une_etape_voisine(self):
        from robot import faits
        v = self._de("tamerlan")
        f = next(x for x in v["faits"] if x["n"] == 14)          # « Shahrukh rétablit l'unité » : 1447 est l'année de sa mort
        self.assertFalse(faits.annee_ecrite(f))
        self.assertTrue(faits.annee_ecrite(next(x for x in v["faits"] if x["n"] == 6)))
        self.assertFalse(faits.annee_ecrite(dict(fait="L'empire est au plus grand.", preuve="At its greatest extent in the late 1700s", contexte="", annee=1700)))
        g = {k: x for k, x in f.items() if k not in ("annee", "etape")} | dict(annee=None)
        faits.marquer_les_etapes([g], dict(v, faits=[]), v["titre"])
        self.assertIsNone(g["annee"])

    def test_plan(self):
        v = self._de("tamerlan")
        d = dict(faits=v["faits"])
        ordre = [x["n"] for x in v["faits"]]
        plan.construire(v, d, "histoire", MUET, lambda *a, **k: (dict(ordre=ordre), "x:y"))
        self.assertNotIn(17, d["plan"])                          # d'un à dix-sept millions de morts
        L = plan.faits_du_plan(d)
        self.assertNotIn("Timur ", " ".join(f["fait"] for f in L))
        self.assertNotIn("Genghis", " ".join(f["fait"] for f in L))
        self.assertTrue(all(f["annee"] != 1447 for f in L))
        self.assertTrue(plan.defaut("L'armée prussienne perd 43 000 hommes à Iéna.", fait(8, 1806, "L'armée prussienne perd environ 43 000 hommes à Iéna.")))

    def test_ecartes_ne_vident_pas_le_plan(self):
        v = self._de("reconquista")
        d = dict(faits=v["faits"][:16], ecartes=v["ecartes"])
        P = plan.construire(v, d, "histoire", MUET, lambda *a, **k: (dict(ordre=[]), "x:y"))
        self.assertGreaterEqual(len(P), plan.CASES_MINI)

    def test_juge_contre_la_source(self):
        f = dict(fait(9, 1806, "Napoléon instaure le Blocus continental par des décrets à Berlin."), preuve="À Berlin, Napoléon promulgue une série de décrets.")
        s = dict(_dossier=dict(faits=[f]))
        self.assertTrue(textes._tout_est_dans_le_fait(dict(ecrit="À Berlin, Napoléon instaure le Blocus continental par des décrets.", fait=[9]), s))
        self.assertFalse(textes._tout_est_dans_le_fait(dict(ecrit="À Berlin, Napoléon ruine les Anglais par le Blocus continental.", fait=[9]), s))


class Napoleon3012(unittest.TestCase):
    """5/10 trois fois de suite : la 2e phrase disait « empereur en 1804 » avant « consul en 1799 », et Tilsit (1807) passait avant août 1806."""
    PAGES = [dict(texte="2 décembre 1805 : bataille d'Austerlitz ;\n14 octobre 1806 : bataille d'Iéna et d'Auersted ;\n18 juin 1815 : bataille de Waterloo ;"),
             dict(texte="The Treaty of Tilsit in 1807 resulted in the Duchy of Warsaw. Napoléon abdique le 6 avril 1814.")]

    def _faits(self):
        return [fait(6, None, "Napoléon bat les Russes lors de la bataille d'Austerlitz."), fait(8, 1806, "L'armée prussienne perd 43 000 hommes à la bataille d'Iéna."),
                fait(12, None, "La Russie devient l'alliée de l'Empire après le traité de Tilsit."), fait(22, None, "Napoléon abdique à Fontainebleau le 6 avril."),
                fait(25, None, "Le Code napoléonien rend chaque personne égale devant la loi.")]

    def test_dates_ecrites_ailleurs(self):
        from robot import faits
        d = dict(faits=self._faits())
        faits.dater(d, self.PAGES, MUET)
        F = {f["n"]: f for f in d["faits"]}
        self.assertEqual([F[n].get("annee") for n in (6, 8, 12, 22, 25)], [1805, 1806, 1807, 1814, None])
        self.assertEqual((F[6]["jour"], F[8]["jour"]), (1202, 1014))
        self.assertTrue(faits.annee_ecrite(F[12]))               # la preuve de l'année est gardée avec le fait
        d = dict(faits=self._faits())                            # deux pages qui se contredisent : rien
        faits.dater(d, self.PAGES + [dict(texte="Après le traité de Tilsit (1809), tout change.")], MUET)
        self.assertIsNone(d["faits"][2].get("annee"))

    def test_nombres_en_lettres_et_environ(self):
        f = fait(24, 1812, "90 000 hommes marchent avec Napoléon jusqu'à Moscou.")
        f.update(preuve="That included about 90,000 who marched with him to Moscow")
        plan.garder_environ(f)
        self.assertEqual(f["fait"], "Environ 90 000 hommes marchent avec Napoléon jusqu'à Moscou.")
        self.assertTrue(plan.defaut("Environ quatre\u2011vingt\u2011mille hommes marchent avec Napoléon jusqu'à Moscou.", f))
        self.assertFalse(plan.defaut("Environ quatre-vingt-dix mille hommes marchent avec Napoléon jusqu'à Moscou.", f))

    def test_la_flotte_n_est_pas_la_meme(self):
        f = dict(fait(11, 844, "Les Vikings atteignent Toulouse en remontant la Garonne."), preuve="Ils remontèrent la Garonne, atteignirent Toulouse en 844.")
        avant = "Une flotte viking ravage Séville et Cadix."
        self.assertTrue(plan._suite_inventee("La flotte remonte la Garonne et atteint Toulouse.", f, avant))
        self.assertFalse(plan._suite_inventee("Les Vikings remontent la Garonne et atteignent Toulouse.", f, avant))


class Essai3112(unittest.TestCase):
    def test_pas_de_phrase_libre_apres_l_accroche(self):
        """« Les Vikings pillent, attaquent et fondent Hedeby » : la 2e phrase résumait la suite, critiquée dans presque tous les textes."""
        L = [fait(1, 793, "Les Vikings pillent l'abbaye de Lindisfarne."), fait(2, 844, "Une flotte ravage Séville.")]
        d = dict(faits=L, plan=[1, 2], accroche="Les Vikings atteignent l'Amérique.")
        s = dict(format="histoire", titre="Les Vikings", _dossier=d, phrases=[
            dict(ecrit="x", case=0), dict(ecrit="Les Vikings pillent, attaquent et fondent des villes.", case=1),
            dict(ecrit="En 793, les Vikings pillent l'abbaye de Lindisfarne.", case=2), dict(ecrit="Une flotte ravage la ville de Séville.", case=3),
            dict(ecrit="Et toi ? Dis-le en commentaire !", case=4)])
        plan.imposer(s, MUET)
        self.assertEqual([p.get("case") for p in s["phrases"]], [0, 2, 3, 4])
        self.assertIn("exactement 4 phrases", plan.consigne(d, "histoire"))

    def test_fait_sans_date_range_par_l_ia(self):
        """Rome : César au Rubicon raconté après la bataille d'Actium."""
        v = dict(titre="Rome")
        L = [fait(1, -390, "Les Gaulois prennent la ville."), fait(2, -31, "Octave gagne à Actium."), fait(3, None, "César franchit le Rubicon avec son armée."),
             fait(4, 330, "Constantin part vers Byzance.")]
        P = plan._choix_histoire(L, v, lambda *a, **k: (dict(ordre=[1, 2, 3, 4], annees={"3": -49}), "x"))
        self.assertEqual([f["n"] for f in P], [1, 3, 2, 4])
        self.assertIsNone(L[2]["annee"])                         # l'année de l'IA range, elle n'est jamais dite
        P = plan._choix_histoire(L, v, lambda *a, **k: (dict(ordre=[1, 2, 3, 4], annees={"3": 9999}), "x"))
        self.assertEqual([f["n"] for f in P], [1, 2, 3, 4])

    def test_lien_invente(self):
        f = dict(fait(11, 844, "Les Vikings atteignent Toulouse en remontant la Garonne."), preuve="Ils remontèrent la Garonne, atteignirent Toulouse en 844.")
        self.assertIn("invente un lien", plan.defaut("Les assaillants ne s'arrêtent pas là et remontent la Garonne jusqu'à Toulouse.", f))
        self.assertFalse(plan.defaut("Les assaillants remontent la Garonne jusqu'à Toulouse.", f))

    def test_ajout_a_son_jour(self):
        """Napoléon : Iéna (14 octobre 1806) ajoutée après le Blocus continental (1er novembre)."""
        from robot import faits
        a, b = dict(fait(9, 1806, "Napoléon impose le Blocus continental."), jour=1101), dict(fait(8, 1806, "La Prusse perd la bataille d'Iéna."), jour=1014)
        ph = [dict(ecrit="Accroche."), dict(ecrit="Il devient consul.", annee=1799, fait=[]), dict(ecrit="Il impose le Blocus.", annee=1806, fait=[9]),
              dict(ecrit="Il perd.", annee=1815, fait=[]), dict(ecrit="Et toi ?")]
        self.assertEqual(faits.place_de(dict(format="histoire", phrases=ph, _dossier=dict(faits=[a, b])), b), 2)

    def test_le_plan_garde_son_ordre(self):
        from robot import chronologie as CH
        ph = [dict(ecrit="Accroche.")] + [dict(ecrit=e, annee=a, sure=e) for e, a in (("Un.", 1249), ("Deux.", 1492), ("Au VIIIe siècle, trois.", None), ("Quatre.", None))] + [dict(ecrit="Et toi ?")]
        s = dict(phrases=list(ph), _dossier=dict(plan=[1, 2, 3, 4]))
        self.assertEqual(CH.remettre_dans_l_ordre(s, MUET), 0)
        self.assertEqual(s["phrases"], ph)

    def test_gpt_oss_n_ecrit_plus(self):
        from unittest import mock
        from robot import ia, recit
        with mock.patch.object(ia, "disponibles", lambda: ["groq", "gemini"]), mock.patch.object(
                ia, "modeles", lambda f: ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"] if f == "groq" else ["gemini-3.8-flash"]):
            self.assertEqual(recit.pas_pour_ecrire(), ["groq:openai/gpt-oss-120b"])


class Essai0101(unittest.TestCase):
    """Relecture des 5 premiers textes acceptés (1er janvier 2027)."""
    TAMERLAN = dict(titre="L'Empire de Tamerlan", accroche="Un chef boiteux va ravager l'Asie, de Delhi à Damas.")

    def test_le_doute_de_la_source(self):
        riazan = dict(fait(7, 1395, "Tamerlan atteint la frontière de la principauté de Riazan en 1395."), preuve="Selon la tradition orthodoxe, plus tard, en 1395, "
                      "Tamerlan aurait atteint la frontière de la principauté de Riazan.")
        anse = dict(fait(18, 1020, "Le site de L'Anse aux Meadows est occupé entre 980 et 1020."), preuve="D'après les analyses du carbone 14, ce site aurait été occupé entre 980 et 1020.")
        sicile = dict(fait(21, 1040, "Harald Hardrada participe à la conquête de la Sicile."), preuve="Harald seems to have been involved in the Norman conquest of Sicily.")
        for f in (riazan, anse, sicile):
            self.assertEqual(plan.hors_recit(f), "la source n'en est pas sûre")
        autre = dict(fait(1, 1402, "Tamerlan bat le sultan Bayezid."), preuve="En 1402, Tamerlan bat Bayezid, qui aurait refusé de se rendre.")
        self.assertFalse(plan.hors_recit(autre))                 # le doute porte sur autre chose

    def test_endroit_plus_precis(self):
        b = "À partir de 919, les Vikings deviennent les maîtres de la Bretagne, plus précisément de la région autour de Nantes."
        self.assertTrue(plan.hors_recit(dict(fait(17, 919, "Les Vikings deviennent les maîtres de la Bretagne."), preuve=b)))
        self.assertFalse(plan.hors_recit(dict(fait(17, 919, "Les Vikings deviennent les maîtres de la région de Nantes."), preuve=b)))

    def test_periode_en_siecles(self):
        self.assertTrue(plan.hors_recit(fait(23, None, "La Reconquista désigne une succession de conflits du VIIIe au XVe siècle.")))
        self.assertFalse(plan.hors_recit(fait(5, None, "Gengis Khan fonde l'Empire mongol au début du XIIIe siècle.")))

    def test_tughlugh_timur_garde_son_nom(self):
        import re
        ancien, nom = next(x for x in plan.UN_SEUL_NOM if x[1] == "Tamerlan")
        self.assertEqual(re.sub(rf"\b{ancien}\b", nom, "Timur rejoint Tughlugh Timur."), "Tamerlan rejoint Tughlugh Timur.")
        self.assertEqual(re.sub(rf"\b{ancien}\b", nom, "Timur Lang prend Delhi."), "Tamerlan prend Delhi.")

    def test_le_niemen_une_seule_fois(self):
        a = dict(fait(15, 1812, "Napoléon franchit la frontière russe après le Niémen le 24 juin 1812."), jour=624)
        b = dict(fait(16, 1812, "La Grande Armée franchit le Niémen le 23 juin 1812."), jour=623)
        self.assertTrue(plan._meme_evenement(a, b))

    def test_la_promesse_de_l_accroche(self):
        from robot import faits
        self.assertEqual(faits.promesses(self.TAMERLAN), ["damas", "delhi"])
        self.assertEqual(faits.promesses(dict(titre="Les Vikings", accroche="Les Vikings atteignent l'Amérique bien avant Christophe Colomb.")), [])
        t = "Tamerlan mène la campagne des Indes. En 1398, Tamerlan prend et pille la ville de Delhi. En 1401, Tamerlan prend la ville de Damas."
        d = dict(faits=[fait(1, 1370, "Tamerlan unifie des tribus."), fait(2, 1405, "Tamerlan meurt à Otrar.")])
        def ia_(consigne, demande, **k):
            if "ACCROCHE" in demande:
                return dict(faits=[dict(fait="Tamerlan prend et pille la ville de Delhi.", preuve="En 1398, Tamerlan prend et pille la ville de Delhi.", annee=1398, importance=9),
                                   dict(fait="Tamerlan prend la ville de Damas.", preuve="En 1401, Tamerlan prend la ville de Damas.", annee=1401, importance=8)]), "x:y"
            return dict(faits=[]), "x:y"
        s = faits.tenir_la_promesse(self.TAMERLAN, d, [dict(titre="Tamerlan", texte=t)], MUET, ia_)
        self.assertEqual(s["accroche"], self.TAMERLAN["accroche"])
        self.assertEqual([(f["n"], f["annee"]) for f in d["faits"]], [(1, 1370), (2, 1405), (3, 1398), (4, 1401)])
        P = plan._choix_histoire(d["faits"], self.TAMERLAN, lambda *a, **k: (dict(ordre=[1, 2]), "x"))      # l'IA les oublie : le robot les remet
        self.assertEqual([f["n"] for f in P], [1, 3, 4, 2])

    def test_promesse_introuvable(self):
        from robot import faits
        d = dict(faits=[fait(1, 1370, "Tamerlan unifie des tribus.")])
        self.assertEqual(faits.tenir_la_promesse(self.TAMERLAN, d, [dict(titre="x", texte="Rien ici.")], MUET)["accroche"], "")
        rome = dict(titre="Rome", accroche="Un village du Tibre va avaler toute la Méditerranée.")
        self.assertEqual(faits.tenir_la_promesse(rome, d, [dict(titre="x", texte="Rien ici.")], MUET), rome)

    def test_fausses_alertes_avec_un_plan(self):
        from robot import chronologie as CH
        def codes(phrases, plan_=(1, 2, 3)):
            s = dict(format="histoire", titre="x", _dossier=dict(plan=list(plan_)), phrases=[dict(ecrit="Un enfant va conquérir un continent.")] + [
                dict(ecrit=e, annee=a, fait=[k]) for k, (e, a) in enumerate(phrases, 1)] + [dict(ecrit="Et toi ? Dis-le en commentaire !")])
            return {f["code"] for f in CH.problemes(s, [], "histoire")}
        self.assertNotIn("annee_recule", codes([("Ces conflits durent jusqu'au XVe siècle.", 1450), ("Alphonse prend la ville de Tolède.", 1085)]))
        self.assertNotIn("evenement_double", codes([("Le grand khan Möngke meurt.", 1259), ("Après la mort de Möngke, Hulagu quitte la Syrie.", 1259)]))
        self.assertNotIn("evenement_double", codes([("Il fonde l'Empire timouride.", 1370), ("Babur fonde l'Empire moghol.", 1526)]))
        self.assertIn("evenement_double", codes([("Le grand khan Möngke meurt.", 1259), ("Möngke meurt en Chine.", 1259)]))

    def test_reproches_de_memoire(self):
        ph = [dict(ecrit="A."), dict(ecrit="L'Italie perd à Adoua."), dict(ecrit="Napoléon pouvait-il gagner ? Dis-le en commentaire !")]
        R = lambda i, e, t="faux": textes._reproche_sans_valeur(dict(phrase=i, type=t, explication=e), ph, {})  # noqa: E731
        self.assertTrue(R(1, "Le nom de la bataille est 'Adwa', pas 'Adoua'."))
        self.assertTrue(R(2, "Pose une hypothèse", "invente"))
        self.assertFalse(R(1, "La bataille est 'Cannes', pas 'Adoua'."))
        self.assertFalse(R(1, "Le texte ajoute « victorieusement »", "invente"))

    def test_le_juge_recoit_la_preuve(self):
        from robot import recit
        s = dict(_dossier=dict(plan=[1], faits=[fait(1, 1896, "L'Italie perd.")]), phrases=[dict(ecrit="A."), dict(ecrit="L'Italie perd.", fait=[1])])
        self.assertIn("PREUVES", recit._preuves_du_plan(s))
        self.assertEqual(recit._preuves_du_plan(dict(phrases=[])), "")


class Essai0201(unittest.TestCase):
    """Relecture des textes du 2 janvier : faits justes, mais mal rangés."""

    @staticmethod
    def ia_(ordre, dates, annees=None):
        return lambda consigne, *a, **k: (dict(dates=dates) if consigne is plan.CONSIGNE_DATES else dict(ordre=ordre, annees=annees or {}), "x")

    def test_ispahan_avant_delhi(self):
        L = [fait(1, 1366, "Tamerlan prend Samarcande."), fait(2, 1398, "Ses troupes pillent Delhi."), fait(3, None, "Le conquérant massacre les habitants d'Ispahan."),
             fait(4, 1405, "Le vieux chef meurt à Otrar.")]
        P = plan._choix_histoire(L, dict(titre="x"), self.ia_([1, 2, 3, 4], [dict(n=3, annee=1387, mois=11)]))
        self.assertEqual([f["n"] for f in P], [1, 3, 2, 4])
        self.assertIsNone(L[2]["annee"])                         # jamais dite
        P = plan._choix_histoire(L, dict(titre="x"), self.ia_([1, 2, 3, 4], [dict(n=3, annee=None, mois=None)]))
        self.assertEqual([f["n"] for f in P], [1, 2, 3, 4])      # pas sûr : l'ordre proposé reste

    def test_les_cent_jours_avant_waterloo(self):
        L = [fait(17, 1814, "Il abdique une première fois."), dict(fait(18, 1815, "La bataille de Waterloo se déroule en Belgique."), jour=618),
             fait(20, 1815, "Napoléon reprend le contrôle de la France pendant cent jours.")]
        P = plan._choix_histoire(L, dict(titre="x"), self.ia_([17, 18, 20], [dict(n=20, annee=1815, mois=3)]))
        self.assertEqual([f["n"] for f in P], [17, 20, 18])
        P = plan._choix_histoire(L, dict(titre="x"), self.ia_([17, 18, 20], [dict(n=20, annee=1799, mois=3)]))
        self.assertEqual([f["n"] for f in P], [17, 18, 20])      # une autre année que la source : ignoré

    def test_sans_ia_l_ordre_reste(self):
        def demander(consigne, *a, **k):
            if consigne is plan.CONSIGNE_DATES:
                raise ia.AucuneIA("x")
            return dict(ordre=[1, 2]), "x"
        L = [fait(1, 1366, "Tamerlan prend Samarcande."), fait(2, None, "Il massacre les habitants d'Ispahan.")]
        self.assertEqual([f["n"] for f in plan._choix_histoire(L, dict(titre="x"), demander)], [1, 2])

    def test_empire_fonde_une_seule_fois(self):
        L = [fait(2, 1206, "Temüjin prend le titre de Gengis Khan."), fait(5, None, "Gengis Khan fonde l'Empire mongol."), fait(6, 1209, "Ses cavaliers envahissent la Chine.")]
        P = plan._choix_histoire(L, dict(titre="x"), self.ia_([2, 5, 6], [dict(n=5, annee=1206, mois=None)]))
        self.assertEqual([f["n"] for f in P], [2, 6])

    def test_ornements_absents_de_la_source(self):
        f = fait(1, -509, "La République romaine commence traditionnellement en 509 avant Jésus-Christ.")
        self.assertEqual(plan.nettoyer("La République romaine commence officiellement en 509 av. J.-C.", 2, f, "histoire"), "La République romaine commence en 509 av. J.-C.")
        f = fait(14, 1236, "Les Castillans prennent la ville de Cordoue en 1236.")
        self.assertEqual(plan.nettoyer("Les chevaliers castillans s'emparent de Cordoue avec une immense fierté.", 2, f, "histoire"), "Les chevaliers castillans s'emparent de Cordoue.")
        f = fait(4, -265, "Rome détruit la cité étrusque de Volsinii.")
        self.assertIn("invente un lien", plan.defaut("Rome contre-attaque et détruit la cité étrusque de Volsinii.", f))

    def test_un_roi_un_seul_nom(self):
        import re
        t = "Afonso Henriques, puis Alfonso Henriques, Afonso III de Portugal et Kubilaï Khan."
        for ancien, nom in plan.UN_SEUL_NOM:
            t = re.sub(rf"\b{ancien}\b", nom, t)
        self.assertEqual(t, "Alphonse Henriques, puis Alphonse Henriques, Alphonse III de Portugal et Kubilai Khan.")

    def test_tokhta_n_est_pas_une_etape(self):
        from robot import faits
        self.assertFalse(faits._raconte("Tokhta de la Horde d'or envoie 20 000 hommes.", None, (1391, "Tamerlan bat la Horde d'Or")))

    def test_la_mort_cachee_n_est_pas_une_deuxieme_mort(self):
        from robot import chronologie as CH
        s = dict(format="histoire", titre="x", _dossier=dict(plan=[1, 2]), phrases=[
            dict(ecrit="Un roi avale six royaumes."), dict(ecrit="Qin Shi Huang meurt en cherchant un élixir d'immortalité.", annee=-210, fait=[1]),
            dict(ecrit="Zhao Gao et Li Si cachent la mort de l'empereur.", annee=-210, fait=[2]), dict(ecrit="Et toi ? Dis-le en commentaire !")])
        self.assertNotIn("evenement_double", {f["code"] for f in CH.problemes(s, [], "histoire")})

    def test_la_longueur_est_demandee(self):
        d = dict(faits=[fait(n, 1000 + n, f"Le roi numéro {n} gagne.") for n in range(1, 17)], plan=list(range(1, 17)))
        self.assertIn("LONGUEUR : ", plan.consigne(d, "histoire"))


if __name__ == "__main__":
    unittest.main()
