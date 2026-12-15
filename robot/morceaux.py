"""UNE PHRASE = UN MORCEAU DE VIDÉO (12/12/2026, idée de l'auteur : « s'il y a une erreur, les IA corrigent sans altérer
tout le reste de la vidéo »).

Avant : une phrase corrigée qui durait 1 s de plus décalait TOUT ce qui suit → toute la fin de la vidéo était redessinée
(7 à 25 min), et chaque nouveau dessin pouvait apporter son lot de changements.
Maintenant :
- les phrases commencent pile sur une image (`aligner` : la pause après chaque phrase est allongée de moins d'1/30 s) ;
- la vidéo est dessinée avec une image-clé au début de chaque phrase (`sb["coupes_images"]`, lu par rendre.mjs), puis rangée
  en MORCEAUX, un par phrase (`decouper`, sans réencoder) dans `<vidéo>.morceaux/` (+ `morceaux.json`) ;
- après une correction (`corriger`), chaque nouveau morceau est comparé à l'ancien morceau de la MÊME phrase (même `uid`,
  même nombre d'images) : images fixes de l'ancien et du nouveau storyboard tous les 15 images (0,5 s), comparées par
  `realisateur.image_changee`. Identique = le fichier est REPRIS tel quel (même si la phrase a glissé dans le temps), sinon
  seul ce morceau est redessiné ; tout est recollé sans réencoder et le nombre d'images est vérifié (sinon rendu complet).
Ce qui dépend du temps de toute la vidéo (frise du temps, année qui défile) est vu par la comparaison : le morceau est alors
redessiné, jamais faux."""
import json
import math
import os
import shutil
import subprocess
import tempfile

IPS = 30
INDEX = "morceaux.json"
PAS_IMAGES = 15            # une image de contrôle tous les 15 images (0,5 s)


def aligner(phrases, ips=IPS):
    """Chaque phrase commence pile sur une image : la pause qui la précède est allongée de moins d'1/30 s (inaudible)."""
    t = 0.0
    for p in phrases:
        fin = t + float(p["duree"]) + float(p.get("_pause") or 0)
        bonne = math.ceil(fin * ips - 1e-6) / ips                    # image entière suivante
        p["_pause"] = round(float(p.get("_pause") or 0) + (bonne - fin), 6)
        t = bonne
    return phrases


def coupes(debuts, ips=IPS):
    """Numéros des images où commence chaque phrase (sauf la 1re)."""
    return [int(round(d * ips)) for d in debuts[1:]]


def bornes(sb, ips=IPS):
    """[(1re image, image d'après)] de chaque morceau."""
    total = int(round(float(sb["duree"]) * ips))
    c = [0] + [x for x in sb.get("coupes_images") or [] if 0 < x < total] + [total]
    return list(zip(c[:-1], c[1:]))


def uids(sb):
    u = sb.get("uids") or []
    return [str(u[k]) if k < len(u) else f"#{k}" for k in range(len(bornes(sb)))]


def dossier_de(video):
    return video + ".morceaux"


