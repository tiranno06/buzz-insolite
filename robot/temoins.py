"""TÉMOINS VISUELS (29/11, l'auteur : « tenir compte des articles pour relater les faits et refaire la construction 3D, mais
aussi des VIDÉOS de ces événements, dans les articles ou tout autre média, presse écrite et vidéo »).

Les vidéos et photos de l'événement servent de RÉFÉRENCE à la reconstitution : elles ne sont jamais montrées dans notre
vidéo (style 100 % fabriqué, aucun extrait repris), elles sont seulement REGARDÉES par une IA qui voit, comme un dessinateur
regarde des photos avant de dessiner.

Sources (gratuites, sans contournement : un refus = source passée) :
  1. les vidéos TikTok de l'événement publiées par les médias suivis (BBC, CNN, Al Jazeera, franceinfo, Brut…), relevées par le
     buzz (`citations.videos_du_meme_evenement`) ;
  2. les vidéos intégrées aux articles (og:video, <video>, <source> : `videos_de_page`), seul le début est lu ;
  3. les photos des articles (`citations.photos_presse`, déjà triées par l'IA : montrent bien CET événement).
Quelques images de chaque vidéo sont montrées à l'IA (`CONSIGNE`), qui ne décrit QUE ce qui se voit : jour / nuit, météo,
type de route et nombre de voies, véhicules (type, couleur, état : renversé, en feu, écrasé), feu, fumée, foule, immeubles.
`fusionner` ne garde qu'un détail vu sur 2 images au moins et majoritaire (jamais un détail vu une seule fois).

Vérification (29/11, l'auteur : « parfois ce ne sont en aucun cas des vidéos de l'événement ») : chaque vidéo / photo est
d'abord montrée (4 images + son texte) avec la description de l'événement PRÉCIS (titre, lieu, récit) : seules celles jugées
« oui, CET événement » sont gardées (doute = écartée) ; puis `ecarter_intrus` retire une source qui contredit toutes les autres.
Reconstitutions 3D d'autres rédactions (comptes `buzz.COMPTES_RECONSTITUTION` ou vidéos reconnues comme telles) : 24 images
analysées plan par plan (`inspirer` : vue, ce qui est montré, objets, positions, actions, étiquettes, effets) et données comme
MODÈLE de mise en scène à l'IA du scénario (`inspiration_pour_ia`), jamais montrées ni copiées.

Utilisation :
  - `texte_pour_ia` : « ce que montrent les vidéos et photos » est donné aux IA qui extraient les faits et écrivent le
    scénario plan par plan (gabarits / reconstitution) ;
  - `appliquer` : la scène 3D prend les détails VUS (moment de la journée si aucune heure n'est dite, pluie, voies,
    terre-plein, immeubles, couleur des véhicules, fumée noire). Jamais un ÉVÉNEMENT : un événement montré doit être raconté
    par le texte (coherence.inventions) ;
  - `confirme` : un fait de la fiche (feu, renversement, choc, type de véhicule) vu sur les images compte comme sourcé
    (coherence.non_sources).
"""
import os
import re
import subprocess
import urllib.parse

from . import ia

CONSIGNE = """Tu regardes des images tirées de VIDÉOS et de PHOTOS DE PRESSE d'un événement réel. Elles servent de référence à
un dessinateur qui va reconstituer la scène en 3D le plus EXACTEMENT possible. Relève TOUS les détails clairement VISIBLES sur
chaque image ; si tu n'es pas sûr d'un détail, mets null (n'invente jamais). Une image qui ne montre pas l'événement
(présentateur, plateau, logo, carte, texte seul, portrait d'archive, illustration) : "evenement": false et rien d'autre.
Réponds uniquement en JSON :
{"images": [{"n": 1, "evenement": true,
  "phase": "avant"|"pendant"|"apres"|null,
  "moment": "jour"|"soir"|"nuit"|null, "meteo": "sec"|"pluie"|"neige"|"brouillard"|null, "eclairage_public": true|false|null,
  "lieu": "autoroute"|"route"|"ville"|"pont"|"campagne"|"usine"|"port"|"mer"|"foret"|"place"|"desert"|"montagne"|null,
  "voies": nombre total de voies visibles ou null, "terre_plein": true|false|null, "glissieres": true|false|null,
  "pont_ou_echangeur": true|false|null, "batiments": true|false|null, "hauteur_batiments": "bas"|"moyens"|"hauts"|null,
  "sol": "asphalte"|"terre"|"sable"|"herbe"|"eau"|null, "vegetation": "aucune"|"palmiers"|"arbres"|"champs"|null,
  "vehicules": [{"type": "voiture"|"camion"|"citerne"|"bus"|"moto"|"camionnette"|"police"|"ambulance"|"pompiers"|"bulldozer"|"grue",
                 "nombre": nombre, "couleur": "blanc"|"noir"|"gris"|"rouge"|"bleu"|"jaune"|"vert"|"orange"|null,
                 "etat": "intact"|"renverse"|"en_feu"|"calcine"|"ecrase"|null,
                 "degats": "avant"|"arriere"|"cote"|"toit"|"tout"|null,
                 "position": "voie_gauche"|"voie_centre"|"voie_droite"|"bas_cote"|"terre_plein"|"travers"|null}],
  "feu": "aucun"|"petit"|"grand"|null, "feu_ou": "un_vehicule"|"plusieurs_vehicules"|"chaussee"|"batiment"|null,
  "flammes_hauteur_m": nombre ou null,
  "fumee": "aucune"|"claire"|"noire_epaisse"|null, "fumee_vers": "gauche"|"droite"|"haut"|null,
  "flaque": true|false|null, "debris": true|false|null,
  "foule": true|false|null, "foule_taille": "quelques"|"dizaines"|"centaines"|null,
  "secours_au_travail": "aucun"|"arrosent"|"soignent"|"bouclent"|"deblaient"|null,
  "repere": "monument, enseigne ou panneau lisible (texte exact) ou null", "detail": "un autre détail visible utile, 12 mots au plus"}]}"""

