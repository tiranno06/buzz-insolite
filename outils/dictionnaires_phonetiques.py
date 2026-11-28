"""Fabrique les DICTIONNAIRES PHONÉTIQUES COMPLETS (28/11, demande de l'auteur : « les dictionnaires de phonétique entiers et
complets »).

Source : le Wiktionnaire FRANÇAIS en entier (fr.wiktionary.org, CC BY-SA 4.0), extrait par Wiktextract (kaikki.org,
https://kaikki.org/frwiktionary/), environ 4 millions de pages, toutes langues : chaque mot avec sa prononciation en alphabet
phonétique, noms propres compris (« Caire » \\kɛʁ\\, « Shenzhen », « Kharkiv »…).
Lu en continu (le fichier de 737 Mo n'est jamais gardé) ; on garde : mot, langue, prononciation.

    python outils/dictionnaires_phonetiques.py SORTIE_DOSSIER [fichier.jsonl.gz ou adresse]

Écrit SORTIE/phon_<langue>.tsv.gz (mot \\t prononciation) pour chaque langue, + SORTIE/resume.json.
Lancé chaque mois par .github/workflows/dictionnaires.yml, qui dépose les fichiers dans la Release « dictionnaires ».
"""
import gzip
import json
import os
import sys
import urllib.request

ADRESSE = "https://kaikki.org/frwiktionary/raw-wiktextract-data.jsonl.gz"


def lignes(source):
    if source.startswith("http"):
        r = urllib.request.urlopen(urllib.request.Request(source, headers={"User-Agent": "buzz-insolite"}), timeout=120)
        return gzip.GzipFile(fileobj=r)
    return gzip.open(source, "rb")


def main():
    sortie = sys.argv[1]
    source = sys.argv[2] if len(sys.argv) > 2 else ADRESSE
    os.makedirs(sortie, exist_ok=True)
    dico = {}                                            # langue → {mot: prononciation}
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
        for s in e.get("sounds") or []:
            ipa = (s.get("ipa") or "").strip().strip("\\/[]").strip()
            if ipa and len(ipa) < 120:
                dico.setdefault(langue, {}).setdefault(mot, ipa)
                break
        if n % 500000 == 0:
            print(f"{n} pages lues, {sum(len(v) for v in dico.values())} prononciations", flush=True)
    resume = {}
    for langue, mots in dico.items():
        if len(mots) < 50:
            continue
        with gzip.open(os.path.join(sortie, f"phon_{langue}.tsv.gz"), "wt", encoding="utf-8") as f:
            for m in sorted(mots):
                f.write(f"{m}\t{mots[m]}\n")
        resume[langue] = len(mots)
    json.dump({"source": "Wiktionnaire français (CC BY-SA 4.0) via kaikki.org", "pages": n, "langues": resume},
              open(os.path.join(sortie, "resume.json"), "w"), ensure_ascii=False, indent=1)
    print(f"FINI : {n} pages, {len(resume)} langues, {sum(resume.values())} prononciations")


if __name__ == "__main__":
    main()
