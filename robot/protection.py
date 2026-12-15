"""Phrases du récit PROTÉGÉES et DEUX PREUVES pour retirer une phrase (15/12, propositions A, B et H acceptées par l'auteur).

Constat sur les vidéos des Mongols et de Rome : un contrôle qui se trompe (voix « mal comprise », « hors sujet », « même fait
deux fois ») RETIRAIT une bonne phrase ; la vidéo devenait moins bonne que si l'on n'avait rien fait (Actium, Auguste et
Marc Aurèle disparus de la vidéo de Rome). Règles, pour TOUTES les vidéos :

A. Une phrase qui porte un fait du récit est PROTÉGÉE (`protegee`) : dans les niches, une date, un chiffre ou un nom propre
   (`controle.porte_le_recit`) ; dans l'actualité, un fait essentiel (`coherence.phrase_essentielle`).
B. Pour retirer une phrase protégée, il faut DEUX preuves : le contrôle qui la trouve fautive, PLUS une grande IA qui confirme,
   avec les sources, qu'elle est vraiment fausse, hors sujet ou une redite exacte (`confirmer`). IA indisponible = pas de
   2e preuve = la phrase est GARDÉE et le doute est SIGNALÉ (`script["_protections"]`, fiche de la vidéo).
   Toujours permis : les retraits légaux ou sûrs (`TOUJOURS` : vie privée non confirmée, phrase absurde « 18 7 18 »).
H. Fausses alertes : une 2e preuve qui contredit le contrôle compte comme une fausse alerte de ce contrôle
   (`script["_fausses_alertes"]` → fiche → `sante.compter_fausses_alertes`), et l'auteur peut en signaler sur le site
   (bouton « ❌ Fausse alerte », ordre `fausse_alerte`). Fichier commun `docs/donnees/fausses_alertes.json` ; un contrôle
   qui a 3 fausses alertes ou plus sur 30 jours devient un simple AVIS (`desactive`) : il ne retire plus et ne bloque plus.
   L'auteur peut le remettre (Réglages → Contrôles, ou en vidant ses fausses alertes).
Un problème refusé par la 2e preuve est MUET pour cette phrase (`muets`) : il ne bloque pas la vidéo et n'est pas réparé
deux fois (avant : la règle le retrouvait à chaque tour et la vidéo restait « à vérifier »)."""
import json
import os
import re
import time

TOUJOURS = {"vie_privee", "phrase_absurde", "markdown", "fragment", "imagination"}
REDITES = {"redite", "repetition", "doublon_texte"}
SEUIL_FAUSSES = 3                                    # fausses alertes sur 30 jours avant de passer en simple avis
JOURS = 30
FICHIER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "donnees", "fausses_alertes.json")
NOMS = {"hors_sujet": "phrase hors sujet", "redite": "même fait deux fois", "repetition": "fait redit", "remplissage":
        "phrase de remplissage", "mot_inconnu": "mot qui n'existe pas", "phrase_coupee": "phrase coupée", "citation_anglaise":
        "citation en anglais", "doublon_texte": "redite", "verification": "fait faux d'après la 2e IA", "chef": "rédacteur en chef",
        "question_milieu": "question au milieu", "voix": "voix mal comprise", "evenement_double": "même événement deux fois"}


def protegee(script, i):
    ph = script.get("phrases") or []
    if not 0 <= i < len(ph):
        return False
    e = ph[i].get("ecrit") or ""
    from . import coherence, controle
    if script.get("format") in ("histoire", "et_si"):
        return controle.porte_le_recit(script, e)
    return coherence.phrase_essentielle(e)


# ---------------------------------------------------------------------------------------------------- H. fausses alertes
def lire():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def ecrire(d):
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def ajouter(d, code, video="", phrase="", qui="robot", le=None):
    """Ajoute une fausse alerte dans le dictionnaire `d` (sans doublon : même contrôle, même vidéo, même phrase)."""
    liste = d.setdefault("alertes", [])
    if any(a.get("code") == code and a.get("video") == video and a.get("phrase") == phrase for a in liste):
        return False
    liste.append(dict(code=code, video=video, phrase=str(phrase)[:160], qui=qui, le=le or time.strftime("%Y-%m-%dT%H:%M:%S")))
    d["alertes"] = liste[-400:]
    return True


