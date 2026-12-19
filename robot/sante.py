"""Santé du robot ET réparation automatique, sans l'aide de l'auteur (workflow sante.yml : chaque nuit, ou bouton du site).

Vérifie : IA gratuites (texte et regard), sources de vidéos libres (YouTube CC, PeerTube, Internet Archive, Wikimedia,
Vimeo), presse (Bing), Buffer, comptes TikTok suivis, créations des dernières 24 h, durée de chaque étape.
Répare tout seul :
- comptes TikTok muets 3 contrôles de suite → mis en pause 7 jours (`buzz.en_pause`), puis réessayés ;
- sujets restés « en_cours » plus de 6 h ou « echec » (création plantée) → remis en « nouveau » une fois ;
- vidéos pas encore publiées : l'IA revoit des images de la vidéo ; trop d'images hors sujet, ou vidéo « à vérifier » →
  REFAITE en corrigeant (robot/refaire.py), 1 fois au plus par vidéo (11/12), 3 réparations par nuit au plus.
Résultat : docs/donnees/sante.json (onglet « 🩺 Santé » du site) + journal.
"""
import datetime
import json
import re
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

from . import depot, ia
from .commun import ROBOT_UA, ecrire, iso, lire, maintenant, noter, reglages

REPARATIONS_PAR_NUIT = 3
REPARATIONS_PAR_VIDEO = 1          # (11/12) une seule correction automatique par vidéo


def _ok(nom, fonction):
    try:
        detail = fonction()
        return {"nom": nom, "ok": True, "detail": str(detail or "")[:120]}
    except Exception as e:
        return {"nom": nom, "ok": False, "detail": str(e)[:160]}


def _json(url, entetes=None):
    req = urllib.request.Request(url, headers={"User-Agent": ROBOT_UA, **(entetes or {})})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def verifier_ia():
    out = []
    for f in ia.ORDRE:
        if not ia.a_cle(f):
            out.append({"nom": f, "ok": False, "detail": "pas de clé (facultatif)" if f in ("cerebras", "cloudflare", "zai", "sambanova") else "pas de clé"}); continue
        out.append(_ok(f, lambda f=f: ia.demander_json('Réponds uniquement en JSON : {"ok": true}', "Petit test, réponds en json.",
                                                       max_tokens=300,
                                                       exclure=[x for x in ia.ORDRE if x != f], journal=lambda *a: None)[1]))
    return out


def quotas_ia(videos):
    """Tableau des quotas des IA gratuites (amélioration 18 du 25/11) : appels et refus des vidéos des 24 dernières heures,
    plus ce qu'il reste chez chaque fournisseur d'après le test de cette nuit (quand il le dit)."""
    import datetime
    limite = maintenant() - datetime.timedelta(hours=24)
    out = {f: {"appels": 0, "refus": 0, "erreurs": 0} for f in ia.ORDRE}
    for v in videos:
        try:
            if datetime.datetime.fromisoformat(v.get("cree_le", "")) < limite:
                continue
        except ValueError:
            continue
        for f, st in (v.get("ia_quotas") or {}).items():
            o = out.setdefault(f, {"appels": 0, "refus": 0, "erreurs": 0})
            for k in ("appels", "refus", "erreurs"):
                o[k] += int(st.get(k) or 0)
    for f, st in ia.QUOTAS.items():                           # restes annoncés lors du test de santé
        for k, val in st.items():
            if k.startswith("restant") or k.startswith("limite"):
                out.setdefault(f, {})[k] = val
    for f, o in out.items():
        total = o.get("appels", 0) + o.get("refus", 0)
        o["sature"] = bool(total) and o.get("refus", 0) / total > 0.3
    return out


