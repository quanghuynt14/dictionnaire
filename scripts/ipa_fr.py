#!/usr/bin/env python3
"""La prononciation des vedettes françaises, tirée de la colonne `syll` de Lexique.

Lexique écrit en SAMPA à lui (« k§-t@ »). On le ramène à l'API, et on corrige
en chemin ce qu'une comparaison avec l'orthographe des 9 700 vedettes a montré :

- toute syllabe ouverte y prend « o » (comment = « ko-m@ »). Les dictionnaires
  écrivent /kɔmɑ̃/ : un `o` simple s'ouvre, sauf devant /z/ ou une voyelle, en
  fin de mot et dans -otion. `ô`, `au`, `eau` restent fermés ;
- quelques syllabes fermées gardent « e » ou « o » (destin, observer) ;
- une poignée d'erreurs et d'emprunts, dans BY_HAND.

Les syllabes ne sont pas marquées : la coupe de Lexique est souvent fausse
(« dep-lwa-je », « Ek-sfam »).
"""

import collections
import csv
import re

import sources as S

API = {"R": "ʁ", "O": "ɔ", "E": "ɛ", "°": "ə", "2": "ø", "9": "œ", "5": "ɛ̃", "1": "œ̃",
       "@": "ɑ̃", "§": "ɔ̃", "8": "ɥ", "S": "ʃ", "Z": "ʒ", "N": "ɲ", "G": "ŋ", "g": "ɡ"}

# La catégorie d'un sens -> celles de Lexique : « président » est un nom, pas
# la forme de présider ; « supporter » est les deux, et se dit de deux façons.
POS = {"Danh từ": ("NOM",), "Động từ": ("VER", "AUX"), "Tính từ": ("ADJ",),
       "Phó từ": ("ADV",), "Thán từ": ("ONO",)}

BY_HAND = {
    "plus": ["ply", "plys"],
    # Absents de Lexique.
    "petit-enfant": ["pətitɑ̃fɑ̃"], "représaille": ["ʁəpʁezaj"], "dénuer": ["denɥe"],
    "pom-pom-girl": ["pɔmpɔmɡœʁl"], "boumer": ["bume"], "hirondeau": ["iʁɔ̃do"],
    "tronçonneur": ["tʁɔ̃sɔnœʁ"], "infécond": ["ɛ̃fekɔ̃"], "seoir": ["swaʁ"], "dépourvoir": ["depuʁvwaʁ"],
    # Des mots plus récents que Lexique, et des sigles.
    "associatif": ["asɔsjatif"], "périurbain": ["peʁiyʁbɛ̃"], "ruralité": ["ʁyʁalite"],
    "désertification": ["dezɛʁtifikasjɔ̃"], "HLM": ["aʃɛlɛm"], "surendettement": ["syʁɑ̃dɛtmɑ̃"],
    "présentiel": ["pʁezɑ̃sjɛl"], "burn-out": ["bœʁnawt"], "procrastiner": ["pʁɔkʁastine"],
    "chatbot": ["tʃatbɔt"], "emoji": ["emɔdʒi"], "émoticône": ["emɔtikon"], "selfie": ["sɛlfi"],
    "streaming": ["stʁimiŋ"], "gamer": ["ɡɛmœʁ"], "skatepark": ["skɛtpaʁk"], "VTT": ["vetete"],
    "paddle": ["padœl"], "ophtalmo": ["ɔftalmo"], "télétravailler": ["teletʁavaje"], "appli": ["apli"],
    "smartphone": ["smaʁtfɔn"], "hashtag": ["aʃtaɡ"], "blog": ["blɔɡ"], "blogueur": ["blɔɡœʁ"],
    "influenceur": ["ɛ̃flyɑ̃sœʁ"], "podcast": ["pɔdkast"], "hameçonnage": ["amsɔnaʒ"],
    "allocataire": ["alɔkatɛʁ"], "auto-entrepreneur": ["otoɑ̃tʁəpʁənœʁ"],
    "entrepreneuriat": ["ɑ̃tʁəpʁənœʁja"], "CDI": ["sedei"], "CDD": ["sedede"], "smic": ["smik"],
    "TVA": ["tevea"], "inclusif": ["ɛ̃klyzif"], "homophobie": ["ɔmɔfɔbi"], "transgenre": ["tʁɑ̃sʒɑ̃ʁ"],
    "doctorant": ["dɔktɔʁɑ̃"], "végan": ["veɡan"], "péremption": ["peʁɑ̃psjɔ̃"], "horodateur": ["ɔʁɔdatœʁ"],
    "incivilité": ["ɛ̃sivilite"], "cybersécurité": ["sibɛʁsekyʁite"], "cyberharcèlement": ["sibɛʁaʁsɛlmɑ̃"],
    "automatiser": ["otɔmatize"], "tartiflette": ["taʁtiflɛt"],
    # Faux dans Lexique.
    "peur": ["pœʁ"], "peuple": ["pœpl"], "tandis que": ["tɑ̃dikə"], "afin que": ["afɛ̃kə"],
    "parce que": ["paʁskə"], "probable": ["pʁɔbabl"], "diplômer": ["diplome"],
    "bingo": ["biŋɡo"], "gringo": ["ɡʁiŋɡo"], "ping-pong": ["piŋpɔ̃ɡ"], "open": ["ɔpɛn"],
    "challenge": ["ʃalɑ̃ʒ"], "junkie": ["dʒœŋki"], "baseball": ["bɛzbol"],
    "base-ball": ["bɛzbol"], "menuisier": ["mənɥizje"], "demi-million": ["dəmimiljɔ̃"],
    "ok": ["oke"], "zoo": ["zo"],
    "alcoolique": ["alkɔlik"], "alcoolo": ["alkɔlo"], "alcoolisme": ["alkɔlizm"],
    "fossile": ["fɔsil"], "coordonnée": ["kɔɔʁdɔne"], "coke": ["kɔk"],
}

