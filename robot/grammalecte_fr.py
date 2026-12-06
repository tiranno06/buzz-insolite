"""Relecture du français par GRAMMALECTE (06/12, plan « tout intégrer », point C).

Grammalecte (Olivier R., licence GPL 3, https://grammalecte.net) est le correcteur libre de LibreOffice et Firefox : accords,
confusions (a / à), typographie (espace avant la virgule, guillemets anglais, « 2,7% » collé). Il n'est PAS copié dans le
dépôt : les machines de création le téléchargent (creer.yml, cache `~/.cache/buzz-grammalecte`) et le lancent comme un outil à
part. Absent = relecture sautée.

Mode « signale seulement » (contrôle `grammalecte` de `liste_controle.EN_ESSAI`) : les remarques vont dans la fiche de la vidéo.
Écartées car invisibles ou voulues dans nos sous-titres : espaces insécables, apostrophes courbes, exposants (« 1er »).
Mesuré le 06/12 sur 4 vraies vidéos (Nvidia r6, Fort Hood, Gizeh, CAN) : 6 remarques utiles, dont « partisan ielle »."""
import os
import sys

DOSSIER = os.environ.get("GRAMMALECTE_DIR") or os.path.expanduser("~/.cache/buzz-grammalecte")
IGNORES = {"nbsp", "apos", "esp"}          # types de remarques sans effet sur nos sous-titres
REGLES_IGNOREES = ("g2__typo_ordinaux", "typo_points_suspension")
_ETAT = {}


def correcteur():
    """Le correcteur chargé une fois, ou None si Grammalecte n'est pas installé."""
    if "gc" not in _ETAT:
        _ETAT["gc"] = None
        if os.path.isdir(os.path.join(DOSSIER, "grammalecte")):
            if DOSSIER not in sys.path:
                sys.path.insert(0, DOSSIER)
            try:
                import grammalecte
                _ETAT["gc"] = grammalecte.GrammarChecker("fr")
            except Exception:
                _ETAT["gc"] = None
    return _ETAT["gc"]


def remarques(texte, gc=None):
    """[(extrait, message, suggestion)] des fautes utiles d'un texte."""
    gc = gc or correcteur()
    if not gc or not str(texte or "").strip():
        return []
    try:
        r = gc.getParagraphErrors(str(texte))
    except Exception:
        return []
    r = r[0] if isinstance(r, tuple) else r
    out = []
    for e in r or []:
        if e.get("sType") in IGNORES or str(e.get("sRuleId", "")).startswith(REGLES_IGNOREES):
            continue
        extrait = str(texte)[e.get("nStart", 0): e.get("nEnd", 0)]
        if e.get("sType") == "unit" and " " in extrait:      # « 56 ans » : seule l'espace insécable manque (invisible)
            continue
        sugg = str((e.get("aSuggestions") or [""])[0]).replace("\xa0", " ")
        out.append((extrait, str(e.get("sMessage") or "").replace("\xa0", " ").strip(), sugg))
    return out
