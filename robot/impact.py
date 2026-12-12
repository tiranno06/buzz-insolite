"""Calculateur d'impact d'astéroïde (12/12, idée n° 12 de la recherche sur les niches).

Formules publiées de Collins, Melosh & Marcus (2005), « Earth Impact Effects Program », Meteoritics & Planetary Science
40(6) : énergie, cratère transitoire puis final, rayon de la boule de feu, séisme équivalent (magnitude), distance où le
souffle casse les vitres / détruit les maisons. Les CHIFFRES de la vidéo « Et si un astéroïde… » viennent de ce calcul
(donné aux IA comme un article, `article`), jamais de l'imagination de l'IA. Ordres de grandeur : à présenter arrondis.
"""
import math
import re

G = 9.81
TNT_J = 4.184e15                       # 1 mégatonne de TNT en joules
HIROSHIMA_MT = 0.015

# scénarios reconnus dans le titre du sujet : diamètre (m), vitesse (km/s), densité (kg/m3), angle (°), cible
SCENARIOS = {
    "chicxulub": dict(nom="l'astéroïde de Chicxulub (fin des dinosaures)", d=10000, v=20, rho=2600, angle=60, cible="roche"),
    "tcheliabinsk": dict(nom="la météorite de Tcheliabinsk (2013)", d=19, v=19, rho=3300, angle=18, cible="roche"),
    "toungouska": dict(nom="l'objet de la Toungouska (1908)", d=50, v=27, rho=2000, angle=45, cible="roche"),
    "apophis": dict(nom="Apophis (370 m)", d=370, v=12.6, rho=3000, angle=45, cible="roche"),
    "defaut": dict(nom="un astéroïde de 1 km", d=1000, v=20, rho=3000, angle=45, cible="roche"),
}


def calculer(d, v, rho=3000, angle=45, cible="roche"):
    """Effets d'un impact. d en mètres, v en km/s. Renvoie un dict de grandeurs (unités dans les noms)."""
    v_ms = v * 1000
    masse = rho * math.pi / 6 * d ** 3
    energie_j = 0.5 * masse * v_ms ** 2
    mt = energie_j / TNT_J
    rho_c = 2500 if cible == "roche" else 1000
    sin_a = math.sin(math.radians(angle))
    # cratère transitoire (Collins et al. 2005, éq. 21) puis final (éq. 22 / 27)
    dtc = 1.161 * (rho / rho_c) ** (1 / 3) * d ** 0.78 * v_ms ** 0.44 * G ** -0.22 * sin_a ** (1 / 3)
    dfr = 1.25 * dtc if dtc < 3200 else 1.17 * dtc ** 1.13 / 3200 ** 0.13
    # boule de feu (éq. 30) et séisme équivalent (éq. 40)
    boule_m = 0.002 * energie_j ** (1 / 3)
    magnitude = 0.67 * math.log10(energie_j) - 5.87
    # souffle : distance où la surpression vaut p (méthode de Glasstone & Dolan reprise par Collins, mise à l'échelle 1 kt)
    def distance_surpression(p_pa):
        kt = mt * 1000
        r1 = _r_1kt(p_pa)
        return r1 * kt ** (1 / 3)
    return dict(diametre_m=d, vitesse_km_s=v, masse_t=masse / 1000, energie_mt=mt, hiroshima=mt / HIROSHIMA_MT,
                cratere_km=dfr / 1000, boule_de_feu_km=boule_m / 1000, magnitude=magnitude,
                vitres_km=distance_surpression(6900) / 1000, maisons_km=distance_surpression(42600) / 1000)


def _r_1kt(p_pa):
    """Distance (m) pour une surpression p à 1 kt, explosion au sol (Collins et al. 2005, éq. 54 inversée)."""
    px, rx = 75000.0, 290.0
    lo, hi = 1.0, 1e6
    for _ in range(80):
        r = math.sqrt(lo * hi)
        p = px * rx / (4 * r) * (1 + 3 * (rx / r) ** 1.3)
        lo, hi = (r, hi) if p > p_pa else (lo, r)
    return math.sqrt(lo * hi)


def arrondi(x):
    """Un ordre de grandeur lisible : 2 chiffres significatifs."""
    if x <= 0:
        return 0
    k = math.floor(math.log10(x)) - 1
    return round(x / 10 ** k) * 10 ** k


def scenario_du_titre(titre):
    t = str(titre or "").lower()
    if not re.search(r"ast[ée]ro[iï]de|m[ée]t[ée]or|com[èe]te|impact|chicxulub|apophis|toungouska|tcheliabinsk", t):
        return None
    for cle in ("chicxulub", "tcheliabinsk", "toungouska", "apophis"):
        if cle in t:
            return SCENARIOS[cle]
    if "dinosaure" in t:
        return SCENARIOS["chicxulub"]
    return SCENARIOS["defaut"]


def _fr(x):
    x = arrondi(x)
    s = f"{x:,.0f}" if x >= 10 else f"{x:.1f}".rstrip("0").rstrip(".")
    return s.replace(",", " ").replace(".", ",")


def article(titre):
    """Pseudo-article (comme une page de presse) avec les chiffres du calcul, ou None si le sujet n'est pas un impact."""
    sc = scenario_du_titre(titre)
    if not sc:
        return None
    r = calculer(sc["d"], sc["v"], sc["rho"], sc["angle"], sc["cible"])
    lignes = [f"Calcul de l'impact ({sc['nom']}) : diamètre {_fr(sc['d'])} mètres, vitesse {_fr(sc['v'])} km/s, "
              f"angle {sc['angle']} degrés (formules de Collins, Melosh et Marcus, 2005, « Earth Impact Effects Program »).",
              f"Énergie libérée : environ {_fr(r['energie_mt'])} mégatonnes de TNT, soit environ {_fr(r['hiroshima'])} fois "
              f"la bombe d'Hiroshima.",
              f"Cratère final : environ {_fr(r['cratere_km'])} km de diamètre.",
              f"Boule de feu : environ {_fr(r['boule_de_feu_km'])} km de rayon.",
              f"Secousse équivalente à un séisme de magnitude {r['magnitude']:.1f}".replace(".", ",") + ".",
              f"Le souffle casse les vitres jusqu'à environ {_fr(r['vitres_km'])} km et détruit les maisons jusqu'à environ "
              f"{_fr(r['maisons_km'])} km.",
              "Ce sont des ordres de grandeur : les vrais effets dépendent de la composition de l'objet, de l'angle et du lieu. "
              "Un petit objet (moins de 50 mètres environ) explose souvent dans l'air avant de toucher le sol."]
    texte = "\n".join(lignes)
    return dict(titre=f"Calcul de l'impact : {sc['nom']}", media="Calcul (Collins et al. 2005)", texte=texte, resume=texte[:300],
                lien="https://impact.ese.ic.ac.uk/ImpactEarth/", officiel=True)
