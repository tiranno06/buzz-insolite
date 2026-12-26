"""Chaque phrase confrontée au PASSAGE exact des sources qui en parle (19/12, analyse des vidéos refaites).

Deux erreurs de fond étaient passées malgré la relecture du récit entier par les IA :
- « Pourquoi Rome est tombée » : « Les insignes impériaux sont alors envoyés au Sénat de l'Orient » — faux, Odoacre les a
  envoyés à l'empereur Zénon, à Constantinople ;
- « Et si Yellowstone se réveillait ? » : « la croûte céderait face à 36 000 atmosphères de pression » — ce chiffre est celui
  d'une EXPÉRIENCE DE LABORATOIRE citée par l'article, pas du volcan.
Une IA qui relit tout le texte d'un coup, avec 30 000 signes de sources, laisse passer ce genre de détail. Ici, pour chaque
phrase, le robot retrouve lui-même (sans IA) les 2 passages des sources qui partagent le plus de mots et de chiffres avec
elle ; une grande IA juge alors la phrase CONTRE ces passages seulement : « soutenue », « contredite » (avec la phrase
corrigée d'après le passage) ou « absente ». Un chiffre sorti de son contexte (labo, autre pays, autre époque) est
« contredite ».
- « contredite » + correction sûre (une seule phrase, aucun nombre ni nom propre qui ne soit dans les sources) → la phrase
  est remplacée, la voix sera redite ;
- sinon → la phrase est notée dans script["_preuves"] et devient un problème GRAVE à l'étape des règles
  (« fait_contredit ») : jamais publiée seule.
Sans IA, rien n'est jugé (on ne devine pas)."""
import re
import unicodedata

from . import ia

MAX_PASSAGES = 2
TAILLE_PASSAGE = 3          # phrases des sources par passage

CONSIGNE = """Tu es un vérificateur de faits très strict. Pour chaque PHRASE d'une vidéo, on te donne les PASSAGES des sources
(Wikipédia, articles) qui en parlent. Juge la phrase SEULEMENT d'après ses passages (jamais ta mémoire) :
- "soutenue" : chaque fait de la phrase (qui, quoi, où, quand, combien, à qui) est dit dans les passages, avec la même portée ;
- "contredite" : un fait est différent dans les passages (autre destinataire, autre lieu, autre date, autre chiffre), OU un
  chiffre est sorti de son contexte (une expérience en laboratoire, un autre volcan, un autre pays, une autre époque
  présentés comme le sujet), OU un chiffre qui MESURE autre chose (« 2,8 m de cendres » quand le passage dit « 2,8 m de
  scories et 1,8 m de cendres »), OU la phrase exagère nettement (« définitivement », « tout », « jamais » quand le passage est
  nuancé) ;
- "absente" : les passages ne parlent pas de ce fait (ni pour, ni contre). « Aucun passage ne le mentionne » = "absente", JAMAIS
  "contredite" : on ne remplace pas un fait par son contraire (« il exécute le rebelle » → « il ne l'exécute pas ») sans un
  passage qui dit ce contraire.
Une conséquence HYPOTHÉTIQUE d'un « Et si… ? » au conditionnel est « soutenue » si elle s'appuie sur un fait des passages.
Un pourcentage garde sa BASE : « 40 % de la marée due à la Lune » n'est pas « 40 % de la marée totale » ; la correction dit de quoi.
Pour "contredite", donne "correction" : la MÊME phrase corrigée d'après les passages, une seule phrase, même longueur,
tutoiement, sans aucun fait absent des passages.
Réponds en JSON : {"phrases": [{"n": numéro, "verdict": "soutenue|contredite|absente", "raison": "courte",
"correction": "…", "extrait": "pour « contredite » : les mots EXACTS du passage qui disent autre chose, recopiés"}]}"""


def _plat(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if not unicodedata.combining(c))


def _mots(t):
    return {w[:6] for w in re.findall(r"[a-z]{4,}", _plat(t))}


def _nombres(t):
    # (25/12) « 2,8 » est UN nombre (avant : « 2 » et « 8 », on retrouvait n'importe quel passage des sources)
    return {re.sub(r"[ \u202f\u00a0]", "", n).replace(".", ",") for n in re.findall(r"\d[\d \u202f\u00a0]*(?:[.,]\d+)?", str(t or ""))}


