"""(22/12) Lance TOUS les tests en parallèle, une copie du dépôt par processus : certains tests écrivent dans docs/ et sortie/, ils
se gêneraient dans le même dossier. Usage : python outils/tests_rapides.py [nombre de processus]
Rien n'est écrit dans le dossier d'origine. Fin en erreur si un test échoue OU si un test n'a pas été lancé."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPS = os.path.expanduser("~/.cache/buzz-tests-temps.json")      # durée de chaque classe au passage d'avant (pour bien répartir)
LOURDS = ("robot/rendu/node_modules",)                            # jamais modifiés par les tests : lien au lieu d'une copie


def classes():
    sys.path.insert(0, RACINE)
    os.chdir(RACINE)
    out = {}

    def voir(suite):
        for t in suite:
            if isinstance(t, unittest.TestSuite):
                voir(t)
            else:
                nom = f"{type(t).__module__}.{type(t).__qualname__}"
                out[nom] = out.get(nom, 0) + t.countTestCases()
    voir(unittest.defaultTestLoader.discover("tests", top_level_dir=None))
    return out


def copier(dest):
    def ignorer(dossier, noms):
        rel = os.path.relpath(dossier, RACINE)
        return [n for n in noms if n in (".git", "__pycache__", "sortie") or os.path.normpath(os.path.join(rel, n)) in LOURDS]
    shutil.copytree(RACINE, dest, ignore=ignorer, symlinks=True)
    for l in LOURDS:
        if os.path.isdir(os.path.join(RACINE, l)):
            os.symlink(os.path.join(RACINE, l), os.path.join(dest, l))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else max(2, os.cpu_count() or 2)
    noms = classes()
    try:
        temps = json.load(open(TEMPS))
    except Exception:
        temps = {}
    file = sorted(noms, key=lambda c: -temps.get(c, 1.0))
    debut, ok, vus = time.time(), True, 0
    base = tempfile.mkdtemp(prefix="buzz-tests-")
    try:
        libres = []
        for i in range(n):
            copier(os.path.join(base, str(i)))
            libres.append(i)
        en_cours = {}
        while file or en_cours:
            while file and libres:
                i, c = libres.pop(), file.pop(0)
                sortie = open(os.path.join(base, f"{i}.log"), "w+")
                module = c if c.startswith("tests.") else "tests." + c
                p = subprocess.Popen([sys.executable, "-m", "unittest", module], cwd=os.path.join(base, str(i)),
                                     stdout=sortie, stderr=subprocess.STDOUT)
                en_cours[p] = (i, c, sortie, time.time())
            for p in [p for p in en_cours if p.poll() is not None]:
                i, c, sortie, t0 = en_cours.pop(p)
                sortie.seek(0)
                texte = sortie.read()
                sortie.close()
                temps[c] = round(time.time() - t0, 2)
                m = re.search(r"^Ran (\d+) test", texte, re.M)
                faits = int(m.group(1)) if m else 0
                vus += faits
                if p.returncode or faits != noms[c]:
                    ok = False
                    print(f"❌ {c} ({faits}/{noms[c]} lancés)\n{texte[-3500:]}", flush=True)
                libres.append(i)
            time.sleep(0.02)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    os.makedirs(os.path.dirname(TEMPS), exist_ok=True)
    json.dump(temps, open(TEMPS, "w"))
    total = sum(noms.values())
    print(f"{'✅' if ok and vus == total else '❌'} {vus}/{total} tests en {time.time() - debut:.0f} s ({n} processus)")
    print("les plus longs : " + ", ".join(f"{c.split('.')[-1]} {temps[c]:.0f} s" for c in sorted(noms, key=lambda c: -temps.get(c, 0))[:8]))
    sys.exit(0 if ok and vus == total else 1)


if __name__ == "__main__":
    main()
