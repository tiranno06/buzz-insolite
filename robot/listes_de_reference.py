"""Listes de contrôle tirées des grandes références publiques (06/12, plan « tout intégrer », point A).

1. LOIS : les erreurs physiques les plus fréquentes des vidéos fabriquées, relevées par les bancs d'essai publics
   VideoPhy-2 (Google / UCLA, 197 actions, ~102 000 annotations : lois violées classées par catégorie), PhyGenBench
   (27 lois : mécanique, optique, chaleur, matériaux), Physics-IQ (DeepMind, 66 scénarios filmés) et VBench-2.0
   (corps humains, physique, bon sens : objets qui apparaissent / disparaissent, mouvements absurdes). Données citées, jamais
   copiées : seules les catégories d'erreurs sont reprises, écrites en français pour nos maquettes.
2. DEONTOLOGIE : règles des médias pour une RECONSTITUTION et pour l'usage de l'IA : lignes éditoriales de la BBC sur les
   reconstitutions, code de l'Ofcom (ne pas tromper le public), Charte de Munich (1971, devoirs des journalistes), Charte de
   Paris sur l'IA et le journalisme (RSF, 2023).
Ces listes sont données aux IA qui contrôlent (réalisateur critique, contrôle de la 3D, rédacteur en chef) ; les contrôles
AUTOMATIQUES correspondants sont dans `liste_controle.py` et `physique.py`."""

DEONTOLOGIE = [
    # (source, règle) : appliquée par le texte, la reconstitution et le contrôle final
    ("BBC", "ne reconstituer QUE ce qu'on sait : aucun détail important inventé, aucune hypothèse montrée comme un fait"),
    ("BBC", "la reconstitution est clairement signalée (mention « Reconstitution » visible pendant la 3D)"),
    ("BBC", "la reconstitution sert à expliquer, pas à divertir : pas de surenchère spectaculaire au-delà des faits"),
    ("Ofcom", "ne pas tromper le public : rien qui puisse être pris pour de vraies images filmées"),
    ("Munich", "respecter la vérité ; séparer les faits des commentaires ; rectifier une information inexacte"),
    ("Munich", "respecter la vie privée et la dignité des personnes (victimes, proches, accusés : présomption d'innocence)"),
    ("Paris (IA)", "dire que la vidéo est fabriquée avec l'IA (étiquette « IA » de TikTok cochée, mention dans la vidéo)"),
    ("Paris (IA)", "ne jamais imiter une vraie prise de vue ni une vraie personne de façon réaliste (style maquette, silhouettes)"),
    ("Paris (IA)", "chaque fait doit pouvoir être relié à sa source (articles cités en fin de vidéo et dans la description)"),
]


def texte_deontologie():
    return "RÈGLES DE DÉONTOLOGIE (BBC, Ofcom, Charte de Munich, Charte de Paris sur l'IA) :\n" + \
        "\n".join(f"- {r}" for _, r in DEONTOLOGIE)
