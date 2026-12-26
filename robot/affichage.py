"""Tout ce qui est ÉCRIT à l'écran est propre (06/12, vidéo Nvidia r5 : « voix_off », « CEO_Nvidia », « Catherine_Cortez_Masto »
affichés tels quels, titre coupé en plein mot « …après détournements de p », petite animation qui chevauchait une étiquette).

Appliqué au storyboard FINAL de chaque vidéo (`realisateur.pour_rendu`), quel que soit le chemin qui l'a fabriqué (IA
réalisatrice, modèle fixe, scénario 3D, motion design) :
- jamais un identifiant interne à l'écran : tirets bas remplacés par des espaces, identifiants collés (« CeoNvidia ») séparés ;
- jamais de « narrateur » / « voix off » dans la scène : la voix n'est pas un personnage ; objet, gestes et étiquettes retirés ;
- jamais un texte coupé en plein mot : coupé au mot entier, sans petit mot qui pend à la fin (« de », « après »…) ;
- les étiquettes de la 3D évitent la petite animation posée dans un coin (`zones_motion`, lu par scenes3d.js)."""
import re

# textes AFFICHÉS (les autres clés sont techniques : id, objet, type, forme, faire, decor, emoji…)
VISIBLES = {"texte", "auteur", "titre", "nom", "role", "valeur", "unite", "quoi", "mot_bloque", "tampon", "entete", "avant",
            "apres", "lieu_date", "source", "mention", "conclusion", "chapitre", "grand", "petit", "quand", "heure", "variation",
            "citation", "legende", "sous", "viseur", "mention_source", "etiquette", "jour", "mois", "annee", "fait", "etape"}
LISTES = {"etiquettes", "points", "titres"}
NARRATEUR = re.compile(r"^(?:narrat(?:eur|rice)|voix[\s_-]*off|voice[\s_-]*over|narrator|presentat(?:eur|rice)|journaliste?)$", re.I)
PETITS_MOTS = r"(?:de|du|des|d'|d’|la|le|les|l'|l’|à|au|aux|et|en|ou|par|pour|sur|sous|après|avant|avec|dans|vers|un|une|ce|ces|son|sa|ses|leur)"
LONGUEURS = {"titre": 60}


def sans_identifiant(t):
    """« CEO_Nvidia » → « CEO Nvidia », « femme_affaires » → « femme affaires », « CatherineCortezMasto » → « Catherine Cortez
    Masto ». Le reste du texte n'est pas touché."""
    if not isinstance(t, str):
        return t
    u = re.sub(r"(?<=\w)_+(?=\w)", " ", t).replace("_", " ")
    # mots collés en « CamelCase » (3 morceaux au moins : « MacArthur », « DeSantis » restent)
    u = re.sub(r"\b(?:[A-Z][a-zà-ÿ]{2,}){3,}\b", lambda m: re.sub(r"(?<=[a-zà-ÿ])(?=[A-Z])", " ", m.group(0)), u)
    return re.sub(r"\s{2,}", " ", u).strip() if u != t else t


def couper_au_mot(t, n):
    """Texte borné à n signes, coupé au MOT entier, sans petit mot qui pend à la fin. Les astérisques du gras sont gardés
    seulement s'ils restent par paire."""
    t = re.sub(r"\s{2,}", " ", str(t or "")).strip()
    if len(t) <= n:
        return t
    coupe = t[:n + 1].rsplit(" ", 1)[0] if " " in t[:n + 1] else t[:n]
    for _ in range(3):
        coupe = re.sub(rf"\s+{PETITS_MOTS}$", "", coupe, flags=re.I).rstrip(" ,;:–—-")
    if coupe.count("**") % 2:
        coupe = coupe.replace("**", "")
    return coupe


def mot_coupe(t):
    """Vrai si le texte finit par un bout de mot après un petit mot (« …de p », « …sur le co ») : 1 ou 2 lettres minuscules
    qui ne sont pas un vrai mot (« a », « y », « il »…)."""
    m = re.search(rf"(?:^|\s)(?i:{PETITS_MOTS})\s+([a-zà-ÿ]{{1,2}})\W*$", str(t or ""))
    return bool(m) and m.group(1) not in {"a", "à", "y", "il", "on", "ia", "ue", "us", "un", "lui", "eux", "moi", "toi"}