def _nb_images(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", video], capture_output=True, text=True, timeout=300)
    try:
        return int((r.stdout.strip() or "0").split(",")[0] or 0)
    except ValueError:
        return 0


def _couper(video, debut_image, plages, dossier, noms):
    """Coupe `video` (qui commence à l'image `debut_image`) aux débuts des `plages` ; écrit les fichiers `noms`."""
    tmp = tempfile.mkdtemp(prefix="coupe-", dir=dossier)
    try:
        cuts = [a - debut_image for a, _ in plages[1:]]
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", video, "-map", "0:v", "-c", "copy", "-f", "segment", "-reset_timestamps", "1"]
        if cuts:
            cmd += ["-segment_frames", ",".join(str(x) for x in cuts)]
        else:
            cmd += ["-segment_time", "100000"]
        r = subprocess.run(cmd + [os.path.join(tmp, "s%04d.mp4")], capture_output=True, text=True)
        faits = sorted(os.listdir(tmp))
        if r.returncode or len(faits) != len(plages):
            raise RuntimeError(f"découpage en morceaux impossible ({len(faits)} au lieu de {len(plages)})")
        for f, (a, b), nom in zip(faits, plages, noms):
            if _nb_images(os.path.join(tmp, f)) != b - a:
                raise RuntimeError(f"morceau {nom} : {_nb_images(os.path.join(tmp, f))} images au lieu de {b - a}")
            shutil.move(os.path.join(tmp, f), os.path.join(dossier, nom))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _nom(uid, a, b):
    return f"m-{''.join(c for c in str(uid) if c.isalnum() or c in '-_#')[:20]}-{a}-{b}.mp4".replace("#", "n")


def decouper(video, sb, journal=print):
    """Range la vidéo dessinée en un morceau par phrase (sans réencoder). Renvoie le nombre de morceaux, 0 si impossible."""
    d = dossier_de(video)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    pl, us = bornes(sb), uids(sb)
    noms = [_nom(u, a, b) for u, (a, b) in zip(us, pl)]
    try:
        _couper(video, 0, pl, d, noms)
    except Exception as e:
        journal(f"  ✂️ morceaux par phrase impossibles ({str(e)[:100]}) : la vidéo reste d'un seul tenant")
        shutil.rmtree(d, ignore_errors=True)
        return 0
    with open(os.path.join(d, INDEX), "w", encoding="utf-8") as f:
        json.dump([dict(uid=u, a=a, b=b, fichier=n) for u, (a, b), n in zip(us, pl, noms)], f, ensure_ascii=False)
    journal(f"  ✂️ vidéo rangée en {len(pl)} morceaux (un par phrase)")
    return len(pl)


def recoller(fichiers, sortie):
    lst = sortie + ".liste.txt"
    with open(lst, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in fichiers)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        "-movflags", "+faststart", sortie], capture_output=True, text=True)
    os.remove(lst)
    if r.returncode or not os.path.exists(sortie):
        raise RuntimeError(f"recollage impossible : {r.stderr[-200:]}")


