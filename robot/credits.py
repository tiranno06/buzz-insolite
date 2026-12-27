"""Vérification des crédits des IA gratuites AVANT de créer une vidéo (demande de l'auteur du 25/11).

Le 25/11, 5 vidéos lancées en même temps ont épuisé les IA gratuites (Mistral « abonnement nécessaire », OpenRouter
« limite du jour », Groq et Gemini saturées) : textes écrits et vérifiés par de petites IA de secours, phrases réduites à des
nombres, titres en anglais, vidéos à 0/100. Désormais :
- `verifier()` essaie chaque IA avec une toute petite question (texte, puis image) ; il faut au moins DEUX IA qui écrivent
  (une qui écrit, une AUTRE qui vérifie les faits) et UNE IA qui voit les images ;
- il compte aussi les vidéos déjà en fabrication : au plus `MAX_EN_MEME_TEMPS` à la fois avec les IA gratuites ;
- si ce n'est pas bon, la création est MISE EN ATTENTE (garde.json → « en_attente ») au lieu de partir : la garde (toutes les
  15 min) refait la vérification et la lance d'elle-même dès que les IA sont de nouveau disponibles (une à la fois).
"""
import base64
import json

from . import ia
from .commun import iso, lire

MAX_EN_MEME_TEMPS = 2                     # vidéos fabriquées en même temps avec les IA gratuites


def _pixel():
    """Petite image (16 × 16, rouge) pour vérifier les IA qui voient, en JPEG base64."""
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (16, 16), (200, 30, 30)).save(b, "JPEG")
    return base64.b64encode(b.getvalue()).decode()


ASSEZ_TEXTE = 3                            # (22/12, n° 8) au-delà, les autres IA ne sont plus essayées : chaque essai compte
#                                            dans leur limite du jour (Groq : 100), et la garde vérifie toutes les 15 min


ATTENTE_REPONSE = 30                       # secondes pour une question de deux mots
PLACE_ESSAI = 300                          # place de la réponse d'essai, réflexion comprise
MUETS_MAX = 2                              # deux modèles muets : le fournisseur est en panne, on passe au suivant ; mais
#                                            (27/12, Magellan) ses GRANDS modèles sont tous essayés : les deux premiers de Gemini
#                                            étaient muets et gemini-3.6-flash, libre la veille dans le même cas, n'était jamais essayé
REFUS_GRANDS = {}                          # « gemini:gemini-3.8-flash » → raison, écrit au journal quand aucune grande IA n'est libre


def _essayer(fourn, modeles, contenu):
    """(répond, modèle ou raison). (25/12, « Et si la Lune » perdue : chaque IA muette faisait attendre 3 min, la vérification
    dépassait les 10 min permises et la création était coupée sans rien dire.)"""
    derniere, muets = "aucun modèle", 0
    for modele in [m for m in modeles if (fourn, m) not in ia._MORTS][:5]:
        if muets >= MUETS_MAX and not _grand(fourn, modele):
            break
        try:
            # (27/12, Magellan) 20 mots-machine avec le « mode JSON » : gpt-oss réfléchissait dans cette place, Groq répondait
            # « Failed to validate JSON » et la seule grande IA libre passait pour occupée. On veut juste savoir si elle répond.
            ia._appel(fourn, modele, [{"role": "user", "content": contenu}], 0, PLACE_ESSAI, timeout=ATTENTE_REPONSE, json_libre=True)
            return True, modele
        except Exception as e:
            derniere = _raison(e)
            if isinstance(e, TimeoutError) or "timed out" in str(e).lower():
                derniere, muets = f"ne répond pas ({ATTENTE_REPONSE} s)", muets + 1
            if _grand(fourn, modele):
                REFUS_GRANDS[f"{fourn}:{modele}"] = derniere
    return False, derniere


def _grand(fourn, modele):
    return (fourn, modele) in ia.GRANDS


def _essai_texte(fourn):
    # (22/12) les GRANDS modèles d'abord : ce sont eux qui écrivent et vérifient le récit. Avant, un petit modèle libre
    # suffisait à dire « IA disponibles » et la création s'arrêtait 15 min plus tard faute de grande IA (Rome, 21/12)
    modeles = sorted(ia.modeles(fourn), key=lambda m: not _grand(fourn, m))
    return _essayer(fourn, modeles, 'Réponds en json : {"ok": true}')


