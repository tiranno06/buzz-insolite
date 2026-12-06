"""(06/12) Noms chinois, japonais et coréens écrits en lettres latines → comment une voix FRANÇAISE doit les dire.

L'auteur, après la vidéo Nvidia (« Huang », « Alice Huang ») : « il ne faut plus jamais ce problème de phonétique ».
Cause : les dictionnaires (Wiktionnaire de 236 langues, CMUdict) rangent ces noms dans leur écriture d'ORIGINE (caractères
chinois, kana, hangeul), jamais en pinyin : « Zheng », « Xu », « Cao », « Xiaoping » n'y sont pas → le robot prenait la
prononciation ANGLAISE de CMUdict (« Zheng » → « zèng », « Xu » → « zou », « Cao » → « kaou »).
Remède COMPLET, sans deviner : les tables OFFICIELLES de transcription sont fermées et régulières :
  - chinois : le pinyin n'a que ~410 syllabes (toutes listées ici) → TOUT nom chinois est couvert ;
  - japonais : la transcription Hepburn suit les ~110 syllabes des kana ;
  - coréen : la romanisation révisée (et McCune-Reischauer : « Kim Jong-un ») suit un petit jeu de lettres.
Chaque nom est découpé en syllabes valides (sinon : pas de cette langue) puis chaque syllabe est écrite à la française,
comme les journalistes français les prononcent (« Xi Jinping » → « Chi Djinne-pinng », « Zhang » → « Djang »).
"""
import re
import unicodedata

# ------------------------------------------------------------------ chinois : TOUTES les syllabes du pinyin
SYLLABES = """a ai an ang ao ba bai ban bang bao bei ben beng bi bian biao bie bin bing bo bu ca cai can cang cao ce cei cen
ceng cha chai chan chang chao che chen cheng chi chong chou chu chua chuai chuan chuang chui chun chuo ci cong cou cu cuan cui
cun cuo da dai dan dang dao de dei den deng di dia dian diao die ding diu dong dou du duan dui dun duo e ei en eng er fa fan
fang fei fen feng fo fou fu ga gai gan gang gao ge gei gen geng gong gou gu gua guai guan guang gui gun guo ha hai han hang
hao he hei hen heng hong hou hu hua huai huan huang hui hun huo ji jia jian jiang jiao jie jin jing jiong jiu ju juan jue jun
ka kai kan kang kao ke kei ken keng kong kou ku kua kuai kuan kuang kui kun kuo la lai lan lang lao le lei leng li lia lian
liang liao lie lin ling liu lo long lou lu luan lun luo lv lve lü lüe ma mai man mang mao me mei men meng mi mian miao mie min
ming miu mo mou mu na nai nan nang nao ne nei nen neng ni nian niang niao nie nin ning niu nong nou nu nuan nuo nv nve nü nüe
o ou pa pai pan pang pao pei pen peng pi pian piao pie pin ping po pou pu qi qia qian qiang qiao qie qin qing qiong qiu qu
quan que qun ran rang rao re ren reng ri rong rou ru rua ruan rui run ruo sa sai san sang sao se sen seng sha shai shan shang
shao she shei shen sheng shi shou shu shua shuai shuan shuang shui shun shuo si song sou su suan sui sun suo ta tai tan tang
tao te teng ti tian tiao tie ting tong tou tu tuan tui tun tuo wa wai wan wang wei wen weng wo wu xi xia xian xiang xiao xie
xin xing xiong xiu xu xuan xue xun ya yan yang yao ye yi yin ying yo yong you yu yuan yue yun za zai zan zang zao ze zei zen
zeng zha zhai zhan zhang zhao zhe zhei zhen zheng zhi zhong zhou zhu zhua zhuai zhuan zhuang zhui zhun zhuo zi zong zou zu
zuan zui zun zuo""".split()
SYLLABES_SET = set(SYLLABES)

INITIALES = [("zh", "dj"), ("ch", "tch"), ("sh", "ch"), ("b", "b"), ("p", "p"), ("m", "m"), ("f", "f"), ("d", "d"), ("t", "t"),
             ("n", "n"), ("l", "l"), ("g", "g"), ("k", "k"), ("h", "h"), ("j", "dj"), ("q", "tch"), ("x", "ch"), ("r", "j"),
             ("z", "dz"), ("c", "ts"), ("s", "s"), ("y", ""), ("w", "")]
# finales écrites comme un Français les lit (« inne » = in, « inng » = ing, « eu » = e…)
FINALES = {"a": "a", "o": "o", "e": "eu", "ai": "aï", "ei": "eï", "ao": "ao", "ou": "o", "an": "anne", "en": "eunne",
           "ang": "ang", "eng": "eung", "ong": "ong", "er": "eur", "i": "i", "ia": "ia", "ie": "iè", "iao": "iao",
           "iu": "iou", "ian": "iènne", "in": "inne", "iang": "iang", "ing": "inng", "iong": "iong", "u": "ou",
           "ua": "oua", "uo": "ouo", "uai": "ouaï", "ui": "oueï", "uan": "ouane", "un": "ouenne", "uang": "ouang",
           "v": "u", "ü": "u", "ve": "uè", "üe": "uè", "ue": "uè", "o_": "o"}
