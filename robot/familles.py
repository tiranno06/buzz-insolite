"""FAMILLE et HUMEUR d'une vidéo. (25/12) Les familles de l'actualité (accident, crime, procès, sport…) sont retirées avec elle :
la chaîne n'a plus que deux niches, et chacune a sa famille."""
import re

NICHES_FAMILLES = {"histoire": "histoire", "et_si": "science"}
# un drame (des morts, des victimes) : jamais de musique joyeuse sur un deuil
DRAME = r"\bmorts?\b|\bmortes?\b|tu[ée]s?\b|tu[ée]es\b|d[ée]c[èe]s|d[ée]c[ée]d|victimes?|bless[ée]s? graves?|p[ée]ri|noy[ée]"


def est_drame(texte):
    return bool(re.search(DRAME, (texte or "").lower()))


def humeur(texte, humeur_ia=None):
    """Musique : celle que propose l'IA si elle convient ; sur un drame, toujours « emotion » ou « tension »."""
    if est_drame(texte):
        return humeur_ia if humeur_ia in ("tension", "emotion") else "tension"
    return humeur_ia if humeur_ia in ("neutre", "tension", "joie", "epique", "emotion") else "neutre"
