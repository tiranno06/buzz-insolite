"""Copie ENTIÈRE des bibliothèques de dessins libres (13/12, l'auteur : « télécharge entièrement et complètement toutes
ces bibliothèques de dessins libres gratuites et tout ce qui va avec »).

Lancé par .github/workflows/dessins.yml (à la main, puis chaque mois) : chaque bibliothèque est téléchargée EN ENTIER
depuis sa source officielle (dépôt GitHub, archive publiée, registre npm…), rangée dans un fichier par bibliothèque, puis
déposée dans la Release « dessins » du dépôt avec catalogue.json (licence, crédit à écrire, source, taille, date).

Règles : seulement des licences qui PERMETTENT l'usage commercial (CC0, domaine public, MIT, Apache, ISC, OFL, BSD,
CC BY, CC BY-SA). Jamais : non commercial (NC), sans licence, « pas de téléchargement automatique » (unDraw), revente de
packs interdite (LottieFiles, SVG Repo), payant. Simples téléchargements, nom de robot clair, jamais de contournement.
Étude des licences : reports/ « Motion design des cartes historiques » (recherche du 13/12).
"""
import datetime
import json
import os
import shutil
import sys
import time
import urllib.parse
import urllib.request
import zipfile

UA = {"User-Agent": "curieuse-terre-robot/1.0 (copie de bibliotheques libres)"}

# Licences d'Iconify gardées (usage commercial permis). GPL, NC, licences maison : écartées.
LICENCES_OK = {"MIT", "Apache-2.0", "ISC", "CC0-1.0", "CC-BY-4.0", "CC-BY-3.0", "CC-BY-SA-4.0", "CC-BY-SA-3.0",
               "OFL-1.1", "Unlicense", "BSD-2-Clause", "BSD-3-Clause", "0BSD", "MPL-2.0"}

# (nom, licence, crédit à écrire dans la description si la licence le demande, adresse(s), ce que c'est)
BIBLIOTHEQUES = [
    ("game-icons", "CC BY 3.0 (quelques dessins CC0)", "Icônes : game-icons.net (CC BY 3.0)",
     ["https://game-icons.net/archives/svg/zip/000000/transparent/game-icons.net.svg.zip",
      "https://github.com/game-icons/icons/archive/refs/heads/master.zip"],
     "4 133 silhouettes : catapultes, trébuchets, galères, drakkars, cavaliers, couronnes, trônes, casques, tentes…"),
    ("fluent-emoji", "MIT", "", ["https://github.com/microsoft/fluentui-emoji/archive/refs/heads/main.zip"],
     "Tous les Fluent Emoji de Microsoft : 3D, couleur, plats, contrastés (SVG et PNG)"),
    ("noto-emoji", "Apache 2.0 (images) / OFL (police)", "", ["https://github.com/googlefonts/noto-emoji/archive/refs/heads/main.zip"],
     "Tous les emojis Noto de Google (SVG, PNG)"),
    ("twemoji", "CC BY 4.0 (images) / MIT (code)", "Emojis : Twemoji (CC BY 4.0)",
     ["https://github.com/jdecked/twemoji/archive/refs/heads/main.zip"], "Twemoji (suite maintenue par jdecked)"),
    ("openmoji", "CC BY-SA 4.0", "Emojis : OpenMoji (CC BY-SA 4.0)",
     ["https://github.com/hfg-gmuend/openmoji/releases/latest/download/openmoji-svg-color.zip",
      "https://github.com/hfg-gmuend/openmoji/releases/latest/download/openmoji-618x618-color.zip"],
     "OpenMoji en SVG et en grandes images PNG"),
    ("milsymbol", "MIT", "", ["npm:milsymbol"], "Symboles militaires OTAN (infanterie, cavalerie, artillerie…) dessinés par du code"),
    ("dicebear-cc0", "CC0", "", ["npm:@dicebear/open-peeps", "npm:@dicebear/notionists", "npm:@dicebear/lorelei",
                                 "npm:@dicebear/thumbs", "npm:@dicebear/shapes"],
     "Personnages dessinés en morceaux (Open Peeps de Pablo Stanley et autres styles CC0)"),
    ("flag-icons", "MIT", "", ["https://github.com/lipis/flag-icons/archive/refs/heads/main.zip"], "Drapeaux de tous les pays (SVG)"),
    ("maki-temaki", "CC0", "", ["https://github.com/mapbox/maki/archive/refs/heads/main.zip",
                                "https://github.com/ideditor/temaki/archive/refs/heads/main.zip"], "Symboles de carte (Maki, Temaki)"),
    ("kenney-opengameart", "CC0", "", [
        "https://opengameart.org/sites/default/files/kenney_medievalRTSpack.zip",
        "https://opengameart.org/sites/default/files/kenney_piratepack.zip",
        "https://opengameart.org/sites/default/files/kenney_particlePack.zip",
        "https://opengameart.org/sites/default/files/kenney_tinybattle.zip",
        "https://opengameart.org/sites/default/files/kenney_mappack.zip",
        "https://opengameart.org/sites/default/files/kenney_cartographypack.zip",
        "https://opengameart.org/sites/default/files/kenney_flagpack.zip",
        "https://opengameart.org/sites/default/files/kenney_boardgameicons.zip",
        "https://opengameart.org/sites/default/files/kenney_animalpack.zip",
        "https://opengameart.org/sites/default/files/kenney_sketchtown.zip"],
     "Packs 2D de Kenney copiés sur OpenGameArt (stratégie médiévale, pirates, particules, cartes, drapeaux…). "
     "kenney.nl n'est pas lu : son téléchargement passe par un script et la page demande à ne pas être aspirée."),
    ("polices-histoire", "OFL 1.1", "", ["gfonts:cinzel", "gfonts:cinzeldecorative", "gfonts:imfelldwpica", "gfonts:imfellenglish",
                                         "gfonts:ebgaramond", "gfonts:uncialantiqua", "gfonts:medievalsharp", "gfonts:pirataone",
                                         "gfonts:unifrakturmaguntia", "gfonts:almendra", "gfonts:grenze", "gfonts:alegreyasc"],
     "Polices pour titres et cartes d'histoire (Google Fonts, OFL)"),
]