# syllabes qui commencent par y / w (sans consonne)
SANS_INITIALE = {"yi": "i", "ya": "ia", "ye": "iè", "yao": "iao", "you": "io", "yan": "iènne", "yin": "inne",
                 "yang": "iang", "ying": "inng", "yong": "iong", "yu": "u", "yue": "uè", "yuan": "uène", "yun": "une",
                 "yo": "io", "wu": "ou", "wa": "oua", "wo": "ouo", "wai": "ouaï", "wei": "oueï", "wan": "ouane",
                 "wen": "ouenne", "wang": "ouang", "weng": "oueng", "e": "eu", "er": "eur", "ei": "eï", "en": "eunne",
                 "eng": "eung", "a": "a", "ai": "aï", "an": "anne", "ang": "ang", "ao": "ao", "o": "o", "ou": "o"}

# noms de famille chinois les plus courants (au-delà, il faut des indices : x, q, zh, deux syllabes…)
NOMS_CHINOIS = set("""wang li zhang liu chen yang huang zhao wu zhou xu sun ma zhu hu guo he lin gao luo zheng liang xie song
tang han feng deng cao peng zeng xiao tian dong pan yuan cai jiang yu du ye cheng wei su lu ding ren shen yao zhong jin cui
tan fan qian qin shi xiong mao hao gu kong bai qiu qiao lei duan hou long hao mo xiang shao wen xue niu fu yin""".split())
MARQUES_CHINOIS = re.compile(r"^(?:x|q|zh)|zh|x[iu]|q[iu]|ao$|iao|uang|iong|ui$|[^aeiou]ian")

# ------------------------------------------------------------------ japonais : syllabes Hepburn
KANA = """a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo ya yu yo
ra ri ru re ro wa wo n ga gi gu ge go za ji zu ze zo da de do ba bi bu be bo pa pi pu pe po kya kyu kyo sha shu sho cha chu
cho nya nyu nyo hya hyu hyo mya myu myo rya ryu ryo gya gyu gyo ja ju jo bya byu byo pya pyu pyo""".split()
KANA_SET = set(KANA)
JAPONAIS = [("tsu", "tsou"), ("shi", "chi"), ("sha", "cha"), ("shu", "chou"), ("sho", "cho"), ("chi", "tchi"), ("cha", "tcha"),
            ("chu", "tchou"), ("cho", "tcho"), ("ji", "dji"), ("ja", "dja"), ("ju", "djou"), ("jo", "djo"), ("fu", "fou"),
            ("ryu", "riou"), ("kyu", "kiou"), ("gyu", "guiou"), ("nyu", "niou"), ("hyu", "hiou"), ("myu", "miou"),
            ("byu", "biou"), ("pyu", "piou"), ("yu", "you"), ("gi", "gui"), ("ge", "gué"), ("u", "ou"), ("e", "é")]
MOTS_JAPON = re.compile(r"\b(?:Japon|japonais\w*|Tokyo|Osaka|Kyoto|Hiroshima|Fukushima|Okinawa|Nagasaki|Sapporo|Yokohama)\b", re.I)

# ------------------------------------------------------------------ coréen : romanisation révisée + McCune-Reischauer
COREEN = [("ee", "i"), ("eo", "o"), ("eu", "eu"), ("ae", "è"), ("oe", "wè"), ("ui", "eui"), ("yeo", "io"), ("ye", "iè"), ("wa", "oua"),
          ("wo", "ouo"), ("we", "oué"), ("ch", "tch"), ("j", "dj"), ("u", "ou"), ("e", "é"), ("ng", "ng")]
NOMS_COREENS = set("""kim lee park choi jung jeong kang cho yoon yun jang lim han oh seo shin kwon hwang ahn song yoo yu hong
jeon go moon mun son yang bae baek heo nam sim noh ha kwak sung cha joo woo koo ryu ri""".split())
SYLL_COREEN = re.compile(r"^(?:(?:kk|tt|pp|ss|jj|ch|[gkndrlmbpsjthy]|ng|w)?(?:yeo|yae|yo|yu|ya|ye|wae|wa|wo|we|wi|oe|ui|eo|eu|ae|"
                         r"[aeiou])(?:ng|[kntlmpg]|ll)?)+$")
MOTS_COREE = re.compile(r"\b(?:Cor[ée]e|cor[ée]en\w*|S[ée]oul|Pyongyang|Busan|Samsung|Hyundai)\b", re.I)
MOTS_CHINE = re.compile(r"\b(?:Chine|chinois\w*|P[ée]kin|Beijing|Shanghai|Hong Kong|Ta[ïi]wan\w*|Macao|Xinjiang|Tibet)\b", re.I)


