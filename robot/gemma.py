"""(26/12, demande de l'auteur : « ajoute Gemma 4 ») GEMMA 4 RELÈVE LES FAITS, sur les machines GitHub : ni clé, ni limite du jour.

Gemma 4 26B-A4B (Google, licence Apache 2.0) tourne sans carte graphique dans llama.cpp ; elle prend ~14 Go de mémoire, donc
toujours sur des machines À PART (gemma.yml, Release temporaire, comme la voix). Elle ne fait QUE relever des faits : chaque fait
garde sa phrase exacte de la source, revérifiée par `faits._valable`. Elle n'écrit jamais le récit (essai : « le premier homme
accompli »). Les grandes IA gratuites gardent ainsi leur crédit pour écrire ; ce qui manque leur est demandé comme avant."""
import json
import os
import re

MACHINES = 3
PAR_MACHINE = 2             # demandes par machine (~4 min chacune, plus ~5 min pour installer et télécharger le modèle)
PLACE = 6000                # signes de sources par demande : lire coûte ~45 mots-machine par seconde
FAITS = 8                   # faits par demande : écrire coûte ~4 mots-machine par seconde
ATTENTE = 25 * 60           # au-delà, on continue sans elle
_DEJA = {}                  # sujet → faits bruts : jamais relancée si l'étape est refaite après une panne


def objets(texte):
    """Les faits d'une réponse, même coupée avant la fin ou entourée de texte : chaque {…} complet est lu à part."""
    out = []
    for m in re.finditer(r"\{[^{}]*\}", str(texte or "")):
        try:
            x = json.loads(m.group(0))
        except ValueError:
            continue
        if isinstance(x, dict) and x.get("fait"):
            out.append(x)
    return out


def possible():
    from . import ia
    return bool(os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN")) and not ia.simulation()


def demandes(sujet, articles, prises):
    """[(consigne, texte, passages lus)] : des passages différents pour chaque demande, les plus parlants d'abord."""
    from . import faits as F
    out, lus = [], set(prises)
    for _ in range(MACHINES * PAR_MACHINE):
        avant = set(lus)
        passages = F.portion(sujet, articles, lus, PLACE)
        if not passages:
            break
        texte = f"SUJET : {sujet.get('titre')}\n"
        if sujet.get("debut") is not None:
            texte += f"PÉRIODE : {sujet['debut']} → {sujet.get('fin')}\n"
        out.append((F.CONSIGNE, texte + f"Donne {FAITS} faits au plus.\n\nARTICLES :\n{passages}", lus - avant))
    return out


def relever(sujet, articles, prises, journal=print):
    """Faits bruts (à vérifier par `faits._valable`) ; `prises` reçoit les passages lus. Jamais bloquant : liste vide si impossible."""
    if not possible():
        return []
    cle = str(sujet.get("titre"))
    if cle not in _DEJA:
        try:
            _DEJA[cle] = _repartir(demandes(sujet, articles, prises), journal)
        except Exception as e:
            journal(f"  💎 Gemma impossible ({str(e)[:100]}) : les autres IA relèvent les faits")
            _DEJA[cle] = ([], set())
    bruts, lus = _DEJA[cle]
    prises |= lus
    return bruts


def _repartir(liste, journal):
    import secrets
    import shutil
    import tempfile
    import time
    from . import realisateur as R
    n = min(MACHINES, len(liste), R.places_libres() or 0)
    if n < 1:
        journal("  💎 Gemma : aucune machine libre, les autres IA relèvent les faits")
        return [], set()
    liste = liste[:n * PAR_MACHINE]
    groupes = [liste[k::n] for k in range(n)]
    tag, d, t0 = f"gemma-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}", tempfile.mkdtemp(prefix="gemma-"), time.time()
    cree = False
    try:
        fichiers = []
        for k, g in enumerate(groupes, 1):
            fichiers.append(os.path.join(d, f"travail-{k}.json"))
            with open(fichiers[-1], "w", encoding="utf-8") as fh:
                json.dump([dict(consigne=c, texte=t) for c, t, _ in g], fh, ensure_ascii=False)
        r = R._gh("release", "create", tag, *fichiers, "--prerelease", "--title", "faits temporaires", "--notes", "faits d'une vidéo en cours")
        if r.returncode:
            raise RuntimeError(f"Release refusée : {r.stderr[:80]}")
        cree = True
        partis = [k for k in range(1, n + 1) if not R._gh("workflow", "run", "gemma.yml", "-f", f"etiquette={tag}", "-f", f"morceau={k}").returncode]
        journal(f"  💎 Gemma 4 relève les faits sur {len(partis)} machine(s), {len(liste)} lectures")
        bruts, lus = [], set()
        while partis and time.time() - t0 < ATTENTE:
            time.sleep(15)
            for k in list(partis):
                if R._gh("release", "download", tag, "--pattern", f"reponse-{k}.json", "--dir", d, "--clobber").returncode:
                    continue
                partis.remove(k)
                with open(os.path.join(d, f"reponse-{k}.json"), encoding="utf-8") as fh:
                    reponses = json.load(fh)
                for (_, _, passages), rep in zip(groupes[k - 1], reponses):
                    faits = objets(rep)
                    if faits:                              # demande ratée : ses passages restent à lire par les autres IA
                        bruts += faits
                        lus |= passages
        journal(f"  💎 Gemma 4 : {len(bruts)} faits proposés en {(time.time() - t0) / 60:.0f} min"
                + (f", {len(partis)} machine(s) sans réponse" if partis else ""))
        return bruts, lus
    finally:
        shutil.rmtree(d, ignore_errors=True)
        if cree:
            R._gh("release", "delete", tag, "--yes", "--cleanup-tag")