def comptes(d=None, maintenant=None):
    d = lire() if d is None else d
    limite = (maintenant or time.time()) - JOURS * 86400
    out = {}
    for a in d.get("alertes") or []:
        try:
            t = time.mktime(time.strptime(str(a.get("le"))[:19], "%Y-%m-%dT%H:%M:%S"))
        except Exception:
            continue
        remis = (d.get("remis") or {}).get(a.get("code")) if isinstance(d.get("remis"), dict) else None
        if t >= limite and not (remis and str(a.get("le")) <= str(remis)):
            out[a["code"]] = out.get(a["code"], 0) + 1
    return out


def remettre(d, code, le=None):
    """L'auteur remet un contrôle en service : ses fausses alertes d'avant ne comptent plus."""
    if not isinstance(d.get("remis"), dict):
        d["remis"] = {}
    d["remis"][code] = le or time.strftime("%Y-%m-%dT%H:%M:%S")


def en_avis(d=None):
    """{code: nombre de fausses alertes} des contrôles passés en simple avis (pour le site et la santé)."""
    return {c: n for c, n in comptes(d).items() if n >= SEUIL_FAUSSES and c not in TOUJOURS}


def desactive(code, d=None):
    """Vrai si ce contrôle s'est trompé 3 fois ou plus en 30 jours : il ne fait plus que signaler."""
    if not code or code in TOUJOURS:
        return False
    return comptes(d).get(code, 0) >= SEUIL_FAUSSES


# ---------------------------------------------------------------------------------------------------- B. deuxième preuve
CONSIGNE = """Tu es le rédacteur en chef d'une chaîne TikTok de vulgarisation. Un contrôle AUTOMATIQUE veut RETIRER une phrase
de la vidéo, pour la raison donnée. Les contrôles automatiques se trompent souvent (une date mal entendue, un nom absent d'un
extrait, deux phrases qui se ressemblent sans dire la même chose). Juge avec le texte entier et les sources.
Réponds "retirer": true SEULEMENT si la phrase est vraiment FAUSSE d'après les sources, ne parle PAS du sujet, ou redit
EXACTEMENT un fait déjà dit dans une autre phrase. Une phrase juste qui fait avancer le récit (une date, une personne, un
événement, une conséquence) doit être GARDÉE ("retirer": false).
Réponds uniquement en JSON : {"retirer": true ou false, "pourquoi": "une phrase courte"}"""


def _sources(script, articles, n=9000):
    from . import regles
    bas = regles._texte_articles(articles or [])
    dossier = script.get("_dossier")
    if dossier:
        bas += "\n" + json.dumps(dossier, ensure_ascii=False)
    return bas[:n]


def confirmer(script, i, code, raison, articles=None, journal=print):
    """2e preuve : True (retirer), False (garder : fausse alerte), None (impossible de demander)."""
    from . import ia
    ph = script["phrases"]
    texte = "\n".join(f"{k + 1}. {q.get('ecrit')}" for k, q in enumerate(ph))
    demande = (f"RAISON DU CONTRÔLE : {NOMS.get(code, code)} — {raison}\nPHRASE À RETIRER : n° {i + 1} « {ph[i].get('ecrit')} »\n\n"
               f"TEXTE ENTIER DE LA VIDÉO :\n{texte}\n\nSOURCES :\n{_sources(script, articles)}")
    try:
        d, qui = ia.demander_json(CONSIGNE, demande, temperature=0.1, max_tokens=200, journal=lambda *a: None, grand=True)
    except Exception as e:
        journal(f"  🛡️ phrase {i + 1} protégée : 2e avis impossible ({str(e)[:60]}), elle est gardée")
        return None
    if not isinstance(d, dict) or not isinstance(d.get("retirer"), bool):
        return None
    journal(f"  🛡️ 2e avis ({qui}) sur la phrase {i + 1} ({NOMS.get(code, code)}) : "
            f"{'retirer' if d['retirer'] else 'garder'} — {str(d.get('pourquoi') or '')[:80]}")
    return d["retirer"]


def faits_de(t):
    """Dates, chiffres et noms propres d'une phrase (le premier mot seulement s'il n'est pas un petit mot de début)."""
    t = str(t or "")
    out = set(re.findall(r"\d[\d\s.,]*\d|\d", t))
    out = {re.sub(r"\D", "", x) for x in out}
    for m in re.finditer(r"(?:^|(?<=[\s'’(«-]))([A-ZÀ-Ý][\w’'-]{2,})", t):
        if m.start() == 0 and m.group(1).lower() in {"le", "la", "les", "un", "une", "des", "en", "au", "aux", "dès", "mais", "puis",
                                                     "alors", "pourtant", "son", "sa", "ses", "leur", "ce", "cette", "il", "elle"}:
            continue
        out.add(m.group(1).lower())
    return out