def verifier_sources():
    from . import buzz, images, sources
    if not buzz.actif():                         # (12/12) chaîne passée à ses niches : leurs vraies sources
        return verifier_sources_niches()
    tests = [
        ("Presse (Bing Actualités)", lambda: f"{len(sources.bing('France', n=5))} articles"),
        ("PeerTube (vidéos libres)", lambda: f"{len(images._cand_peertube('Paris', print))} vidéos"),
        ("Internet Archive (vidéos libres)", lambda: f"{len(images._cand_archive('Paris', print))} vidéos"),
        ("Wikimedia Commons", lambda: _json("https://commons.wikimedia.org/w/api.php?action=query&format=json&list=search&srsearch=Paris&srlimit=1")["query"]["search"][0]["title"]),
        ("YouTube Creative Commons", lambda: f"{len(images._cand_youtube('Paris', print))} vidéos"),
    ]
    if os.environ.get("VIMEO_TOKEN"):
        tests.append(("Vimeo (vidéos libres)", lambda: f"{len(images._cand_vimeo('Paris', print))} vidéos"))
    return [_ok(n, f) for n, f in tests]


def verifier_sources_niches():
    """(12/12) Sources des niches « l'Histoire en cartes » et « Et si… ? » : pages Wikipédia (français, anglais) et frontières
    de l'époque (historical-basemaps). La presse, les vidéos libres et les comptes TikTok ne servent plus."""
    from . import frontieres, sources

    def page(titre, langue):
        a = sources.article_wikipedia(titre, langue, maxi=2000, journal=lambda *x: None)
        if not a or len(a.get("texte") or "") < 300:
            raise RuntimeError("page vide ou refusée")
        return f"« {a['titre']} » lue"
    tests = [("Wikipédia en français (sources de l'histoire et des « Et si »)", lambda: page("Empire mongol", "fr")),
             ("Wikipédia en anglais", lambda: page("Mongol Empire", "en")),
             ("Frontières de l'époque (historical-basemaps)",
              lambda: f"{len(frontieres.annees())} cartes du monde, {len(frontieres.noms(1279))} territoires en 1279")]
    return [_ok(n, f) for n, f in tests]


def verifier_buffer():
    from . import publier
    if not os.environ.get("BUFFER_API_KEY"):
        return {"nom": "Buffer", "ok": False, "detail": "pas de clé"}
    return _ok("Buffer", lambda: ", ".join(c["nom"] for c in publier.comptes_tiktok()))


def comptes_et_pauses(precedent):
    """Comptes TikTok : muets à 3 contrôles de suite = pause de 7 jours (réessayés ensuite)."""
    B = lire("buzz.json") or {}
    R = reglages()
    series = dict((precedent or {}).get("comptes_muets") or {})
    pauses = dict(R["buzz"].get("en_pause") or {})
    for pseudo, e in (B.get("comptes") or {}).items():
        series[pseudo] = 0 if e.get("ok") else series.get(pseudo, 0) + 1
        if series[pseudo] >= 3 and pseudo not in pauses:
            pauses[pseudo] = iso()
            noter(f"🩺 Compte @{pseudo} muet 3 fois de suite : mis en pause 7 jours (réessayé ensuite).", "attention")
    limite = maintenant() - datetime.timedelta(days=7)
    for pseudo, quand in list(pauses.items()):
        if datetime.datetime.fromisoformat(quand) < limite:
            pauses.pop(pseudo); series[pseudo] = 0
    return series, pauses


def durees_moyennes(videos):
    recentes = [v for v in videos if v.get("durees")][:10]
    if not recentes:
        return {}
    etapes = {k for v in recentes for k in v["durees"]}
    out = {k: round(sum(v["durees"].get(k, 0) for v in recentes) / len(recentes)) for k in etapes}
    out["total"] = round(sum(v.get("fabrication_s", 0) for v in recentes) / len(recentes))
    return out


