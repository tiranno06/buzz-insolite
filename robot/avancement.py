"""Avancement en temps réel de la vidéo en cours de création, affiché par le site (barre de progression).

Le robot écrit un petit fichier avancement.json sur une branche à part du dépôt (« avancement »), remplacée à chaque mise
à jour (aucun historique, la branche main n'est jamais touchée). Pendant le montage, le pourcentage est relayé :
une mise à jour toutes les 5 s au plus, et un signe de vie toutes les 15 s même au milieu d'une longue étape (voix,
contrôle) : temps écoulé et fin prévue toujours à jour. Le site relit ce fichier toutes les 5 s (demande de l'auteur du 25/11).
"""
import json
import os
import subprocess
import threading
import time

from .commun import RACINE, SORTIE, iso, maintenant

BRANCHE = "avancement"
INTERVALLE = 5                  # secondes entre deux envois (sauf changement d'étape, envoyé tout de suite)
BATTEMENT = 15                  # signe de vie : envoi toutes les 15 s même si rien n'a bougé

_etat = {}
_dernier_envoi = 0.0


def demarrer(vid, format_, titre=""):
    global _dernier_envoi
    _etat.clear()
    _etat.update(id=vid, format=format_, titre=titre, etat="en_cours", etape="Démarrage du robot", detail="", pourcent=1,
                 machine=os.environ.get("MACHINE", "1"),
                 debut=iso(), debut_s=time.time(), run=os.environ.get("GITHUB_RUN_ID", ""))
    _dernier_envoi = 0.0
    _envoyer(force=True)
    _lancer_battement()


def _lancer_battement():
    """Fil discret qui renvoie l'avancement toutes les 15 s tant que la vidéo est en fabrication (une étape longue, comme
    la voix, ne fige plus la barre ni l'heure de fin sur le site)."""
    if _BATTEMENT["fil"] and _BATTEMENT["fil"].is_alive():
        return

    def boucle():
        while True:
            time.sleep(BATTEMENT)
            try:
                if not _etat or _etat.get("etat") not in ("en_cours", "en_attente"):
                    continue
                if time.time() - _dernier_envoi >= BATTEMENT:
                    _envoyer(force=True)
            except Exception:
                pass
    _BATTEMENT["fil"] = threading.Thread(target=boucle, daemon=True)
    _BATTEMENT["fil"].start()


_BATTEMENT = {"fil": None}


# (06/12, l'auteur : « le pourcentage de fin de la création TOTALE de la vidéo, et non pas celui de l'étape ») : le
# pourcentage affiché est la part du TEMPS de toute la fabrication déjà faite. Chaque étape pèse sa durée moyenne réelle
# (10 dernières vidéos, page Santé : le contrôle final pèse à lui seul plus de la moitié) ; dans une étape, on avance d'après
# ce qu'elle annonce (phrase 3/18, écran 5/12) ou, à défaut, d'après le temps déjà passé dedans (95 % de sa durée au plus).
# Voix et images se font EN MÊME TEMPS : elles comptent ensemble pour la plus longue des deux branches. Une étape déjà
# faite (reprise, vidéo corrigée) ou sautée ne pèse rien.
ORDRE = ["articles", "ecriture", "texte", "voix", "images", "controle_images", "avant_dessin", "montage", "controle_final", "extraits",
         "regles", "chef", "reparation", "comparaison", "rangement"]
POIDS_DEFAUT = {"articles": 30, "ecriture": 60, "texte": 300, "voix": 850, "images": 550, "controle_images": 120, "avant_dessin": 60,
                "montage": 400, "controle_final": 3000, "extraits": 60, "regles": 370, "chef": 100, "reparation": 60,
                "comparaison": 30, "rangement": 30}
OPTIONNELLES = ("avant_dessin", "extraits", "chef", "reparation", "comparaison", "controle_images")   # pas faites à chaque vidéo
BRANCHE_VOIX, BRANCHE_IMAGES = ("voix",), ("images", "controle_images")
FRACTION_MAX = 0.95