def n_apporte_rien(script, i):
    """Vrai si toutes les dates, tous les chiffres et tous les noms propres de la phrase i sont déjà dans une AUTRE phrase :
    la retirer ne fait perdre aucun fait (vraie redite)."""
    ph = script.get("phrases") or []
    a = faits_de(ph[i].get("ecrit"))
    autres = set().union(*[faits_de(q.get("ecrit")) for k, q in enumerate(ph) if k != i]) if len(ph) > 1 else set()
    return a <= autres


def _cle(script, i, code):
    from . import controle
    return f"{code}:{controle.uid(script, i)}"


def peut_retirer(script, i, code, raison="", articles=None, journal=print):
    """Le seul passage pour RETIRER une phrase pour une faute (jamais pour recoller deux morceaux). Renvoie True / False."""
    ph = script.get("phrases") or []
    if not 0 <= i < len(ph):
        return False
    if code in TOUJOURS:
        return True
    if desactive(code):
        _noter(script, i, code, raison, "contrôle mis en simple avis (trop de fausses alertes)", journal)
        script.setdefault("_retraits", {})[_cle(script, i, code)] = False
        return False
    if not protegee(script, i):
        return True
    if code in REDITES and n_apporte_rien(script, i):
        return True                       # 2e preuve sans IA : ses dates, chiffres et noms sont tous dits ailleurs
    deja = script.setdefault("_retraits", {})
    cle = _cle(script, i, code)
    if cle in deja:
        return deja[cle]
    ok = confirmer(script, i, code, raison, articles, journal)
    deja[cle] = ok is True
    if ok is True:
        return True
    if ok is False:
        script.setdefault("_fausses_alertes", []).append(dict(code=code, phrase=str(ph[i].get("ecrit"))[:160]))
    _noter(script, i, code, raison, "gardée : la 2e IA la trouve juste" if ok is False else "gardée : pas de 2e avis", journal)
    return False


def _noter(script, i, code, raison, decision, journal):
    e = str(script["phrases"][i].get("ecrit") or "")
    msg = f"phrase {i + 1} « {e[:60]} » : {NOMS.get(code, code)} ({str(raison)[:60]}) → {decision}"
    liste = script.setdefault("_protections", [])
    if msg not in liste:
        liste.append(msg)
        journal(f"  🛡️ {msg}")


def muets(script):
    """Clés « code:uid » des problèmes refusés par la 2e preuve (ou dont le contrôle est en simple avis)."""
    return {k for k, v in (script.get("_retraits") or {}).items() if v is False}


def filtrer(script, problemes):
    """Retire des problèmes ceux que la 2e preuve a jugés faux (ils deviennent des avis) et ceux d'un contrôle désactivé."""
    from . import controle
    m = muets(script)
    d = lire()
    garde, avis = [], []
    for x in problemes:
        i = x.get("ecran")
        cle = None
        if isinstance(i, int) and 0 <= i < len(script.get("phrases") or []):
            cle = f"{x.get('regle')}:{controle.uid(script, i)}"
        if (cle and cle in m) or desactive(x.get("regle"), d):
            avis.append(f"(signalé seulement) {x.get('message')}")
        else:
            garde.append(x)
    return garde, avis


def retirer(script, i, code, raison="", articles=None, journal=print):
    """Retire la phrase i si `peut_retirer` le permet. Renvoie True si elle a été retirée."""
    from . import commun
    if peut_retirer(script, i, code, raison, articles, journal):
        commun.retirer_phrase(script, i)
        return True
    return False


def resume(script):
    return dict(protections=list(script.get("_protections") or [])[:20],
                fausses_alertes=list(script.get("_fausses_alertes") or [])[:20])


def _sans_accents(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if unicodedata.category(c) != "Mn")


def code_de_message(message):
    """Code de contrôle d'un message du bulletin (pour le bouton « Fausse alerte » du site) : le plus long nom reconnu."""
    m = _sans_accents(str(message or "")).lower()
    for code, nom in sorted(NOMS.items(), key=lambda x: -len(x[1])):
        if _sans_accents(nom).lower() in m or code in m:
            return code
    return re.sub(r"\W+", "_", m)[:30] or "autre"