def creations_24h():
    """Créations des dernières 24 h (réussies / ratées), lues sur GitHub."""
    try:
        r = subprocess.run(["gh", "api", f"repos/{depot.depot()}/actions/workflows/creer.yml/runs?per_page=30"],
                           capture_output=True, text=True, timeout=60)
        runs = json.loads(r.stdout).get("workflow_runs") or []
    except Exception:
        return {}
    limite = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)
    recents = [x for x in runs if datetime.datetime.fromisoformat(x["created_at"].replace("Z", "+00:00")) > limite]
    return {"reussies": sum(1 for x in recents if x.get("conclusion") == "success"),
            "ratees": sum(1 for x in recents if x.get("conclusion") == "failure"),
            "en_cours": sum(1 for x in recents if x.get("status") != "completed")}


CONSIGNE_AUDIT = """On te montre des images d'une vidéo TikTok d'actualité sur le SUJET donné. Pour chaque image numérotée,
dis si elle a un rapport avec le sujet (le sujet lui-même, son lieu, ses personnes, son domaine) : "colle" true / false.
Une image de titre ou de texte compte comme « colle ». Réponds uniquement en JSON :
{"images": [{"n": numéro, "colle": true/false, "probleme": "…"}]}"""


def audit_video(v, journal=print):
    """Revoit 8 images de la vidéo finie : renvoie la liste des problèmes trouvés (vide = rien à redire)."""
    with tempfile.TemporaryDirectory() as d:
        mp4 = os.path.join(d, "v.mp4")
        req = urllib.request.Request(v["url"], headers={"User-Agent": ROBOT_UA})
        with urllib.request.urlopen(req, timeout=300) as r, open(mp4, "wb") as f:
            f.write(r.read())
        duree = float(v.get("duree") or 60)
        imgs = []
        for k in range(8):
            img = os.path.join(d, f"i{k}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{duree * (0.06 + 0.11 * k):.2f}", "-i", mp4,
                            "-frames:v", "1", "-vf", "scale=432:-2", img])
            if os.path.exists(img):
                imgs.append(img)
        problemes = []
        for k in range(0, len(imgs), 5):
            paquet = imgs[k:k + 5]
            avis, _ = ia.regarder_json(CONSIGNE_AUDIT, f"SUJET : {v.get('sujet') or v['titre']}", paquet, journal=journal)
            for a in avis.get("images") or []:
                if a.get("colle") is False:
                    problemes.append(str(a.get("probleme") or "image hors sujet")[:80])
        return problemes if len(problemes) >= 2 else []


def deja_en_refaire():
    """Identifiants des vidéos qu'une création « Refaire <id> » est déjà en train de refaire (jamais deux fois en même temps :
    le 24/11, la santé lancée à la main a refait une vidéo déjà en cours de refaire)."""
    ids = set()
    for statut in ("in_progress", "queued"):
        try:
            r = subprocess.run(["gh", "api", f"repos/{depot.depot()}/actions/workflows/creer.yml/runs?status={statut}&per_page=50"],
                               capture_output=True, text=True, timeout=60)
            for x in json.loads(r.stdout).get("workflow_runs") or []:
                titre = str(x.get("display_title") or "")
                if titre.startswith("Refaire "):
                    ids.add(titre.split()[1])
        except Exception:
            pass
    # … ou qui attend déjà son tour faute d'IA disponibles (garde.json → en_attente) : pas une 2e fois (25/11)
    ids |= {str((x.get("inputs") or {}).get("refaire")) for x in (lire("garde.json") or {}).get("en_attente") or []
            if (x.get("inputs") or {}).get("refaire")}
    return ids


OBJECTIF_PREMIER_COUP = 0.8      # (11/12) 8 vidéos sur 10 publiables dès leur 1re fabrication


