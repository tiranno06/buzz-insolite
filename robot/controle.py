"""Contrôle qualité en 4 niveaux (+ contrôle avant publication), demandé par l'auteur le 24/11/2026.

1. TEXTE (avant toute fabrication) : faits vérifiés par une 2e IA (ecrire.verifier) + règles : nombres écrits en lettres pour
   la voix, accroche courte, question finale, titres d'écran courts, phrases trop longues, doublons, durée d'au moins 1 minute.
   Seules les phrases en défaut sont réécrites (IA), puis revérifiées.
2. VOIX (phrase par phrase, voix.preparer) : mots compris par Whisper, durée normale pour le nombre de mots (une voix qui
   « bafouille » parle trop longtemps). Seule la phrase fautive est refaite.
3. IMAGES (écran par écran) : écran noir, uni ou flou (mesuré), puis une IA qui VOIT l'image juge si elle colle à la phrase,
   sans texte incrusté en langue étrangère (un logo n'est pas un défaut : choix de l'auteur du 24/11). Seul l'écran fautif reçoit une nouvelle image (sinon un écran de texte).
4. VIDÉO FINIE : format, durée, son, écrans noirs ; sous-titres réécoutés (Whisper sur la vidéo finie, phrase par phrase) ;
   l'IA regarde une image de chaque écran terminé (titres coupés, textes qui se chevauchent, image hors sujet). Seuls les
   écrans fautifs sont refaits (montage.monter garde les autres), puis la vidéo est réassemblée et recontrôlée (2 tours).
5. AVANT PUBLICATION (publication_auto, commande) : vidéo en ligne, description et hashtags, aucun défaut grave restant.

Chaque vidéo a un bulletin (problèmes trouvés, corrigés ou non) et une note de confiance /100. Un défaut grave non corrigé =
statut « a_verifier » : jamais publiée automatiquement.
"""
import json
import os
import re
import shutil
import subprocess
import urllib.request

from . import commun, ia, images, nombres
from . import voix as V

NIVEAUX = ("texte", "voix", "images", "video", "publication")


class Bulletin:
    """Problèmes trouvés. Un problème reste OUVERT jusqu'à ce que la revérification du passage le trouve réglé ;
    la vidéo n'est gardée qu'avec zéro problème ouvert (consigne de l'auteur du 24/11)."""
    def __init__(self):
        self.lignes = []; self.sautes = []

    def ouvrir(self, niveau, probleme, ecran=None, gravite="moyen"):
        for l in self.lignes:                         # même passage, même niveau : on compte un essai de plus
            if not l["corrige"] and l["niveau"] == niveau and l["ecran"] == ecran:
                l.update(probleme=str(probleme)[:200], essais=l.get("essais", 1) + 1)
                return l
        l = dict(niveau=niveau, ecran=ecran, gravite=gravite, probleme=str(probleme)[:200], corrige=False, essais=1)
        self.lignes.append(l)
        return l

    def fermer(self, niveau, ecran, solution=""):
        for l in self.lignes:
            if not l["corrige"] and l["niveau"] == niveau and l["ecran"] == ecran:
                l.update(corrige=True, solution=solution or l.get("solution", ""))

    def ajouter(self, niveau, probleme, ecran=None, gravite="moyen", corrige=False, solution=""):
        """Problème trouvé et (si corrige) déjà réglé sur place."""
        self.lignes.append(dict(niveau=niveau, ecran=ecran, gravite=gravite, probleme=str(probleme)[:200], corrige=corrige,
                                essais=1, solution=solution))

    def ouverts(self, niveau=None):
        return [l for l in self.lignes if not l["corrige"] and (niveau is None or l["niveau"] == niveau)]

    def saute(self, controle):
        if controle not in self.sautes:
            self.sautes.append(controle)

    def restants(self, gravite=None):
        return [l for l in self.ouverts() if gravite is None or l["gravite"] == gravite]

    def note(self):
        """100 = aucun problème restant et tous les contrôles faits. (Nvidia du 05/12 : une phrase hors sujet laissée par le
        rédacteur en chef donnait encore 75/100) : un défaut GRAVE restant = 49 au plus, la vidéo est clairement à refaire."""
        n = max(0, 100 - sum(25 if l["gravite"] == "grave" else 10 for l in self.ouverts()) - 10 * len(self.sautes))
        return min(n, 49) if any(l["gravite"] == "grave" for l in self.ouverts()) else n

    def resume(self):
        return dict(note=self.note(), lignes=self.lignes, sautes=self.sautes,
                    corriges=sum(1 for l in self.lignes if l["corrige"]), restants=len(self.ouverts()),
                    graves_restants=len(self.ouverts()) + len(self.sautes))     # tout reste bloque la publication auto


# ------------------------------------------------------------------ 1. texte
CONSIGNE_REECRIRE = """Tu corriges certaines phrases d'un texte de vidéo TikTok (chaîne « Buzz et insolite »). On te donne le
texte complet numéroté, les articles de presse, et pour chaque phrase à corriger le problème. Réécris SEULEMENT ces phrases,
avec des faits présents dans les articles. Pour chacune : "voix" (nombres en lettres), "ecrit" (nombres en chiffres),
"ecran" (chiffre fort ou nom, 3 mots max, ou ""), "image" (2 à 4 mots anglais concrets et filmables), "entite" (la vraie
personne / le lieu / l'objet dont parle la phrase, comme le titre de son article Wikipédia, ou "").
Si on te demande d'AJOUTER des phrases, donne-les dans "ajouts" (même format + "apres": numéro de la phrase après laquelle
elle se place, À SA PLACE DANS L'ORDRE DU RÉCIT : un fait du début de l'événement ne va jamais à la fin), sans jamais
redire un fait déjà raconté.
Réponds uniquement en JSON : {"phrases": {"numéro": {...}}, "ajouts": [{...}]}"""


def _mots(t):
    return len(re.findall(r"\w+", t))


def _dit(p):
    """(19/12) Texte DIT d'une phrase ; une phrase ajoutée par la réécriture du récit n'a pas encore sa version « voix »
    (KeyError 'voix' : Yellowstone refaite 2 fois pour rien le 19/12) : le texte écrit sert alors d'estimation."""
    return p.get("voix") or p.get("ecrit") or p.get("texte") or ""


def duree_estimee(phrases, mots_par_seconde=3.5):      # mesuré sur la vidéo GTA VI du 24/11 (voix Chatterbox)
    return sum(_mots(_dit(p)) for p in phrases) / mots_par_seconde + 0.18 * len(phrases) + 1.6


def regles_texte(script):
    """Problèmes du texte : [(n° de phrase ou None, problème, corrigeable sans IA)]."""
    ph = script["phrases"]; pb = []
    vus = set()
    for i, p in enumerate(ph):
        if re.search(r"\d", _dit(p)):
            pb.append((i, "chiffres dans la phrase dite (la voix les lit mal)", True))
        cle = re.sub(r"\W", "", p["ecrit"].lower())
        if cle in vus:
            pb.append((i, "phrase en double", True))
        vus.add(cle)
        if len(p.get("ecran") or "") > 24 or len((p.get("ecran") or "").split()) > 4:
            pb.append((i, "titre d'écran trop long", True))
        if _mots(_dit(p)) > 32:
            pb.append((i, "phrase trop longue (plus de 32 mots)", False))
    if ph and _mots(ph[0]["voix"]) > 15:
        pb.append((0, "accroche trop longue (plus de 15 mots) : on perd le spectateur", False))
    if ph and "?" not in ph[-1]["ecrit"]:
        pb.append((len(ph) - 1, "la dernière phrase n'est pas une question au spectateur", False))
    if duree_estimee(ph) < 62:
        pb.append((None, f"texte trop court (environ {duree_estimee(ph):.0f} s, il faut plus d'1 minute)", False))
    return pb


def corriger_sans_ia(script, pb):
    ph = script["phrases"]
    for i, probleme, simple in sorted(pb, key=lambda x: -(x[0] or 0)):
        if not simple or i is None:
            continue
        if probleme.startswith("chiffres"):
            ph[i]["voix"] = nombres.dire_les_nombres(ph[i]["voix"])
        elif probleme == "titre d'écran trop long":
            ph[i]["ecran"] = " ".join(ph[i]["ecran"].split()[:3])[:24]
        elif probleme == "phrase en double" and 0 < i < len(ph) - 1:
            from . import protection
            protection.retirer(script, i, "doublon_texte", probleme, script.get("_articles"))


