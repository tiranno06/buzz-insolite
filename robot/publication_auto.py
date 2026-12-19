"""Garde (workflow garde.yml, toutes les 15 minutes) : publication automatique et création automatique aux heures choisies.

- Publication : à chaque heure de Réglages → Publication (2 par jour par défaut), la vidéo « À publier » cochée la première part
  sur TikTok par Buffer. Une vidéo en échec est notée et sautée (la suivante part au créneau suivant).
- Création : si elle est activée, une vidéo est lancée (workflow creer.yml) à chaque heure de Réglages → Création.
Un créneau compte s'il est passé depuis moins de 3 heures (GitHub saute parfois des réveils) et pas encore fait aujourd'hui.
"""
import datetime
import os
import subprocess

from . import controle, depot, publier
from .commun import ecrire, iso, lire, maintenant, noter, reglages

FENETRE = datetime.timedelta(hours=3)


def creneaux_dus(heures, faits, now):
    """Heures « HH:MM » passées aujourd'hui depuis moins de 3 h et pas encore faites."""
    out = []
    for h in heures:
        try:
            hh, mm = (int(x) for x in str(h).split(":"))
        except ValueError:
            continue
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if t <= now < t + FENETRE and h not in faits:
            out.append(h)
    return out


def prochaine(file):
    """Vidéo à publier : cochée « À publier » la première (ordre de coche)."""
    attente = [v for v in file.get("videos", []) if v.get("statut") == "a_publier" and not v.get("essai")]
    return min(attente, key=lambda v: v.get("coche_le") or v.get("cree_le") or "") if attente else None