def _reparer_coupe(t):
    if not mot_coupe(t):
        return t
    u = re.sub(r"\s+\S{1,2}\W*$", "", t)
    for _ in range(3):
        u = re.sub(rf"\s+{PETITS_MOTS}$", "", u, flags=re.I).rstrip(" ,;:–—-")
    if u.count("**") % 2:
        u = u.replace("**", "")
    return u


# (26/12, Cannes : « prépare une double enveloppe qui va », Pompéi : « LE JOUR OÙ TOUT ») mots après lesquels on attend une suite
PENDANTS = re.compile(r"(?:\s+|^)(?:de|du|des|d['’]|la|le|les|l['’]|à|au|aux|et|en|ou|où|par|pour|sur|sous|avant|avec|dans|vers|un|une|ce|cet|"
                      r"cette|ces|son|sa|ses|leurs?|que|qu['’]|qui|dont|sans|entre|chez|contre|tandis|pendant|afin|lorsque|quand|si|ni|mais|car|puis|comme|parmi|jusqu['’]?(?:à|au|aux)?|"
                      r"va|vont|allait|est|sont|était|étaient|a|ont|avait|avaient|peut|peuvent|doit|doivent|pourrait|pourraient|devrait|"
                      r"fait|font|devient|deviennent|veut|veulent|se|s['’]|ne|n['’]|(?<=où )tout|très|plus de|environ)$", re.I)
GARDE = re.compile(r"\b(?:(?:il y en|il|elle|on|ça|n['’]y) (?:y )?(?:a|va|est|fait|peut|doit|veut)|en fait|tout à fait|c['’]est fait)$", re.I)


ADJECTIF_SEUL = re.compile(r"\s+(?:(?:d['’]|de\s+)\s*(?:immenses|énormes|grande?s|petite?s|nouveaux|nouvelles|vastes|longue?s|gros(?:ses)?|premiers|premières|"
                           r"nombreux|nombreuses|anciens|anciennes)|à\s+(?:très\s+)?(?:long|court|grand))$", re.I)
# « de fusionner », « de 21 km s'efface » : la fin d'une phrase dont le début n'est pas écrit
SANS_DEBUT = re.compile(r"^(?:(?:de\s+|d['’])[a-zà-ÿ]{3,}(?:(?<!i)er|ir)\b|(?:de|du|des)\s+\d)", re.I)


def finir(t):
    """Un texte affiché est une idée ENTIÈRE : ce qui attend une suite est retiré (« … qui va » → « … »)."""
    u = str(t or "").rstrip()
    if re.search(r"[.!?»\")]$", u):
        return u
    for _ in range(6):
        if GARDE.search(u):
            break
        v = PENDANTS.sub("", u).rstrip(" ,;:–—-")
        v = ADJECTIF_SEUL.sub("", v)                      # « Création d'immenses » (… quoi ?), « à très long »
        if v == u or not v:
            break
        u = v
    return u


# clés dont le texte est écrit d'un bloc à l'écran (un mot seul, un nom, un chiffre ne sont jamais raccourcis)
ENTIERS = {"role", "sous", "petit", "quoi", "conclusion", "texte", "legende", "fait"}


def _texte(cle, v):
    v = sans_identifiant(v)
    if isinstance(v, str):                              # (06/12, Nvidia r9 : « WASHINGTON · 1 DÉCEMBRE ») toujours « 1er »
        v = re.sub(r"\b1\s+(janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[ûu]t|septembre|octobre|novembre|d[ée]cembre)\b",
                   r"1er \1", v, flags=re.I)
    if cle in LONGUEURS:
        v = couper_au_mot(v, LONGUEURS[cle])
    if cle in ENTIERS and isinstance(v, str) and (len(v.split()) >= 3 or SANS_DEBUT.match(v) or ADJECTIF_SEUL.search(v)):
        court = finir(v)
        # un seul mot qui reste, ou une fin de phrase sans son début, ne veut rien dire : rien
        v = "" if SANS_DEBUT.match(court) or (court != v and len(court.split()) < 2) else court
    return _reparer_coupe(v) if cle in ("titre", "texte", "nom", "role", "quoi", "conclusion") else v