def couper_en_deux(phrase):
    """Coupe une phrase trop longue à la virgule SÛRE la plus proche du milieu : deux phrases. (05/12, vidéo Nvidia : coupes
    dans une citation, avant « qui avait répondu… », au milieu de « commission des Affaires étrangères ») : jamais dans une
    citation ni avant un relatif ; aucune coupe sûre = la phrase reste entière (une seule phrase dans la liste)."""
    from .coherence import coupe_sure
    def coupe(m):
        virgules = [k + 1 for k, x in enumerate(m[:-1]) if x.endswith(",") and coupe_sure(m, k + 1)]
        if not virgules:
            return None
        k = min(virgules, key=lambda k: abs(k - len(m) / 2))
        return " ".join(m[:k]).rstrip(",") + ".", " ".join(m[k:])
    e = coupe(phrase["ecrit"].split())
    if not e:
        return [phrase]
    e1, e2 = e
    e2 = e2[:1].upper() + e2[1:]
    if phrase.get("voix") in (None, "", phrase.get("ecrit")):
        v1, v2 = e1, e2
    else:
        v = coupe(phrase["voix"].split())
        v1, v2 = (v[0], v[1][:1].upper() + v[1][1:]) if v else (e1, e2)
    return [dict(phrase, voix=v1, ecrit=e1), dict(phrase, voix=v2, ecrit=e2, ecran="")]


QUESTION_TYPE = "Et toi, tu en penses quoi ? Dis-le en commentaire !"


def solutions_garanties(script, pb):
    """Dernier recours sans IA, qui règle à coup sûr chaque problème (sauf « trop court »)."""
    ph = script["phrases"]
    for i, probleme, _ in sorted(pb, key=lambda x: -(x[0] if x[0] is not None else -1)):
        if i is None:
            continue
        if probleme.startswith("la dernière phrase"):
            q = str(script.get("question") or "").strip()
            q = q if q.endswith("?") else QUESTION_TYPE
            ph.append(dict(voix=nombres.dire_les_nombres(q), ecrit=q, ecran="", image=ph[-1].get("image", "")))
        elif probleme.startswith(("phrase trop longue", "accroche trop longue")) and i < len(ph):
            ph[i:i + 1] = couper_en_deux(ph[i])


def controle_texte(script, articles, B, journal=print, tours=3):
    """Niveau 1. Corrige le texte sur place jusqu'à ce qu'AUCUNE règle ne soit enfreinte : d'abord les corrections simples,
    puis l'IA réécrit seulement les phrases en défaut, puis des solutions sans IA qui marchent toujours. Un texte qui reste
    trop court (pas assez de faits dans les articles) : LookupError = sujet abandonné, jamais une vidéo trop courte."""
    for tour in range(tours + 1):
        pb = regles_texte(script)
        if not pb:
            break
        corriger_sans_ia(script, pb)
        for i, probleme, simple in pb:
            if simple:
                B.ajouter("texte", probleme, i, "info", corrige=True, solution="corrigé automatiquement")
        dur = [x for x in pb if not x[2]]
        if not dur:
            continue
        for i, probleme, _ in dur:
            B.ouvrir("texte", probleme, i)
        if tour == tours:                                  # l'IA n'a pas suffi : solutions qui marchent à coup sûr
            solutions_garanties(script, dur)
            continue
        ph = script["phrases"]
        texte = "TEXTE :\n" + "\n".join(f"{k}. {p['ecrit']}" for k, p in enumerate(ph))
        texte += "\n\nÀ CORRIGER :\n" + "\n".join(f"- phrase {i} : {probleme}" if i is not None else
                                                  f"- AJOUTER 2 à 4 phrases de faits : {probleme}" for i, probleme, _ in dur)
        from .ecrire import _articles_texte            # (15/12, F) chaque section des pages a sa place
        texte += "\n\nARTICLES :\n" + _articles_texte(articles, 12000)
        try:
            d, qui = ia.demander_json(CONSIGNE_REECRIRE, texte, temperature=0.5, journal=journal)
        except ia.AucuneIA:
            B.saute("réécriture du texte par l'IA (aucune IA disponible)")
            solutions_garanties(script, dur)
            continue
        refaites = 0
        signalees = {i for i, _, _ in dur if i is not None}
        for k, nouv in (d.get("phrases") or {}).items():
            try:
                k = int(k)
            except ValueError:
                continue
            if k in signalees and 0 <= k < len(ph) and str(nouv.get("voix") or "").strip() \
                    and not phrase_absurde(str(nouv.get("ecrit") or nouv["voix"])):   # jamais une phrase saine ni absurde
                garde = {c: ph[k][c] for c in ("reponse",) if ph[k].get(c)}
                ph[k] = dict(voix=nombres.dire_les_nombres(str(nouv["voix"])), ecrit=str(nouv.get("ecrit") or nouv["voix"]),
                             ecran=str(nouv.get("ecran") or "")[:24], image=str(nouv.get("image") or ph[k].get("image", "")), **garde)
                refaites += 1
        for a in d.get("ajouts") or []:
            # phrase ajoutée par l'IA : une VRAIE phrase seulement (25/11, IA de secours saturée : « 74 », « 2 », « 2026 »
            # ajoutés comme phrases → vidéos à 0/100)
            if isinstance(a, dict) and str(a.get("voix") or "").strip() and not phrase_absurde(str(a.get("ecrit") or a["voix"])) \
                    and len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", str(a.get("ecrit") or a["voix"]))) >= 5:
                ph.insert(place_ajout(a, ph), dict(voix=nombres.dire_les_nombres(str(a["voix"])), ecrit=str(a.get("ecrit") or a["voix"]),
                                                   ecran=str(a.get("ecran") or "")[:24], image=str(a.get("image") or script.get("theme_image", ""))))
                refaites += 1
        journal(f"  contrôle du texte (tour {tour + 1}) : {len(pb)} problème(s), {refaites} phrase(s) réécrite(s) par {qui}")
    restant = regles_texte(script)
    if any(i is None for i, _, _ in restant):              # trop court : la fabrication complétera avec du contexte
        return script
    for l in B.ouverts("texte"):                            # tout est réglé : les problèmes ouverts sont fermés
        B.fermer("texte", l["ecran"], "phrase réécrite et revérifiée")
    return script


# ------------------------------------------------------------------ 3. images
def _image_de(media, dossier, nom, instant=1.0):
    """Une image .jpg (512 px de large) du média, pour la montrer à l'IA."""
    sortie = os.path.join(dossier, nom)
    entree = media["chemin"]
    if not os.path.exists(entree):
        raise OSError(f"{os.path.basename(entree)} : fichier absent")
    if media["type"] == "photo":                         # photo : Pillow directement (ffmpeg n'en tirait rien sur GitHub, 25/11)
        from PIL import Image
        with Image.open(entree) as im:
            im = im.convert("RGB"); im.thumbnail((512, 2048)); im.save(sortie, "JPEG", quality=85)
        return sortie
    t = media.get("debut", 0) + instant
    erreur = ""
    for essai_t in (t, 0):                               # vidéo plus courte que prévu : on prend sa toute première image
        if os.path.exists(sortie):
            os.remove(sortie)
        r = subprocess.run(["ffmpeg", "-y", "-v", "warning", "-ss", str(essai_t), "-i", entree, "-frames:v", "1",
                            "-vf", "scale=512:-2", "-q:v", "4", sortie], check=False, capture_output=True, text=True)
        if os.path.exists(sortie) and os.path.getsize(sortie) > 0:
            return sortie
        erreur = (r.stderr or "").strip().splitlines()[-1:] or [f"code {r.returncode}, aucune image produite"]
    raise OSError(f"{os.path.basename(entree)} ({os.path.getsize(entree)} octets) : {erreur[0][:90]}")


def mesures_image(chemin):
    """(luminosité moyenne 0-255, netteté) d'une image : noire < 20, unie / floue si la netteté est très basse."""
    from PIL import Image, ImageFilter, ImageStat
    im = Image.open(chemin).convert("L")
    lum = ImageStat.Stat(im).mean[0]
    nettete = ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).stddev[0]
    return lum, nettete


CONSIGNE_IMAGES = """Tu contrôles les images d'une vidéo TikTok d'actualité. Pour chaque image numérotée, on te donne la phrase
dite pendant qu'elle s'affiche et le sujet de la vidéo. Réponds pour CHAQUE image :
- "rapport" : le lien entre l'image et la vidéo : "exact" (montre ce que dit la phrase), "sujet" (montre le sujet de la
  vidéo : la même personne, le même lieu, le même objet, même pour une autre partie de l'histoire — ex. un A320 en vol pour
  une phrase sur sa chaîne de montage), "domaine" (même domaine : stade et supporters pour un sujet de football) ou "aucun"
  (rien à voir : chevaux pour une élève qui fait un malaise, paysage au hasard, sujet sans aucun lien) ;
- une photo d'ARCHIVE ou ANCIENNE de la même personne, équipe, pays ou lieu = "sujet" ; un autre match de la même équipe,
  une autre manifestation sur le même thème, un autre discours de la même personne = "sujet" ou "domaine", JAMAIS "aucun" ;
- en cas de doute entre "domaine" et "aucun", choisis "domaine" : un spectateur doit pouvoir voir un lien, même lointain ;
- "colle" : false SEULEMENT si "rapport" vaut "aucun" ;
- "texte_etranger" : true si un texte incrusté en langue étrangère ou des sous-titres sont visibles ;
- un logo ou un filigrane visible n'est PAS un problème : ne le signale pas ;
- "probleme" : en quelques mots, sinon "" ;
- "recherche" : si l'image ne va pas, 2 à 4 mots ANGLAIS concrets pour trouver une meilleure vidéo, sinon "".
Réponds uniquement en JSON : {"images": [{"n": numéro, "rapport": "…", "colle": …, "texte_etranger": …, "probleme": "…", "recherche": "…"}]}"""