def _plat(t):
    t = t.replace("ü", "v").replace("Ü", "v")                 # « Lü » → lv (syllabe du pinyin)
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def decouper(mot, valides, maxi=6):
    """Le mot découpé en syllabes valides (le découpage qui donne le moins de syllabes), sinon None."""
    m = _plat(mot).replace("'", "").replace("’", "").replace("-", "")
    if not m or not m.isalpha():
        return None
    meilleur = {0: []}
    for i in range(len(m)):
        if i not in meilleur:
            continue
        for j in range(i + 1, min(len(m), i + maxi) + 1):
            s = m[i:j]
            if s in valides and (j not in meilleur or len(meilleur[j]) > len(meilleur[i]) + 1):
                meilleur[j] = meilleur[i] + [s]
    return meilleur.get(len(m))


def syllabe_pinyin(s):
    """Une syllabe du pinyin écrite à la française."""
    s = s.replace("v", "ü")
    if s in SANS_INITIALE:
        return SANS_INITIALE[s]
    for ini, fr in INITIALES:
        if s.startswith(ini) and len(s) > len(ini):
            fin = s[len(ini):]
            if ini in ("z", "c", "s", "zh", "ch", "sh", "r") and fin == "i":
                return fr + "eu"                         # zi, ci, si, zhi, chi, shi, ri : voyelle « eu »
            if ini in ("j", "q", "x"):
                fin = {"u": "ü", "uan": "üan", "un": "ün", "ue": "üe"}.get(fin, fin)
                if fin == "üan":
                    return fr + "uène"
                if fin == "ün":
                    return fr + "une"
            if ini == "h":
                return "h" + FINALES.get(fin, fin) if fin[:1] not in "u" else FINALES.get(fin, fin)
            if fin == "o" and ini in "bpmf":
                return fr + "o"
            if ini == "g" and fin[:1] in "ie":
                return "gu" + FINALES.get(fin, fin)
            return fr + FINALES.get(fin, fin)
    return FINALES.get(s, s)


FIN_CHINOISE = re.compile(r"(?:n|ng|ao|ou|ai|ei|ui|iu|i|u|a|o)$")


def pinyin(mot, texte="", connu=False):
    """« Zheng » → « Djeung », « Xiaoping » → « Chiao-pinng » ; « » si ce n'est pas du pinyin (ou pas sûr).
    `connu` : le mot est déjà un mot ou un prénom d'une autre langue (« Alice », « Lee ») → il faut un indice FORT
    (nom de famille chinois courant, x / q / zh…, ou contexte chinois et fin de syllabe typique)."""
    syl = decouper(mot, SYLLABES_SET)
    if not syl:
        return ""
    m = _plat(mot)
    chine = bool(MOTS_CHINE.search(texte or ""))
    fort = m in NOMS_CHINOIS or bool(MARQUES_CHINOIS.search(m))
    if connu:
        chinois = fort or (chine and len(syl) >= 2 and FIN_CHINOISE.search(m) and not m.endswith("e"))
    else:
        chinois = fort or (len(syl) >= 2 and chine) or (chine and m in SYLLABES_SET)
    if not chinois:
        return ""
    out = "-".join(syllabe_pinyin(s) for s in syl)
    out = out.replace("-h", "-")                         # h muet en français (« Hu » → « Hou »)
    return out[:1].upper() + out[1:]


def japonais(mot, texte="", connu=False):
    syl = decouper(mot, KANA_SET, maxi=3)
    if not syl or len(syl) < 2 or not MOTS_JAPON.search(texte or ""):
        return ""
    out = []
    for s in syl:
        for a, b in JAPONAIS:
            if s == a or (s.endswith(a) and len(a) == 1 and s not in ("n",)):
                s = s[: len(s) - len(a)] + b if s != a else b
                break
        out.append(s)
    t = "".join(out).replace("gué", "gué")
    return t[:1].upper() + t[1:]


def coreen(mot, texte="", connu=False):
    m = _plat(mot).replace("-", "")
    if not SYLL_COREEN.match(m) or not (m in NOMS_COREENS and (not connu or MOTS_COREE.search(texte or ""))
                                        or MOTS_COREE.search(texte or "") and not connu):
        return ""
    table = dict(COREEN)
    motif = "|".join(sorted(table, key=len, reverse=True))
    t = re.sub(motif, lambda x: table[x.group(0)], m)
    return t[:1].upper() + t[1:]


def transcrire(mot, texte="", connu=False):
    """Le nom écrit à la française d'après la table officielle de sa langue (chinois, coréen, japonais), sinon « ».
    `connu` : le mot existe déjà dans un dictionnaire d'une autre langue (CMUdict, Lexique…) → indice fort exigé."""
    if not mot or not mot[:1].isupper():
        return ""
    parties = mot.split("-")
    if len(parties) > 1:                                  # « Jong-un », « Xi-Jinping »
        r = [transcrire(p[:1].upper() + p[1:], texte, connu) for p in parties]
        if not all(r):
            return ""
        return "-".join([r[0]] + [x[:1].lower() + x[1:] for x in r[1:]])
    m = _plat(mot)
    ordre = (pinyin, coreen, japonais)
    if MOTS_JAPON.search(texte or "") and not (m in NOMS_CHINOIS or MARQUES_CHINOIS.search(m)):
        ordre = (japonais, coreen, pinyin)                # « Fukushima » : japonais, pas « Fou-kou-cheu-ma »
    for f in ordre:
        r = f(mot, texte, connu)
        if r:
            return r
    return ""