COULEURS = {"blanc": "#eeeeee", "noir": "#1d1f24", "gris": "#8a9099", "rouge": "#c0392b", "bleu": "#2d6cdf", "jaune": "#f1c40f",
            "vert": "#27ae60", "orange": "#e67e22"}
IMAGES_PAR_VIDEO = 16          # (29/11, l'auteur : « bien plus de 4 images par vidéo »)
IMAGES_MAXI = 120              # en tout (24 regards de l'IA par paquets de 5)
VIDEOS_MAXI = 6


# ------------------------------------------------------------------------------------------------------- les sources
def videos_de_page(page, url, maxi=3):
    """Vidéos intégrées à un article : og:video, twitter:player:stream, <video src>, <source src> (mp4, webm, m3u8)."""
    out = []
    for motif in (r'<meta[^>]+(?:property|name)=["\'](?:og:video(?::url|:secure_url)?|twitter:player:stream)["\'][^>]+content=["\']([^"\']+)',
                  r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:video(?::url|:secure_url)?|twitter:player:stream)',
                  r'<(?:video|source)[^>]+src=["\']([^"\']+)'):
        out += re.findall(motif, page, re.I)
    propres = []
    for u in out:
        u = urllib.parse.urljoin(url, u.replace("&amp;", "&"))
        if u.startswith("http") and re.search(r"\.(mp4|webm|m3u8|mov)(\?|$)", u.lower()) and u not in propres:
            propres.append(u)
    return propres[:maxi]


def _instants(d, plans, nb):
    """Instants à regarder : le milieu de chaque PLAN (changement de plan = nouvel angle, nouveau détail), complétés par des
    instants réguliers, sans le tout début ni la fin (titres, génériques). nb au plus, dans l'ordre."""
    bornes = [0.0] + [p for p in plans if 0 < p < d] + [d]
    cand = [(a + b) / 2 for a, b in zip(bornes, bornes[1:]) if b - a >= 0.4]
    pas = max(0.8, d / (nb + 1))
    cand += [d * 0.05 + k * pas for k in range(int(d * 0.9 / pas) + 1)]
    cand = sorted(t for t in cand if d * 0.04 <= t <= d * 0.97)
    garde = []
    for t in cand:                                          # pas deux instants à moins de 0,6 s
        if not garde or t - garde[-1] >= 0.6:
            garde.append(t)
    if len(garde) > nb:                                     # répartis sur toute la vidéo
        garde = [garde[round(k * (len(garde) - 1) / (nb - 1))] for k in range(nb)]
    return garde


def _images_de_video(fichier, dossier, base, nb=IMAGES_PAR_VIDEO):
    """Jusqu'à nb images de la vidéo, une par plan d'abord, sans deux images presque identiques."""
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fichier],
                                 capture_output=True, text=True, timeout=30).stdout.strip() or 0)
    except Exception:
        d = 0
    if d <= 1:
        return []
    try:
        from . import vision
        plans = vision.scenes(fichier)
    except Exception:
        plans = []
    from .citations import _empreinte
    out, vues = [], []
    for k, t in enumerate(_instants(d, plans, nb)):
        chemin = os.path.join(dossier, f"{base}-{k:02d}.jpg")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", fichier, "-frames:v", "1",
                            "-vf", "scale=720:-2", chemin], capture_output=True, timeout=60)
        if r.returncode != 0 or not os.path.exists(chemin) or os.path.getsize(chemin) <= 2000:
            continue
        try:
            e = _empreinte(chemin)
            if any(bin(e ^ x).count("1") <= 4 for x in vues):   # même image (plan fixe) : inutile de la regarder deux fois
                os.remove(chemin)
                continue
            vues.append(e)
        except Exception:
            pass
        out.append(chemin)
    return out


# (29/11, r12 bloquée plus d'une heure) : un BUDGET pour les témoins visuels. Ils aident la 3D mais ne doivent jamais retenir
# la vidéo : 90 s au plus par regard, 3 regards ratés de suite = l'IA qui voit est saturée (on arrête), 12 min en tout, et les
# regards partent par 3 en même temps.
DELAI_REGARD = 90
BUDGET_S = 12 * 60
EN_PARALLELE = 2              # (3 en même temps faisait buter Gemini sur sa limite à la minute)
_ETAT = {"fin": None, "rates": 0}