def poids():
    """Durée attendue de chaque étape (secondes) : moyenne réelle de la page Santé, sinon valeur par défaut."""
    try:
        from .commun import lire
        reel = ((lire("sante.json") or {}).get("durees") or {})
    except Exception:
        reel = {}
    w = {}
    for nom in ORDRE:
        v = reel.get(nom)
        if isinstance(v, (int, float)) and v > 0:
            w[nom] = float(v)
        elif reel and nom in OPTIONNELLES:          # étape jamais faite par les vidéos récentes : elle ne pèse rien
            w[nom] = 0.0
        else:
            w[nom] = float(POIDS_DEFAUT[nom])
    return w


def _fraction(nom, w, maintenant_s=None):
    """Part faite d'une étape (0 à 1)."""
    st = _etat.get("_etapes", {}).get(nom)
    if not st:
        return 0.0
    if st.get("fin") or st.get("sautee"):
        return 1.0
    f = st.get("fraction", 0.0)
    if w.get(nom):
        f = max(f, ((maintenant_s or time.time()) - st["debut"]) / w[nom])
    return min(FRACTION_MAX, f)


def calculer(w=None):
    """Pourcentage de TOUTE la fabrication (part du temps total déjà faite), 1 à 99."""
    if not _etat.get("_etapes"):
        return _etat.get("pourcent", 1)
    w = w or _etat.get("_poids") or poids()
    sts = _etat["_etapes"]
    compte = {n: (0.0 if sts.get(n, {}).get("sautee") else w[n]) for n in ORDRE}
    t = time.time()
    total = fait = 0.0
    branches = BRANCHE_VOIX + BRANCHE_IMAGES
    for n in ORDRE:
        if n in branches:
            continue
        total += compte[n]
        fait += compte[n] * _fraction(n, w, t)
    gv = sum(compte[n] for n in BRANCHE_VOIX)
    gi = sum(compte[n] for n in BRANCHE_IMAGES)
    g = max(gv, gi)
    if g:
        def avance(noms, poids_branche):
            if all(sts.get(n, {}).get("fin") or sts.get(n, {}).get("sautee") for n in noms):
                return g                                    # branche finie : elle n'attend plus que l'autre
            return sum(compte[n] * _fraction(n, w, t) for n in noms) * (g / poids_branche if poids_branche else 1)
        total += g
        fait += min(avance(BRANCHE_VOIX, gv), avance(BRANCHE_IMAGES, gi))
    if total <= 0:
        return _etat.get("pourcent", 1)
    return max(1.0, min(99.0, round(100 * fait / total, 1)))


def _maj_pourcent():
    if _etat.get("_etapes"):
        _etat["pourcent"] = max(_etat.get("pourcent", 0), calculer())


def etape(texte, pourcent=None, detail="", titre=None, nom=None):
    """Nouvelle étape (envoyée tout de suite). `nom` (une des ÉTAPES) : le pourcentage devient celui de toute la vidéo ;
    sans `nom`, seul le texte change (sous-étape) ; `pourcent` seul = ancien fonctionnement (pourcentage donné)."""
    if not _etat:
        return
    if titre:
        _etat["titre"] = titre
    _etat.update(etape=texte, detail=detail)
    if nom in ORDRE:
        _etat.setdefault("_poids", poids())
        sts = _etat.setdefault("_etapes", {})
        sts[nom] = {"debut": time.time(), "fraction": 0.0}
        branches = BRANCHE_VOIX + BRANCHE_IMAGES
        for n in ORDRE[:ORDRE.index(nom)]:              # étapes d'avant jamais annoncées : sautées (elles n'ont rien coûté)
            if n not in sts and not (nom in branches and n in branches):
                sts[n] = {"sautee": True}
    elif pourcent is not None and not _etat.get("_etapes"):
        _etat["pourcent"] = max(_etat.get("pourcent", 0), min(99, round(pourcent, 1)))
    _maj_pourcent()
    _envoyer(force=True)