def main():
    R = reglages(); now = maintenant(); jour = f"{now:%Y-%m-%d}"
    E = lire("garde.json") or {}
    heures_pub = R["publication"]["heures"]
    S = lire("stats.json") or {}
    if R["publication"].get("heures_auto") and len(S.get("meilleures_heures") or []) == 2:
        heures_pub = S["meilleures_heures"]                  # heures où nos vidéos font le plus de vues
    # (11/12, l'auteur : « quand je veux publier les vidéos, il ne veut pas ») : la publication « auto » est coupée depuis la
    # pause du 27/11, et les vidéos COCHÉES « À publier » attendaient pour toujours (« Lune » cochée le 08/12, jamais partie).
    # Une vidéo cochée par l'auteur est SON choix : elle part au prochain créneau même quand « auto » est coupé.
    cochees = any(v.get("statut") == "a_publier" and not v.get("essai") for v in (lire("file.json") or {}).get("videos") or [])
    pub_dus = creneaux_dus(heures_pub, (E.get("publication") or {}).get(jour, []), now) \
        if (R["publication"].get("auto") or cochees) else []
    cre_dus = creneaux_dus(R["creation"]["heures"], (E.get("creation") or {}).get(jour, []), now) \
        if R["creation"].get("auto") else []
    reprendre_coupees(E)                                 # créations coupées par GitHub (machine arrêtée) : remises en file
    relancer_attente(E)                                  # créations en attente des IA : lancées dès qu'elles sont prêtes
    try:                                                 # alertes officielles (séismes, cyclones…) : une fois par heure
        from . import alertes
        alertes.verifier_si_temps()
    except Exception as e:
        print(f"Alertes officielles impossibles : {str(e)[:120]}")
    if not pub_dus and not cre_dus:
        print("Rien à faire maintenant.")
        return
    lancer = []
    # Buffer appelé UNE seule fois, avant l'enregistrement (qui peut se répéter si quelqu'un écrit en même temps)
    file = publier.mettre_a_jour(lire("file.json") or {"videos": []})
    resultats = {}                                       # créneau → (id de la vidéo, réponse Buffer ou erreur)
    deja = set()
    refusees = {}                                        # vidéos bloquées par le contrôle avant publication
    for h in pub_dus:
        resultats[h] = (None, None)
        while True:                                      # une vidéo refusée par le contrôle : la suivante tente sa chance
            v = prochaine({"videos": [x for x in file["videos"] if x["id"] not in deja]})
            if not v:
                break
            deja.add(v["id"])
            try:
                resultats[h] = (v["id"], controle.verifier_et_envoyer(v, R, forcer=bool(v.get("force"))))
                break
            except controle.Refusee as e:
                refusees[v["id"]] = str(e)
            except Exception as e:
                resultats[h] = (v["id"], e)
                break

    def appliquer():
        E = lire("garde.json") or {}
        file = publier.mettre_a_jour(lire("file.json") or {"videos": []})
        par_id = {x["id"]: x for x in file["videos"]}
        for vid, raison in refusees.items():
            if vid in par_id:
                par_id[vid].update(statut="a_verifier", echec_publication=f"{iso()} : {raison}")
                noter(f"🛡️ « {par_id[vid]['titre']} » non publiée : {raison[:180]}", "attention")
        for h in pub_dus:
            E.setdefault("publication", {}).setdefault(jour, []).append(h)
            vid, rep = resultats[h]
            v = par_id.get(vid)
            if not vid:
                noter(f"📤 Créneau de {h} : aucune vidéo « À publier » (coche des vidéos sur le site).", "attention")
            elif v is None:
                continue
            elif isinstance(rep, Exception):
                v.update(statut="echec", echec_publication=f"{iso()} : {str(rep)[:200]}")
                noter(f"❌ « {v['titre']} » : publication refusée ({str(rep)[:160]})", "erreur")
            else:
                controle.description_secours(v)
                v.update(statut="publiee", publiee_le=iso(), buffer=rep)
                noter(f"📤 « {v['titre']} » publiée sur TikTok (créneau de {h})."
                      + ("" if rep.get("etiquette_ia") else " Étiquette IA refusée par Buffer : coche-la dans l'appli TikTok."))
        for h in cre_dus:
            E.setdefault("creation", {}).setdefault(jour, []).append(h)
            if h not in lancer:
                lancer.append(h)
        for cle in ("publication", "creation"):            # on ne garde que la dernière semaine
            for j in sorted(E.get(cle, {}))[:-7]:
                del E[cle][j]
        ecrire("garde.json", E)
        ecrire("file.json", file)
    depot.enregistrer(appliquer, f"Garde de {now:%H:%M}")
    for h in lancer:
        format_ = format_auto(R, now, h)
        if depot.en_ligne():
            # les crédits des IA sont vérifiés AVANT (demande de l'auteur du 25/11) : sinon la création attend
            from . import credits
            ok, resume, detail = credits.verifier(1)
            if not ok:
                credits.mettre_en_attente({"nombre": "1", "format": format_, "origine": f"auto {h}"}, resume.lstrip("⏸️ "), detail)
                continue
            subprocess.run(["gh", "workflow", "run", "creer.yml", "-f", "nombre=1", "-f", f"format={format_}",
                            "-f", f"origine=auto {h}"], check=False, env=dict(os.environ))
        noter(f"🤖 Création automatique lancée (créneau de {h}, format {format_}).")


REPRISES_MAX = 2                                         # relances automatiques d'une même création coupée
FENETRE_REPRISE = datetime.timedelta(hours=6)


def demande_de(titre, job):
    """Ce qu'avait demandé une création, retrouvé d'après le titre de la tâche GitHub (« Créer 1 vidéo(s) buzz site »,
    « Refaire <id> (images) ») et le nom de sa machine (« creer (1, id1,id2) ») ; None si on ne peut pas le savoir
    (sujet écrit à la main : son texte n'est pas dans ces noms)."""
    import re
    m = re.match(r"Refaire (\S+) \((\w+)\)", titre or "")
    if m:
        return {"refaire": m.group(1), "etape": m.group(2), "origine": "reprise"}
    m = re.match(r"Créer \d+ vidéo\(s\) (\w+)", titre or "")
    j = re.match(r"creer \((\d+), ?([^)]*)\)", job or "")
    if not m or not j:
        return None
    format_, sujets = m.group(1), j.group(2).strip()
    if not sujets and format_ not in ("semaine", "monde60"):
        return None                                      # sujet libre (texte inconnu) ou sujet de la presse : pas de reprise
    return {"nombre": "1", "sujet": sujets, "format": format_, "origine": "reprise"}