def _nettoyer(x, journal, vus):
    if isinstance(x, dict):
        for k, v in list(x.items()):
            if isinstance(v, str) and k in VISIBLES:
                u = _texte(k, v)
                if u != v:
                    vus.append(f"{v[:30]} → {u[:30]}"); x[k] = u
            elif isinstance(v, list) and k in LISTES:
                for j, e in enumerate(v):
                    if isinstance(e, str):
                        u = _texte(k, e)
                        if u != e:
                            vus.append(f"{e[:30]} → {u[:30]}"); v[j] = u
                    else:
                        _nettoyer(e, journal, vus)
            elif isinstance(v, (dict, list)) and k not in ("mots",):
                _nettoyer(v, journal, vus)
    elif isinstance(x, list):
        for e in x:
            _nettoyer(e, journal, vus)


def est_narrateur(o):
    return any(NARRATEUR.match(str(o.get(k) or "").strip().replace("_", " ")) for k in ("id", "role", "nom"))


def sans_narrateur(sc):
    """La voix qui raconte n'est pas un personnage : objet, gestes, repères, suivis et cadres qui la visent retirés."""
    objets = sc.get("objets")
    if not isinstance(objets, list):
        return 0
    ids = {o.get("id") for o in objets if isinstance(o, dict) and est_narrateur(o)}
    if not ids:
        return 0
    sc["objets"] = [o for o in objets if o.get("id") not in ids]
    for cle in ("actions", "reperes"):
        if isinstance(sc.get(cle), list):
            sc[cle] = [a for a in sc[cle] if not (isinstance(a, dict) and (a.get("objet") in ids or a.get("cible") in ids
                                                                            or a.get("vers") in ids))]
    if isinstance(sc.get("suivis"), list):
        sc["suivis"] = [s for s in sc["suivis"] if (s.get("objet") if isinstance(s, dict) else s) not in ids]
    for cle in ("plans", "cadres"):
        v = sc.get(cle)
        if isinstance(v, list):
            sc[cle] = [p for p in v if not (isinstance(p, dict) and p.get("objet") in ids)]
    return len(ids)


def zones_motion(sb):
    """Pour chaque scène 3D, les moments (en temps de la scène) où une petite animation occupe un coin de l'écran : les
    étiquettes de la 3D se posent alors de l'autre côté (scenes3d.js)."""
    scenes = sb.get("scenes") or []
    motions = [s for s in scenes if s.get("type") == "motion"]
    for s in scenes:
        if s.get("type") != "3d" or not motions:
            continue
        d0 = float(s.get("debut") or 0)
        z = [dict(debut=round(float(m["debut"]) - d0, 3), fin=round(float(m["fin"]) - d0 + 0.5, 3),
                  cote="gauche" if m.get("cote") == "gauche" else "droite")
             for m in motions if m.get("debut") is not None and m.get("fin") is not None and float(m["fin"]) > d0]
        if z:
            s["zones_motion"] = z


def nettoyer(sb, journal=print):
    """Storyboard final : textes affichés propres, narrateur retiré, étiquettes qui évitent les animations. Renvoie le
    nombre de corrections."""
    vus = []
    n = 0
    for s in sb.get("scenes") or []:
        n += sans_narrateur(s)
    _nettoyer(sb, journal, vus)
    zones_motion(sb)
    if n:
        journal(f"  🧹 affichage : {n} « narrateur / voix off » retiré(s) de la scène (la voix n'est pas un personnage)")
    if vus:
        journal(f"  🧹 affichage : {len(vus)} texte(s) technique(s) ou coupé(s) réparé(s) (" + " ; ".join(vus[:4]) + ")")
    return n + len(vus)


def defauts(sb):
    """Ce qui resterait de technique à l'écran (contrôle des règles) : [texte]."""
    out = []

    def voir(x, cle=None):
        if isinstance(x, dict):
            if any(est_narrateur(o) for o in x.get("objets") or [] if isinstance(o, dict)):
                out.append("narrateur dans la scène")
            for k, v in x.items():
                if k in ("mots",):
                    continue
                if isinstance(v, str) and k in VISIBLES and ("_" in v or mot_coupe(v) and k in ("titre", "texte", "nom", "role")):
                    out.append(v)
                elif isinstance(v, (dict, list)):
                    voir(v, k)
        elif isinstance(x, list):
            for e in x:
                if isinstance(e, str) and cle in LISTES and "_" in e:
                    out.append(e)
                else:
                    voir(e, cle)
    voir(sb)
    return out