def juger_images(lots, sujet, journal=print):
    """lots = [(n° d'écran, image .jpg, phrase)] → {n: avis} ; {} si aucune IA qui voit n'est disponible."""
    avis = {}
    for k in range(0, len(lots), 5):
        paquet = lots[k:k + 5]
        texte = f"SUJET : {sujet}\n" + "\n".join(f"Image {j + 1} (écran {n}) : « {phrase} »" for j, (n, _, phrase) in enumerate(paquet))
        d, qui = ia.regarder_json(CONSIGNE_IMAGES, texte, [c for _, c, _ in paquet], journal=journal)
        for r in d.get("images") or []:
            try:
                j = int(r.get("n")) - 1
            except (TypeError, ValueError):
                continue
            if 0 <= j < len(paquet):
                avis[paquet[j][0]] = r
    return avis


def uid(script, i):
    """Numéro fixe d'une phrase (il ne change pas quand une phrase est ajoutée ou retirée) : sert au suivi des problèmes."""
    p = script["phrases"][i]
    if "uid" not in p:
        p["uid"] = max([q.get("uid", -1) for q in script["phrases"]] + [len(script["phrases"]) - 1]) + 1
    return p["uid"]


def _image_deja_bonne(script, i):
    """Dernier recours avant l'écran de texte, SANS doublon (demande de l'auteur du 25/11) : 1) la scène d'avant CONTINUE
    (même vraie vidéo, la suite des images) ; 2) un passage PAS ENCORE MONTRÉ d'une vraie vidéo déjà validée par l'IA."""
    ph = script["phrases"]
    avant = (ph[i - 1].get("media") or {}) if i > 0 else {}
    if avant.get("type") == "video" and ph[i - 1].get("_valide") and not avant.get("presse"):
        return dict(avant, id=f"{str(avant.get('id', 'media')).split('-suite')[0]}-suite{i}", suite=True)
    for q in ph[:-1]:
        m = q.get("media") or {}
        if m.get("type") != "video" or not q.get("_valide") or not m.get("chemin"):
            continue
        fin_vue = max((x["media"].get("debut", 0) for x in ph if (x.get("media") or {}).get("chemin") == m["chemin"]), default=0) + 10
        if fin_vue + 5 <= (m.get("duree") or 0):          # il reste au moins 5 s jamais montrées dans cette vidéo
            return dict(m, debut=fin_vue, id=f"{str(m.get('id', 'media')).split('-suite')[0]}-p{int(fin_vue)}", suite=False)
    return None


CONSIGNE_DEUXIEME_AVIS = """Une vidéo TikTok d'actualité n'a trouvé AUCUNE autre image pour un écran. Sans cette image, l'écran
sera un simple fond de couleur avec du texte. On te montre l'image refusée, la phrase dite et le sujet. Question : un
spectateur peut-il voir un lien, même lointain, entre l'image et le sujet (même personne, équipe, pays, lieu, thème, époque) ?
Réponds "garder" : true si oui ; false seulement si l'image n'a vraiment rien à voir (ex. des chevaux pour un malaise
d'élève) ou si elle est choquante ou trompeuse. Réponds uniquement en JSON : {"garder": true/false, "raison": "…"}"""


def deuxieme_avis(script, i, sujet, journal=print):
    """Dernier recours avant l'écran de texte : l'image refusée la plus récente est montrée de nouveau à une IA avec une
    question plus large (lien même lointain). Si elle est gardée, l'écran garde une vraie image. Renvoie True si gardée."""
    p = script["phrases"][i]
    for r in reversed(p.get("_rejetees") or []):
        m, img = r.get("media") or {}, r.get("img")
        if not img or not os.path.exists(img) or not m.get("chemin") or not os.path.exists(m["chemin"]):
            continue
        if any(q is not p and (q.get("media") or {}).get("chemin") == m["chemin"]
               and (q.get("media") or {}).get("debut", 0) == m.get("debut", 0) for q in script["phrases"]):
            continue                                       # déjà montrée ailleurs : jamais de doublon
        try:
            d, _ = ia.regarder_json(CONSIGNE_DEUXIEME_AVIS, f"SUJET : {sujet}\nPHRASE : « {p['ecrit']} »", [img], journal=journal)
        except ia.AucuneIA:
            return False
        if d.get("garder") is True:
            p["media"] = m; p["_garde_2e_avis"] = True; p["_valide"] = True
            journal(f"    écran {i + 1} : image gardée après un 2e avis ({str(d.get('raison') or '')[:60]})")
            return True
    return False


def nouvelle_image(script, i, dossier, deja, journal, recherche="", sujet=""):
    """Échelle de solutions pour une image fautive (demande de l'auteur du 24/11 : plus jamais une vidéo sans images) :
    1) recherche proposée par l'IA ; 2) vraies vidéos libres de ce dont parle la phrase ; 3) passages de réserve des vidéos du
    sujet ; 4) le thème général du sujet ; 5) une vraie image déjà acceptée sur un autre écran (autre moment de la vidéo) ;
    6) écran de texte, seulement s'il n'existe vraiment aucune image dans toute la vidéo."""
    p = script["phrases"][i]
    p["_essais_image"] = p.get("_essais_image", 0) + 1
    n = p["_essais_image"]
    m = None
    try:
        if n == 1:
            requete = recherche or p.get("image", "")
            m = images.trouver(requete, dossier, 50 + i, deja, journal, "", entite=p.get("entite", ""),
                               generiques=script.get("images_generiques", False)) if (requete or p.get("entite")) else None
            quoi = f"nouvelle image (« {requete} »)"
        elif n == 2:
            cible = p.get("entite") or script.get("titre", "")
            clips = images.videos_du_sujet(cible, [], dossier, journal, maxi=1, ecrans=2, prefixe=f"remplace{i}", deja=deja)
            m = clips[0] if clips else None
            script.setdefault("_reserve", []).extend(clips[1:])
            quoi = f"vraie vidéo de « {cible} »"
        elif n == 3:
            reserve = script.get("_reserve") or []
            m = reserve.pop(0) if reserve else None
            quoi = "autre passage d'une vraie vidéo du sujet"
        elif n == 4:
            requete = script.get("theme_image") or p.get("image", "")
            m = images.trouver(requete, dossier, 80 + i, deja, journal, "", entite=script.get("entite_sujet", ""),
                               generiques=script.get("images_generiques", False)) if requete else None
            quoi = f"image du thème (« {requete} »)"
        else:
            m = _image_deja_bonne(script, i)
            quoi = "vraie image d'un autre écran, à un autre moment"
    except Exception as e:
        journal(f"    écran {i + 1} : solution {n} impossible ({str(e)[:80]})")
    if m:
        deja.add(m.get("id", ""))
        p["media"] = m
        return quoi
    if n >= 5:
        if deuxieme_avis(script, i, sujet or script.get("titre", ""), journal):
            return "image refusée gardée après un 2e avis (lien avec le sujet confirmé)"
        p["media"] = None
        return "écran de texte (aucune autre image trouvée)"
    return nouvelle_image(script, i, dossier, deja, journal, recherche, sujet)       # solution suivante tout de suite


def part_illustree(script):
    """(écrans avec une VRAIE image ou vidéo, écrans à illustrer) : la dernière question et la carte ne comptent pas, et un
    titre de presse n'est PAS une vraie image (demande de l'auteur du 24/11 : « pas seulement des titres de journaux »)."""
    ecrans = [p for p in script["phrases"][:-1] if not (p.get("media") or {}).get("type") == "carte"]
    return sum(1 for p in ecrans if p.get("media") and not p["media"].get("presse")), len(ecrans)