def premier_coup(videos, jours=7):
    """(11/12, « des vidéos plus fiables ») Mesure de la fiabilité : part des vidéos des 7 derniers jours publiables du
    PREMIER COUP (jamais refaites, note de 90 au moins, aucune règle non respectée). Objectif : 80 %."""
    limite = maintenant() - datetime.timedelta(days=jours)
    vues, bonnes = set(), set()
    for v in videos or []:
        if v.get("essai"):
            continue
        try:
            if datetime.datetime.fromisoformat(v.get("cree_le", "")) < limite:
                continue
        except (TypeError, ValueError):
            continue
        base = re.sub(r"-r\d+$", "", str(v.get("id")))
        vues.add(base)
        if base == v.get("id") and not v.get("refaite_de") and (v.get("controles") or {}).get("note", 0) >= 90 \
                and not v.get("regles_non_respectees"):
            bonnes.add(base)
    n = len(vues)
    part = len(bonnes) / n if n else 0.0
    return {"videos": n, "bonnes": len(bonnes), "part": round(part, 2), "objectif": OBJECTIF_PREMIER_COUP,
            "texte": f"{len(bonnes)}/{n} vidéos publiables du 1er coup ({part:.0%}, objectif {OBJECTIF_PREMIER_COUP:.0%})"}


def reparer(journal=print):
    """Vidéos pas encore publiées qui ont un problème → refaites en corrigeant (sans l'aide de l'auteur)."""
    file = lire("file.json") or {"videos": []}
    occupees = deja_en_refaire()
    limite = maintenant() - datetime.timedelta(days=7)
    faites = []
    for v in file["videos"]:
        if len(faites) >= REPARATIONS_PAR_NUIT:
            break
        if v.get("essai") or v.get("statut") not in ("nouvelle", "a_verifier") or not v.get("url", "").startswith("https"):
            continue                                     # « À publier » : choix de l'auteur, jamais refaite seule
        try:
            if datetime.datetime.fromisoformat(v.get("cree_le", "")) < limite:
                continue
        except ValueError:
            continue
        if v.get("force"):                       # l'auteur l'a mise « À publier » malgré le bulletin : on n'y touche plus
            continue
        if int(v.get("reparations", 0)) >= REPARATIONS_PAR_VIDEO or v["id"] in occupees:
            continue
        if re.search(r"-r\d+$", str(v["id"])):          # (11/12) déjà corrigée une fois : elle attend l'auteur
            continue
        raisons = []
        if v.get("statut") == "a_verifier":
            raisons = [l["probleme"] for l in (v.get("controles") or {}).get("lignes") or [] if not l.get("corrige")][:3] or ["à vérifier"]
            etape = "auto"
        else:
            try:
                raisons = audit_video(v, journal)
            except Exception as e:
                journal(f"  audit de « {v['titre']} » impossible ({str(e)[:80]})")
            etape = "images"
        if not raisons:
            continue
        remarque = "Réparation automatique : " + " ; ".join(raisons)[:250]
        r = subprocess.run(["gh", "workflow", "run", "creer.yml", "-f", f"refaire={v['id']}", "-f", f"etape={etape}",
                            "-f", f"remarque={remarque}", "-f", "origine=reparation"], capture_output=True, text=True)
        if r.returncode == 0:
            faites.append({"id": v["id"], "titre": v["titre"], "etape": etape, "raison": remarque, "le": iso()})
            journal(f"  🔧 « {v['titre']} » sera refaite ({etape}) : {remarque}")
        else:
            journal(f"  réparation de « {v['titre']} » non lancée : {r.stderr[-160:]}")
    return faites


def debloquer_sujets():
    """Sujets restés réservés plus de 6 h, ou en échec : remis en jeu (une seule fois pour un échec)."""
    B = lire("buzz.json") or {"sujets": []}
    remis = 0
    for s in B.get("sujets") or []:
        vieux = False
        if s.get("statut") == "en_cours" and s.get("reserve_le"):
            vieux = maintenant() - datetime.datetime.fromisoformat(s["reserve_le"]) > datetime.timedelta(hours=6)
        if vieux or (s.get("statut") == "echec" and not s.get("deja_remis")):
            s["statut"] = "nouveau"; s.pop("reserve_le", None)
            s["deja_remis"] = s.get("deja_remis", False) or not vieux
            remis += 1
    return B, remis


