"""(27/12) LA PORTE ET LA RÉSERVE DE TEXTES : aucune image n'est dessinée sans un texte jugé bon.

- `juger` : le texte FINI (après toutes les retouches) est relu et noté par une autre IA que celle qui l'a écrit. Il passe avec NOTE_MIN (8/10)
  et aucune faute grave ; sinon les phrases critiquées sont corrigées sur place, puis il est rejugé.
- `ecrire` : écriture complète ; un texte refusé est réécrit de zéro avec les mêmes faits prouvés, sans rien dessiner.
- la réserve : `python -m robot.textes` (textes.yml, plusieurs fois par jour) prépare des textes à l'avance, un sujet après l'autre, quand
  aucune vidéo ne se fabrique ; `principal.fabriquer` prend le texte prêt de son sujet. Fichiers : docs/donnees/textes/<sujet>.json.
  « premier_coup » dit si le tout premier texte du sujet a passé la porte : c'est la mesure de la qualité (`bilan`)."""
import argparse
import json
import os
import re
import time

from . import controle, depot, ia
from .commun import DONNEES, iso

DOSSIER = os.path.join(DONNEES, "textes")
RESERVE = 10                 # textes d'avance
COMMENCES = 3                # (28/12) sujets commencés en même temps : 8 dossiers ouverts la 1re nuit, plus une IA libre pour finir un seul texte
ECRITURES = 2                # textes entiers écrits dans un même passage pour un sujet
JUGEMENTS = 3                # notes demandées pour un même texte (deux corrections au plus)
ATTENTE_MIN = 60             # la réserve n'est pas pressée : elle attend un juge plus longtemps qu'une vidéo
AGE_MAX_S = 60 * 86400


def _chemin(cle):
    return os.path.join(DOSSIER, re.sub(r"[^\w-]+", "-", str(cle or "sans-nom"))[:80] + ".json")


