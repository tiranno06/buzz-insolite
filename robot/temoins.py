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
VIDEOS_MAXI = 5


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


def rassembler(sujet, articles, dossier, journal=print):
    """[(source, chemin_image)] : images des vidéos TikTok de l'événement, des vidéos des articles, et photos de presse."""
    from . import citations, sources
    os.makedirs(dossier, exist_ok=True)
    imgs, n_videos = [], 0
    try:                                                    # 1. vidéos des médias sur TikTok
        for k, v in enumerate(citations.videos_du_meme_evenement(sujet, journal, maxi=VIDEOS_MAXI)):
            f = os.path.join(dossier, f"tiktok-{k}.mp4")
            try:
                citations.telecharger(v["url"], f, essais=2)
                vues = _images_de_video(f, dossier, f"tiktok-{k}")
                if vues:
                    n_videos += 1
                    imgs += [(f"vidéo @{v.get('compte')}", c) for c in vues]
            except Exception as e:
                journal(f"  vidéo @{v.get('compte')} illisible ({str(e)[:60]})")
            finally:
                if os.path.exists(f):
                    os.remove(f)
    except Exception as e:
        journal(f"  vidéos TikTok de l'événement indisponibles ({str(e)[:60]})")
    for k, a in enumerate(articles or []):                  # 2. vidéos intégrées aux articles (début seulement)
        lien = a.get("lien") or ""
        if not lien.startswith("http") or "news.google.com" in lien or n_videos >= VIDEOS_MAXI + 3:
            continue
        try:
            page = sources._ouvrir(lien, timeout=20).decode("utf-8", "ignore")
        except Exception:
            continue
        for j, u in enumerate(videos_de_page(page, lien, maxi=2)):
            f = os.path.join(dossier, f"article-{k}-{j}.mp4")
            try:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", "60", "-i", u, "-c", "copy", f], capture_output=True, timeout=120)
                vues = _images_de_video(f, dossier, f"article-{k}-{j}") if os.path.exists(f) else []
                if vues:
                    n_videos += 1
                    imgs += [(f"vidéo de l'article ({a.get('media') or 'presse'})", c) for c in vues]
            except Exception:
                pass
            finally:
                if os.path.exists(f):
                    os.remove(f)
    try:                                                    # 3. photos des articles (déjà triées par l'IA)
        for m in citations.photos_presse(articles or [], sujet, dossier, journal, maxi=6):
            imgs.append((f"photo ({m.get('compte')})", m["chemin"]))
    except Exception as e:
        journal(f"  photos de presse indisponibles ({str(e)[:60]})")
    journal(f"  👁️ témoins visuels : {n_videos} vidéo(s) et {sum(1 for s, _ in imgs if s.startswith('photo'))} photo(s) "
            f"de l'événement ({len(imgs)} images à regarder)")
    return imgs


# ---------------------------------------------------------------------------------------------- regarder et fusionner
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
    obs, ratees = [], 0
    for k in range(0, len(choisies), 5):
        paquet = choisies[k:k + 5]
        try:
            d, _ = ia.regarder_json(CONSIGNE, f"ÉVÉNEMENT : {sujet.get('titre', '')} — {sujet.get('resume', '')}\n"
                                    + "\n".join(f"Image {j + 1} : {src}" for j, (src, _) in enumerate(paquet)),
                                    [c for _, c in paquet], journal=journal)
        except Exception as e:
            ratees += 1
            journal(f"  témoins visuels : paquet {k // 5 + 1} non regardé ({str(e)[:60]})")
            if ratees >= 3:
                break
            continue
        for r in (d.get("images") if isinstance(d, dict) else None) or []:
            try:
                i = int(r.get("n")) - 1
            except (TypeError, ValueError):
                continue
            if 0 <= i < len(paquet) and r.get("evenement") is not False:
                obs.append(dict(r, source=paquet[i][0]))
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


def observer(sujet, articles, dossier, journal=print):
    """Rassemble, regarde et fusionne. Renvoie la fiche visuelle ({} si rien d'exploitable)."""
    imgs = rassembler(sujet, articles, os.path.join(dossier, "temoins"), journal)
    if not imgs:
        return {}
    v = fusionner(regarder(imgs, sujet, journal))
    r = resume(v)
    journal(f"  👁️ ce que montrent les vidéos et photos ({v['images']} images de l'événement) : {r or 'rien de sûr'}")
    return v if r else {}


# --------------------------------------------------------------------------------------------------------- l'emploi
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
