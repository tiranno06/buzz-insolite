"""CHAQUE phrase jouée dans la 3D (05/12, l'auteur après la vidéo Nvidia : « la reconstruction ne va pas assez loin, chaque
phrase devrait être intégrée et reconstruite dans la vidéo 3D, ce qui est prononcé doit coïncider avec ce qu'on voit »).

Constat sur la vidéo Nvidia : 5 figurines apparaissaient une à une, puis plus rien ne bougeait pendant 70 s, alors que le
texte racontait une audition (le patron qui répond, le juriste qui parle, la sénatrice qui accuse, le sénateur qui prévient).

Règle pour TOUTES les vidéos : pour chaque phrase jouée par une scène 3D (ni l'accroche, ni la question finale), la personne
dont parle la phrase (son nom, ou son rôle : « le PDG », « la sénatrice ») :
  - FAIT quelque chose à cette phrase : si rien n'est prévu pour elle, elle « parle » (geste animé + anneau jaune qui pulse
    sous ses pieds) quand la phrase dit qu'elle parle, répond, accuse, témoigne, annonce… ;
  - est FILMÉE : la caméra va sur elle pendant sa phrase (`suivis`), sauf si la phrase a déjà son sujet ;
  - est NOMMÉE : une étiquette « nom · rôle » apparaît à sa première phrase.
Rien n'est inventé : seule une personne DÉJÀ dans la scène est animée, jamais une personne absente ; pas de geste si la
phrase ne la cite pas. Les phrases restées sans rien de nouveau sont comptées au journal.
"""
import re
import unicodedata

PAROLE = re.compile(r"d[ée]clar|admi[st]|avou|accus|qualifi|pr[ée]vien|pr[ée]venu|rappel|r[ée]clam|r[ée]pond|affirm|assur|"
                    r"d[ée]nonc|t[ée]moign|reconn|\bni[ée]|explique|annonc|insist|interrog|soutien|soutenu|\bdit\b|demand|"
                    r"menac|critiqu|d[ée]fend|jur[ée]|r[ée]agi|estim|compar|parl|questionn|r[ée]v[ée]l|fourni|promet|"
                    r"said|told|warn|accus|testif", re.I)
HUMAINS = ("personne",)
MOTS_VIDES = {"le", "la", "les", "de", "du", "des", "et", "un", "une", "chef", "homme", "femme", "personne"}