def reparer_brouillons(journal=print):
    """Vidéos dont la Release est restée en brouillon (invisibles sur le site et pour Buffer) : rendues publiques."""
    if not depot.en_ligne():
        return []
    faites = []
    for tag in depot.releases_brouillon():
        try:
            depot.rendre_publique(tag)
            faites.append(tag)
        except Exception as e:
            journal(f"  {tag} toujours en brouillon ({str(e)[:80]})")
    if faites:
        noter(f"🩺 {len(faites)} vidéo(s) rendue(s) de nouveau visible(s) sur le site (restées en brouillon sur GitHub).", "attention")
    return faites


ARCHIVE_JOURS = 30          # (05/12, choix n° 9 de l'auteur) archives de travail des vidéos publiées / écartées gardées 30 jours
ORPHELINE_H = 36            # Release d'une vidéo absente du site (ou rendu temporaire) : supprimée après 36 h


def _age_jours(date):
    try:
        return (maintenant() - datetime.datetime.fromisoformat(date)).total_seconds() / 86400
    except (TypeError, ValueError):
        return 0


def a_menager(videos, releases):
    """Ce que le ménage automatique supprime. `releases` : [{tagName, createdAt}].
    Renvoie (tags de Releases entières à supprimer, [(tag, id)] des archives de travail à effacer).
    Jamais une vidéo en attente / à publier / à vérifier, jamais le fichier vidéo d'une vidéo encore sur le site."""
    sur_le_site = {v.get("tag") for v in videos if v.get("tag")}
    tags = []
    for r in releases:
        t = r.get("tagName") or ""
        if re.match(r"^(v|rendu)-", t) and t not in sur_le_site and _age_jours(r.get("createdAt")) * 24 >= ORPHELINE_H:
            tags.append(t)
    archives = []
    for v in videos:
        if v.get("archive_effacee_le") or not v.get("tag"):
            continue
        if v.get("statut") == "publiee":
            date = v.get("publiee_le")
        elif v.get("statut") == "ecartee":
            date = v.get("cree_le")
        else:
            continue
        if _age_jours(date) >= ARCHIVE_JOURS:
            archives.append((v["tag"], v["id"]))
    return tags, archives


def cle_sujet(v):
    """Le sujet d'une vidéo : son `sujet_id` (une niche, un sujet du buzz), sinon son identifiant sans « -rN »."""
    return "s:" + str(v["sujet_id"]) if v.get("sujet_id") else "i:" + re.sub(r"-r\d+$", "", str(v.get("id")))


def doublons(videos):
    """(05/12, l'auteur : « tous les doublons doivent être supprimés ») Versions en trop d'une même vidéo sur le site : par
    sujet (même identifiant sans « -rN »), seule la version la plus récente reste (numéro le plus haut, puis la plus
    récemment créée) ; une version déjà PUBLIÉE n'est jamais retirée (ses statistiques en dépendent)."""
    groupes = {}
    for v in videos:                                     # (12/12, l'auteur : « des doubles ») même SUJET = même vidéo, même
        groupes.setdefault(cle_sujet(v), []).append(v)   # si elle a été recréée sous un autre identifiant
    out = []
    for vs in groupes.values():
        if len(vs) < 2:
            continue
        num = lambda v: int((re.search(r"-r(\d+)$", str(v.get("id"))) or [0, 0])[1])
        garde = max(vs, key=lambda v: (str(v.get("cree_le") or ""), num(v)))
        out += [v for v in vs if v is not garde and v.get("statut") != "publiee"]
    return out