def passages(articles, taille=TAILLE_PASSAGE):
    """Les sources découpées en petits passages de quelques phrases (avec leur média)."""
    out = []
    for a in articles or []:
        t = re.sub(r"\s+", " ", str(a.get("texte") or ""))
        phr = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý«\"])", t)
        for i in range(0, len(phr), max(1, taille - 1)):
            morceau = " ".join(phr[i:i + taille]).strip()
            if len(morceau) > 40:
                out.append(dict(texte=morceau[:900], media=a.get("media") or a.get("titre") or ""))
    return out


def meilleurs(phrase, pas, n=MAX_PASSAGES):
    """Les n passages qui partagent le plus de mots (et surtout de chiffres) avec la phrase."""
    m, nb = _mots(phrase), _nombres(phrase)
    if not m:
        return []
    notes = []
    for p in pas:
        mp = _mots(p["texte"])
        s = len(m & mp) / len(m) + 0.6 * len(nb & _nombres(p["texte"]))
        if s > 0.25:
            notes.append((s, p))
    notes.sort(key=lambda x: -x[0])
    gardes = [p for _, p in notes[:n]]
    # (26/12, Magellan : « exécute le chef rebelle » jugé sans le passage « Quesada est exécuté après jugement ») un passage de plus :
    # celui du mot le plus rare de la phrase que les premiers ne disent pas
    vus = set().union(*(_mots(p["texte"]) for p in gardes)) if gardes else set()
    par_mot = {}
    for p in pas:
        for w in (m - vus) & _mots(p["texte"]):
            par_mot.setdefault(w, []).append(p)
    if gardes and par_mot:
        rare = min(par_mot, key=lambda w: (len(par_mot[w]), w))
        gardes.append(max(par_mot[rare], key=lambda p: len(m & _mots(p["texte"]))))
    return gardes


PAS_DIT = re.compile(r"\baucune? (?:des )?(?:sources?|passages?|mention)|\b(?:sources?|passages?)\b[^.]{0,40}\bne (?:le |la |les |l')?(?:mentionn|parl|evoqu|dis|indiqu|"
                     r"precis|confirm)|\bn'est (?:pas|jamais) (?:mentionn|dit|evoqu|precis|confirm)|\b(?:non|pas) (?:mentionn|evoqu|confirm)")
NEGATION = re.compile(r"\b(?:ne|n')\s?(?:[\w'-]+\s+){1,3}?(?:pas|jamais|aucune?|rien|plus)\b")


def nie(avant, apres):
    """(26/12, Magellan : « exécute le chef rebelle » → « ne fait pas exécuter le chef rebelle », alors que Quesada a bien été exécuté)
    la correction dit le CONTRAIRE de la phrase."""
    plat = lambda t: _plat(t).replace("’", "'")            # noqa: E731
    return bool(NEGATION.search(plat(apres))) and not NEGATION.search(plat(avant))


def correction_sure(avant, apres, articles):
    """Une correction est sûre : une seule phrase, aucun nombre ni nom propre absent des sources."""
    apres = str(apres or "").strip()
    if not apres or len(re.findall(r"[.!?](\s|$)", apres)) > 1 or len(apres.split()) > len(str(avant).split()) * 1.6 + 4:
        return False
    src = " ".join(str(a.get("texte") or "") for a in articles or [])
    ps, nombres_src = _plat(src), _nombres(src)
    if any(n not in nombres_src for n in _nombres(apres) - _nombres(avant)):
        return False
    for nom in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÀ-Ý][a-zà-ÿ]{2,}", apres):
        if nom not in avant and _plat(nom)[:5] not in ps:
            return False
    return True