def _plat(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")


def _jetons(o):
    """Ce qui permet de reconnaître une personne dans une phrase : les morceaux de son identifiant / nom (« alice_huang » →
    alice + huang, tous exigés) et les mots de son rôle (« sénatrice », « directeur juridique »)."""
    nom = [m for m in re.split(r"[_\s\-']+", _plat(o.get("nom") or o.get("id"))) if len(m) >= 3 and m not in MOTS_VIDES]
    # rôle : les mots communs (« sénatrice », « directeur juridique ») et les sigles (« PDG »), jamais un nom d'entreprise
    # (« PDG Nvidia » : « Nvidia a créé deux postes » ne parle pas du PDG)
    role = [_plat(m) for m in re.findall(r"[A-Za-zÀ-ÿ]{3,}", str(o.get("role") or ""))
            if (m.islower() and len(m) >= 5) or (m.isupper() and len(m) <= 4)]
    return nom, [m for m in role if m not in MOTS_VIDES]


def _premier_nom_absent(phrase, personnes):
    """Position du premier nom propre de la phrase qui n'est PAS une personne de la scène (« Brian Mast a qualifié la
    réponse de Huang » : Brian Mast parle, pas Huang). -1 s'il n'y en a pas."""
    connus = {m for o in personnes for m in _jetons(o)[0]}
    for m in re.finditer(r"\b[A-ZÀ-Ý][a-zà-ÿ]{2,}(?:\s+[A-ZÀ-Ý][a-zà-ÿ]{2,})+", phrase.strip()):
        if not any(x in connus for x in re.findall(r"[a-z]+", _plat(m.group(0)))):
            return m.start()
    return -1


def qui_parle(phrase, personnes):
    """La personne dont parle la phrase : par son NOM d'abord (tous les morceaux du nom présents ; le plus précis gagne :
    « Alice Huang » avant « Huang »), sinon par son rôle. Rien si personne n'est cité."""
    t = _plat(phrase)
    mots = set(re.findall(r"[a-z0-9]+", t))
    meilleurs = []
    for o in personnes:
        nom, role = _jetons(o)
        if nom and all(m in mots for m in nom):
            meilleurs.append((2, len(nom), -t.find(nom[0]), o))
        elif role and any(m in mots for m in role):
            meilleurs.append((1, 0, 0, o))
    if not meilleurs:
        return None
    meilleurs.sort(key=lambda x: x[:3], reverse=True)
    if meilleurs[0][0] == 2:                          # par le nom : le plus précis, puis le premier cité dans la phrase
        top = [m for m in meilleurs if m[0] == 2 and m[1] == meilleurs[0][1]]
        return min(top, key=lambda m: -m[2])[3]
    return meilleurs[0][3]


def jouer_chaque_phrase(script, journal=print):
    """Ajoute à chaque phrase d'une scène 3D le geste, le plan et l'étiquette de la personne dont elle parle. Renvoie le
    nombre de phrases nouvellement jouées."""
    anim = script.get("animation") or {}
    ph = script.get("phrases") or []
    n = len(ph)
    scenes = anim.get("scenes") or []
    s3 = [sc for sc in scenes if sc.get("type") == "3d" and not sc.get("accroche")]
    if not s3 or n < 3:
        return 0
    debut_de = lambda sc: min(sc.get("phrases") or [n])
    bases = sorted([debut_de(sc) for sc in scenes if sc.get("type") in ("carte", "3d", "photo", "fond") and not sc.get("accroche")])
    ajoutees, sans = 0, []
    for sc in s3:
        d0 = debut_de(sc)
        fin = next((b for b in bases if b > d0), n - 1)      # la 3D joue jusqu'au décor suivant (les « suite » comprises)
        personnes = [o for o in sc.get("objets") or [] if o.get("type") in HUMAINS]
        if not personnes:
            continue
        actions = sc.setdefault("actions", [])
        suivis = sc.setdefault("suivis", {})
        reperes = sc.setdefault("reperes", [])
        for k in range(max(1, d0), min(fin, n - 1)):
            o = qui_parle(ph[k].get("ecrit") or "", personnes)
            if not o:
                if not any(str(a.get("phrase")) == str(k) for a in actions):
                    sans.append(k + 1)
                continue
            e = ph[k].get("ecrit") or ""
            absent = _premier_nom_absent(e, personnes)
            sujet = absent < 0 or absent > _plat(e).find(next(iter(_jetons(o)[0] or _jetons(o)[1] or [""]), ""))
            ici = [a for a in actions if str(a.get("phrase")) == str(k) and a.get("objet") == o["id"]
                   and a.get("faire") not in ("apparaitre", "disparaitre")]       # apparaître n'est pas « jouer » la phrase
            if not ici and sujet and PAROLE.search(e):
                actions.append(dict(objet=o["id"], faire="parler", phrase=k, duree=3.5, retard=0.3))
                ajoutees += 1
            elif not ici:
                sans.append(k + 1)
            if str(k) not in suivis:
                suivis[str(k)] = o["id"]
            if not any(r.get("objet") == o["id"] for r in reperes):
                texte = " · ".join(x for x in (str(o.get("nom") or "").strip(), str(o.get("role") or "").strip()) if x) \
                    or o["id"].replace("_", " ").title()
                reperes.append(dict(objet=o["id"], texte=texte[:30], phrase=k))
    # le nom d'une personne ne reste affiché que pendant les phrases qui parlent d'elle (sinon 5 noms empilés en haut)
    for sc in s3:
        suivis = sc.get("suivis") or {}
        for r in sc.get("reperes") or []:
            les_siennes = [int(k) for k, v in suivis.items() if v == r.get("objet") and str(k).isdigit()]
            if les_siennes and len([o for o in sc.get("objets") or [] if o.get("type") in HUMAINS]) >= 3:
                r["jusqu_a"] = min(n - 1, max(les_siennes) + 1)
    # pendant qu'une personne parle dans la 3D, rien ne la cache : un pictogramme ou un mot posé par-dessus sa phrase (vidéo
    # Nvidia : « WARREN » et un parchemin géant pendant que la sénatrice accusait) laisse la place à la 3D ; une fiche
    # « QUI EST QUI » reste (elle dit qui parle) mais n'assombrit plus la scène
    joue = {int(a["phrase"]) for sc in s3 for a in sc.get("actions") or [] if a.get("faire") == "parler" and str(a.get("phrase")).isdigit()}
    for sc in scenes:
        ph_ = sc.get("phrases") or []
        if ph_ and set(ph_) <= joue:
            if sc.get("type") in ("icone", "mot"):
                journal(f"  🎭 phrase {ph_[0] + 1} : {sc['type']} retiré, la 3D montre qui parle")
                for k_ in list(sc):
                    if k_ not in ("phrases",):
                        sc.pop(k_)
                sc["type"] = "suite"
            elif sc.get("type") == "fiche":
                sc["sans_voile"] = True
    if ajoutees or sans:
        journal(f"  🎭 chaque phrase jouée : {ajoutees} geste(s) ajouté(s) à la phrase qui les dit"
                + (f" ; rien de nouveau dans la 3D aux phrases {', '.join(map(str, sans[:12]))}" if sans else ""))
    return ajoutees