def _essai_image(fourn):
    modeles = ia.modeles(fourn, vision=True)
    contenu = [{"type": "text", "text": 'Réponds en json : {"ok": true}'},
               {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + _pixel()}}]
    return _essayer(fourn, modeles, contenu)


def _raison(e):
    """Raison lisible d'un refus (pour le journal et la page Santé)."""
    corps = ""
    try:
        corps = e.read()[:300].decode("utf-8", "ignore") if hasattr(e, "read") else str(e)
    except Exception:
        corps = str(e)
    bas = corps.lower()
    code = getattr(e, "code", None)
    if code == 402 or "subscription" in bas or "billing" in bas:
        return "abonnement nécessaire (clé à renouveler)"
    if code in (401, 403):
        return "clé refusée"
    if code == 429 and ("per-day" in bas or "per day" in bas or "(rpd)" in bas or "daily" in bas):
        return "limite du jour atteinte"
    if code == 429:
        return "trop de demandes en ce moment"
    return f"erreur {code or ''} {corps[:60]}".strip()


def en_fabrication(avant=None):
    """Vidéos en fabrication en ce moment (tâches « Créer » qui tournent sur GitHub). (19/12) `avant` = numéro de la tâche
    qui pose la question : seules les tâches lancées AVANT elle comptent (elle-même exclue). Avant, 3 demandes envoyées
    ensemble se voyaient l'une l'autre (« déjà 2 vidéos en fabrication ») et les 3 étaient mises en attente."""
    try:
        import subprocess
        ids = set()
        for st in ("in_progress", "queued"):
            r = subprocess.run(["gh", "run", "list", "--workflow", "creer.yml", "--status", st, "--json", "databaseId"],
                               capture_output=True, text=True, timeout=60)
            ids |= {int(x["databaseId"]) for x in json.loads(r.stdout or "[]")}
        return len([i for i in ids if avant is None or i < avant])
    except Exception:
        return 0


def verifier(nombre=1, deja_en_cours=None, journal=print):
    """(ok, résumé, détail par IA). ok = assez d'IA disponibles et au moins une place libre (voir `places`)."""
    texte, vision = {}, {}
    REFUS_GRANDS.clear()
    for f in ia.ORDRE:
        if ia.secours_seulement(f):          # (18/12) OVH, SambaNova : petits secours, jamais comptés ni essayés ici
            continue
        if not ia.a_cle(f):
            texte[f] = (False, "pas de clé"); continue
        if sum(ok for ok, _ in texte.values()) >= ASSEZ_TEXTE:
            texte[f] = (False, "pas essayée (déjà assez d'IA)"); continue
        texte[f] = _essai_texte(f)
    for f in ia.VISION_ORDRE:
        if ia.secours_seulement(f):
            continue
        if not ia.a_cle(f) or not texte.get(f, (False,))[0]:
            vision[f] = (False, texte.get(f, (False, "pas de clé"))[1]); continue
        if any(ok for ok, _ in vision.values()):
            vision[f] = (False, "pas essayée (déjà une IA qui voit)"); continue
        vision[f] = _essai_image(f)
    ecrivent = [f for f, (ok, _) in texte.items() if ok]
    voient = [f for f, (ok, _) in vision.items() if ok]
    en_cours = en_fabrication() if deja_en_cours is None else deja_en_cours
    raisons = []
    if len(ecrivent) < 2:
        raisons.append(f"{len(ecrivent)} IA qui écrit disponible (il en faut 2 : une écrit, une autre vérifie)")
    if ecrivent and not any(_grand(f, texte[f][1]) for f in ecrivent):
        raisons.append("aucune GRANDE IA qui écrit libre (le récit ne pourrait pas être écrit ni vérifié)")
    if not voient:
        raisons.append("aucune IA qui voit les images disponible")
    if en_cours >= MAX_EN_MEME_TEMPS:
        raisons.append(f"déjà {en_cours} vidéo(s) en fabrication (au plus {MAX_EN_MEME_TEMPS} à la fois avec les IA gratuites)")
    detail = {f: {"ecrit": texte[f][0], "voit": vision.get(f, (False,))[0],
                  "raison": "" if texte[f][0] else texte[f][1]} for f in texte}
    resume = ("✅ IA disponibles : " + ", ".join(ecrivent) + (" ; voient : " + ", ".join(voient) if voient else "")) \
        if not raisons else "⏸️ " + " ; ".join(raisons)
    journal(f"  vérification des IA avant création : {resume}")
    for f, d in detail.items():
        if not d["ecrit"]:
            journal(f"    {f} : {d['raison']}")
    if ecrivent and not any(_grand(f, texte[f][1]) for f in ecrivent):
        journal("    ont répondu : " + ", ".join(f"{f}:{texte[f][1]}" for f in ecrivent))
        for m, raison in REFUS_GRANDS.items():
            journal(f"    grande IA {m} : {raison}")
    return not raisons, resume, detail