def supprimer_doublons(journal=print):
    """Retire du site les doublons (`doublons`), leur miniature et leur fichier vidéo."""
    tags = []

    def appliquer():
        F = lire("file.json") or {"videos": []}
        trop = doublons(F.get("videos") or [])
        gardees = [v for v in F.get("videos") or [] if not any(v is x for x in trop)]
        tags[:] = [x.get("tag") for x in trop if x.get("tag") and x.get("tag") not in {v.get("tag") for v in gardees}]
        if trop:
            F["videos"] = gardees
            ecrire("file.json", F)
            noter(f"🧹 {len(trop)} doublon(s) de vidéo supprimé(s) du site : " + ", ".join(str(x.get("id")) for x in trop))
    if not doublons((lire("file.json") or {}).get("videos") or []):
        return []
    depot.enregistrer(appliquer, "Doublons de vidéos supprimés")
    for t in dict.fromkeys(tags):
        depot.supprimer_release(t)
    return tags


def retirer_orphelins(videos):
    """(audit du 19/12) Miniatures et story-boards d'aperçu dont la vidéo n'est plus sur le site (restes d'essais, vidéos
    supprimées) : retirés. Renvoie les fichiers retirés."""
    from .commun import DOCS, MINIATURES
    ids = {v.get("id") for v in videos}
    retires = []
    for dossier, ext in ((MINIATURES, ".jpg"), (os.path.join(DOCS, "donnees", "storyboards"), ".json")):
        for nom in (os.listdir(dossier) if os.path.isdir(dossier) else []):
            if nom.endswith(ext) and nom[: -len(ext)] not in ids:
                os.remove(os.path.join(dossier, nom)); retires.append(nom)
    return retires


def menage_automatique(journal=print):
    """Ménage de l'espace GitHub : Releases orphelines (vidéos supprimées du site, rendus répartis abandonnés) et
    archives de travail (`travail-<id>.tar.gz`) des vidéos publiées ou écartées depuis 30 jours. Le fichier vidéo
    lui-même reste (le lien TikTok / Buffer en dépend). « Refaire » une vieille vidéo repart alors de zéro."""
    if not depot.en_ligne():
        return [], []
    import json as _json
    r = subprocess.run(["gh", "release", "list", "--limit", "300", "--json", "tagName,createdAt"], cwd=depot.RACINE,
                       capture_output=True, text=True)
    try:
        releases = _json.loads(r.stdout or "[]")
    except ValueError:
        return [], []
    tags, archives = a_menager((lire("file.json") or {}).get("videos") or [], releases)
    for t in tags:
        depot.supprimer_release(t)
    effacees = []
    for tag, vid in archives:
        x = subprocess.run(["gh", "release", "delete-asset", tag, f"travail-{vid}.tar.gz", "--yes"], cwd=depot.RACINE,
                           capture_output=True, text=True)
        if x.returncode == 0 or "not found" in (x.stderr or "").lower():
            effacees.append(vid)
        else:
            journal(f"  archive de {vid} non effacée ({(x.stderr or '')[:80]})")
    if tags or effacees:
        noter(f"🧹 Ménage automatique : {len(tags)} fichier(s) vidéo hors du site et {len(effacees)} archive(s) de travail "
              f"de plus de {ARCHIVE_JOURS} jours supprimés.")
    return tags, effacees


def compter_fausses_alertes(fa, videos):
    """(15/12, H) Les fausses alertes trouvées par la 2e preuve pendant la fabrication (fiche de chaque vidéo,
    `fausses_alertes`) rejoignent le fichier commun : un contrôle qui se trompe souvent passe en simple avis."""
    from . import protection
    for v in videos:
        for x in v.get("fausses_alertes") or []:
            if x.get("code"):
                protection.ajouter(fa, x["code"], video=v.get("id", ""), phrase=x.get("phrase", ""), qui="robot",
                                   le=v.get("cree_le"))
    return fa