def lire(url, essais=3, delai=5):
    for k in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
                return r.read()
        except Exception as e:
            derniere = e
            time.sleep(delai * (k + 1))
    raise derniere


def npm(nom):
    meta = json.loads(lire(f"https://registry.npmjs.org/{urllib.parse.quote(nom, safe='@')}"))
    ver = meta["dist-tags"]["latest"]
    return meta["versions"][ver]["dist"]["tarball"], ver, meta["versions"][ver].get("license", "")


def gfonts(nom):
    """Tous les fichiers d'une police du dépôt google/fonts (dossier ofl/<nom>)."""
    lst = json.loads(lire(f"https://api.github.com/repos/google/fonts/contents/ofl/{nom}"))
    return [(x["name"], x["download_url"]) for x in lst if x.get("type") == "file"]


def iconify(dossier, journal):
    """Chaque jeu d'icônes d'Iconify dont la licence permet l'usage commercial (près de 300 jeux)."""
    base = "https://raw.githubusercontent.com/iconify/icon-sets/master"
    coll = json.loads(lire(f"{base}/collections.json"))
    gardes, ecartes = {}, {}
    os.makedirs(dossier, exist_ok=True)
    for prefixe, info in sorted(coll.items()):
        lic = (info.get("license") or {}).get("spdx") or ""
        if lic not in LICENCES_OK:
            ecartes[prefixe] = lic or "licence inconnue"
            continue
        try:
            with open(os.path.join(dossier, f"{prefixe}.json"), "wb") as f:
                f.write(lire(f"{base}/json/{prefixe}.json"))
            gardes[prefixe] = dict(nom=info.get("name"), licence=lic, auteur=(info.get("author") or {}).get("name"),
                                   icones=info.get("total"))
        except Exception as e:
            journal(f"  ⚠️ iconify {prefixe} : {e}")
        time.sleep(0.3)
    json.dump(dict(gardes=gardes, ecartes=ecartes), open(os.path.join(dossier, "_licences.json"), "w"), ensure_ascii=False, indent=1)
    journal(f"  Iconify : {len(gardes)} jeux gardés ({sum(g['icones'] or 0 for g in gardes.values())} icônes), "
            f"{len(ecartes)} écartés (licence non commerciale, GPL ou inconnue)")
    return gardes, ecartes


def noto_animes(dossier, journal):
    """Les emojis ANIMÉS de Google (Lottie, CC BY 4.0) : un fichier par emoji."""
    os.makedirs(dossier, exist_ok=True)
    api = json.loads(lire("https://googlefonts.github.io/noto-emoji-animation/data/api.json"))
    liste = api.get("icons") or []
    n = 0
    for ic in liste:
        cp = ic.get("codepoint")
        if not cp:
            continue
        try:
            with open(os.path.join(dossier, f"{cp}.json"), "wb") as f:
                f.write(lire(f"https://fonts.gstatic.com/s/e/notoemoji/latest/{cp}/lottie.json", essais=2, delai=2))
            n += 1
        except Exception as e:
            journal(f"  ⚠️ noto animé {cp} : {e}")
        time.sleep(0.15)
    json.dump(liste, open(os.path.join(dossier, "_liste.json"), "w"), ensure_ascii=False)
    journal(f"  Noto animés : {n} animations Lottie")
    return n


def zipper(dossier, sortie):
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for racine, _, fichiers in os.walk(dossier):
            for f in fichiers:
                p = os.path.join(racine, f)
                z.write(p, os.path.relpath(p, dossier))