class Arret(Exception):
    """Budget des témoins épuisé ou IA qui voit saturée : on continue avec ce qui a déjà été vu."""


def _reste():
    return (_ETAT["fin"] - __import__("time").time()) if _ETAT["fin"] else 1e9


def _voir(consigne, texte, images, journal):
    if _ETAT["rates"] >= 3 or _reste() <= 5:
        raise Arret("IA qui voit saturée" if _ETAT["rates"] >= 3 else "budget de temps épuisé")
    try:
        d = ia.regarder_json(consigne, texte, images, journal=journal, delai=min(DELAI_REGARD, max(10, _reste())))[0]
        _ETAT["rates"] = 0
        return d
    except Exception:
        _ETAT["rates"] += 1
        raise


def _en_parallele(taches, journal):
    """taches = [fonction sans argument] → résultats (None pour une tâche ratée), dans l'ordre."""
    from concurrent.futures import ThreadPoolExecutor
    def sure(f):
        try:
            return f()
        except Arret:
            return None
        except Exception as e:
            journal(f"  témoins visuels : un regard raté ({str(e)[:60]})")
            return None
    with ThreadPoolExecutor(EN_PARALLELE) as ex:
        return list(ex.map(sure, taches))


CONSIGNE_VERIF = """Tu vérifies qu'une vidéo ou une photo montre BIEN l'événement PRÉCIS décrit (même lieu, même jour, même
accident / incendie / fait), et pas un autre événement qui lui ressemble, une archive, un autre pays, un autre accident.
Pour chaque GROUPE (les images d'une même vidéo, ou une photo seule), regarde les images ET le texte de la vidéo / de l'article.
- "oui" seulement si tout colle : décor et type de lieu, véhicules / bâtiments / éléments décrits, moment, texte qui parle de
  CET événement. Le moindre indice d'un autre événement (autre ville, autre date, autre véhicule, autre type d'accident,
  « archive », « en 2019 ») = "non". Si tu ne peux pas savoir = "doute".
- "genre" : "images_reelles" (filmé sur place, caméra, téléphone, drone), "reconstitution_3d" (scène animée en 3D / maquette /
  infographie animée qui reconstitue l'événement), "plateau_tv" (présentateur, interview en studio), "carte" (carte seule),
  "autre".
Réponds uniquement en JSON : {"groupes": [{"n": 1, "meme_evenement": "oui"|"non"|"doute", "genre": "...",
"raison": "ce qui colle ou ne colle pas, 15 mots au plus"}]}"""

CONSIGNE_INSPIRATION = """Ces images viennent, DANS L'ORDRE, d'une RECONSTITUTION 3D de l'événement faite par une autre rédaction.
Un réalisateur veut refaire la même reconstitution avec ses propres modèles 3D : relève, image par image, la MISE EN SCÈNE.
Réponds uniquement en JSON :
{"images": [{"n": 1, "vue": "dessus"|"maquette"|"large"|"cote"|"face"|"suivi"|"interieur"|"carte",
  "montre": "ce que montre ce plan, 15 mots au plus (ex. la citerne roule sur la voie de droite)",
  "objets": [{"type": "voiture"|"camion"|"citerne"|"bus"|"moto"|"police"|"ambulance"|"pompiers"|"bulldozer"|"personne"|"foule"|"batiment",
              "position": "voie_gauche"|"voie_centre"|"voie_droite"|"bas_cote"|"travers"|"centre"|null,
              "action": "roule"|"freine"|"percute"|"se_renverse"|"brule"|"explose"|"arrive"|"arrete"|"fuit"|null}],
  "etiquette": "texte affiché à l'écran ou null", "effet": "fleche"|"anneau"|"ralenti"|"zoom"|"trajectoire"|null}]}"""
IMAGES_RECONSTITUTION = 24
RECONSTITUTIONS_MAXI = 4


def _duree(fichier):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fichier],
                                    capture_output=True, text=True, timeout=30).stdout.strip() or 0)
    except Exception:
        return 0.0


def evenement_de(sujet, script=None):
    """Description de l'événement PRÉCIS pour l'IA qui vérifie : titre, lieu, date, et le récit (phrases du texte)."""
    morceaux = [f"TITRE : {sujet.get('titre', '')}", f"RÉSUMÉ : {sujet.get('resume', '')}"]
    if script:
        if script.get("lieu"):
            morceaux.append(f"LIEU : {script['lieu']}")
        morceaux.append("RÉCIT : " + " ".join(p.get("ecrit", "") for p in (script.get("phrases") or [])[:-1])[:1500])
    return "\n".join(morceaux)


