"""Bande son : la voix devant, une musique libre très discrète derrière, et des bruitages.

- « woosh » à chaque changement d'écran (sauf le premier), très court et bas ;
- « ding » quand un écran affiche un chiffre fort (« 378 JOURS », « 22 MIN ») ;
- « dun dun dun » au moment de la réponse d'un « Vrai ou faux ? ».
Musique : boucles de sons/musique (« neutre », « tension », « joie » choisie par l'IA d'après le sujet), à -26 dB environ,
qui baisse encore pendant la voix (compression « sidechain ») et s'efface à la fin. Licences : sons/LICENCES.md.
"""
import glob
import os
import random
import re
import subprocess

from .commun import RACINE

SONS = os.path.join(RACINE, "sons")
HUMEURS = ("neutre", "tension", "joie", "epique", "emotion")
# rythme voulu pour chaque ambiance (battements par minute) : la musique est choisie d'abord dans cette plage
TEMPOS = {"joie": (110, 150), "tension": (70, 110), "epique": (90, 140), "emotion": (55, 95), "neutre": (85, 125)}


def musique(humeur, classique=False):
    """Musique de l'ambiance demandée (amélioration 9 du 25/11 : ambiance ET rythme, catalogue sons/musique/catalogue.json
    rempli par robot/musiques.py) ; sans catalogue : les boucles d'origine, comme avant."""
    humeur = humeur if humeur in HUMEURS else "neutre"
    dossier = os.path.join(SONS, "musique")
    try:
        import json
        cat = [m for m in json.load(open(os.path.join(dossier, "catalogue.json"), encoding="utf-8"))
               if os.path.exists(os.path.join(dossier, m["fichier"]))]
    except Exception:
        cat = []
    if cat:
        lo, hi = TEMPOS[humeur]
        meme = [m for m in cat if m["humeur"] == humeur]
        if classique:                                    # (12/12) l'Histoire : vraie musique classique du domaine public d'abord
            meme = [m for m in meme if m.get("categorie") == "commons"] or meme
        bons = [m for m in meme if lo <= (m.get("tempo") or 0) <= hi] or meme or [m for m in cat if m["humeur"] == "neutre"]
        if bons:
            return os.path.join(dossier, random.choice(bons)["fichier"])
    choix = sorted(glob.glob(os.path.join(dossier, f"{humeur}_*.mp3"))) or sorted(glob.glob(os.path.join(dossier, "neutre_*.mp3")))
    return random.choice(choix) if choix else None


_BATTEMENTS = {}