def main():
    precedent = lire("sante.json") or {}
    journal = print
    reparer_brouillons(journal)
    try:
        supprimer_doublons(journal)
    except Exception as e:
        journal(f"  doublons non supprimés : {str(e)[:120]}")
    try:
        _, archives_effacees = menage_automatique(journal)
    except Exception as e:                      # le ménage ne bloque jamais la santé
        journal(f"  ménage automatique impossible : {str(e)[:120]}"); archives_effacees = []
    for f in ia.ORDRE:                     # modèles réellement disponibles (préférés encore publiés + secours trouvés en ligne)
        if ia.a_cle(f):
            journal(f"  modèles {f} : texte {', '.join(ia.modeles(f)) or 'aucun'} ; images {', '.join(ia.modeles(f, vision=True)) or 'aucun'}")
    ias, sources_, buffer_ = verifier_ia(), verifier_sources(), verifier_buffer()
    from . import buzz
    series, pauses = comptes_et_pauses(precedent) if buzz.actif() else ({}, dict(reglages()["buzz"].get("en_pause") or {}))
    videos = (lire("file.json") or {}).get("videos") or []
    # création automatique en pause (27/11 : nouveau style en cours de mise au point) : aucune vidéo refaite toute seule
    en_pause = not (reglages().get("creation") or {}).get("auto", True)
    reparations = [] if "--sans-reparation" in sys.argv or en_pause else reparer(journal)
    B, remis = debloquer_sujets()
    B_comptes = (lire("buzz.json") or {}).get("comptes") or {}
    # (audit du 19/12) une IA facultative SANS clé n'est pas « en panne » (zai, cloudflare, cerebras s'affichaient en panne)
    pannes = [x["nom"] for x in ias + sources_ + [buffer_] if not x["ok"] and "pas de clé" not in str(x.get("detail") or "")]
    S = {"maj": iso(), "ia": ias, "sources": sources_, "buffer": buffer_,
         "comptes": {"lus": sum(1 for e in B_comptes.values() if e.get("ok")), "total": len(B_comptes),
                     "en_pause": sorted(pauses)},
         "comptes_muets": series, "durees": durees_moyennes(videos), "creations_24h": creations_24h(),
         "quotas": quotas_ia(videos), "premier_coup": premier_coup(videos),
         "reparations": (reparations + (precedent.get("reparations") or []))[:20], "sujets_remis": remis,
         "resume": ("✅ Tout fonctionne" if not pannes else "⚠️ En panne : " + ", ".join(pannes))
         + (f" · {premier_coup(videos)['texte']}" if premier_coup(videos)["videos"] else "")}

    def appliquer():
        fa = compter_fausses_alertes(lire("fausses_alertes.json") or {}, (lire("file.json") or {}).get("videos") or [])
        ecrire("fausses_alertes.json", fa)
        from . import protection
        S["controles_en_avis"] = protection.en_avis(fa)
        ecrire("sante.json", S)
        R = reglages(); R["buzz"]["en_pause"] = pauses; ecrire("reglages.json", R)
        if remis:
            B2, _ = debloquer_sujets(); ecrire("buzz.json", B2)
        F = lire("file.json") or {"videos": []}
        for v in F["videos"]:
            if any(r["id"] == v["id"] for r in reparations):
                v["reparations"] = int(v.get("reparations", 0)) + 1
            if v["id"] in archives_effacees:
                v["archive_effacee_le"] = iso()
        ecrire("file.json", F)
        orphelins = retirer_orphelins(F["videos"])
        if orphelins:
            journal(f"  🧹 {len(orphelins)} miniature(s) / story-board(s) sans vidéo retiré(s) du site")
        noter(f"🩺 Santé du robot : {S['resume']}" + (f" ; {len(reparations)} vidéo(s) en réparation" if reparations else "")
              + (f" ; {remis} sujet(s) débloqué(s)" if remis else ""), "info" if not pannes else "attention")
    depot.enregistrer(appliquer, "Santé du robot")


if __name__ == "__main__":
    main()