def verifier_groupes(groupes, evenement, journal=print):
    """groupes = [(étiquette, texte de la source, [images])] → [(verdict, genre, raison)] (un par groupe). Un groupe de 4 images
    au plus ; plusieurs groupes dans un même regard tant qu'on reste à 5 images. IA indisponible = « doute » (écarté)."""
    out = [("doute", "autre", "non vérifié")] * len(groupes)
    lot, taille = [], 0
    def envoyer(lot):
        imgs, lignes = [], []
        for k, (i, (lab, txt, ims)) in enumerate(lot):
            debut = len(imgs) + 1
            imgs += ims
            lignes.append(f"Groupe {k + 1} = images {debut} à {len(imgs)} — {lab} — texte : {str(txt or '')[:300]}")
        try:
            d = _voir(CONSIGNE_VERIF, "ÉVÉNEMENT PRÉCIS :\n" + evenement + "\n\n" + "\n".join(lignes), imgs, journal)
        except Exception as e:
            journal(f"  vérification des vidéos impossible ({str(e)[:60]})")
            return
        for r in (d.get("groupes") if isinstance(d, dict) else None) or []:
            try:
                k = int(r.get("n")) - 1
            except (TypeError, ValueError):
                continue
            if 0 <= k < len(lot):
                v = str(r.get("meme_evenement") or "doute").lower()
                out[lot[k][0]] = (v if v in ("oui", "non", "doute") else "doute", str(r.get("genre") or "autre"), str(r.get("raison") or "")[:120])
    lots = []
    for i, g in enumerate(groupes):
        ims = g[2][:4]
        if taille + len(ims) > 5 and lot:
            lots.append(lot); lot, taille = [], 0
        lot.append((i, (g[0], g[1], ims))); taille += len(ims)
    if lot:
        lots.append(lot)
    _en_parallele([lambda lo=lo: envoyer(lo) for lo in lots], journal)
    return out


def _candidats(sujet, articles, dossier, journal):
    """Vidéos candidates téléchargées : [(étiquette, texte de la source, fichier)]."""
    from . import citations, sources
    vids = []
    try:                                                    # 1. TikTok : médias suivis + comptes de reconstitutions 3D
        tout = citations.videos_du_meme_evenement(sujet, journal, maxi=60, reconstitutions=True)
        # (r11 : les 4 reconstitutions du Caire étaient coupées par la limite) : des places RÉSERVÉES aux reconstitutions
        choisis = [v for v in tout if not v.get("reconstitution")][:VIDEOS_MAXI + 3] + \
                  [v for v in tout if v.get("reconstitution")][:RECONSTITUTIONS_MAXI]
        journal(f"  🎬 reconstitutions 3D de l'événement trouvées : {sum(1 for v in tout if v.get('reconstitution'))}")
        for k, v in enumerate(choisis):
            if _reste() < BUDGET_S * 0.45:                   # plus de la moitié du budget passée à télécharger : on s'arrête
                journal("  👁️ téléchargements arrêtés (budget de temps)"); break
            f = os.path.join(dossier, f"tiktok-{k}.mp4")
            try:
                citations.telecharger(v["url"], f, essais=2)
                if _duree(f) > 1:
                    vids.append((f"vidéo @{v.get('compte')}" + (" (compte de reconstitutions 3D)" if v.get("reconstitution") else ""),
                                 v.get("texte") or "", f))
            except Exception as e:
                journal(f"  vidéo @{v.get('compte')} illisible ({str(e)[:60]})")
    except Exception as e:
        journal(f"  vidéos TikTok de l'événement indisponibles ({str(e)[:60]})")
    n_art = 0
    for k, a in enumerate(articles or []):                  # 2. vidéos intégrées aux articles (début seulement)
        lien = a.get("lien") or ""
        if not lien.startswith("http") or "news.google.com" in lien or n_art >= 4:
            continue
        try:
            page = sources._ouvrir(lien, timeout=20).decode("utf-8", "ignore")
        except Exception:
            continue
        titre = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
        for j, u in enumerate(videos_de_page(page, lien, maxi=2)):
            f = os.path.join(dossier, f"article-{k}-{j}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", "90", "-i", u, "-c", "copy", f], capture_output=True, timeout=150)
            if os.path.exists(f) and _duree(f) > 1:
                n_art += 1
                vids.append((f"vidéo de l'article ({a.get('media') or 'presse'})",
                             (titre.group(1).strip() if titre else "") + " — " + (a.get("titre") or ""), f))
    return vids