def verifier(script, articles, journal=print, demander=None):
    """Juge chaque phrase contre ses passages. Corrige ce qui peut l'être, range le reste dans script["_preuves"]."""
    from . import mesures
    mesures.corriger(script, articles, journal)          # sans IA : un chiffre qui mesure autre chose dans les sources
    ph = script.get("phrases") or []
    pas = passages(articles)
    if len(ph) < 3 or not pas:
        return []
    from . import faits as FT                            # (26/12) d'abord la phrase exacte du fait que la phrase raconte
    connus = {f["n"]: f for f in FT.de(script.get("_dossier"))}
    blocs = []
    for i, p in enumerate(ph[:-1]):
        txt = str(p.get("ecrit") or "")
        if not re.search(r"\d|[A-ZÀ-Ý][a-zà-ÿ]{2,}.*[A-ZÀ-Ý]|\b(envoy|donn|dans|sous|vers|apr)", txt) and len(txt.split()) < 6:
            continue
        cites = [dict(texte=connus[n]["contexte"][:900], media=connus[n].get("page", "")) for n in FT.numeros(p) if n in connus][:2]
        best = cites + meilleurs(txt, pas)[:3 - len(cites)]
        if best:
            blocs.append((i, txt, best))
    if not blocs:
        return []
    def ecrire(nb):
        return "\n\n".join(f"PHRASE {i} : {t}\nPASSAGES :\n" + "\n".join(f"- ({b['media']}) {b['texte']}" for b in best[:nb])
                           for i, t, best in blocs)
    demande = ecrire(MAX_PASSAGES + 1)
    if len(demande) > 24000:                             # trop long : jamais une phrase coupée, seulement moins de passages
        demande = ecrire(MAX_PASSAGES)
    try:
        r, par = (demander or ia.demander_json)(CONSIGNE, demande[:24000], temperature=0.1, max_tokens=3000,
                                                journal=lambda *a: None, grand=True)
    except Exception as e:
        journal(f"  🔎 preuves : IA indisponible ({str(e)[:60]}), rien de jugé")
        return []
    fautes, absentes, jugees = [], [], {i for i, _, _ in blocs}
    tout = FT.plat_mots(" ".join(b["texte"] for _, _, best in blocs for b in best))
    for x in (r.get("phrases") if isinstance(r, dict) else None) or []:
        try:
            i = int(x.get("n"))
        except (TypeError, ValueError):
            continue
        verdict, raison = str(x.get("verdict") or "").lower(), str(x.get("raison") or "")
        if not 0 <= i < len(ph) - 1 or verdict not in ("contredite", "absente"):
            continue
        avant = ph[i]["ecrit"]
        jugees.discard(i)
        extrait = FT.plat_mots(x.get("extrait"))
        if verdict == "contredite" and len(extrait.split()) >= 3 and extrait not in tout:
            journal(f"  🔎 phrase {i} : reproche ignoré, l'extrait cité par le vérificateur n'est pas dans les sources")
            jugees.add(i)                                # (26/12) le vérificateur aussi doit prouver ce qu'il dit
            continue
        if verdict == "absente" or PAS_DIT.search(_plat(raison).replace("’", "'")):
            absentes.append(dict(phrase=i, texte=avant, raison=raison[:160]))
            continue                                     # les sources n'en parlent pas : signalé, ni nié ni retiré
        corr = str(x.get("correction") or "").strip()
        if corr and corr[-1] not in ".!?…»":              # (26/12, Magellan) deux phrases collées à l'écran, note 49/100
            corr += "."
        if corr and corr != avant and correction_sure(avant, corr, articles) and not nie(avant, corr):
            ph[i]["ecrit"] = corr
            ph[i].pop("voix", None)
            journal(f"  🔎 phrase {i} corrigée d'après les sources : « {avant} » → « {corr} » ({x.get('raison', '')})")
        else:
            fautes.append(dict(phrase=i, texte=avant, raison=str(x.get("raison") or "")[:160]))
            journal(f"  🔎 phrase {i} contredite par les sources, non corrigée : {x.get('raison', '')}")
    script["_preuves"], script["_absentes"] = fautes, absentes
    script["_soutenues"] = [ph[i]["ecrit"] for i in sorted(jugees)]
    for a in absentes:
        journal(f"  🔎 phrase {a['phrase']} : les passages des sources n'en parlent pas « {a['texte'][:90]} »")
        avis = f"écran {a['phrase'] + 1} : pas retrouvé dans les sources (à relire) : « {a['texte'][:90]} »"
        if avis not in script.setdefault("_avis_texte", []):
            script["_avis_texte"].append(avis)
    journal(f"  🔎 preuves : {len(blocs)} phrase(s) confrontée(s) à leurs passages ({par}), {len(fautes)} encore contredite(s)")
    return fautes