VOWEL = "aiyuoOeE°2951@§"
# Les lettres qui se disent /o/ ou /ɔ/, dans l'ordre du mot. Un `o` nasal ou
# pris dans `ou`, `oi`, `oy`, `œ`, `oo` n'en est pas.
O_LETTERS = re.compile(r"eau|au|ô|(?<!c)oo|o[uùûiîyœ]|œu?|oe(?=[ui])|o[nm](?![aeiouyéèêëâîôûœhnm])|o")
# `o` fermé en syllabe ouverte, contre la règle.
CLOSED = re.compile(r"gross|foss|doss|otion")


def open_o(word, syll):
    """« ko-m@ » -> « kO-m@ », en suivant les lettres du mot."""
    letters = [m for m in O_LETTERS.finditer(word)
               if m.group() in ("eau", "au", "ô", "o")]
    sounds = [m.start() for m in re.finditer("[oO]", syll)]
    if len(letters) != len(sounds):
        return syll
    out = list(syll)
    for m, i in zip(letters, sounds):
        if m.group() != "o" or CLOSED.match(word, max(0, m.start() - 2)) \
                or CLOSED.match(word, max(0, m.start() - 1)) or CLOSED.match(word, m.start()):
            continue
        rest = syll[i + 1:]
        if (re.match(rf"-[^{VOWEL}z]", rest)              # ko-m@
                or re.match(rf"[^{VOWEL}z-]+-", rest)     # op-sER-ve
                or rest == "s"):                          # kOs-mos
            out[i] = "O"
    return "".join(out)


def to_ipa(word, syll):
    syll = open_o(word, syll)
    syll = re.sub(rf"o(?=R(?:[^{VOWEL}jw8-]*(?:-|$)))", "O", syll)
    if not word.startswith("dés"):
        syll = re.sub(r"e(?=k-|s-[tk])", "E", syll)
    if "eu" not in word and "œ" not in word:  # brevet : « bR2-vE »
        syll = syll.replace("2", "°")
    # prévenir : « pRE-v° » ; l'accent aigu dit /e/. (événement se dit avec ɛ.)
    if word.count("é") > syll.count("e") and word != "événement":
        syll = re.sub(r"E(?=-)", "e", syll, count=1)
    return "".join(API.get(c, c) for c in syll if c not in "- ")


def load():
    rows = collections.defaultdict(list)
    with open(S.LEXIQUE, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            rows[r["ortho"].replace("oe", "œ")].append(r)
    return rows


def pronunciations(entry, rows):
    """['/pʁezidɑ̃/'] : une par prononciation, dans l'ordre des sens."""
    word = entry["word"]
    # Une entrée peut porter sa prononciation : elle l'emporte.
    if entry.get("ipa"):
        return entry["ipa"]
    if word in BY_HAND:
        return [f"/{p}/" for p in BY_HAND[word]]
    # « poêle », « moelle » s'écrivent oe dans Lexique, « cœur » aussi.
    key = word.replace("oe", "œ")
    found = rows.get(key, [])
    own = [r for r in found if r["lemme"].replace("oe", "œ") == key] or found
    out = []
    for sense in entry["senses"]:
        tags = POS.get(sense["pos"])
        fit = [r for r in own if tags and r["cgram"].split(":")[0] in tags]
        if fit:
            best = max(fit, key=lambda r: float(r["freqfilms2"] or 0))
            out.append(to_ipa(word, best["syll"]))
    if not out and own:
        out = [to_ipa(word, max(own, key=lambda r: float(r["freqfilms2"] or 0))["syll"])]
    return [f"/{p}/" for p in dict.fromkeys(out)]