def lire(cle):
    try:
        with open(_chemin(cle), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def tous():
    noms = sorted(os.listdir(DOSSIER)) if os.path.isdir(DOSSIER) else []
    return [d for d in (lire(n[:-5]) for n in noms if n.endswith(".json")) if d]


def pret(sujet, format_):
    d = lire(sujet.get("id"))
    if d and d.get("statut") == "pret" and d.get("format") == format_ and time.time() - float(d.get("le_s") or 0) < AGE_MAX_S and (d.get("script") or {}).get("phrases"):
        return d
    return None


def oublier(sujet):
    try:
        os.remove(_chemin(sujet.get("id")))
    except OSError:
        pass


def ranger(sujet, format_, script, porte, dossier, journal=print, attente=""):
    """Le texte et son jugement, prêt ou refusé. `premier_coup` et `essais` survivent d'un passage à l'autre."""
    avant = lire(sujet.get("id")) or {}
    bon, essais = bool(porte and porte["ok"]), int(avant.get("essais") or 0) + (porte or {}).get("ecritures", 0)
    d = dict(id=sujet.get("id"), titre=sujet.get("titre"), format=format_, le=iso(), le_s=time.time(), essais=essais,
             statut="pret" if bon else "attente_ia" if attente else "refuse", attente=attente,
             premier_coup=avant.get("premier_coup") if avant.get("premier_coup") is not None else (porte or {}).get("premier_coup"),
             premiere_note=avant.get("premiere_note") if avant.get("premiere_note") is not None else (porte or {}).get("premiere_note"),
             note=(porte or {}).get("note"), par=(porte or {}).get("par"), auteur=((script or {}).get("_recit") or {}).get("auteur"),
             reproches=(porte or {}).get("reproches") or [], texte=[p.get("ecrit") for p in (script or {}).get("phrases") or []],
             dossier=dossier, script=script if bon or attente else None)
    # (01/01) le compteur général garde les échecs des anciennes règles : chaque version du plan a aussi son 1er résultat
    v, d["premiers"] = str((dossier or {}).get("plan_v") or ""), dict(avant.get("premiers") or {})
    if v and v not in d["premiers"] and (porte or {}).get("premier_coup") is not None:
        d["premiers"][v] = bool(porte["premier_coup"])
    contenu = json.dumps(d, ensure_ascii=False, default=str)

    def appliquer():
        os.makedirs(DOSSIER, exist_ok=True)
        with open(_chemin(sujet.get("id")), "w", encoding="utf-8") as f:
            f.write(contenu)
    depot.enregistrer(appliquer, f"Texte {'prêt' if bon else 'en attente' if attente else 'refusé'} : {sujet.get('titre')}")
    return d


# ------------------------------------------------------------------ la porte
def _phrase(x, n):
    s = str(x.get("phrase"))
    return int(s) if s.isdigit() and int(s) < n else None


def _tout_est_dans_le_fait(p, script):
    """(29/12, Napoléon : « le Blocus n'a pas été décrété à Berlin », dit de mémoire par le juge contre la source) chaque mot fort de la phrase
    est dans son fait ou dans la phrase exacte de la source : le reproche « faux » ne bloque pas."""
    from . import faits as FT
    L = [f for f in FT.de(script.get("_dossier")) if f["n"] in FT.numeros(p)]
    mots = FT._racines(FT.MEMES_SENS(p.get("ecrit")))
    return bool(L and mots) and mots <= FT._racines(FT.MEMES_SENS(" ".join(f"{f['fait']} {f.get('preuve') or ''}" for f in L)))


def _reproche_sans_valeur(f, ph, script):
    """(01/01) Le juge parle de mémoire : une QUESTION n'est ni fausse ni inventée ; « Adoua » et « Fachoda » sont les formes françaises d'Adwa et Fashoda."""
    import difflib
    from .faits import plat
    i = _phrase(f, len(ph))
    if f.get("type") not in ("faux", "invente") or i is None:
        return False
    if i == len(ph) - 1 and "?" in ph[i]["ecrit"]:
        return True
    m = re.search(r"['«\"“]\s*([^'»\"”]{3,40}?)\s*['»\"”],? (?:et )?(?:pas|non|au lieu de) ['«\"“]\s*([^'»\"”]{3,40}?)\s*['»\"”]", str(f.get("explication") or ""))
    return bool(m and not re.search(r"\d", m.group(0)) and difflib.SequenceMatcher(None, plat(m.group(1)), plat(m.group(2))).ratio() >= 0.6)


def juger(script, articles, format_, journal=print, demander=None):
    """Note finale par une autre IA que l'auteur. Lève AucuneIA si personne ne peut juger : jamais un texte non jugé."""
    from . import chronologie as CH, plan, recit
    jugement = None
    for essai in range(JUGEMENTS):
        qui, fautes, lecture = demander(script, articles, journal) if demander else recit.examiner(script, articles, journal, porte=True)
        note = (lecture or {}).get("note")
        if not qui or note is None:
            raise ia.AucuneIA("aucune autre IA libre pour noter le texte fini")
        ph = script["phrases"]
        faits_ = {p["fait"] for p in (script.get("_dossier") or {}).get("faits") or [] if isinstance(p, dict) and p.get("fait")}
        accroche = (script.get("_dossier") or {}).get("accroche") or None      # préparée et relue d'avance (« un officier corse inconnu »)
        # la phrase exacte d'un fait prouvé (retrouvée mot pour mot dans la source) ne peut pas être « fausse » ni « inventée »
        graves = [f for f in fautes if f.get("type") in recit.FAUTES_GRAVES and not _reproche_sans_valeur(f, ph, script)
                  and not (f["type"] in ("faux", "invente") and _phrase(f, len(ph)) is not None and ph[_phrase(f, len(ph))]["ecrit"] == accroche)
                  and not (f["type"] in ("faux", "invente") and (i := _phrase(f, len(ph))) is not None and (ph[i]["ecrit"] in faits_ or _tout_est_dans_le_fait(ph[i], script)))]
        regles = [f for f in CH.problemes(script, articles, format_) if f["grave"] and f["code"] not in CH.POUR_LA_REECRITURE]
        remarques = (lecture or {}).get("remarques") or []
        reproches = ([f"phrase {f['phrase']} : {f['type']}, {f['explication']}" for f in graves] + [f"phrase {f['phrase']} : {f['texte']}" for f in regles]
                     + [f"phrase {r['phrase']} : {r['remarque']}" for r in remarques])
        ok = note >= recit.NOTE_MIN and not graves and not regles
        premiere = script.setdefault("_premiere_note", note)     # gardée si les IA s'arrêtent entre deux corrections
        jugement = dict(ok=ok, note=note, par=qui, reproches=reproches[:14], premiere_note=premiere)
        journal(f"  🚪 porte du texte : {note}/10 par {qui}, {len(graves) + len(regles)} faute(s) grave(s) → {'accepté' if ok else 'refusé'}")
        for r in [] if ok else reproches[:8]:
            journal(f"     - {r[:200]}")
        # un fait critiqué pour sa place ou sa vérité ne se corrige pas avec d'autres mots : le prochain texte s'en passe
        # (30/12, Napoléon : consulat, sacre et Austerlitz jetés à cause de la 2e phrase) une étape clé du sujet n'est jamais écartée
        etapes = {f["n"] for f in plan.FT.de(script.get("_dossier")) if "etape" in f}
        jugement["ecarter"] = sorted({n for f in graves if f["type"] in ("ordre", "redite", "faux") and (i := _phrase(f, len(ph))) is not None
                                      for n in plan.FT.numeros(ph[i])} - etapes)
        script.setdefault("_recit", {}).update(lecture=lecture, verifie_par=qui)
        script["verifie"] = ok
        if ok or essai == JUGEMENTS - 1:
            break
        a_faire = {}
        for liste, grave in ((remarques, False), (regles, True), (graves, True)):
            for x in liste:
                i = _phrase(x, len(ph))
                if i is not None:
                    a_faire[i] = (grave, str(x.get("remarque") or x.get("texte") or f"{x.get('type')} : {x.get('explication')} {x.get('piste') or ''}"))
        retiree = False
        if any(f["type"] in ("faux", "invente", "redite", "ordre") and _phrase(f, len(ph)) == 1 for f in graves) and ph[1].get("case") == 1 and format_ == "histoire":
            from . import protection                     # (28/12) la phrase d'ambiance n'est tirée d'aucun fait : fausse, elle s'en va
            dite = ph[1]["ecrit"]
            if protection.retirer(script, 1, "invente", a_faire.get(1, (True, ""))[1], articles, journal):
                journal(f"  ✂️ phrase d'ambiance fausse, retirée : « {dite} »")
                a_faire, retiree = {i - 1 if i > 1 else i: x for i, x in a_faire.items() if i != 1}, True
        if not plan.corriger(script, a_faire, journal) and not retiree:
            break                                        # rien n'a changé : inutile de redemander une note
    script["_porte"] = jugement
    return jugement


# ------------------------------------------------------------------ écrire jusqu'à un bon texte
class TexteRefuse(Exception):
    """Aucun des textes écrits n'est assez bon : rien n'est dessiné, le sujet sera réécrit plus tard."""


def ecrire(sujet, articles, format_, B=None, journal=print, dossier=None, premier=None, attente=None):
    """(script, jugement, dossier). `premier` = récit déjà commencé (brouillon). Une IA épuisée lève IAEpuisees (dossier dans `.dossier`)."""
    from . import dossier as DS, plan, principal as P, recit
    dossier, dernier = dossier if dossier is not None else DS.preparer(sujet, articles, journal), None
    P.relever_les_faits(sujet, articles, format_, dossier, journal)
    if premier is not None and dossier.get("plan") and dossier.get("plan_v") != plan.VERSION:
        premier = None                                   # écrit d'après un plan d'avant : réécrit avec les mêmes faits prouvés
    def planifier():
        nonlocal sujet
        try:
            if format_ == "histoire":
                sujet = P.avec_ia(lambda: plan.FT.tenir_la_promesse(sujet, dossier, articles, journal), journal)
            plan.FT.dater(dossier, articles, journal)
            P.avec_ia(lambda: plan.construire(sujet, dossier, format_, journal, exiger=True), journal)
        except P.IAEpuisees as e:
            e.dossier = dossier
            raise
    if dossier.get("plan_v") != plan.VERSION and premier is None:        # un récit déjà commencé sans plan (vidéo refaite) n'est pas redécoupé
        dossier.pop("ecartes", None)
        planifier()
    script = premier
    # vidéo refaite avec une remarque de l'auteur : un texte neuf l'oublierait, le sujet attend donc une meilleure correction
    combien = 1 if ((premier or {}).get("_recit") or {}).get("remarque_auteur") else ECRITURES
    for n in range(1, combien + 1):
        try:
            if script is None:
                script = P.avec_ia(lambda: recit.ecrire(sujet, articles, format_, dossier, journal), journal)
            bulletin = controle.Bulletin()
            if not script.get("_texte_gele"):            # texte déjà fini, arrêté faute de juge : il est seulement noté
                script = P.texte_niche(script, sujet, articles, format_, bulletin, journal)
            jugement = P.avec_ia(lambda s=script: juger(s, articles, format_, journal), journal, attente)
        except P.IAEpuisees as e:
            e.script, e.dossier = getattr(e, "script", None) or script, dossier
            note = dernier[1]["premiere_note"] if dernier else (script or {}).get("_premiere_note")
            if note is not None:                         # (28/12, Vikings : 6/10 puis « jamais noté ») une mauvaise note n'est jamais oubliée
                e.jugement = dict(ok=False, ecritures=n - 1, premiere_note=note, premier_coup=False if dernier else None)
            raise
        jugement.update(ecritures=n, premier_coup=jugement["ok"] and n == 1)
        if dernier:
            jugement["premiere_note"] = dernier[1]["premiere_note"]
        if jugement["ok"]:
            if B is not None:
                B.__dict__.update(bulletin.__dict__)
            return script, jugement, dossier
        if not dernier or jugement["note"] > dernier[1]["note"]:
            dernier = (script, jugement)
        journal(f"  🚪 texte {n}/{combien} refusé ({jugement['note']}/10) : " + ("réécrit de zéro, rien n'est dessiné" if n < combien else "le sujet sera repris plus tard"))
        script = None
        if jugement.get("ecarter") and dossier.get("plan"):
            dossier["ecartes"] = sorted(set(dossier.get("ecartes") or []) | set(jugement["ecarter"]))
            try:
                planifier()
            except P.IAEpuisees as e:
                e.jugement = dict(dernier[1], ecritures=n, premier_coup=False)
                raise
    dernier[1]["ecritures"] = combien
    dernier[1]["premier_coup"] = False
    e = TexteRefuse(f"texte refusé {combien} fois ({dernier[1]['note']}/10 au mieux)")
    e.script, e.jugement, e.dossier = dernier[0], dernier[1], dossier
    raise e


# ------------------------------------------------------------------ la réserve
def bilan():
    L = [d for d in tous() if d.get("premier_coup") is not None]
    return dict(prets=sum(1 for d in tous() if d["statut"] == "pret"), juges=len(L), premier_coup=sum(1 for d in L if d["premier_coup"]))


def bilan_version():
    """(bons du premier coup, jugés) avec les règles actuelles du plan."""
    from . import plan
    L = [d["premiers"][str(plan.VERSION)] for d in tous() if str(plan.VERSION) in (d.get("premiers") or {})]
    return sum(L), len(L)


def a_preparer():
    """Les sujets à écrire : les textes finis qui attendent leur note, puis de nouveaux sujets seulement si la réserve n'est pas complète, puis les refusés."""
    from . import niches
    connus = {d["id"]: d for d in tous()}
    commences = sorted((d for d in connus.values() if d["statut"] != "pret"), key=lambda d: d.get("le_s") or 0)
    out = [(niches.trouver(d["format"], d["id"]), d["format"]) for d in commences]
    faits = niches.deja_faits()
    listes = [[(s, f) for s in niches.prochains(f, 40, connus) if s["id"] not in faits] for f in niches.NICHES]
    neufs = [x for paire in zip(*listes) for x in paire]                     # une histoire, un « Et si », une histoire…
    finis = [x for x, d in zip(out, commences) if d["statut"] == "attente_ia" and (d.get("script") or {}).get("_texte_gele")]     # il ne manque que leur note
    return [x for x in finis if x[0]] + neufs[:max(0, min(RESERVE - len(connus), COMMENCES - sum(1 for d in commences if d["statut"] == "attente_ia")))] + [x for x in out if x[0] and x not in finis]


def passage(minutes, journal=print, seulement=None):
    """Prépare des textes pendant `minutes` (un texte commencé est toujours fini). Renvoie le nombre de textes prêts."""
    from . import credits, niches, principal as P
    debut, prets = time.time(), 0
    for sujet, format_ in [x for x in a_preparer() if not seulement or x[0]["id"] in seulement]:
        if time.time() - debut > minutes * 60:
            break
        if credits.en_fabrication():
            journal("⏸️ une vidéo se fabrique : elle a besoin des IA, la réserve attend")
            break
        journal(f"▶ Texte : {sujet['titre']}")
        ia.CONTEXTE = niches.contexte(format_)
        avant = lire(sujet["id"]) or {}
        fini = bool((avant.get("script") or {}).get("_texte_gele"))
        dossier = avant.get("dossier") or None
        try:
            articles = niches.articles(sujet, journal)
            script, jugement, dossier = ecrire(sujet, articles, format_, None, journal, dossier, avant.get("script"), 0 if fini else ATTENTE_MIN)
            ranger(sujet, format_, script, jugement, dossier, journal)
            prets += 1
        except TexteRefuse as e:
            ranger(sujet, format_, e.script, e.jugement, e.dossier, journal)
        except P.IAEpuisees as e:
            journal(f"⏸️ IA gratuites épuisées ({str(e)[:120]}) : la suite au prochain passage")
            ranger(sujet, format_, getattr(e, "script", None), getattr(e, "jugement", None), getattr(e, "dossier", dossier), journal, attente=str(e)[:200] or "IA épuisées")
            if not fini:                                 # un texte fini sans juge libre : on écrit le suivant en attendant
                break
        except Exception as e:                           # un sujet qui plante ne bloque pas les autres
            import traceback
            traceback.print_exc()
            journal(f"  ⚠️ « {sujet['titre']} » : {str(e)[:160]}")
    b = bilan()
    journal(f"📚 réserve : {b['prets']} texte(s) prêt(s) ; bons du premier coup : {b['premier_coup']} sur {b['juges']} ; avec les règles actuelles : {' sur '.join(map(str, bilan_version()))}")
    return prets


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--minutes", type=int, default=200)
    a.add_argument("--sujets", default="", help="identifiants séparés par des virgules (facultatif)")
    o = a.parse_args()
    passage(o.minutes, seulement={x.strip() for x in o.sujets.split(",") if x.strip()} or None)
