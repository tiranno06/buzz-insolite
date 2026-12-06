"""Fabrique les DICTIONNAIRES PHONÉTIQUES COMPLETS (28/11, demande de l'auteur : « les dictionnaires de phonétique entiers et
complets »).

Source : le Wiktionnaire FRANÇAIS en entier (fr.wiktionary.org, CC BY-SA 4.0), extrait par Wiktextract (kaikki.org,
https://kaikki.org/frwiktionary/), environ 4 millions de pages, toutes langues : chaque mot avec sa prononciation en alphabet
phonétique, noms propres compris (« Caire » \\kɛʁ\\, « Shenzhen », « Kharkiv »…).
Lu en continu (le fichier de 737 Mo n'est jamais gardé) ; on garde : mot, langue, prononciation.

    python outils/dictionnaires_phonetiques.py SORTIE_DOSSIER [fichier(s) .jsonl.gz ou adresse(s)]

Écrit SORTIE/phon_<langue>.tsv.gz (mot \\t prononciation) pour chaque langue, SORTIE/noms_monde.tsv.gz (nom en lettres
latines sans accents \\t langue \\t prononciation : noms propres et écritures latines officielles de toutes les langues)
+ SORTIE/resume.json.
Lancé chaque mois par .github/workflows/dictionnaires.yml, qui dépose les fichiers dans la Release « dictionnaires ».
"""
import gzip
import json
import os
import sys
import unicodedata
import urllib.request

ADRESSE = "https://kaikki.org/frwiktionary/raw-wiktextract-data.jsonl.gz"
# (06/12, l'auteur : « un paquet complet d'absolument tout, pour tout ce qui est phonétique de tous les mots et noms ») :
# le Wiktionnaire ANGLAIS entier en plus (CC BY-SA 4.0, ~10 millions de pages, ~4 000 langues) : il donne aussi l'écriture en
# LETTRES LATINES des mots écrits en chinois, japonais, coréen, russe, arabe, hindi, grec, géorgien… avec leur prononciation.
ADRESSE_EN = "https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz"
SOURCES = [ADRESSE, ADRESSE_EN]                          # le français d'abord : il passe avant l'anglais


def lignes(source):
    if source.startswith("http"):
        r = urllib.request.urlopen(urllib.request.Request(source, headers={"User-Agent": "buzz-insolite"}), timeout=120)
        return gzip.GzipFile(fileobj=r)
    return gzip.open(source, "rb") if source.endswith(".gz") else open(source, "rb")


def plat(t):
    """Clé de recherche d'un nom en lettres latines : minuscules, sans accents (« Wałęsa » → « walesa »)."""
    t = unicodedata.normalize("NFD", t.replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("đ", "d"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower()


def latin(t):
    return bool(t) and all(c.isspace() or c in "-'’." or ("LATIN" in unicodedata.name(c, "") and c.isalpha()) for c in t)


def prononciation(e):
    for s in e.get("sounds") or []:
        ipa = (s.get("ipa") or "").strip().strip("\\/[]").strip()
        if ipa and len(ipa) < 120:
            return ipa
    return ""


def lire(source, dico, noms, journal=print):
    """Ajoute les prononciations d'une source (sans remplacer celles déjà trouvées)."""
    n = 0
    for ligne in lignes(source):
        n += 1
        try:
            e = json.loads(ligne)
        except Exception:
            continue
        mot, langue = e.get("word"), e.get("lang_code")
        if not mot or not langue or len(mot) > 60:
            continue
        ipa = prononciation(e)
        if not ipa:
            continue
        dico.setdefault(langue, {}).setdefault(mot, ipa)
        # l'anglais a déjà CMUdict ; le chinois mandarin a ses tables complètes (robot/romanisations.py, pinyin officiel)
        nom = (e.get("pos") == "name" or mot[:1].isupper()) and langue not in ("en", "zh", "cmn", "yue")
        # NOMS du monde en lettres latines : le nom lui-même (« Wałęsa », « Erdoğan »), ou son écriture latine officielle
        # (pinyin, romaji, translittération du russe, de l'arabe…) quand il est écrit dans une autre écriture
        if nom and latin(mot):
            noms.setdefault(plat(mot), (langue, ipa))
        if nom:
            for f in e.get("forms") or []:
                r = (f.get("form") or "").strip()
                if "romanization" in (f.get("tags") or []) and latin(r) and len(r) < 40 and r.count(" ") <= mot.count(" "):
                    noms.setdefault(plat(r), (langue, ipa))
        if n % 500000 == 0:
            journal(f"{source.rsplit('/', 2)[-2]} : {n} pages lues, {sum(len(v) for v in dico.values())} prononciations, "
                    f"{len(noms)} noms du monde")
    return n


def main():
    sortie = sys.argv[1]
    sources = sys.argv[2:] or SOURCES
    os.makedirs(sortie, exist_ok=True)
    dico, noms, pages = {}, {}, {}                       # langue → {mot: prononciation} ; clé latine → (langue, prononciation)
    for src in sources:
        pages[src] = lire(src, dico, noms)
    resume = {}
    # une Release GitHub garde 1 000 fichiers au plus : les 900 langues les mieux fournies (les autres restent dans noms_monde)
    gardees = sorted((lg for lg in dico if len(dico[lg]) >= 50), key=lambda lg: -len(dico[lg]))[:900]
    for langue in gardees:
        mots = dico[langue]
        with gzip.open(os.path.join(sortie, f"phon_{langue}.tsv.gz"), "wt", encoding="utf-8") as f:
            for m in sorted(mots):
                f.write(f"{m}\t{mots[m]}\n")
        resume[langue] = len(mots)
    with gzip.open(os.path.join(sortie, "noms_monde.tsv.gz"), "wt", encoding="utf-8") as f:
        for k in sorted(noms):
            f.write(f"{k}\t{noms[k][0]}\t{noms[k][1]}\n")
    json.dump({"source": "Wiktionnaire français et Wiktionnaire anglais (CC BY-SA 4.0) via kaikki.org", "pages": pages,
               "langues": resume, "noms_monde": len(noms)},
              open(os.path.join(sortie, "resume.json"), "w"), ensure_ascii=False, indent=1)
    print(f"FINI : {sum(pages.values())} pages, {len(resume)} langues, {sum(resume.values())} prononciations, "
          f"{len(noms)} noms du monde")


if __name__ == "__main__":
    main()