def controle_images(script, dossier, B, journal=print, deja=None, sujet="", sans_ia=False):
    """Niveau 3. Boucle jusqu'à ce qu'AUCUNE image ne pose problème ; seuls les écrans fautifs changent d'image."""
    deja = deja if deja is not None else {p["media"]["id"] for p in script["phrases"] if p.get("media") and p["media"].get("id")}
    for tour in range(5):
        lots, fautifs = [], {}
        for i, p in enumerate(script["phrases"]):
            m = p.get("media")
            if not m or m["type"] == "carte" or m.get("presse"):      # carte et titre de presse : écrans fabriqués par nous
                continue
            try:
                img = _image_de(m, dossier, f"controle{i:02d}.jpg")
                lum, net = mesures_image(img)
            except Exception as e:
                fautifs[i] = (f"image illisible ({str(e)[:70]})", ""); continue
            if lum < 20:
                fautifs[i] = ("écran presque noir", "")
            elif net < 6:
                fautifs[i] = ("image unie ou floue", "")
            elif m.get("citation"):                        # extrait de la vidéo d'origine : c'est l'événement lui-même
                p["_valide"] = True
            else:
                lots.append((i, img, p["ecrit"]))
        avis = {}
        if sans_ia and tour == 0:
            B.saute("regard de l'IA sur les images (mode secours)")
        for essai in range(0 if sans_ia else 5):          # IA occupée (5 vidéos à la fois) : on attend de plus en plus
            try:
                avis = juger_images(lots, sujet, journal) if lots else {}
                break
            except ia.AucuneIA as e:
                if essai == 4:
                    B.saute(f"regard de l'IA sur les images (IA indisponible : {str(e)[:120]})")
                else:
                    import time; time.sleep(60 * (essai + 1))
        for i, a in avis.items():
            rapport = str(a.get("rapport") or "").lower()
            hors_sujet = rapport == "aucun" or (not rapport and a.get("colle") is False)   # « autre aspect du sujet » = bon
            if script["phrases"][i].get("_garde_2e_avis") and not a.get("texte_etranger"):
                continue                                   # déjà jugée deux fois : gardée (sinon boucle sans fin)
            if hors_sujet or a.get("texte_etranger"):
                fautifs[i] = (a.get("probleme") or "image qui ne colle pas", a.get("recherche") or "")
        for i, _, _ in lots:                               # validée par l'IA : peut servir sur un autre écran
            if i not in fautifs and (avis or sans_ia):
                script["phrases"][i]["_valide"] = True
        regles = {uid(script, i) for i in fautifs}
        for l in B.ouverts("images"):                      # revérifié : plus de problème sur ce passage
            if l["ecran"] not in regles:
                B.fermer("images", l["ecran"])
        if not fautifs:
            break
        journal(f"  contrôle des images (tour {tour + 1}) : {len(fautifs)} écran(s) à changer : "
                + ", ".join(f"écran {i + 1} ({str(pb)[:50]})" for i, (pb, _) in fautifs.items()))
        images_lues = {i: img for i, img, _ in lots}
        for i, (probleme, recherche) in fautifs.items():
            p = script["phrases"][i]
            if p.get("media") and i in images_lues:         # gardée en mémoire pour un éventuel 2e avis
                copie = os.path.join(dossier, f"rejetee{i:02d}-{len(p.get('_rejetees') or [])}.jpg")
                shutil.copyfile(images_lues[i], copie)       # l'image du contrôle est réécrite au tour suivant
                p.setdefault("_rejetees", []).append(dict(media=p["media"], img=copie))
            l = B.ouvrir("images", probleme, uid(script, i))
            l["solution"] = nouvelle_image(script, i, dossier, deja, journal, recherche, sujet)
            if p.get("_garde_2e_avis"):
                B.fermer("images", uid(script, i))
    illustres, total = part_illustree(script)              # une vidéo presque sans images n'a JAMAIS 100/100
    journal(f"  écrans illustrés : {illustres}/{total}")
    if total and illustres < 0.7 * total:
        B.ouvrir("images", f"trop peu d'images : {illustres} écran(s) illustré(s) sur {total}", None, "grave")
    else:
        B.fermer("images", None)
    return script


# ------------------------------------------------------------------ 4. vidéo finie
def _probe(fichier):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                                            "-of", "json", fichier]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    return float(d["format"]["duration"]), v.get("width"), v.get("height"), any(s["codec_type"] == "audio" for s in d["streams"])