def main(sortie="/tmp/dessins", seulement=None):
    os.makedirs(sortie, exist_ok=True)
    travail = os.path.join(sortie, "_travail")
    journal = lambda m: print(m, flush=True)
    catalogue = dict(date=datetime.date.today().isoformat(), bibliotheques=[], refus=[])
    for nom, licence, credit, adresses, quoi in BIBLIOTHEQUES:
        if seulement and nom not in seulement:
            continue
        journal(f"📥 {nom} ({licence})")
        d = os.path.join(travail, nom)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        sources, manque = [], []
        for a in adresses:
            try:
                if a.startswith("npm:"):
                    url, ver, lic = npm(a[4:])
                    fic = f"{a[4:].replace('/', '_').lstrip('@')}-{ver}.tgz"
                    open(os.path.join(d, fic), "wb").write(lire(url))
                    sources.append(dict(adresse=url, licence_npm=lic))
                elif a.startswith("gfonts:"):
                    for fn, url in gfonts(a[7:]):
                        os.makedirs(os.path.join(d, a[7:]), exist_ok=True)
                        open(os.path.join(d, a[7:], fn), "wb").write(lire(url))
                    sources.append(dict(adresse=f"https://github.com/google/fonts/tree/main/ofl/{a[7:]}"))
                else:
                    fic = os.path.basename(urllib.parse.urlparse(a).path) or "fichier"
                    if fic in ("main.zip", "master.zip"):
                        fic = a.split("/")[4] + ".zip"
                    open(os.path.join(d, fic), "wb").write(lire(a))
                    sources.append(dict(adresse=a))
            except Exception as e:
                manque.append(dict(adresse=a, erreur=str(e)[:200]))
                journal(f"  ⚠️ {a} : {e}")
        if not sources:
            catalogue["refus"].append(dict(nom=nom, raisons=manque))
            continue
        archive = os.path.join(sortie, f"{nom}.zip")
        zipper(d, archive)
        taille = os.path.getsize(archive)
        catalogue["bibliotheques"].append(dict(nom=nom, licence=licence, credit=credit, contenu=quoi, sources=sources,
                                               manquants=manque, fichier=f"{nom}.zip", taille_mo=round(taille / 1e6, 1)))
        journal(f"  ✅ {nom}.zip : {taille / 1e6:.1f} Mo")
        shutil.rmtree(d, ignore_errors=True)
    # Iconify (tous les jeux libres) et emojis animés de Google
    for nom, licence, credit, quoi, f in (
            ("iconify-libres", "selon chaque jeu (_licences.json) : MIT, Apache, ISC, CC0, CC BY, CC BY-SA, OFL…",
             "selon le jeu utilisé (_licences.json)", "Tous les jeux d'icônes d'Iconify à licence commerciale", iconify),
            ("noto-emoji-animes", "CC BY 4.0", "Emojis animés : Noto Emoji Animation de Google (CC BY 4.0)",
             "Les emojis animés de Google en Lottie", noto_animes)):
        if seulement and nom not in seulement:
            continue
        journal(f"📥 {nom}")
        d = os.path.join(travail, nom)
        shutil.rmtree(d, ignore_errors=True)
        try:
            info = f(d, journal)
        except Exception as e:
            catalogue["refus"].append(dict(nom=nom, raisons=[str(e)[:200]]))
            journal(f"  ⚠️ {nom} : {e}")
            continue
        archive = os.path.join(sortie, f"{nom}.zip")
        zipper(d, archive)
        catalogue["bibliotheques"].append(dict(nom=nom, licence=licence, credit=credit, contenu=quoi, fichier=f"{nom}.zip",
                                               taille_mo=round(os.path.getsize(archive) / 1e6, 1),
                                               ecartes=(info[1] if isinstance(info, tuple) else None)))
        shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(travail, ignore_errors=True)
    catalogue["exclues"] = {
        "unDraw": "interdit la distribution en packs et le téléchargement automatique",
        "LottieFiles": "interdit de rassembler les animations",
        "SVG Repo": "pas de redistribution telle quelle, licence image par image",
        "Armoria (meubles WappenWiki)": "CC BY-NC (non commercial)",
        "Kenney sur kenney.nl": "téléchargement par script et page « noai » : seulement les copies OpenGameArt",
        "Openclipart (archive complète)": "serveur muet au 13/12",
    }
    json.dump(catalogue, open(os.path.join(sortie, "catalogue.json"), "w"), ensure_ascii=False, indent=1)
    journal(f"📚 {len(catalogue['bibliotheques'])} bibliothèques, {len(catalogue['refus'])} introuvables, "
            f"{sum(b['taille_mo'] for b in catalogue['bibliotheques']):.0f} Mo en tout")
    return catalogue


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/dessins", set(sys.argv[2:]) or None)