def deja_relancee(run, runs):
    """(05/12) Une création annulée À LA MAIN pour être relancée avec un code plus récent n'est pas une machine coupée :
    si une autre fabrication du MÊME titre a démarré après elle, on ne la reprend jamais (avant : la garde relançait la
    même vidéo une 2e fois, deux fabrications identiques tournaient en même temps)."""
    titre = run.get("display_title") or run.get("name")
    debut = run.get("created_at") or ""
    return any(r.get("id") != run.get("id") and (r.get("display_title") or r.get("name")) == titre
               and (r.get("created_at") or "") > debut for r in runs)


def annulee_par_quelqu_un(job_id):
    """(19/12, l'auteur : « ne plus jamais relancer une vidéo annulée à la main ») : quand une PERSONNE annule une tâche,
    GitHub écrit « The run was canceled by @<nom> » dans ses annotations ; une machine coupée par GitHub (mémoire pleine,
    « shutdown signal ») ne l'écrit pas. Annulée par quelqu'un = jamais reprise. Annotations illisibles = on reprend
    comme avant (une vraie coupure ne doit pas être perdue)."""
    import json
    try:
        r = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/check-runs/{job_id}/annotations"],
                           capture_output=True, text=True, timeout=60)
        notes = json.loads(r.stdout or "[]")
    except Exception:
        return False
    return annulation_humaine(notes)


def annulation_humaine(notes):
    import re
    return any(re.search(r"canceled by @", str(n.get("message") or ""), re.I) for n in (notes if isinstance(notes, list) else []))


def creations_coupees(depuis):
    """Machines de création arrêtées avant la fin (04/12 : 4 créations sur 5 coupées par GitHub pendant la voix, « The
    runner has received a shutdown signal ») : [(n° de tâche, nom de la machine, demande)]. Une machine qui a fini
    normalement (même avec un problème dans la vidéo) n'est jamais reprise."""
    import json
    out = []
    try:
        r = subprocess.run(["gh", "api", "repos/{owner}/{repo}/actions/workflows/creer.yml/runs?per_page=40"],
                           capture_output=True, text=True, timeout=60)
        runs = json.loads(r.stdout or "{}").get("workflow_runs") or []
    except Exception:
        return out
    for run in runs:
        fin = run.get("updated_at") or ""
        if run.get("status") != "completed" or run.get("conclusion") not in ("failure", "cancelled") or fin < depuis:
            continue
        if deja_relancee(run, runs):
            continue
        try:
            r = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/actions/runs/{run['id']}/jobs"],
                               capture_output=True, text=True, timeout=60)
            jobs = json.loads(r.stdout or "{}").get("jobs") or []
        except Exception:
            continue
        for j in jobs:
            if j.get("name", "").startswith("creer") and j.get("conclusion") in ("failure", "cancelled"):
                if j.get("conclusion") == "cancelled" and j.get("id") and annulee_par_quelqu_un(j["id"]):
                    continue                             # (19/12) annulée à la main : jamais relancée
                d = demande_de(run.get("display_title") or run.get("name"), j["name"])
                if d:
                    out.append((str(run["id"]), j["name"], d))
    return out