def rassembler(sujet, articles, dossier, journal=print, script=None):
    """Images à regarder, SEULEMENT de l'événement PRÉCIS (vérifié par l'IA sur 4 images + le texte de chaque source) :
    renvoie (images réelles [(source, chemin)], reconstitutions 3D [(source, [chemins dans l'ordre])])."""
    from . import citations
    os.makedirs(dossier, exist_ok=True)
    evenement = evenement_de(sujet, script)
    vids = _candidats(sujet, articles, dossier, journal)
    echantillons = [(lab, txt, _images_de_video(f, dossier, f"verif-{k}", nb=4)) for k, (lab, txt, f) in enumerate(vids)]
    verdicts = verifier_groupes([e for e in echantillons if e[2]], evenement, journal) if any(e[2] for e in echantillons) else []
    it = iter(verdicts)
    imgs, recons, ecartees = [], [], []
    for k, ((lab, txt, f), (_, _, ech)) in enumerate(zip(vids, echantillons)):
        verdict, genre, raison = next(it) if ech else ("doute", "autre", "illisible")
        if verdict == "oui" and genre == "images_reelles" and "reconstitutions 3D" not in lab:
            imgs += [(lab, c) for c in _images_de_video(f, dossier, f"video-{k}")]
        elif verdict == "oui" and (genre in ("reconstitution_3d", "infographie") or "reconstitutions 3D" in lab):
            vues = _images_de_video(f, dossier, f"reconstitution-{k}", nb=IMAGES_RECONSTITUTION)
            if vues:
                recons.append((lab, vues))
        else:
            ecartees.append(f"{lab} ({verdict}, {genre} : {raison})")
        if os.path.exists(f):
            os.remove(f)
    try:                                                    # 3. photos des articles, revérifiées sur l'événement PRÉCIS
        photos = citations.photos_presse(articles or [], sujet, dossier, journal, maxi=6)
        avis = verifier_groupes([(f"photo ({m.get('compte')})", "", [m["chemin"]]) for m in photos], evenement, journal) if photos else []
        for m, (verdict, genre, raison) in zip(photos, avis):
            if verdict == "oui" and genre == "images_reelles":
                imgs.append((f"photo ({m.get('compte')})", m["chemin"]))
            else:
                ecartees.append(f"photo ({m.get('compte')}) ({verdict} : {raison})")
    except Exception as e:
        journal(f"  photos de presse indisponibles ({str(e)[:60]})")
    if ecartees:
        journal("  👁️ écartées (pas CET événement, doute ou plateau) : " + " ; ".join(ecartees[:8]))
    journal(f"  👁️ témoins visuels de l'événement précis : {len({s for s, _ in imgs})} source(s) réelle(s), {len(imgs)} images ; "
            f"{len(recons)} reconstitution(s) 3D d'autres rédactions")
    return imgs, recons


def _repartir(imgs, maxi=IMAGES_MAXI):
    """Au plus `maxi` images, prises À TOUR DE RÔLE dans chaque source (aucune source oubliée si on dépasse)."""
    par_source = {}
    for src, c in imgs:
        par_source.setdefault(src, []).append((src, c))
    out, k = [], 0
    while len(out) < maxi and any(k < len(l) for l in par_source.values()):
        out += [l[k] for l in par_source.values() if k < len(l)][:maxi - len(out)]
        k += 1
    return out


def regarder(imgs, sujet, journal=print):
    """Observations de l'IA qui voit, une par image (paquets de 5, images d'une même source ensemble et dans l'ordre)."""
    choisies = _repartir(imgs)
    rang = {c: i for i, (_, c) in enumerate(imgs)}
    choisies.sort(key=lambda x: rang[x[1]])
    paquets = [choisies[k:k + 5] for k in range(0, len(choisies), 5)]
    texte = f"ÉVÉNEMENT : {sujet.get('titre', '')} — {sujet.get('resume', '')}\n"
    reponses = _en_parallele([lambda p=p: _voir(CONSIGNE, texte + "\n".join(f"Image {j + 1} : {src}" for j, (src, _) in enumerate(p)),
                                                 [c for _, c in p], journal) for p in paquets], journal)
    obs = []
    for paquet, d in zip(paquets, reponses):
        for r in (d.get("images") if isinstance(d, dict) else None) or []:
            try:
                i = int(r.get("n")) - 1
            except (TypeError, ValueError):
                continue
            if 0 <= i < len(paquet) and r.get("evenement") is not False:
                obs.append(dict(r, source=paquet[i][0]))
    vus = sum(1 for d in reponses if d)
    if vus < len(paquets):
        journal(f"  👁️ {len(paquets) - vus} paquet(s) sur {len(paquets)} non regardé(s) (IA saturée ou budget de temps)")
    journal(f"  👁️ {len(choisies)} images regardées, {len(obs)} montrent l'événement")
    return obs


def _majorite(valeurs, mini=2):
    """Valeur vue au moins `mini` fois ET par plus de la moitié des images qui en disent quelque chose, sinon None."""
    vals = [v for v in valeurs if v not in (None, "", [])]
    if not vals:
        return None
    meilleure = max(set(map(str, vals)), key=lambda v: sum(1 for x in vals if str(x) == v))
    n = sum(1 for x in vals if str(x) == meilleure)
    if n >= mini and n * 2 > len(vals):
        return next(x for x in vals if str(x) == meilleure)
    return None


CHAMPS = ("moment", "meteo", "eclairage_public", "lieu", "terre_plein", "glissieres", "pont_ou_echangeur", "batiments",
          "hauteur_batiments", "sol", "vegetation", "feu", "feu_ou", "fumee", "fumee_vers", "flaque", "debris", "foule",
          "foule_taille", "secours_au_travail")