def battements(fichier):
    """Instants des temps forts de la musique (et des demi-temps) : tempo trouvé par autocorrélation de l'énergie (musique à
    tempo régulier). Sert à couper les écrans PILE sur le rythme (demande de l'auteur du 24/11). [] si illisible."""
    if fichier in _BATTEMENTS:
        return _BATTEMENTS[fichier]
    try:
        import numpy as np
        brut = subprocess.check_output(["ffmpeg", "-v", "error", "-i", fichier, "-t", "120", "-f", "f32le", "-ac", "1",
                                        "-ar", "11025", "-"])
        x = np.frombuffer(brut, np.float32)
        pas = 256                                             # ~23 ms
        e = np.sqrt(np.add.reduceat(x[: len(x) // pas * pas] ** 2, np.arange(0, len(x) // pas * pas, pas)) / pas)
        o = np.maximum(0, np.diff(e, prepend=e[0]))           # montée d'énergie = attaque d'une note
        o = o - o.mean()
        hz = 11025 / pas
        ac = np.correlate(o, o, "full")[len(o) - 1:]
        lo, hi = int(0.33 * hz), int(1.0 * hz)                # 60 à 180 battements par minute
        periode = (lo + int(np.argmax(ac[lo:hi]))) / hz
        phases = np.arange(0, periode, 1 / hz)
        score = [o[np.clip((np.arange(ph, len(o) / hz, periode) * hz).astype(int), 0, len(o) - 1)].sum() for ph in phases]
        depart = phases[int(np.argmax(score))]
        temps = np.arange(depart, len(o) / hz, periode / 2)   # temps et demi-temps
        _BATTEMENTS[fichier] = [round(float(t), 3) for t in temps]
    except Exception:
        _BATTEMENTS[fichier] = []
    return _BATTEMENTS[fichier]


PAUSE_CHAPITRE = 0.4   # (12/12, « trop mou » : 0,7 → 0,4) silence avant un nouveau chapitre d'une vidéo d'histoire / « Et si »


# ------------------------------------------------------------------ du relief : un silence, la musique monte, le moment fort tombe
MOMENT_FORT = re.compile(r"\bpérissent|\bpérit\b|carnage|massacr|\bmeur(?:t|ent)\b|tombe mort|\btuée?s?\b|assassin|empoisonn|\btrahi|poignard|"
                         r"projette|explos|engloutit|\brecouvre|ensevelit|s['’](?:effondr|éteind|arrêterai|embras)|\bdétrui|\brase(?:nt)?\b|incendi|"
                         r"anéanti|\bdisparaî|\bécras(?:e|ent)\b|s['’]empare|\bencercl|chaoti|extinction|glaciale?|gèler", re.I)
SILENCE_FORT = 0.6       # silence juste avant un moment fort
MUSIQUE_FORTE = 2.2      # la musique monte jusque-là dans ce silence, puis redescend sous la voix
VOIX_FORTE = 1.15        # la voix appuie un peu (+1,2 dB)


def moments_forts(phrases, maxi=2):
    """(26/12, volume presque plat dans toutes les vidéos) les 2 phrases les plus fortes du récit, éloignées l'une de l'autre ; jamais
    l'accroche, la promesse, la conclusion ni la question."""
    notes = []
    for i, p in enumerate(phrases):
        if not 3 <= i < len(phrases) - 2 or not p.get("ecrit"):
            continue
        e = p["ecrit"]
        n = len({m.lower()[:6] for m in MOMENT_FORT.findall(e)})
        if n:                                            # un grand nombre, un superlatif ou le cœur du récit pèsent plus
            n += bool(re.search(r"\d\s\d{3}|\bmillions?\b|\bmilliards?\b", e)) + bool(re.search(r"sans précédent|jamais|dévasta|mortel|extrême|trente", e, re.I))
            notes.append((-n, abs(i / len(phrases) - 0.6), i))
    out = []
    for _n, _d, i in sorted(notes):
        if len(out) < maxi and all(abs(i - j) >= 4 for j in out):
            out.append(i)
    return sorted(out)


def _relief(phrases, debuts):
    """(volume de la musique, volume de la voix) selon l'instant, en langage ffmpeg ; « » s'il n'y a pas de moment fort."""
    mus, vx = [], []
    for i in moments_forts(phrases):
        d = float(debuts[i])
        vide = d - float(phrases[i - 1].get("_pause") or 0.1)
        # monte pendant 1,2 s avant la fin de la phrase d'avant, pleine dans le silence, redescend en 0,9 s sous la voix
        mus.append(f"{MUSIQUE_FORTE - 1:.2f}*clip(min((t-{vide - 1.2:.2f})/1.4,({d + 0.9:.2f}-t)/0.9),0,1)")
        f = d + float(phrases[i].get("duree") or 3)
        vx.append(f"{VOIX_FORTE - 1:.2f}*clip(min((t-{d - 0.1:.2f})/0.1,({f + 0.1:.2f}-t)/0.1),0,1)")
    return ("1+" + "+".join(mus), "1+" + "+".join(vx)) if mus else ("", "")


def caler_pauses(phrases, temps, pause=0.12, mini=0.06, maxi=0.3):   # (12/12, « trop mou » : 0,18 → 0,12)
    """Durée du silence après chaque phrase pour que l'écran suivant commence sur un temps de la musique (entre `mini` et
    `maxi` s de silence ; sinon la pause habituelle). Écrit p["_pause"]."""
    t = 0.0
    forts = set(moments_forts(phrases))
    for k, p in enumerate(phrases):
        fin = t + p["duree"]
        p["_pause"] = pause
        lo, hi, voulu = mini, maxi, pause
        suivante = phrases[k + 1] if k + 1 < len(phrases) else None
        # (12/12, niches) changement de CHAPITRE (« temps » du récit) : une vraie respiration, comme un conteur
        if suivante and p.get("temps") and suivante.get("temps") and p["temps"] != suivante["temps"]:
            lo, hi, voulu = PAUSE_CHAPITRE - 0.15, PAUSE_CHAPITRE + 0.25, PAUSE_CHAPITRE
            p["_pause"] = voulu
        # (18/12, P6) respiration dramatique après une révélation, une destruction, une trahison (robot/cinema.py)
        if suivante and p.get("ecrit"):
            try:
                from . import cinema
                plus = cinema.silence_apres(p["ecrit"])
            except Exception:
                plus = 0.0
            if plus:
                voulu = max(voulu, pause + plus)
                lo, hi = voulu - 0.1, voulu + 0.15
                p["_pause"] = voulu
        if k + 1 in forts:                               # (26/12) le silence qui précède un moment fort
            voulu = max(voulu, SILENCE_FORT)
            lo, hi = voulu - 0.12, voulu + 0.15
            p["_pause"] = voulu
        if temps:
            bons = [b - fin for b in temps if lo <= b - fin <= hi]
            if bons:
                p["_pause"] = round(min(bons, key=lambda x: abs(x - voulu)), 3)
        t = fin + p["_pause"]


def bruitages(phrases, debuts, format_="", transitions=False):
    """[(fichier, instant, volume)] à placer sur la vidéo. Le « woosh » entre les écrans est coupé par défaut (l'auteur ne
    l'aime pas, 24/11/2026 ; réglage video.transitions)."""
    out = []
    for i, p in enumerate(phrases):
        if transitions and i and (p.get("media") or p.get("ecran")):
            out.append(("woosh.wav", max(0.0, debuts[i] - 0.12), 0.35))
        if re.search(r"\d", p.get("ecran") or "") and not p.get("reponse"):
            out.append(("ding.wav", debuts[i] + 0.05, 0.30))
        if p.get("reponse"):
            out.append(("dun_dun.wav", max(0.0, debuts[i] - 0.2), 0.55))
    return out


# (18/12, P7 du studio documentaire) musique qui ÉVOLUE avec le récit : une ambiance par grand chapitre (« temps » du récit),
# choisie d'après l'intention dominante de ses phrases (robot/cinema.py), fondus enchaînés de 1,5 s au changement.
HUMEUR_INTENTION = {"affrontement": "epique", "conquete": "epique", "destruction": "epique", "apogee": "epique",
                    "tension": "tension", "trahison": "tension", "declin": "emotion", "revelation": "emotion"}
SEGMENT_MIN_S = 14.0      # un morceau de musique dure au moins 14 s (sinon il se fond dans le précédent)
SEGMENTS_MAX = 3          # 3 ambiances au plus par vidéo
FONDU_MUSIQUE = 1.5


CATASTROPHE = re.compile(r"\b(?:éruption|explos\w*|catastroph\w*|détrui\w*|destruct\w*|mort[se]?\b|meurent|tu[ée]s?\b|famine|"
                         r"effondr\w*|ravag\w*|extinction|apocalyp\w*|hiver volcanique|tsunami|séisme|guerre|massacre|pandémie|"
                         r"épidémie|incendie|anéanti\w*|pulvéris\w*)", re.I)


def plan_musical(phrases, debuts, total, humeur="neutre", format_=""):
    """[(humeur, debut, fin)] : un segment par grand chapitre des vidéos des niches (histoire, et_si) ; sinon un seul."""
    if format_ not in ("histoire", "et_si") or not phrases or len(debuts) != len(phrases):
        return [(humeur, 0.0, total)]
    texte = " ".join(str(p.get("ecrit") or p.get("texte") or "") for p in phrases)
    if humeur == "joie" and CATASTROPHE.search(texte):
        humeur = "tension"           # (20/12, Yellowstone : musique joyeuse sur une superéruption et un hiver volcanique)
    try:
        from . import cinema
    except Exception:
        return [(humeur, 0.0, total)]
    groupes = []
    for i, p in enumerate(phrases):
        cle = p.get("temps") or ""
        if groupes and groupes[-1][0] == cle:
            groupes[-1][1].append(i)
        else:
            groupes.append((cle, [i]))
    segs = []
    for _, idx in groupes:
        votes = {}
        for i in idx:
            it = cinema.intention_de(phrases[i].get("ecrit") or phrases[i].get("texte") or "")
            h = HUMEUR_INTENTION.get(it)
            if h:
                votes[h] = votes.get(h, 0) + 1
        h = max(votes, key=lambda k: (votes[k], k)) if votes and max(votes.values()) * 2 >= len(idx) else humeur
        d = 0.0 if not segs else debuts[idx[0]]
        if segs and segs[-1][0] == h:
            continue
        segs.append([h, d])
    # segments trop courts fondus dans le précédent, puis 3 au plus
    bornes = [s[1] for s in segs[1:]] + [total]
    segs = [[h, d, f] for (h, d), f in zip(segs, bornes)]
    propre = []
    for s in segs:
        if propre and (s[2] - s[1] < SEGMENT_MIN_S or propre[-1][0] == s[0]):
            propre[-1][2] = s[2]
        else:
            propre.append(s)
    if len(propre) > 1 and propre[0][2] - propre[0][1] < SEGMENT_MIN_S:
        propre[1][1] = 0.0
        propre.pop(0)
    while len(propre) > SEGMENTS_MAX:
        k = min(range(1, len(propre)), key=lambda j: propre[j][2] - propre[j][1])
        propre[k - 1][2] = propre[k][2]
        propre.pop(k)
    return [(h, round(d, 3), round(f, 3)) for h, d, f in propre]


def musiques_du_recit(phrases, debuts, total, humeur="neutre", format_="", deja=None):
    """[{fichier, debut, fin, humeur}] ; `deja` = choix d'une fabrication précédente (même ambiance = même fichier : une
    correction ne change pas la musique)."""
    anciens = {m.get("humeur"): m.get("fichier") for m in (deja or []) if m.get("fichier")}
    choisis, out = {}, []
    for h, d, f in plan_musical(phrases, debuts, total, humeur, format_):
        if h not in choisis:                       # même ambiance = même morceau (la musique « revient »)
            ancien = anciens.get(h)
            choisis[h] = ancien if ancien and os.path.exists(ancien) else musique(h, classique=format_ == "histoire")
        if choisis[h]:
            out.append({"fichier": choisis[h], "debut": d, "fin": f, "humeur": h})
    return out


def _filtres_musique(segments, n0, total):
    """Entrées et filtres ffmpeg d'une musique en plusieurs segments (fondus enchaînés). Renvoie (entrees, filtres, sortie)."""
    entrees, filtres, noms = [], [], []
    for j, sg in enumerate(segments):
        d, f = float(sg["debut"]), float(sg["fin"])
        debut = max(0.0, d - (FONDU_MUSIQUE / 2 if j else 0))
        fin = min(total, f + (FONDU_MUSIQUE / 2 if j < len(segments) - 1 else 0))
        long_ = max(0.5, fin - debut)
        f_in = FONDU_MUSIQUE if j else 1.0
        f_out = FONDU_MUSIQUE if j < len(segments) - 1 else 2.0
        ms = int(debut * 1000)
        entrees += ["-stream_loop", "-1", "-i", sg["fichier"]]
        filtres.append(f"[{n0 + j}:a]atrim=0:{long_:.3f},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,aresample=44100,"
                       f"volume=0.10,afade=t=in:d={f_in:.2f},afade=t=out:st={max(0, long_ - f_out):.3f}:d={f_out:.2f},"
                       f"adelay={ms}|{ms}[ms{j}]")
        noms.append(f"[ms{j}]")
    if len(noms) == 1:
        filtres.append(f"{noms[0]}apad[mus0]")
    else:
        filtres.append(f"{''.join(noms)}amix=inputs={len(noms)}:duration=longest:normalize=0,apad[mus0]")
    return entrees, filtres


def mixer(voix, phrases, debuts, total, humeur, sortie, avec_musique=True, format_="", avec_bruitages=True, transitions=False,
          effets=()):
    """Fabrique la bande son complète (wav stéréo 44,1 kHz). `effets` = bruitages des reconstitutions 3D
    [{son, t, duree?}] (choc, explosion, débris, feu, sirène : sons/reconstitution, CC0), sous la voix."""
    entrees = ["-i", voix]
    monte, appuie = _relief(phrases, debuts) if len(debuts or []) == len(phrases) else ("", "")
    monte = f",volume='{monte}':eval=frame" if monte else ""
    appuie = f",volume='{appuie}':eval=frame" if appuie else ""
    filtres = [f"[0:a]aformat=channel_layouts=stereo,aresample=44100,apad,volume=1.5{appuie},asplit=2[vx][cle]"]
    melange = ["[vx]"]
    n = 1
    segments = avec_musique if isinstance(avec_musique, list) and avec_musique else None
    m = None if segments else ((avec_musique if isinstance(avec_musique, str) else musique(humeur)) if avec_musique else None)
    if segments:                                   # (18/12, P7) plusieurs ambiances, fondus enchaînés
        e, f = _filtres_musique(segments, n, total)
        entrees += e; filtres += f
        filtres.append(f"[mus0][cle]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400{monte}[mus]")
        melange.append("[mus]"); n += len(segments)
    elif m:
        entrees += ["-stream_loop", "-1", "-i", m]
        filtres.append(f"[{n}:a]aformat=channel_layouts=stereo,aresample=44100,volume=0.10,"
                       f"afade=t=in:d=1.0,afade=t=out:st={max(0, total - 2.0):.2f}:d=2.0[mus0]")
        filtres.append(f"[mus0][cle]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400{monte}[mus]")
        melange.append("[mus]"); n += 1
    if not segments and not m:
        filtres[0] = filtres[0].replace(",asplit=2[vx][cle]", "[vx]")
    for fichier, t, vol in (bruitages(phrases, debuts, format_, transitions) if avec_bruitages else []):
        chemin = os.path.join(SONS, fichier)
        if not os.path.exists(chemin):
            continue
        entrees += ["-i", chemin]
        ms = int(t * 1000)
        filtres.append(f"[{n}:a]aformat=channel_layouts=stereo,aresample=44100,volume={vol},adelay={ms}|{ms}[b{n}]")
        melange.append(f"[b{n}]"); n += 1
    from .realisateur import EFFETS
    for e in effets or ():
        fichier, vol = EFFETS.get(e.get("son"), (None, 0))
        chemin = os.path.join(SONS, "reconstitution", fichier or "")
        if e.get("chemin"):                        # son trouvé à la demande (Freesound CC0, 28/11)
            chemin, vol, fichier = e["chemin"], float(e.get("volume") or 0.3), os.path.basename(e["chemin"])
        if not fichier or not os.path.exists(chemin):
            continue
        ms, duree = int(float(e["t"]) * 1000), e.get("duree")
        if duree:                                  # son qui dure (feu, sirène) : répété, puis s'efface doucement
            entrees += ["-stream_loop", "-1", "-i", chemin]
            d = float(duree)
            filtres.append(f"[{n}:a]atrim=0:{d:.2f},aformat=channel_layouts=stereo,aresample=44100,volume={vol},"
                           f"afade=t=in:d=0.6,afade=t=out:st={max(0.0, d - 1.2):.2f}:d=1.2,adelay={ms}|{ms}[e{n}]")
        else:
            entrees += ["-i", chemin]
            filtres.append(f"[{n}:a]aformat=channel_layouts=stereo,aresample=44100,volume={vol},adelay={ms}|{ms}[e{n}]")
        melange.append(f"[e{n}]"); n += 1
    filtres.append(f"{''.join(melange)}amix=inputs={len(melange)}:duration=first:normalize=0,atrim=0:{total:.3f}[a]")
    brut = sortie + ".brut.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[a]",
                    "-ar", "44100", "-ac", "2", brut], check=True)
    niveau(brut, sortie)
    os.remove(brut)
    return sortie


def niveau(entree, sortie, cible=-14.0):
    """Volume réglé comme TikTok le conseille (-14 LUFS, crêtes à -1,5 dB) en DEUX passages : mesure, puis réglage exact et
    sans « pompage » (le même volume pour toutes nos vidéos)."""
    import json
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", entree, "-af", f"loudnorm=I={cible}:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        if "inf" in str(m.get("input_i", "")).lower() or "inf" in str(m.get("target_offset", "")).lower():
            # son entièrement silencieux (trouvé par le rejeu de la vidéo CAN le 25/11 : ffmpeg plantait) : copié tel quel
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", entree, "-ar", "44100", "-ac", "2", sortie], check=True)
            return
        filtre = (f"loudnorm=I={cible}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                  f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError):
        filtre = f"loudnorm=I={cible}:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", entree, "-af", filtre, "-ar", "44100", "-ac", "2", sortie], check=True)