def reprendre_coupees(E):
    """Une création coupée en route est remise dans la file d'attente (garde.json → « en_attente ») : elle repart toute
    seule, une à la fois, dès qu'une place se libère (`relancer_attente`). 2 reprises au plus par sujet (une création qui
    planterait à chaque fois ne tourne pas sans fin) ; un sujet déjà mis en vidéo entre-temps n'est jamais refait."""
    if not depot.en_ligne():
        return
    depuis = (datetime.datetime.now(datetime.timezone.utc) - FENETRE_REPRISE).strftime("%Y-%m-%dT%H:%M:%SZ")
    deja = E.get("reprises") or {}
    coupees = [c for c in creations_coupees(depuis) if f"{c[0]}/{c[1]}" not in deja]
    if not coupees:
        return
    sujets = (lire("buzz.json") or {}).get("sujets") or []
    ids = lambda s: [s["id"], *(s.get("alias") or [])]                 # anciens identifiants d'un sujet fusionné compris
    faits = {i for s in sujets if s.get("statut") == "utilise" for i in ids(s)}
    videos = {v["id"] for v in (lire("file.json") or {}).get("videos") or []}
    titres = {i: s.get("titre", "") for s in sujets for i in ids(s)}

    def appliquer():
        G = lire("garde.json") or {}
        R = G.setdefault("reprises", {})
        attente = G.setdefault("en_attente", [])
        for run, job, d in coupees:
            cle = f"{run}/{job}"
            if cle in R:
                continue
            quoi = d.get("refaire") or d.get("sujet") or d.get("format")
            n = sum(1 for x in R.values() if x.get("quoi") == quoi and x.get("relance"))
            R[cle] = {"le": iso(), "quoi": quoi, "relance": False}
            premier = (d.get("sujet") or "").split(",")[0]
            nom = titres.get(premier) or d.get("refaire") or d.get("format")
            if n >= REPRISES_MAX:
                noter(f"❌ « {nom} » : la machine de GitHub s'est encore arrêtée en route ({n + 1}e fois). Plus de reprise "
                      "automatique : relance-la à la main si tu veux.", "erreur")
                continue
            niches = (reglages().get("creation") or {}).get("niches") or []
            if niches and not d.get("refaire") and (d.get("format") or "buzz") not in niches:
                continue                                 # (12/12) une création de l'ancien thème n'est jamais reprise
            if premier in faits or (d.get("refaire") and d["refaire"] not in videos):
                continue                                 # déjà fait entre-temps (ou vidéo à refaire disparue)
            if premier and premier not in titres:
                noter(f"⚠️ Une création coupée par GitHub n'a pas pu être relancée : son sujet n'est plus dans l'onglet "
                      "Sujets (remplacé par une nouvelle recherche). Relance-la depuis l'onglet Sujets.", "attention")
                continue
            if any((x.get("inputs") or {}) == d for x in attente):
                continue                                 # déjà dans la file (même création coupée plusieurs fois)
            R[cle]["relance"] = True
            attente.append({"inputs": d, "demande_le": iso(), "raison": "reprise après une machine arrêtée"})
            noter(f"🔁 « {nom} » : la machine de GitHub s'est arrêtée pendant la fabrication. Création remise dans la file "
                  f"d'attente : elle repart toute seule (reprise {n + 1}/{REPRISES_MAX}).", "attention")
        # mémoire des reprises : 3 jours suffisent
        limite = iso(maintenant() - datetime.timedelta(days=3))
        G["reprises"] = {k: v for k, v in R.items() if v.get("le", "") >= limite}
        ecrire("garde.json", G)
    depot.enregistrer(appliquer, "Créations coupées remises dans la file d'attente")
    E.clear(); E.update(lire("garde.json") or {})


def relancer_attente(E):
    """Créations mises en attente faute d'IA disponibles (`credits.mettre_en_attente`) : la plus ancienne est lancée dès
    que la vérification des crédits passe (une seule par passage de la garde, pour ne pas resaturer les IA)."""
    attente = E.get("en_attente") or []
    if not attente or not depot.en_ligne():
        return
    # une vidéo à refaire qui n'existe plus (déjà refaite entre-temps, par exemple par la santé de la nuit) : oubliée
    # … ou que l'auteur a décidé de garder telle quelle (cochée « À publier » malgré le bulletin, publiée, écartée : 25/11,
    # la vidéo de l'arche cochée « À publier » aurait été refaite et remplacée dès que les IA se seraient libérées)
    ids = {v["id"] for v in (lire("file.json") or {}).get("videos") or []
           if v.get("statut") in ("nouvelle", "a_verifier", "echec") and not v.get("force")}
    perimees = [x for x in attente if (x.get("inputs") or {}).get("refaire") and x["inputs"]["refaire"] not in ids]
    if perimees:
        def oublier():
            G = lire("garde.json") or {}
            G["en_attente"] = [x for x in G.get("en_attente") or [] if x not in perimees]
            ecrire("garde.json", G)
        depot.enregistrer(oublier, "Créations en attente déjà faites : oubliées")
        attente = [x for x in attente if x not in perimees]
        E["en_attente"] = attente
        if not attente:
            return
    from . import credits
    prets = [x for x in attente if credits.pret(x)]      # (15/12, D) celles qui attendent 9 h 05 restent dans la file
    if not prets:
        print(f"{len(attente)} création(s) en attente de la remise à zéro des IA ({attente[0].get('pas_avant', '')})")
        return
    ok, resume, _ = credits.verifier(1)
    if not ok:
        print(f"{len(attente)} création(s) en attente : {resume}")
        return
    attente = prets
    # (04/12, l'auteur : « la vidéo en attente ne démarre pas ») : autant de créations que de PLACES libres (2 vidéos en
    # fabrication au plus), plus une seule par passage ; et creer.yml relance la garde dès qu'une vidéo finit
    demandes = a_lancer(attente, credits.places())
    meme = lambda x: any(x == d or ((d.get("inputs") or {}).get("refaire")
                                    and (x.get("inputs") or {}).get("refaire") == d["inputs"]["refaire"]) for d in demandes)

    def appliquer():
        G = lire("garde.json") or {}
        G["en_attente"] = [x for x in G.get("en_attente") or [] if not meme(x)]
        G["credits"] = {"le": iso(), "resume": resume}
        ecrire("garde.json", G)
        noter(f"▶️ {len(demandes)} création(s) en attente lancée(s) ({resume.lstrip('✅ ')}).")
    depot.enregistrer(appliquer, "Création en attente lancée")
    E["en_attente"] = [x for x in attente if not meme(x)]
    for demande in demandes:
        args = ["gh", "workflow", "run", "creer.yml"]
        for k, v in (demande.get("inputs") or {}).items():
            args += ["-f", f"{k}={v}"]
        subprocess.run(args, check=False, env=dict(os.environ))


