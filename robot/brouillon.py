"""(22/12, n° 8 : moins d'appels aux IA) Brouillon du récit : quand une création s'arrête faute d'IA, tout ce qui a déjà été
écrit et relu est gardé dans docs/donnees/brouillons/<sujet>.json ; à la reprise, on repart de là.
Avant (Rome empire, 6 arrêts les 20 et 21/12) : chaque reprise refaisait le dossier, le récit et les relectures depuis zéro,
et vidait de nouveau les 100 demandes du jour de Groq avant d'arriver au bout."""
import json
import os
import re
import time

from . import depot
from .commun import DONNEES

DOSSIER = os.path.join(DONNEES, "brouillons")
AGE_MAX_S = 7 * 86400


def _chemin(cle):
    return os.path.join(DOSSIER, re.sub(r"[^\w-]+", "-", str(cle or "sans-nom"))[:80] + ".json")


def garder(sujet, format_, script, dossier=None, journal=print):
    """Range le récit déjà écrit (texte et relectures seulement : ni voix, ni images). Ne lève jamais d'erreur."""
    if not script or not script.get("phrases") or script.get("animation"):
        return False
    d = dict(le=time.time(), format=format_, script=script, dossier=dossier or script.get("_dossier"))
    try:
        texte = json.dumps(d, ensure_ascii=False, default=str)

        def appliquer():
            os.makedirs(DOSSIER, exist_ok=True)
            with open(_chemin(sujet.get("id")), "w", encoding="utf-8") as f:
                f.write(texte)
        depot.enregistrer(appliquer, "Brouillon du récit gardé (IA gratuites épuisées)")
        journal(f"  📝 récit déjà écrit gardé ({len(script['phrases'])} phrases) : la reprise repartira de là")
        return True
    except Exception as e:
        journal(f"  (brouillon non gardé : {str(e)[:80]})")
        return False


def reprendre(sujet, format_, journal=print):
    """Le brouillon de ce sujet (même format, moins de 7 jours), ou None."""
    try:
        with open(_chemin(sujet.get("id")), encoding="utf-8") as f:
            d = json.load(f)
        if d.get("format") != format_ or time.time() - float(d["le"]) > AGE_MAX_S or not d["script"].get("phrases"):
            return None
        journal(f"  📝 récit repris du brouillon ({len(d['script']['phrases'])} phrases) : rien à réécrire depuis zéro")
        return d
    except (OSError, ValueError, KeyError, TypeError):
        return None


def oublier(sujet):
    """Récit terminé : le brouillon ne sert plus (à appeler dans un `depot.enregistrer`)."""
    try:
        os.remove(_chemin(sujet.get("id") if isinstance(sujet, dict) else sujet))
    except OSError:
        pass