def instants(a, b, ips=IPS):
    """Images de contrôle d'un morceau (numéros relatifs) : la 1re, une tous les 15 images, la dernière."""
    n = b - a
    return sorted({0, n - 1, *range(PAS_IMAGES // 2, n, PAS_IMAGES)})


def a_reprendre(ancien_sb, sb, apercus, image_changee, journal=print, dossier_tmp=None):
    """{indice du nouveau morceau: ancienne entrée de l'index} pour les morceaux identiques à un ancien (même phrase, même
    nombre d'images, mêmes images de contrôle). `apercus(sb, temps, dossier)` dessine des images fixes."""
    ancien_index = {}
    d_ancien = ancien_sb.get("_morceaux_index") or []
    for e in d_ancien:
        ancien_index.setdefault(e["uid"], []).append(e)
    pl, us = bornes(sb), uids(sb)
    paires = []
    for k, (u, (a, b)) in enumerate(zip(us, pl)):
        cand = next((e for e in ancien_index.get(u, []) if e["b"] - e["a"] == b - a), None)
        if cand:
            paires.append((k, cand))
    if not paires:
        return {}
    t_nouveau, t_ancien, qui = [], [], []
    for k, e in paires:
        a, b = pl[k]
        for r in instants(a, b):
            t_nouveau.append((a + r) / IPS)
            t_ancien.append((e["a"] + r) / IPS)
            qui.append(k)
    tmp = tempfile.mkdtemp(prefix="comparer-", dir=dossier_tmp)
    try:
        anciens = apercus({k: v for k, v in ancien_sb.items() if k != "_morceaux_index"}, t_ancien, os.path.join(tmp, "ancien"))
        nouveaux = apercus(sb, t_nouveau, os.path.join(tmp, "nouveau"))
        differents = {k for k, x, y in zip(qui, anciens, nouveaux) if image_changee(x, y)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {k: e for k, e in paires if k not in differents}


PLAGE_MAX_S = 12


def corriger(ancien_json, sb, video, rendre_plages, apercus, image_changee, journal=print):
    """Après une correction : ne redessine que les morceaux (phrases) qui changent. `rendre_plages(json, [(a, b)], dossier)`
    dessine des plages d'images (secondes) et renvoie leurs fichiers. Renvoie video, ou None = rendu complet à faire."""
    d = dossier_de(video)
    if not (os.path.exists(ancien_json) and os.path.exists(os.path.join(d, INDEX))):
        return None
    with open(ancien_json, encoding="utf-8") as f:
        ancien = json.load(f)
    with open(os.path.join(d, INDEX), encoding="utf-8") as f:
        index = json.load(f)
    if not ancien.get("coupes_images") or not all(os.path.exists(os.path.join(d, e["fichier"])) for e in index):
        return None
    ancien["_morceaux_index"] = index
    pl, us = bornes(sb), uids(sb)
    garde = a_reprendre(ancien, sb, apercus, image_changee, journal, d)
    refaire = [k for k in range(len(pl)) if k not in garde]
    duree = float(sb["duree"])
    if not refaire:
        journal("  ✂️ correction sans effet visible : tous les morceaux sont repris tels quels")
    # plages à redessiner : morceaux voisins réunis (moins de tâches), mais jamais plus de PLAGE_MAX_S secondes par plage
    # (15/12, Rome : 11 morceaux voisins = UNE plage de 62 s dessinée sur une seule machine en 26 min ; découpée, elle part
    # sur plusieurs machines en ~5 min)
    plages = []
    for k in refaire:
        if plages and plages[-1][1] == k - 1 and (pl[k][1] - pl[plages[-1][0]][0]) / IPS <= PLAGE_MAX_S:
            plages[-1][1] = k
        else:
            plages.append([k, k])
    nouveaux = {}
    if plages:
        secondes = sum(pl[k][1] - pl[k][0] for k in refaire) / IPS
        journal(f"  ✂️ {len(refaire)} morceau(x) sur {len(pl)} à redessiner ({secondes:.0f} s sur {duree:.0f} s), "
                f"{len(garde)} repris tels quels")
        sbj = os.path.join(d, "nouveau.json")
        with open(sbj, "w", encoding="utf-8") as f:
            json.dump(sb, f, ensure_ascii=False)
        fichiers = rendre_plages(sbj, [(pl[i][0] / IPS, pl[j][1] / IPS) for i, j in plages], d)
        for (i, j), fichier in zip(plages, fichiers):
            noms = [_nom(us[k], *pl[k]) + ".nouveau" for k in range(i, j + 1)]
            _couper(fichier, pl[i][0], pl[i:j + 1], d, [n + ".mp4" for n in noms])
            for k, n in zip(range(i, j + 1), noms):
                nouveaux[k] = n + ".mp4"
            os.remove(fichier)
        os.remove(sbj)
    liste = [os.path.join(d, nouveaux[k] if k in nouveaux else garde[k]["fichier"]) for k in range(len(pl))]
    provisoire = video + ".recolle.mp4"
    recoller(liste, provisoire)
    if _nb_images(provisoire) != pl[-1][1]:
        os.remove(provisoire)
        journal("  ✂️ recollage des morceaux incomplet : rendu complet")
        return None
    os.replace(provisoire, video)
    # nouvel index : chaque morceau garde un nom stable ; les anciens fichiers inutiles sont effacés
    entrees, utiles = [], set()
    for k, (u, (a, b)) in enumerate(zip(us, pl)):
        nom = _nom(u, a, b)
        src = os.path.join(d, nouveaux[k] if k in nouveaux else garde[k]["fichier"])
        dst = os.path.join(d, nom)
        if os.path.abspath(src) != os.path.abspath(dst):
            if os.path.exists(dst) and dst in utiles:
                nom = nom.replace(".mp4", f"-{k}.mp4"); dst = os.path.join(d, nom)
            shutil.copy(src, dst)
        utiles.add(dst)
        entrees.append(dict(uid=u, a=a, b=b, fichier=nom))
    for f in os.listdir(d):
        if f.endswith(".mp4") and os.path.join(d, f) not in utiles:
            os.remove(os.path.join(d, f))
    with open(os.path.join(d, INDEX), "w", encoding="utf-8") as f:
        json.dump(entrees, f, ensure_ascii=False)
    return video