def a_lancer(attente, places):
    """Les créations de la file à lancer maintenant : les plus anciennes, une par place libre (1 au moins : la vérification
    des IA vient de dire qu'il y a de la place), jamais deux fois la même vidéo à refaire."""
    out, refs = [], set()
    for x in attente:
        ref = (x.get("inputs") or {}).get("refaire")
        if ref and ref in refs:
            continue
        refs.add(ref)
        out.append(x)
        if len(out) >= max(1, places):
            break
    return out


SERIES = {0: ("chiffre", "LE CHIFFRE DU LUNDI", "lechiffredulundi"),
          4: ("vrai_faux", "VRAI OU FAUX DU VENDREDI", "vraioufauxduvendredi")}


def serie_du_jour(R, now, h):
    """Séries récurrentes (amélioration 23 du 25/11) : le 1er créneau du lundi = « Le chiffre du lundi », du vendredi =
    « Vrai ou faux du vendredi » (les abonnés reviennent pour un rendez-vous). (format, étiquette, hashtag) ou None."""
    if not R["creation"].get("series", True) or h != min(R["creation"]["heures"]):
        return None
    return SERIES.get(now.weekday())


def format_auto(R, now, h):
    """Séries du lundi et du vendredi ; dimanche, dernier créneau : « 3 actus de la semaine » ; samedi soir : « Le monde en
    60 secondes » ; sinon « Vrai ou faux ? » une vidéo sur N ; sinon buzz."""
    # (12/12) la chaîne passe à ses NICHES (« l'Histoire en cartes », « Et si… ? ») : elles se suivent à tour de rôle
    niches = [x for x in (R["creation"].get("niches") or []) if x in ("histoire", "et_si")]
    if niches:
        deja = sum(len(x) for x in (lire("garde.json") or {}).get("creation", {}).values())
        return niches[deja % len(niches)]
    serie = serie_du_jour(R, now, h)
    if serie:
        return serie[0]
    F = R["creation"].get("formats") or {}
    if F.get("semaine") and now.weekday() == 6 and h == max(R["creation"]["heures"]):
        return "semaine"
    if F.get("monde60") and now.weekday() == 5 and h == max(R["creation"]["heures"]):
        return "monde60"                                    # samedi soir : « Le monde en 60 secondes »
    deja = sum(len(x) for x in (lire("garde.json") or {}).get("creation", {}).values())
    for nom in ("vrai_faux", "chiffre", "region"):          # 1 vidéo sur N pour chaque format (0 = jamais)
        n = int(F.get(nom) or 0)
        if n and deja % n == n - 1:
            return nom
    return "buzz"


if __name__ == "__main__":
    main()