HEURE_REMISE = (9, 5)          # (15/12, proposition D) les limites du jour de Gemini repartent à zéro à minuit (heure du
#                                Pacifique) = 9 h à Paris, été comme hiver ; 5 min de marge


def prochaine_remise(maintenant=None):
    """Prochain 9 h 05 (heure de Paris), au format ISO avec le fuseau : l'heure où les IA ont de nouveau tout leur crédit."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Europe/Paris")
    now = (maintenant or datetime.now(tz)).astimezone(tz)
    cible = now.replace(hour=HEURE_REMISE[0], minute=HEURE_REMISE[1], second=0, microsecond=0)
    if now >= cible:
        cible += timedelta(days=1)
    return cible.isoformat(timespec="minutes")


def dans_minutes(n, maintenant=None):
    """L'heure (ISO, heure de Paris) dans n minutes."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    now = (maintenant or datetime.now(ZoneInfo("Europe/Paris")))
    return (now + timedelta(minutes=n)).isoformat(timespec="minutes")


def limite_du_jour(detail):
    """Vrai si au moins une IA est bloquée par sa limite DU JOUR (attendre 15 min ne servirait à rien)."""
    return any("jour" in str((d or {}).get("raison") or "") for d in (detail or {}).values())


def pret(x, maintenant=None):
    """Une création en attente peut-elle partir ? (pas avant l'heure de remise à zéro si elle attend les IA du lendemain)"""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    pa = x.get("pas_avant")
    if not pa:
        return True
    try:
        return (maintenant or datetime.now(ZoneInfo("Europe/Paris"))) >= datetime.fromisoformat(pa)
    except Exception:
        return True


def mettre_en_attente(inputs, raison, detail=None, pas_avant=None):
    """Création demandée mais IA insuffisantes : rangée dans garde.json (« en_attente ») pour la garde. (15/12, D) Limite du
    JOUR atteinte (`detail`) ou `pas_avant` donné : elle ne repart qu'après 9 h 05 (heure de Paris), quand les IA ont de
    nouveau tout leur crédit (avant : relancée toutes les 15 min, elle tombait sur des IA à moitié vides)."""
    # (19/12) seulement si ce sont les IA qui manquent : faute de PLACE (2 vidéos en fabrication), elle repart dès qu'une
    # place se libère (avant : une IA à sa limite du jour suffisait à tout repousser au lendemain 9 h 05)
    if pas_avant is None and limite_du_jour(detail) and "IA qui" in raison:
        pas_avant = prochaine_remise()
    from . import depot
    from .commun import ecrire, noter

    def appliquer():
        G = lire("garde.json") or {}
        attente = G.setdefault("en_attente", [])
        ref = inputs.get("refaire")
        if ref and any((x.get("inputs") or {}).get("refaire") == ref for x in attente):
            return                                            # même vidéo déjà en attente : pas deux fois
        x = {"inputs": inputs, "demande_le": iso(), "raison": raison}
        if pas_avant:
            x["pas_avant"] = pas_avant
        attente.append(x)
        G["credits"] = {"le": iso(), "resume": raison}
        ecrire("garde.json", G)
        quand = (f"Elle partira toute seule après {pas_avant[11:16]} le {pas_avant[8:10]}/{pas_avant[5:7]}, quand les IA "
                 "gratuites auront de nouveau tout leur crédit." if pas_avant else
                 "Elle partira toute seule dès que les IA gratuites seront de nouveau disponibles (vérifié toutes les 15 min).")
        noter(f"⏸️ Création mise en attente : {raison}. {quand}", "attention")
    depot.enregistrer(appliquer, "Création mise en attente (IA gratuites saturées)")


def places(deja_en_cours=None):
    """Nombre de vidéos qui peuvent partir maintenant (au plus `MAX_EN_MEME_TEMPS` en fabrication)."""
    en_cours = en_fabrication() if deja_en_cours is None else deja_en_cours
    return max(0, MAX_EN_MEME_TEMPS - en_cours)