def ecrans_noirs(fichier, debuts):
    """Écrans où la vidéo est noire plus d'une demi-seconde."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", fichier, "-vf", "blackdetect=d=0.5:pix_th=0.08", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    out = set()
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr):
        milieu = (float(a) + float(b)) / 2
        out.add(max(k for k, d in enumerate(debuts) if d <= milieu))
    return out


def sous_titres_ecoutes(fichier, phrases, debuts):
    """Écrans où la vidéo finie, réécoutée par Whisper, ne dit pas la phrase prévue (moins de 60 % des mots)."""
    entendus = V.mots_entendus(fichier, " ".join(str(p.get("ecrit") or "") for p in phrases))
    out = {}
    for i, p in enumerate(phrases):
        a, b = debuts[i] - 0.2, debuts[i] + p["duree"] + 0.3
        mots = [m for m in entendus if a <= (m[1] + m[2]) / 2 <= b]
        r = V.compris(p, mots)
        if r < 0.6:
            out[i] = r
    return out


CONSIGNE_FINALE = """Tu contrôles des images d'une vidéo TikTok TERMINÉE (textes et sous-titres incrustés compris). Pour chaque
image, réponds : "titre_coupe" (un texte coupé au bord ou qui dépasse), "chevauchement" (deux textes AJOUTÉS l'un sur l'autre :
gros titre, étiquette, sous-titres ; ou un texte sur un visage), "illisible" (sous-titre ou titre impossible à lire),
"probleme" (quelques mots, sinon ""). Un texte qui fait partie de l'IMAGE de fond (article de presse, panneau, affiche) n'est
PAS un chevauchement tant que les sous-titres restent lisibles. Sur un extrait d'une vidéo d'un média (logo, bandeau
« @compte » en haut), les textes et sous-titres de CETTE vidéo d'origine font partie de l'image : seuls NOS sous-titres (gros,
sur bandeau noir) et NOTRE titre jaune comptent.
Réponds uniquement en JSON : {"images": [{"n": numéro, "titre_coupe": …, "chevauchement": …, "illisible": …, "probleme": "…"}]}"""


def controle_video(fichier, script, dossier, B, journal=print, leger=False, sans_ia=False, seulement=None, anime=False):
    """Niveau 4. Renvoie {n° d'écran (ou None = toute la vidéo): (problème, action)} ;
    action = "image", "titre", "voix", "allonger" (trop court) ou "refaire" (format, son)."""
    from . import montage
    ph = script["phrases"]; debuts, total = montage.debuts_et_total(ph)
    fautifs = {}
    duree, w, h, son = _probe(fichier)
    if (w, h) != (1080, 1920) or not son:
        fautifs[None] = (f"format {w}×{h}" + ("" if son else ", pas de son"), "refaire")
    if duree < 61 and not leger and not script.get("_allonger_impossible"):     # (l'essai sans réseau est court)
        # TikTok ne paie que les vidéos de PLUS d'1 minute : 61 s au moins, avec une marge (texte visé : 62 s)
        fautifs[None] = (f"vidéo de {duree:.0f} s : pas plus d'1 minute (pas payée par TikTok)", "allonger")
    for i in ([] if anime else ecrans_noirs(fichier, debuts)):   # nouveau style : fonds sombres voulus, rien à remplacer
        if ph[i].get("media"):
            fautifs[i] = ("écran noir dans la vidéo finie", "image")
    # (22/12, n° 10) niches dessinées : chaque voix a déjà eu ses 3 prises AVANT le dessin (la meilleure est gardée) ; une prise
    # de plus ici changeait la durée et faisait redessiner presque toute la vidéo (Rome empire : 89 min) → signalée, c'est tout
    figee = anime and script.get("format") in ("histoire", "et_si")
    for i, p in enumerate(ph):
        if p.get("_voix_defaut") and not figee:
            fautifs[i] = (p["_voix_defaut"], "voix")
    if leger:                                             # essai sans réseau : contrôles techniques seulement
        return fautifs
    try:
        for i, r in sous_titres_ecoutes(fichier, ph, debuts).items():
            if figee:
                # la phrase seule (sans musique) est bien comprise : c'est Whisper que la musique gêne, pas la voix
                seule = V.compris(ph[i])
                if seule < V.SEUIL_COMPRIS:
                    B.ouvrir("voix", f"voix à écouter : phrase comprise à {seule:.0%}", uid(script, i), "moyen")
                continue
            fautifs[i] = (f"voix et sous-titres ne correspondent pas ({r:.0%})", "voix")
    except Exception as e:
        B.saute(f"réécoute des sous-titres ({str(e)[:60]})")
    lots = []
    for i in range(len(ph)):
        if i in fautifs or (seulement is not None and i not in seulement):
            continue                                       # (tours suivants) seuls les écrans refaits sont regardés de nouveau
        img = os.path.join(dossier, f"final{i:02d}.jpg")
        # (20/12, porte 3 : Yellowstone, compteurs jugés « faux » à 12 592 ou 0 alors qu'ils défilaient vers le bon chiffre →
        # écrans redessinés pour rien) : une vidéo DESSINÉE est regardée à la FIN de chaque phrase, animations terminées
        t = debuts[i] + (max(0.5, float(ph[i]["duree"]) - 0.35) if anime else min(1.2, ph[i]["duree"] / 2))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", fichier, "-frames:v", "1", "-vf", "scale=540:-2",
                        "-q:v", "4", img], check=False)
        if os.path.exists(img) and os.path.getsize(img) > 0:
            lots.append((i, img))
    if anime and (script.get("animation") or {}).get("style") == "histoire":
        # (12/12) cartes de l'Histoire : frontières tirées des données (historical-basemaps), rien à juger comme une 3D
        return fautifs
    if figee and script.get("_3d_regarde"):
        return fautifs                                    # (22/12) planches déjà regardées par l'IA avant le dessin (mêmes images)
    if anime:                                             # reconstitution 3D : une IA regarde chaque plan (27/11)
        # (28/11) déjà regardée sur images fixes AVANT le rendu, et regardée de NOUVEAU ici sur la vidéo finie (idée de
        # l'auteur) : une correction ne redessine que les passages changés (realisateur.rendre_partiel)
        return _regarder_anime(lots, script, fautifs, B, journal, sans_ia)
    if sans_ia:
        B.saute("regard de l'IA sur la vidéo finie (mode secours)")
    for essai in range(0 if sans_ia else 3):
        try:
            for k in range(0, len(lots), 5):
                paquet = lots[k:k + 5]
                d, _ = ia.regarder_json(CONSIGNE_FINALE, "\n".join(f"Image {j + 1} = écran {n}" for j, (n, _) in enumerate(paquet)),
                                        [c for _, c in paquet], journal=journal)
                for r in d.get("images") or []:
                    try:
                        n = paquet[int(r.get("n")) - 1][0]
                    except (TypeError, ValueError, IndexError):
                        continue
                    if r.get("titre_coupe") or r.get("chevauchement") or r.get("illisible"):
                        # titre déjà raccourci puis retiré et toujours un problème : c'est l'IMAGE qui gêne, on la change
                        # (la vidéo du GTA du 24/11 a tourné 7 tours de suite sur un titre déjà retiré)
                        deja_vu = next((l for l in B.ouverts("video") if l["ecran"] == uid(script, n)), None)
                        citation = (script["phrases"][n].get("media") or {}).get("citation")
                        if citation and deja_vu and (deja_vu.get("essais", 1) >= 2 or not script["phrases"][n].get("ecran")):
                            # extrait de l'événement : JAMAIS remplacé pour un texte de la vidéo d'origine (vidéo CAN du
                            # 25/11 : l'accroche d'Al Jazeera remplacée par une photo Wikipédia, 12 tours, 56 min) ;
                            # nos sous-titres sont sur bandeau noir, donc lisibles
                            continue
                        action = "image" if deja_vu and deja_vu.get("essais", 1) >= 2 else "titre"
                        fautifs[n] = (r.get("probleme") or "texte mal placé", action)
            break
        except ia.AucuneIA as e:
            if essai == 2:
                B.saute(f"regard de l'IA sur la vidéo finie (IA indisponible : {str(e)[:120]})")
            else:
                import time; time.sleep(60 * (essai + 1))
    return fautifs


CONSIGNE_3D = """Tu contrôles une RECONSTITUTION 3D animée (style maquette) d'un fait divers, pour une vidéo TikTok. Pour chaque
image on te donne la phrase dite à ce moment. Signale seulement les VRAIS défauts visibles :
- "flotte" : un véhicule, un bâtiment ou une personne en l'air alors qu'il devrait être au sol (un AVION, un hélicoptère ou un
  oiseau EN VOL au-dessus de la ville est normal : ce n'est jamais « flotte ») ;
- "camera" : la caméra est dans un mur, un objet ou le sol, ou l'image est presque entièrement bouchée par un objet / de la fumée ;
- "vide" : l'image ne montre presque rien (ciel vide, sol vide, noir) ;
- "incoherent" : ce qu'on voit contredit la phrase (ex. un choc alors que la phrase parle des secours, un véhicule intact alors
  qu'il vient d'exploser) ;
- "texte" : un encadré ou une étiquette cache l'action principale.
Une maquette simple, des couleurs vives, des flammes en particules sont NORMALES : ce ne sont pas des défauts. Une CARTE
satellite (vue de la Terre d'en haut, pays ou ville repérés) est TOUJOURS une image de jour, même pour un drame de nuit : ce
n'est pas un défaut (r15). Une carte qui situe le lieu pendant une phrase de date / de lieu n'est pas incohérente. Un grand
PANNEAU D'EXPLICATION animé (motion design : puce, chiffres, flèche entre deux pays, bourse, fiche « qui est qui ») posé
par-dessus la scène est VOULU : ce n'est jamais un défaut « texte » ni « vide » (05/12).
Réponds uniquement en JSON : {"images": [{"n": 1, "defaut": "aucun" | "flotte" | "camera" | "vide" | "incoherent" | "texte",
"explication": "…"}]}"""
# (06/12) liste des erreurs physiques des bancs d'essai publics : un de ces défauts = « incoherent » (ou « flotte »)
from .listes_de_reference import texte_lois as _texte_lois  # noqa: E402
CONSIGNE_3D += "\n" + _texte_lois() + "\nUne de ces erreurs bien visible = « incoherent » (« flotte » pour un objet en l'air)."


CONSIGNE_MOTION = """Tu contrôles une vidéo TikTok en MOTION DESIGN (planches animées : silhouette dessinée d'une
personne avec son nom, bulle de citation, chiffres, puce, flèche entre deux pays, horloge, liste). Ce n'est PAS une scène 3D :
le fond animé, les silhouettes simples et les grands textes sont VOULUS. Pour chaque image on te donne la phrase dite. Signale
seulement les VRAIS défauts visibles :
- "texte" : un texte coupé, qui déborde de l'écran, qui en chevauche un autre ou illisible ;
- "incoherent" : la planche contredit la phrase (autre personne, autre chiffre, autre pays) ;
- "vide" : l'image ne montre presque rien.
L'image est prise à la FIN de la phrase : un chiffre peut être écrit sans unité ni phrase autour, c'est voulu ; un chiffre
DIFFÉRENT de celui de la phrase est un défaut.
Réponds uniquement en JSON : {"images": [{"n": 1, "defaut": "aucun" | "texte" | "incoherent" | "vide", "explication": "…"}]}"""


def est_motion(script):
    """Vidéo en motion design plein écran (06/12, Nvidia r6 : jugée avec la consigne de la 3D → « 11 passages à corriger »)."""
    return (script.get("animation") or {}).get("style") == "explication"


def _regarder_anime(lots, script, fautifs, B, journal, sans_ia):
    """Regard de l'IA sur la vidéo 3D finie (avant : aucun, les défauts n'étaient vus que par l'auteur). Un plan fautif est
    rendu au robot (`principal` : plan large au 1er tour, action retirée au 2e)."""
    lots = [(n, c) for n, c in lots if n is None or n < len(script["phrases"]) - 1]   # (r13) jamais l'écran de la question
    if sans_ia or not lots:
        if sans_ia:
            B.saute("regard de l'IA sur la reconstitution 3D (mode secours)")
        return fautifs
    ph = script["phrases"]
    for essai in range(3):
        try:
            for k in range(0, len(lots), 5):
                paquet = lots[k:k + 5]
                from .temoins import resume as _vu       # (29/11) les VRAIES vidéos de l'événement servent de référence
                ref = _vu(script.get("_visuel"))
                entete = "" if est_motion(script) or not ref else (
                    f"RÉFÉRENCE — les vraies vidéos et photos de l'événement montrent : {ref}. Un écart flagrant avec cette "
                    "référence (jour au lieu de nuit, mauvais véhicule, mauvaise couleur, mauvais état) est un défaut « incohérence ».\n")
                d, qui = ia.regarder_json(CONSIGNE_MOTION if est_motion(script) else CONSIGNE_3D,
                                          entete + "\n".join(f"Image {j + 1} = phrase « {ph[n]['ecrit']} »" for j, (n, _) in enumerate(paquet)),
                                          [c for _, c in paquet], journal=journal)
                for r in d.get("images") or []:
                    try:
                        n = paquet[int(r.get("n")) - 1][0]
                    except (TypeError, ValueError, IndexError):
                        continue
                    if str(r.get("defaut") or "aucun").lower() not in ("aucun", "none", "ok", ""):
                        nature = "motion design" if est_motion(script) else "3D"      # (17/12) jamais « 3D » pour une planche
                        fautifs[n] = (f"{nature} : {r.get('defaut')} — {str(r.get('explication') or '')[:120]}", "anime")
            return fautifs
        except ia.AucuneIA as e:
            if essai == 2:
                B.saute(f"regard de l'IA sur la reconstitution 3D (IA indisponible : {str(e)[:120]})")
            else:
                import time; time.sleep(60 * (essai + 1))
    return fautifs


def regarder_3d_avant_rendu(script, sb, debuts, dossier, B, journal=print, sans_ia=False):
    """(28/11) Une image fixe par phrase filmée en 3D, dessinée en quelques secondes, regardée par l'IA AVANT le rendu
    complet. Renvoie les plans fautifs (même forme que controle_video)."""
    from . import realisateur
    if sans_ia:
        return {}
    ph = script["phrases"]
    bases = sorted((s_ for s_ in sb.get("scenes") or [] if s_.get("type") in realisateur.BASES), key=lambda s_: s_.get("debut", 0))
    temps, numeros = [], []
    for i, p in enumerate(ph):
        t = debuts[i] + min(1.2, (p.get("duree") or 2) / 2)
        decor = next((s_ for s_ in reversed(bases) if s_.get("debut", 0) <= t), None)
        if decor and decor.get("type") == "3d":
            temps.append(t); numeros.append(i)
        elif est_motion(script) and i < len(ph) - 1:      # (22/12) motion design : l'image de la FIN de la phrase
            temps.append(debuts[i] + max(0.5, float(p.get("duree") or 2) - 0.35)); numeros.append(i)
    if not temps:
        return {}
    try:
        fichiers = realisateur.apercus(sb, temps, os.path.join(dossier, "apercus"), journal)
    except Exception as e:
        B.saute(f"images fixes de la 3D ({str(e)[:80]})")
        return {}
    lots = [(i, f) for i, f in zip(numeros, fichiers) if os.path.exists(f) and os.path.getsize(f) > 0 and i < len(ph) - 1]
    return {i: v for i, v in _regarder_anime(lots, script, {}, B, journal, False).items() if v[1] == "anime"}


def corriger_anime(script, fautifs, tour, journal=print):
    """Plans 3D signalés : 1er tour = la caméra passe en plan large ; ensuite = les actions de cette phrase sont retirées
    (sauf le feu / l'explosion qui portent le récit) et ses étiquettes enlevées. Renvoie le nombre de plans changés."""
    anim, n = script.get("animation") or {}, 0
    if est_motion(script):                              # (06/12) motion design : la planche de la phrase est refaite
        from . import explication
        ks = sorted(i for i, (_, a) in fautifs.items() if a == "anime" and i is not None)
        if ks:
            explication.refaire_planches(script, ks, journal)
        return len(ks)
    for i, (probleme, action) in fautifs.items():
        if action != "anime" or i is None:
            continue
        for sc in anim.get("scenes") or []:
            if sc.get("type") != "3d":
                continue
            if tour == 0:                               # clés toujours en texte : un mélange 3 / "3" faisait planter le
                cad = {str(k): v for k, v in (sc.get("cadres") or {}).items()}   # rendu 7 fois (Gizeh r3, 28/11)
                cad[str(i)] = "large"; sc["cadres"] = cad; n += 1
            else:
                avant = len(sc.get("actions") or [])
                # (Gizeh r9, 28/11 : l'IA « ne voit pas le bulldozer » → l'extinction et le bulldozer étaient retirés, les
                # épaves brûlaient jusqu'à la fin) jamais retirés : le cœur du récit, l'extinction, l'arrosage, et ce que
                # font les secours et les engins (les retirer rend la scène encore plus fausse)
                types = {o.get("id"): o.get("type") for o in sc.get("objets") or []}
                sc["actions"] = [a for a in sc.get("actions") or [] if str(a.get("phrase")) != str(i)
                                 or a.get("faire") in ("bruler", "exploser", "heurter", "se_coucher", "deverser", "eteindre", "arroser")
                                 or types.get(a.get("objet")) in ("bulldozer", "police", "ambulance", "pompiers", "personne", "foule")]
                n += avant != len(sc["actions"])
        for sc in anim.get("scenes") or []:
            if i in (sc.get("phrases") or []) and tour > 0:
                sc["etiquettes"] = []
    journal(f"  reconstitution : {n} plan(s) corrigé(s) ({'plan large' if tour == 0 else 'actions retirées'})")
    return n


def phrase_absurde(t):
    """Phrase qui n'en est pas une : moins de 3 vrais mots, ou surtout des chiffres (« 18 7 18 », vidéo CAN r13 du 25/11)."""
    mots = re.findall(r"[A-Za-zÀ-ÿ]{2,}", t or "")
    chiffres = re.findall(r"\d+", t or "")
    return len(mots) < 3 or len(chiffres) > len(mots)


def simplification_valable(avant, apres, articles=()):
    """Une phrase simplifiée par l'IA doit rester une vraie phrase et parler de la même chose : au moins 1 mot sur 3 de
    l'ancienne phrase (sans les petits mots), AUCUN nombre ni nom propre nouveau, pas plus longue de moitié, et ses mots
    importants doivent se retrouver dans l'ancienne phrase ou dans les articles.
    (Vidéo Nvidia du 05/12 : la « phrase » à simplifier était « 2025. », sans aucun mot ; tout était alors accepté, et une
    petite IA a répondu par 3 phrases sur une éclipse solaire. Une phrase sans mot n'est jamais simplifiée.)"""
    if not apres.strip() or phrase_absurde(apres):
        return False
    a = {m.lower() for m in re.findall(r"[A-Za-zÀ-ÿ]{4,}", avant)}
    b = {m.lower() for m in re.findall(r"[A-Za-zÀ-ÿ]{4,}", apres)}
    if not a or len(a & b) < max(1, len(a) // 3):
        return False
    if len(apres.split()) > max(8, 1.5 * len(avant.split())) or len(re.findall(r"[.!?](?:\s|$)", apres.strip())) > 1:
        return False
    if set(re.findall(r"\d+", apres)) - set(re.findall(r"\d+", avant)):
        return False
    noms = lambda t: {m for m in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÀ-Ý][a-zà-ÿ]{2,}", t.strip())}
    if noms(apres) - noms(avant) - {m.capitalize() for m in a}:
        return False
    corpus = " ".join(str(x.get("texte") or x.get("resume") or "") + " " + str(x.get("titre") or "") for x in articles or []).lower()
    if corpus:
        nouveaux = [m for m in b - a if len(m) >= 6]
        if nouveaux and sum(m in corpus for m in nouveaux) < len(nouveaux) / 2:
            return False
    return True


CONSIGNE_SIMPLIFIER = """Réécris cette phrase d'une vidéo TikTok avec des mots plus simples et plus courts, faciles à prononcer
pour une voix de synthèse (pas de sigle, pas de nom étranger difficile si on peut l'éviter), en gardant exactement le même fait.
Réponds uniquement en JSON : {"voix": "nombres en lettres", "ecrit": "nombres en chiffres"}"""


def corriger_ecrans(script, fautifs, dossier, B, journal=print, nom_voix="", vitesse=0.8, articles=()):  # noqa: C901
    """Corrige les seuls passages fautifs, avec une échelle de solutions (la dernière marche à coup sûr) ; le montage ne
    refera que ces écrans. Lève LookupError si la vidéo reste trop courte (sujet abandonné, jamais de vidéo trop courte)."""
    deja = {p["media"]["id"] for p in script["phrases"] if p.get("media") and p["media"].get("id")}
    ph = script["phrases"]
    for i, (probleme, action) in sorted(fautifs.items(), key=lambda x: -(x[0] if x[0] is not None else -1)):
        if i is None:
            l = B.ouvrir("video", probleme, None, "grave")
            if action == "allonger":
                if l["essais"] > 3:                         # jamais d'abandon : la vidéo reste marquée « à vérifier »
                    script["_allonger_impossible"] = True
                    continue
                avant = len(ph)
                try:
                    controle_texte_ajout(script, articles, journal)
                except ia.AucuneIA:
                    continue
                for k in range(len(ph)):
                    if "duree" not in ph[k]:                # phrases ajoutées : voix et image
                        ph[k]["son"] = os.path.join(dossier, f"voix_ajout{uid(script, k):02d}.wav")
                        V.preparer([ph[k]], nom_voix, vitesse, journal, memoire=os.path.join(dossier, "memoire_voix"))
                        ph[k]["media"] = images.trouver(ph[k].get("image", ""), dossier, 70 + k, deja, journal,
                                                        script.get("theme_image", ""), entite=ph[k].get("entite", ""),
                                                        generiques=script.get("images_generiques", False))
                l["solution"] = f"{len(ph) - avant} phrase(s) de faits ajoutée(s)"
            else:
                for q in ph:
                    q.pop("_sig", None)                     # tout l'écran est refait
                l["solution"] = "vidéo refaite"
            continue
        p = ph[i]; cle = uid(script, i)
        niveau = "voix" if action == "voix" else "video"
        l = B.ouvrir(niveau, probleme, cle, "grave" if action == "voix" else "moyen")
        if action == "image":
            l["solution"] = nouvelle_image(script, i, dossier, deja, journal)
        elif action == "titre":
            p["ecran"] = " ".join((p.get("ecran") or "").split()[:2])[:14] if l["essais"] == 1 else ""
            l["solution"] = "titre raccourci" if p["ecran"] else "titre retiré"
        elif action == "voix":
            # (Gizeh r15 du 29/11 : la MÊME phrase refaite une fois par tour, 4 tours, chaque fois toute la 3D redessinée
            # — 30 min perdues — et jamais réussie) : toute l'échelle est montée ICI, sans rien redessiner (une prise de
            # voix se contrôle seule par Whisper) : nouvelle prise → mots simplifiés → phrase retirée ; la vidéo n'est
            # redessinée qu'UNE fois après
            # (20/12, porte 3 : Rome empire, les phrases datées « av. J.-C. » redites 6 fois chacune, 60 min, et chaque
            # prise changeait la durée → 13 morceaux sur 14 redessinés) : vidéo des niches = 2 prises au plus, une par tour
            niche = script.get("format") in ("histoire", "et_si")
            plafond = 2 if niche else 6
            if l.get("prises", 0) >= plafond:            # prises épuisées : on ne redessine plus la vidéo pour rien
                journal(f"  écran {i + 1} : voix toujours imparfaite après {plafond} prises, laissée au bulletin")
                if niche:                                # souvent une date ancienne ou un nom propre mal transcrit par Whisper :
                    l["gravite"] = "moyen"               # signalé (à écouter), pas bloquant
                continue
            for k in range(1 if niche else 3):
                n = l["prises"] = l.get("prises", 0) + 1
                from . import coherence
                if n >= 3 and 0 < i < len(ph) - 1 and _duree_sans(ph, i) >= 62 and not coherence.phrase_essentielle(p.get("ecrit")) \
                        and not porte_le_recit(script, p.get("ecrit")):
                    commun.retirer_phrase(script, i)     # dernier recours : la phrase est retirée (vidéo assez longue)
                    l.update(solution="phrase retirée", corrige=True)
                    break
                if n in (1, 2) or n > 4:
                    try:
                        d, _ = ia.demander_json(CONSIGNE_SIMPLIFIER, p["ecrit"], temperature=0.6, journal=journal)
                        if simplification_valable(p["ecrit"], str(d.get("ecrit") or d.get("voix") or ""), articles):
                            p["voix"] = nombres.dire_les_nombres(str(d["voix"])); p["ecrit"] = str(d.get("ecrit") or d["voix"])
                            l["solution"] = "phrase simplifiée puis refaite"
                        else:                              # réponse absurde de l'IA (« 18 7 18 », vidéo CAN r13) : refusée
                            journal(f"  écran {i + 1} : simplification refusée (« {str(d.get('ecrit') or d.get('voix'))[:40]} »)")
                    except ia.AucuneIA:
                        pass
                p.pop("mots", None); p.pop("_voix_defaut", None)
                V.oublier(p, nom_voix, vitesse, os.path.join(dossier, "memoire_voix"))
                V.preparer([p], nom_voix, vitesse, journal, memoire=os.path.join(dossier, "memoire_voix"))
                l.setdefault("solution", "voix refaite")
                if not p.get("_voix_defaut"):
                    break


def porte_le_recit(script, ecrit):
    """(15/12, vidéo de Rome : « En 31 av. J.-C., Octave écrase Marc Antoine à Actium » et « En 27 av. J.-C., Octave devient
    Auguste » retirées pour une voix imparfaite → « Le nouveau maître instaure le principat » sans dire qui) : dans les
    niches, une phrase qui porte une date ou un nom propre fait avancer le récit : jamais retirée pour la voix."""
    if script.get("format") not in ("histoire", "et_si"):
        return False
    t = str(ecrit or "")
    return bool(re.search(r"\d", t) or re.search(r"(?<=\s)[A-ZÉÈÀÂÔÎ][a-zéèêëàâîïôöûüç'-]{2,}", t))


def _duree_sans(ph, i):
    """Durée de la vidéo sans la phrase i : durées RÉELLES des voix quand elles existent (r15 : l'estimation à 3,5 mots/s
    disait moins de 62 s pour une vidéo de 71 s → la phrase n'était jamais retirée), sinon l'estimation."""
    reste = ph[:i] + ph[i + 1:]
    if all(q.get("duree") for q in reste):
        return sum(float(q["duree"]) + float(q.get("_pause") or 0.18) for q in reste) + 1.0
    return duree_estimee(reste)


def place_ajout(a, ph):
    """(29/11, r13 : « 40 ambulances ont été dépêchées » ajouté APRÈS la réouverture de la route et l'enquête) : une phrase
    ajoutée va à sa place dans l'ordre du récit (« apres » donné par l'IA), jamais avant l'accroche ni après la question."""
    try:
        k = int(a.get("apres")) + 1
    except (TypeError, ValueError):
        return len(ph) - 1
    return max(1, min(len(ph) - 1, k))


def controle_texte_ajout(script, articles, journal=print):
    """Ajoute 2 à 4 phrases de faits (pour une vidéo trop courte), sans toucher aux autres."""
    ph = script["phrases"]
    texte = "TEXTE :\n" + "\n".join(f"{k}. {p['ecrit']}" for k, p in enumerate(ph))
    texte += "\n\nÀ CORRIGER :\n- AJOUTER 2 à 4 phrases de faits : la vidéo fait moins d'1 minute"
    from .ecrire import _articles_texte                # (15/12, F) chaque section des pages a sa place
    texte += "\n\nARTICLES :\n" + _articles_texte(articles, 12000)
    d, _ = ia.demander_json(CONSIGNE_REECRIRE, texte, temperature=0.5, journal=journal, grand=True)
    ajouts = d.get("ajouts") or []
    if not ajouts:
        journal(f"  ajout de faits : réponse sans « ajouts » (clés : {', '.join(list(d)[:6]) or 'aucune'})")
    if isinstance(ajouts, dict):
        ajouts = list(ajouts.values())
    for a in ajouts:
        if isinstance(a, str):
            a = dict(ecrit=a)
        if isinstance(a, dict) and not str(a.get("voix") or "").strip():
            a["voix"] = str(a.get("ecrit") or a.get("texte") or "")   # (20/12, Yellowstone : ajouts sans « voix » = 0 ajouté)
        if isinstance(a, dict) and str(a.get("voix") or "").strip() and not phrase_absurde(str(a.get("ecrit") or a["voix"])) \
                and len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", str(a.get("ecrit") or a["voix"]))) >= 5:
            commun.inserer_phrase(script, place_ajout(a, ph), dict(voix=nombres.dire_les_nombres(str(a["voix"])), ecrit=str(a.get("ecrit") or a["voix"]),
                                               ecran=str(a.get("ecran") or "")[:24], image=str(a.get("image") or script.get("theme_image", "")),
                                               entite=str(a.get("entite") or "")[:80]))


# ------------------------------------------------------------------ 5. avant publication
class Refusee(Exception):
    """Le contrôle avant publication a trouvé un problème : la vidéo n'est pas envoyée."""


def verifier_et_envoyer(v, R, forcer=False):
    """Contrôle avant publication, puis envoi par Buffer. Lève Refusee si un problème bloque."""
    from . import publier
    description_secours(v)
    pb = avant_publication(v, R, forcer)
    if pb:
        raise Refusee("contrôle avant publication : " + " ; ".join(pb))
    return publier.envoyer(v, R)


# ------------------------------------------------------------------ extraits perdus (exigence de l'auteur du 25/11)
def _base(m):
    return str((m or {}).get("id", "")).split("-suite")[0]


def extraits_perdus(script):
    """Extraits VIDÉO de l'événement trouvés pour cette vidéo (`script["_citations_toutes"]`) qui ne sont PLUS à l'écran
    alors qu'un écran montre autre chose qu'un extrait (photo, titre de presse, écran de texte…) : ils ont été « perdus »
    en route (vidéo CAN r10 du 25/11 : texte refait, extraits BBC / franceinfo remplacés par des timbres)."""
    ph = script["phrases"]
    montres = {_base(p.get("media")) for p in ph if (p.get("media") or {}).get("citation")}
    places = [i for i, p in enumerate(ph[:-1]) if not (p.get("media") or {}).get("citation")
              and (p.get("media") or {}).get("type") != "carte"]
    perdus = [m for m in script.get("_citations_toutes") or [] if m.get("type") == "video" and _base(m) not in montres
              and m.get("chemin") and os.path.exists(m["chemin"])]
    return perdus[:len(places)]


def reposer_extraits(script, journal=print):
    """Remet chaque extrait perdu à l'écran, à la place de ce qui montre le moins l'événement : écran de texte d'abord,
    puis titre de presse, puis photo ou vidéo qui n'est pas de l'événement (jamais la carte ni la question finale).
    Renvoie le nombre d'extraits remis."""
    perdus = extraits_perdus(script)
    if not perdus:
        return 0
    ph = script["phrases"]

    def rang(i):
        m = ph[i].get("media") or {}
        return 0 if not m else 1 if m.get("presse") else 2 if m.get("type") == "photo" else 3
    places = sorted([i for i, p in enumerate(ph[:-1]) if not (p.get("media") or {}).get("citation")
                     and (p.get("media") or {}).get("type") != "carte"], key=lambda i: (rang(i), i))
    for m, i in zip(perdus, places):
        ph[i]["media"] = dict(m, suite=False, reelle=True); ph[i]["_valide"] = True; ph[i].pop("_sig", None)
        journal(f"  extrait perdu remis à l'écran {i + 1} : @{m.get('compte')} ({_base(m)})")
    return min(len(perdus), len(places))


def description_secours(v):
    """Description vide (vidéo de l'arche du 25/11) : écrite à partir du titre et de la question, au lieu de bloquer."""
    if not str(v.get("description") or "").strip():
        q = str(v.get("question") or "").strip()
        v["description"] = (f"{v.get('titre', '').strip()} 👀" + (f"\n{q}" if q else "")).strip()
    return v["description"]


def lien_en_ligne(url):
    """La vidéo se télécharge-t-elle ? (début du fichier seulement : GitHub répond 401 à une demande HEAD, 25/11)"""
    req = urllib.request.Request(url, headers={"User-Agent": "buzz-insolite-robot/1.0", "Range": "bytes=0-1023"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status < 400 and bool(r.read(1024))


def regles_encore(v):
    """(05/12, vidéo Nvidia : « écran 17 : vous au lieu de tu » alors que ce « vous » était dans une citation) : une règle de
    TEXTE notée à la fabrication est relue sur le texte de la vidéo avec les règles d'aujourd'hui ; un faux blocage, corrigé
    depuis dans le code, ne retient plus la vidéo. Les autres règles restent telles quelles."""
    import re
    from .regles import VOUVOIEMENT
    from .coherence import questions_ok
    from .texte_propre import nos_hashtags, sans_accent
    texte = v.get("texte") or []
    out = []
    for m in v.get("regles_non_respectees") or []:
        m = str(m)
        e = re.match(r"écran (\d+) : « vous » au lieu de « tu »", m)
        if e and 0 < int(e.group(1)) <= len(texte) and not VOUVOIEMENT.search(texte[int(e.group(1)) - 1]):
            continue
        # (11/12) blocages venus de règles FAUSSES, corrigées depuis : relus avec le code d'aujourd'hui
        if texte and re.search(r"questions? dans la vidéo|une seule question, à la fin", m) and questions_ok(texte):
            continue                                       # « Vrai ou faux ? » comptait comme une 2e question
        h = re.match(r"hashtag\(s\) mal écrit\(s\) : (.+)", m)
        if h and all(sans_accent(x.lstrip("#")).lower() in nos_hashtags() for x in h.group(1).split()):
            continue                                       # hashtags de NOS séries
        if re.search(r"deux planches identiques", m) and not planches_identiques_encore(v):
            continue                                       # comparaison trop grossière (deux planches « mot » différentes)
        r = re.match(r"écran (\d+) : rien de ce qui est dit n'est montré", m)
        if r and ecran_montre_encore(v, int(r.group(1)) - 1):
            continue                                       # (13/12) plongée 3D de l'Histoire oubliée par l'ancienne règle
        d = re.match(r"vidéo de (\d+) s : il faut PLUS", m)
        if d and (v.get("duree") or 0) >= 61:
            continue
        out.append(m)
    return out


def ecran_montre_encore(v, k):
    """(13/12, Mongols) relit le storyboard rangé : au milieu de la phrase k, une plongée 3D ou une carte avec territoires est
    à l'écran = la phrase est montrée (l'ancienne règle ne comptait pas les plongées). Sans storyboard : le blocage reste."""
    from .commun import lire
    sb = lire(f"storyboards/{v.get('id')}.json")
    if not isinstance(sb, dict) or not sb.get("coupes_images"):
        return False
    ips = sb.get("ips") or 30
    c = list(sb["coupes_images"]) + [round((sb.get("duree") or 0) * ips)]
    if not 0 <= k < len(c) - 1:
        return False
    t = (c[k] + c[k + 1]) / 2 / ips
    return any(sc.get("debut", 0) <= t < sc.get("fin", 0) and (
        (sc.get("type") == "plongee" and sc.get("plan")) or (sc.get("type") == "carte" and sc.get("formes")))
        for sc in sb.get("scenes") or [])


def planches_identiques_encore(v):
    """Relit le storyboard rangé de la vidéo (docs/donnees/storyboards) avec la comparaison complète d'aujourd'hui. Sans
    storyboard : on ne sait pas → le blocage reste."""
    from .commun import lire
    from .explication import identique
    sb = lire(f"storyboards/{v.get('id')}.json")
    if not isinstance(sb, dict):
        return True
    planches = [pl for sc in sb.get("scenes") or [] if isinstance(sc, dict) for pl in sc.get("planches") or [] if isinstance(pl, dict)]
    return any(identique(a, b) and not a.get("infos") for a, b in zip(planches, planches[1:]))


# (11/12, l'auteur : « quand je veux publier les vidéos, il ne veut pas ») règles de PRÉSENTATION : elles bloquent la
# publication automatique, mais jamais « Publier quand même » (choix de l'auteur, qui a regardé la vidéo). Les règles de
# FOND (fait introuvable dans les articles, accusation, vie privée, faits non vérifiés, hors sujet, raison inventée, extraits
# perdus, trop peu d'images) bloquent toujours.
PRESENTATION = re.compile(r"il faut PLUS d'1 minute|deux planches identiques|questions? dans la vidéo|une seule question, à la fin"
                          r"|hashtag|rien de ce qui est dit n'est montré|sans image \(écran de texte\)|image figée"
                          r"|jamais affiché|« \d+ [^»]*» affiché \(phrase|texte technique ou coupé|même passage que"
                          r"|caractère|mot coupé|titre absent|accroche mal écrite|répète|phrase de remplissage")


def avant_publication(v, R, forcer=False):
    """Liste des problèmes qui empêchent la publication (vide = on peut publier)."""
    pb = []
    if v.get("essai"):
        pb.append("vidéo d'essai")
    if (v.get("controles") or {}).get("graves_restants") and not forcer:
        pb.append("défaut grave non corrigé (voir le bulletin)")
    # JAMAIS publiée sans vraies images (exigence de l'auteur du 24/11 : « pas un simple écran bleu ou violet »), même avec
    # « Publier quand même » : au moins 70 % des écrans avec une vraie vidéo ou image.
    total = v.get("ecrans_total") or max(1, len(v.get("texte") or []) - 1)
    if (v.get("ecrans_illustres") or 0) < 0.7 * total:
        pb.append(f"trop peu de vraies images ({v.get('ecrans_illustres') or 0} écran(s) illustré(s) sur {total}) : à refaire")
    restantes = regles_encore(v)
    if restantes != (v.get("regles_non_respectees") or []):
        v["regles_non_respectees"] = restantes          # règle relue avec le code d'aujourd'hui : faux blocage levé
    bloquantes = [m for m in restantes if not (forcer and PRESENTATION.search(str(m)))]
    if bloquantes:                                        # règles de la vidéo (robot/regles.py) : jamais publiée sans elles
        pb.append("règle(s) non respectée(s) : " + " ; ".join(bloquantes)[:200])
    if v.get("extraits_perdus"):                          # JAMAIS publiée avec des extraits perdus, même « quand même »
        pb.append(f"{v['extraits_perdus']} extrait(s) de l'événement perdu(s) : à refaire")
    if (v.get("duree") or 0) < (20 if forcer else 58):     # « quand même » : TikTok accepte une vidéo de moins d'1 minute
        pb.append(f"vidéo trop courte ({v.get('duree', 0):.0f} s)")
    if not str(v.get("description") or "").strip():
        pb.append("description vide")
    tags = v.get("hashtags") or []
    if not 3 <= len(tags) <= 10:
        pb.append(f"{len(tags)} hashtag(s) (il en faut 3 à 10)")
    if not str(v.get("url", "")).startswith("https://"):
        pb.append("vidéo sans adresse publique")
    else:
        try:
            if not lien_en_ligne(v["url"]):
                pb.append("vidéo introuvable en ligne")
        except Exception as e:
            pb.append(f"vidéo injoignable ({str(e)[:60]})")
    if not str((R.get("publication") or {}).get("compte") or "").strip():
        pb.append("compte TikTok de Buffer non choisi (Réglages)")
    return pb