def _nombre(valeurs):
    """Nombre médian de ce qui est vu (2 images au moins)."""
    vals = sorted(int(x) for x in valeurs if str(x).isdigit())
    return vals[len(vals) // 2] if len(vals) >= 2 else None


def fusionner(obs):
    """La FICHE VISUELLE : seulement les détails vus sur 2 images au moins et majoritaires (jamais un détail vu une fois)."""
    v = dict(images=len(obs), sources=len({o.get("source") for o in obs}))
    for cle in CHAMPS:
        v[cle] = _majorite([o.get(cle) for o in obs])
    v["voies"] = _majorite([int(o["voies"]) for o in obs if str(o.get("voies") or "").isdigit() and 1 <= int(o["voies"]) <= 12])
    v["flammes_hauteur_m"] = _nombre(o.get("flammes_hauteur_m") for o in obs)
    vehicules = {}
    for o in obs:
        for x in o.get("vehicules") or []:
            if isinstance(x, dict) and x.get("type"):
                vehicules.setdefault(x["type"], []).append(x)
    v["vehicules"] = {}
    for t, liste in vehicules.items():
        vus = len({id(o) for o in obs for x in o.get("vehicules") or [] if isinstance(x, dict) and x.get("type") == t})
        if vus < 2:
            continue                                        # vu sur une seule image : pas assez sûr
        deux_fois = lambda cle: sorted({x.get(cle) for x in liste if x.get(cle) and sum(1 for y in liste if y.get(cle) == x.get(cle)) >= 2})
        v["vehicules"][t] = dict(vu=vus, nombre=_nombre(x.get("nombre") for x in liste), couleur=_majorite([x.get("couleur") for x in liste]),
                                 etats=deux_fois("etat"), degats=_majorite([x.get("degats") for x in liste]),
                                 position=_majorite([x.get("position") for x in liste]))
    reperes = {}                                            # monuments, enseignes, panneaux lisibles (vus 2 fois)
    for o in obs:
        r = str(o.get("repere") or "").strip()
        if 3 <= len(r) <= 60 and r.lower() not in ("null", "none", "aucun"):
            reperes[r.lower()] = reperes.get(r.lower(), (r, 0))[0], reperes.get(r.lower(), (r, 0))[1] + 1
    v["reperes"] = [r for r, n in reperes.values() if n >= 2][:4]
    v["phases"] = {}                                        # ce qu'on voit AVANT / PENDANT / APRÈS (ordre des images)
    for ph in ("avant", "pendant", "apres"):
        lot = [o for o in obs if o.get("phase") == ph]
        if len(lot) >= 2:
            etats = sorted({f"{x.get('type')} {x.get('etat').replace('_', ' ')}" for o in lot for x in o.get("vehicules") or []
                            if isinstance(x, dict) and x.get("etat") and x.get("etat") != "intact"})
            v["phases"][ph] = dict(images=len(lot), etats=etats[:5], secours=_majorite([o.get("secours_au_travail") for o in lot]))
    return v


def resume(v):
    """La fiche visuelle en phrases lisibles (journal, consignes des IA, contrôle de la 3D)."""
    if not v or not v.get("images"):
        return ""
    m = []
    if v.get("moment"):
        m.append({"jour": "en plein jour", "soir": "au crépuscule", "nuit": "de nuit"}.get(v["moment"], v["moment"])
                 + (", éclairage public allumé" if v.get("eclairage_public") else ""))
    if v.get("meteo") and v["meteo"] != "sec":
        m.append(f"temps : {v['meteo']}")
    if v.get("lieu"):
        m.append(v["lieu"] + (f" à {v['voies']} voies" if v.get("voies") else "") + (" avec terre-plein central" if v.get("terre_plein") else "")
                 + (", glissières" if v.get("glissieres") else "") + (", pont ou échangeur" if v.get("pont_ou_echangeur") else ""))
    if v.get("batiments"):
        m.append(f"immeubles {v.get('hauteur_batiments') or ''} autour".replace("  ", " "))
    if v.get("sol") and v["sol"] != "asphalte":
        m.append(f"sol : {v['sol']}")
    if v.get("vegetation") and v["vegetation"] != "aucune":
        m.append(f"végétation : {v['vegetation']}")
    for t, x in (v.get("vehicules") or {}).items():
        bout = " ".join(filter(None, [f"{x['nombre']} ×" if x.get("nombre") and x["nombre"] > 1 else "", t, x.get("couleur"),
                                       ", ".join(e.replace("_", " ") for e in x.get("etats") or []),
                                       f"dégâts {x['degats']}" if x.get("degats") else "",
                                       f"({x['position'].replace('_', ' ')})" if x.get("position") else ""]))
        m.append(bout)
    if v.get("feu") and v["feu"] != "aucun":
        m.append(f"feu {v['feu']}" + (f" ({v['feu_ou'].replace('_', ' ')})" if v.get("feu_ou") else "")
                 + (f", flammes d'environ {v['flammes_hauteur_m']} m" if v.get("flammes_hauteur_m") else ""))
    if v.get("fumee") and v["fumee"] != "aucune":
        m.append("fumée " + v["fumee"].replace("_", " ") + (f" poussée vers la {v['fumee_vers']}" if v.get("fumee_vers") in ("gauche", "droite") else ""))
    if v.get("flaque"):
        m.append("flaque de carburant au sol")
    if v.get("debris"):
        m.append("débris sur la chaussée")
    if v.get("foule"):
        m.append("foule sur place" + (f" ({v['foule_taille']})" if v.get("foule_taille") else ""))
    if v.get("secours_au_travail") and v["secours_au_travail"] != "aucun":
        m.append(f"secours qui {v['secours_au_travail']}")
    if v.get("reperes"):
        m.append("repères visibles : " + ", ".join(f"« {r} »" for r in v["reperes"]))
    for ph, x in (v.get("phases") or {}).items():
        if x.get("etats") or x.get("secours"):
            m.append(f"{ph} : " + ", ".join(x.get("etats") or []) + (f" ; secours qui {x['secours']}" if x.get("secours") and x["secours"] != "aucun" else ""))
    return " ; ".join(b for b in m if b.strip())


def ecarter_intrus(obs, journal=print):
    """Dernier filet : une source dont les images contredisent TOUTES les autres sur le moment ET le lieu (nuit / jour,
    autoroute / ville…) montre sans doute un autre événement : ses observations sont retirées."""
    sources_ = sorted({o.get("source") for o in obs})
    if len(sources_) < 3:
        return obs
    garde = []
    for src in sources_:
        siennes = [o for o in obs if o.get("source") == src]
        autres = [o for o in obs if o.get("source") != src]
        contre = 0
        for cle in ("moment", "lieu"):
            a, b = _majorite([o.get(cle) for o in siennes], 1), _majorite([o.get(cle) for o in autres])
            contre += bool(a and b and a != b)
        if contre == 2:
            journal(f"  👁️ {src} écartée : ses images contredisent les autres sources (autre moment ET autre lieu)")
        else:
            garde += siennes
    return garde


def inspirer(recons, sujet, journal=print):
    """Analyse PLAN PAR PLAN des reconstitutions 3D d'autres rédactions (24 images chacune, dans l'ordre)."""
    taches, cles = [], []
    for src, vues in recons:
        for k in range(0, len(vues), 5):
            paquet = vues[k:k + 5]
            cles.append(src)
            taches.append(lambda src=src, k=k, paquet=paquet, n=len(vues): _voir(
                CONSIGNE_INSPIRATION, f"ÉVÉNEMENT : {sujet.get('titre', '')} — images {k + 1} à {k + len(paquet)} sur {n} de la "
                f"reconstitution de {src}", paquet, journal))
    plans = []
    for src, d in zip(cles, _en_parallele(taches, journal)):
        for r in (d.get("images") if isinstance(d, dict) else None) or []:
            if isinstance(r, dict) and r.get("montre"):
                plans.append(dict(r, source=src))
    if not plans:
        return {}
    fusion = []                                             # plans qui se suivent avec la même vue et le même contenu = un plan
    for p in plans:
        if fusion and fusion[-1]["vue"] == p.get("vue") and fusion[-1]["montre"] == p.get("montre"):
            continue
        fusion.append(dict(vue=p.get("vue"), montre=str(p.get("montre"))[:120], etiquette=p.get("etiquette"),
                           effet=p.get("effet"), source=p["source"],
                           objets=[o for o in p.get("objets") or [] if isinstance(o, dict) and o.get("type")][:6]))
    vues = {}
    for p in fusion:
        vues[p["vue"]] = vues.get(p["vue"], 0) + 1
    return dict(sources=sorted({p["source"] for p in fusion}), plans=fusion[:30], vues=vues,
                etiquettes=list(dict.fromkeys(p["etiquette"] for p in fusion if p.get("etiquette")))[:8])


def resume_inspiration(ins):
    if not ins or not ins.get("plans"):
        return ""
    lignes = []
    for i, p in enumerate(ins["plans"][:20], start=1):
        obj = ", ".join(" ".join(filter(None, [o.get("type"), (o.get("position") or "").replace("_", " "), o.get("action")]))
                        for o in p.get("objets") or [])
        lignes.append(f"{i}. vue {p.get('vue')} : {p['montre']}" + (f" [{obj}]" if obj else "") + (f" (effet : {p['effet']})" if p.get("effet") else ""))
    return "\n".join(lignes)


def observer(sujet, articles, dossier, journal=print, script=None):
    """Rassemble (événement PRÉCIS vérifié), regarde, écarte les intrus, fusionne ; analyse les reconstitutions 3D d'autres
    rédactions. Renvoie la fiche visuelle ({} si rien d'exploitable), avec `inspiration` si une reconstitution a été vue."""
    import time
    debut = time.time()
    _ETAT.update(fin=debut + BUDGET_S, rates=0)
    try:
        return _observer(sujet, articles, dossier, journal, script)
    finally:
        journal(f"  👁️ témoins visuels faits en {(time.time() - debut) / 60:.1f} min")
        _ETAT.update(fin=None, rates=0)


def _observer(sujet, articles, dossier, journal, script):
    imgs, recons = rassembler(sujet, articles, os.path.join(dossier, "temoins"), journal, script=script)
    v = {}
    if imgs:
        v = fusionner(ecarter_intrus(regarder(imgs, sujet, journal), journal))
        r = resume(v)
        journal(f"  👁️ ce que montrent les vidéos et photos ({v['images']} images de l'événement) : {r or 'rien de sûr'}")
        if not r:
            v = {}
    if recons:
        ins = inspirer(recons, sujet, journal)
        if ins:
            v = v or dict(images=0, sources=0)
            v["inspiration"] = ins
            journal(f"  🎬 reconstitution(s) 3D de {', '.join(ins['sources'])} analysée(s) : {len(ins['plans'])} plans, vues "
                    + ", ".join(f"{k} ×{n}" for k, n in sorted(ins["vues"].items(), key=lambda x: -x[1])))
    return v


def texte_pour_ia(v):
    """Pseudo-article donné aux IA qui extraient les faits et écrivent le scénario 3D (jamais pour écrire le texte dit)."""
    r = resume(v)
    if not r:
        return None
    return dict(titre="CE QUE MONTRENT LES VIDÉOS ET PHOTOS DE L'ÉVÉNEMENT (référence visuelle pour la reconstitution)",
                texte=f"Vu sur {v['images']} images de {v['sources']} source(s) : {r}. Reconstitue la scène avec CES détails "
                      "(moment, route, voies, terre-plein, immeubles, véhicules : nombre, couleur, état, côté des dégâts, position "
                      "sur la route ; feu, fumée et son sens, flaque, débris, foule, travail des secours, ce qu'on voit avant / "
                      "pendant / après). Ce qui n'est pas vu reste simple ; aucun événement ajouté.",
                media="Témoins visuels", lien="")


def inspiration_pour_ia(v):
    """Pseudo-article : la reconstitution d'une autre rédaction, plan par plan, comme MODÈLE de mise en scène."""
    r = resume_inspiration((v or {}).get("inspiration"))
    if not r:
        return None
    return dict(titre="RECONSTITUTION 3D DE CET ÉVÉNEMENT PAR UNE AUTRE RÉDACTION (modèle de mise en scène)",
                texte="Une autre rédaction a reconstitué cet événement en 3D, plan par plan :\n" + r + "\nRefais la MÊME mise en place "
                      "(positions des véhicules, trajectoires, ordre des plans, angles quand ils existent chez nous : large, côté, "
                      "face, dessus, suivi, maquette) avec nos modèles, sans copier leurs graphismes ni leurs textes, et sans "
                      "ajouter un événement que notre texte ne raconte pas.",
                media="Inspiration (reconstitution d'une autre rédaction)", lien="")


def appliquer(script, journal=print):
    """Pose les détails VUS dans la scène 3D (jamais un événement). Renvoie la liste des réglages posés."""
    v = script.get("_visuel") or {}
    if not v:
        return []
    faits = []
    for sc in (script.get("animation") or {}).get("scenes") or []:
        if sc.get("type") != "3d":
            continue
        if v.get("moment") in ("jour", "soir", "nuit") and sc.get("moment") != v["moment"] and not sc.get("_moment_dit"):
            sc["moment"] = v["moment"]; faits.append(f"moment : {v['moment']}")
        if v.get("meteo") == "pluie" and not sc.get("pluie"):
            sc["pluie"] = True; faits.append("pluie")
        if v.get("meteo") == "brouillard":
            sc["brouillard"] = 160; faits.append("brouillard")
        if sc.get("decor") in ("autoroute", "route", "ville"):
            if v.get("voies") and 2 <= int(v["voies"]) <= 10 and sc.get("voies") != int(v["voies"]):
                sc["voies"] = int(v["voies"]); faits.append(f"{v['voies']} voies")
            if v.get("terre_plein") is not None and sc.get("decor") == "autoroute":
                sc["terre_plein"] = bool(v["terre_plein"])
            if v.get("batiments") and sc.get("decor") != "ville":
                sc["batiments"] = True; faits.append("immeubles autour")
        if v.get("fumee") == "noire_epaisse" and not sc.get("fumee_dense"):
            sc["fumee_dense"] = True; faits.append("fumée noire épaisse")
        for o in sc.get("objets") or []:
            x = (v.get("vehicules") or {}).get(o.get("type"))
            if x and x.get("couleur") in COULEURS and not o.get("couleur") and not str(o.get("id")).startswith(("bouchon", "circulation")):
                o["couleur"] = COULEURS[x["couleur"]]; faits.append(f"{o['id']} {x['couleur']}")
    faits = list(dict.fromkeys(faits))
    if faits:
        journal("  👁️ reconstitution d'après les vidéos et photos : " + ", ".join(faits))
    return faits


def confirme(v, cle):
    """Un fait de la fiche (coherence.contrat) est-il VU sur les images ? (feu, renverse, choc, percute:<type>, explosion)"""
    if not v:
        return False
    etats = {e for x in (v.get("vehicules") or {}).values() for e in x.get("etats") or []}
    if cle == "feu":
        return v.get("feu") in ("petit", "grand") or bool(etats & {"en_feu", "calcine"})
    if cle == "renverse":
        return "renverse" in etats
    if cle == "choc":
        return "ecrase" in etats
    if cle.startswith("percute:"):
        return cle.split(":")[1] in (v.get("vehicules") or {})
    return False