def etape_finie(nom, deja=False):
    """Étape terminée ; `deja` = faite lors d'un passage précédent (reprise) : elle ne pèse rien."""
    if not _etat or nom not in ORDRE:
        return
    sts = _etat.setdefault("_etapes", {})
    _etat.setdefault("_poids", poids())
    if deja and nom not in sts:
        sts[nom] = {"sautee": True}
    else:
        sts.setdefault(nom, {"debut": time.time()})["fin"] = True
    _maj_pourcent()


def progres_etape(nom, fraction, detail=None):
    """Progrès à l'intérieur d'une étape : `fraction` de CETTE étape (0 à 1), converti en part de toute la vidéo."""
    if not _etat:
        return
    st = _etat.setdefault("_etapes", {}).get(nom)
    if st is not None and not st.get("fin"):
        st["fraction"] = max(st.get("fraction", 0.0), min(1.0, float(fraction)))
    if detail is not None:
        _etat["detail"] = detail
    _maj_pourcent()
    _envoyer()


def progres(pourcent, detail=None):
    """Progrès donné directement en pourcentage (ancien fonctionnement, gardé pour les autres appels)."""
    if not _etat:
        return
    if not _etat.get("_etapes"):
        _etat["pourcent"] = max(_etat.get("pourcent", 0), min(99, round(pourcent, 1)))
    if detail is not None:
        _etat["detail"] = detail
    _maj_pourcent()
    _envoyer()


def finir(ok, texte):
    if not _etat:
        return
    _etat.update(etat="fini" if ok else "erreur", etape=texte, detail="", pourcent=100 if ok else _etat.get("pourcent", 0))
    _envoyer(force=True)


def duree_typique():
    """Durée moyenne réelle d'une vidéo (10 dernières, page Santé), sinon 40 min."""
    try:
        from .commun import lire
        return int(((lire("sante.json") or {}).get("durees") or {}).get("total") or 40 * 60)
    except Exception:
        return 40 * 60


def contenu():
    """Ce que lit le site, avec l'heure de fin estimée (d'après le temps déjà passé et le pourcentage)."""
    ecoule = time.time() - _etat["debut_s"]
    if _etat.get("etat") == "en_cours":
        _maj_pourcent()                                 # le pourcentage avance aussi pendant une longue étape
    p = _etat["pourcent"]
    typique = duree_typique()
    if _etat["etat"] == "en_attente":
        reste = typique
    elif _etat["etat"] != "en_cours":
        reste = 0
    elif p < 12:                                        # début : on se fie à la durée habituelle
        reste = max(60, typique - ecoule)
    else:                                               # ensuite : au rythme réel de cette création
        reste = max(20, ecoule * (100 - p) / p)
    d = {k: v for k, v in _etat.items() if k != "debut_s" and not k.startswith("_")}
    d.update(maj=iso(), ecoule_s=round(ecoule), reste_s=round(reste))
    return d


_VERROU = threading.Lock()                      # voix et images avancent en même temps (deux fils d'exécution)


def publier_medias(ids):
    """Vidéos et images déjà prises par CETTE vidéo : les autres machines ne les reprennent pas (jamais deux vidéos en
    construction avec les mêmes passages)."""
    if _etat:
        _etat["medias"] = sorted({str(i).rsplit("-", 1)[0] for i in ids if i})[-300:]
        _envoyer(force=True)


def medias_des_autres():
    """Médias pris par les autres vidéos en construction en ce moment."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return set()
    moi = _nom()
    return {m for f, (_, d) in _lire_branche().items() if f != moi and d.get("etat") == "en_cours" and _age_min(d) < 30
            for m in d.get("medias") or []}


def _envoyer(force=False):
    with _VERROU:
        _envoyer_seul(force)


def _envoyer_seul(force=False):
    global _dernier_envoi
    if not force and time.time() - _dernier_envoi < INTERVALLE:
        return
    _dernier_envoi = time.time()
    texte = json.dumps(contenu(), ensure_ascii=False)
    try:
        os.makedirs(SORTIE, exist_ok=True)
        with open(os.path.join(SORTIE, "avancement.json"), "w", encoding="utf-8") as f:
            f.write(texte)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            _pousser_sur(texte)
    except Exception as e:                              # l'avancement ne doit jamais gêner la création de la vidéo
        print(f"  (avancement non envoyé : {e})", flush=True)


def _git(*args, entree=None):
    return subprocess.run(["git", *args], cwd=RACINE, input=entree, capture_output=True, text=True, check=True,
                          timeout=30).stdout.strip()


def _nom():
    """Un fichier par machine (séries en parallèle) : av-<run>-<machine>.json."""
    return f"av-{os.environ.get('GITHUB_RUN_ID', 'local')}-{os.environ.get('MACHINE', '1')}.json"


def _lire_branche():
    """{fichier: (sha, contenu)} des fichiers d'avancement de toutes les machines ({} si la branche n'existe pas)."""
    out = {}
    if subprocess.run(["git", "fetch", "-q", "origin", BRANCHE], cwd=RACINE, capture_output=True, timeout=30).returncode != 0:
        return out
    for ligne in _git("ls-tree", "FETCH_HEAD").splitlines():
        mode_type_sha, fichier = ligne.split("\t", 1)
        if fichier.endswith(".json"):
            sha = mode_type_sha.split()[2]
            try:
                out[fichier] = (sha, json.loads(_git("cat-file", "-p", sha)))
            except Exception:
                pass
    return out


def attendre_validation(minutes, journal=print):
    """(04/12, proposition E de l'auteur) PAUSE AVANT LE DESSIN 3D : l'aperçu du scénario est déjà sur le site ; la barre
    d'avancement montre « ✅ C'est bon » et « ✏️ Corriger » (ordre `valider_scenario` → fichier « ok-<machine> » sur la branche
    avancement). Renvoie {"ok": True} ou {"remarque": "…"} ; personne n'a répondu au bout de `minutes` = None (on dessine)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or not _etat or not minutes:
        return None
    moi, debut = "ok-" + _nom(), time.time()
    etape_avant = (_etat.get("etape"), _etat.get("detail"))
    _etat.update(validation="attente", etape="🎬 À toi : regarde l'aperçu 3D et valide le scénario",
                 detail=f"sans réponse dans {minutes} min, le dessin commence quand même")
    _envoyer(force=True)
    journal(f"  🎬 en attente de ta validation du scénario 3D ({minutes} min au plus)")
    try:
        while time.time() - debut < minutes * 60:
            d = _lire_branche().get(moi)
            if d:
                r = d[1]
                journal("  🎬 scénario validé par l'auteur" if r.get("ok") else f"  🎬 remarque de l'auteur : {str(r.get('remarque'))[:120]}")
                return {"ok": True} if r.get("ok") else {"remarque": str(r.get("remarque") or "")[:600]}
            time.sleep(20)
        journal("  🎬 pas de réponse : le dessin commence")
        return None
    finally:
        _etat.pop("validation", None)
        _etat.update(etape=etape_avant[0], detail=etape_avant[1] or "")
        _envoyer(force=True)


def repondre_validation(fichier, ok, remarque="", plans=None, remarques=None):
    """Réponse de l'auteur (ordre du site) posée sur la branche avancement, à côté de la barre de la machine.
    (13/12) Story-board des vidéos d'histoire : `plans` {phrase: code du plan} et `remarques` {phrase: texte}."""
    d = {"ok": bool(ok), "remarque": remarque, "maj": iso(), "etat": "reponse"}
    if plans:
        d["plans"] = {str(k): str(v)[:30] for k, v in dict(plans).items() if str(k).isdigit()}
    if remarques:
        d["remarques"] = {str(k): str(v)[:300] for k, v in dict(remarques).items() if str(k).isdigit() and str(v).strip()}
    _pousser(json.dumps(d, ensure_ascii=False), nom="ok-" + fichier)


def publier_planches(d):
    """(13/12) STORY-BOARD À VALIDER : une petite image par phrase + le plan choisi (fichier « planches-av-… »)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or not _etat:
        return False
    d = dict(d, maj=iso(), etat="planches", id=_etat.get("id", ""), titre_video=_etat.get("titre", ""))
    with _VERROU:
        try:
            _pousser(json.dumps(d, ensure_ascii=False), nom="planches-" + _nom())
            return True
        except subprocess.CalledProcessError:
            return False


def attendre_reponse(minutes, depuis, journal=print, etape="🎬 À toi : valide le story-board", relancer=None):
    """(13/12) Attend une réponse de l'auteur postérieure à `depuis` (heure ISO). Renvoie le dict de la réponse, ou None
    au bout de `minutes`. `relancer()` est appelée toutes les 80 min (les fichiers de plus de 2 h sont effacés)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or not _etat or not minutes:
        return None
    moi, debut, relance = "ok-" + _nom(), time.time(), time.time()
    etape_avant = (_etat.get("etape"), _etat.get("detail"))
    _etat.update(validation="plans", etape=etape,
                 detail=f"sans réponse dans {minutes} min, la vidéo est dessinée telle quelle")
    _envoyer(force=True)
    try:
        while time.time() - debut < minutes * 60:
            d = _lire_branche().get(moi)
            if d and str(d[1].get("maj") or "") >= depuis:
                return d[1]
            if relancer and time.time() - relance > 80 * 60:
                relance = time.time()
                relancer()
            time.sleep(20)
        journal("  🎬 pas de réponse : la vidéo est dessinée telle quelle")
        return None
    finally:
        _etat.pop("validation", None)
        _etat.update(etape=etape_avant[0], detail=etape_avant[1] or "")
        _envoyer(force=True)


def _age_min(d):
    import datetime
    try:
        return (maintenant() - datetime.datetime.fromisoformat(d["maj"])).total_seconds() / 60
    except Exception:
        return 1e9


def attendre_son_tour(limite, journal=print, attente_max_min=200):
    """File d'attente commune à TOUTES les séries : au plus `limite` vidéos dans la partie lourde (voix, images, montage) en
    même temps. Appelée APRÈS l'écriture du texte (préparé pendant l'attente). Une machine qui attend porte file="attente"
    (avec l'heure de sa demande) ; celles qui fabriquent portent file="active". Une machine muette depuis 30 min (active) ou
    3 min (en attente) ne compte plus. Au-delà de `attente_max_min`, elle part quand même (jamais bloquée pour toujours)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or not _etat:
        return
    moi = _nom(); debut = time.time()
    _etat.update(file="attente", demande=_etat.get("debut") or iso())
    etape_avant = (_etat.get("etape"), _etat.get("detail"))
    deja_dit = None
    while True:
        autres = {f: d for f, (_, d) in _lire_branche().items() if f != moi}
        actifs = [d for d in autres.values() if d.get("etat") == "en_cours" and _age_min(d) < 30
                  and d.get("file", "active") == "active"]                     # (anciennes versions : sans « file »)
        attente = [d for d in autres.values() if d.get("file") == "attente" and _age_min(d) < 3] + [dict(_etat, nom=moi)]
        attente.sort(key=lambda d: (d.get("demande", ""), d.get("run", ""), str(d.get("machine", ""))))
        rang = next(k for k, d in enumerate(attente) if d.get("nom") == moi)
        places = limite - len(actifs)
        if rang < places or time.time() - debut > attente_max_min * 60:
            _etat.update(file="active", etape=etape_avant[0], detail=etape_avant[1] or "")
            _envoyer(force=True)
            return
        avant = rang - places + 1
        _etat["etape"] = "En file d'attente (texte prêt)"
        _etat["detail"] = f"{avant} vidéo(s) avant celle-ci ({len(actifs)} en fabrication, {limite} au plus en même temps)"
        if _etat["detail"] != deja_dit:
            journal(f"⏳ File d'attente : {_etat['detail']}")
            deja_dit = _etat["detail"]
        _envoyer(force=True)
        time.sleep(30)


def publier_storyboard(sb):
    """(28/11) Le storyboard de la vidéo en construction, pour l'APERÇU EN DIRECT du site (fichier « sb-… » à part : le
    fichier d'avancement, relu toutes les 5 s, reste léger)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or not _etat:
        return
    d = dict(sb, maj=iso(), etat="storyboard", id=_etat.get("id", ""), titre_video=_etat.get("titre", ""))
    with _VERROU:
        try:
            _pousser(json.dumps(d, ensure_ascii=False), nom="sb-" + _nom())
        except subprocess.CalledProcessError:
            pass


def _pousser(texte, nom=None):
    """Remplace la branche « avancement » par un seul commit : notre fichier + ceux des autres machines encore actives
    (mis à jour il y a moins de 2 h). Deux machines qui envoient en même temps : l'une perd sa mise à jour pour 10 s."""
    import datetime
    nom = nom or _nom()
    garde = []
    if subprocess.run(["git", "fetch", "-q", "origin", BRANCHE], cwd=RACINE, capture_output=True, timeout=30).returncode == 0:
        for ligne in _git("ls-tree", "FETCH_HEAD").splitlines():
            mode_type_sha, fichier = ligne.split("\t", 1)
            sha = mode_type_sha.split()[2]
            if fichier == nom or not fichier.endswith(".json"):
                continue
            try:
                d = json.loads(_git("cat-file", "-p", sha))
                maj = datetime.datetime.fromisoformat(d["maj"])
                # vidéo finie ou en erreur : affichée 30 min puis effacée ; en cours / en attente : 2 h sans nouvelles = plantée
                duree = (datetime.timedelta(minutes=1) if d.get("etat") == "annulee" else
                         datetime.timedelta(minutes=30) if d.get("etat") in ("fini", "erreur") else datetime.timedelta(hours=2))
                if maintenant() - maj < duree:
                    garde.append(f"100644 blob {sha}\t{fichier}")
            except Exception:
                pass
    blob = _git("hash-object", "-w", "--stdin", entree=texte)
    arbre = _git("mktree", entree="\n".join(garde + [f"100644 blob {blob}\t{nom}"]) + "\n")
    env = dict(os.environ, GIT_AUTHOR_NAME="robot-buzz", GIT_AUTHOR_EMAIL="robot-buzz@users.noreply.github.com",
               GIT_COMMITTER_NAME="robot-buzz", GIT_COMMITTER_EMAIL="robot-buzz@users.noreply.github.com")
    commit = subprocess.run(["git", "commit-tree", arbre, "-m", f"avancement {maintenant():%H:%M:%S}"], cwd=RACINE,
                            capture_output=True, text=True, check=True, env=env, timeout=30).stdout.strip()
    _git("push", "-q", "--force", "origin", f"{commit}:refs/heads/{BRANCHE}")


def _pousser_sur(texte):
    """Deux machines qui écrivent au même instant : un 2e essai après 2 s (au lieu de perdre la mise à jour)."""
    try:
        _pousser(texte)
    except subprocess.CalledProcessError:
        time.sleep(2)
        _pousser(texte)


def annuler():
    """Fabrication annulée sur GitHub (étape « if: cancelled() » de creer.yml) : la barre de cette machine disparaît."""
    moi = _nom()
    for f, (_, d) in _lire_branche().items():
        if f == moi:
            _etat.clear(); _etat.update(d)
            _etat["debut_s"] = time.time()
            _etat.update(etat="annulee", etape="Fabrication annulée", detail="")
            _envoyer(force=True)
            return


if __name__ == "__main__":
    import sys
    if "--annuler" in sys.argv:
        annuler()

