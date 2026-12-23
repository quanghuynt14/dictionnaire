#!/usr/bin/env python3
"""La prononciation anglaise, tirée du CMUdict (Carnegie Mellon, licence BSD).

Le Wiktionnaire vietnamien n'en donne que pour 8 800 mots, et de fausses parmi
elles : « now » s'y lit /nɒ/. Le CMUdict couvre 9 913 des 10 000 mots les plus
courants, d'une seule main et d'un seul accent : **l'américain**. Il passe donc
devant ; la prononciation du Wiktionnaire reste aux mots qu'il ne connaît pas.

Une retouche qui pose `ipa` (data/edits-en.jsonl) l'emporte sur les deux.

Le CMUdict écrit des phonèmes ARPABET, l'accent sur la voyelle. L'API le met
devant la syllabe : on coupe au plus long groupe de consonnes qui peut ouvrir
un mot anglais. Un mot d'une syllabe n'a pas de marque.
"""

import collections
import json
import re

import sources as S

VOWELS = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "ER": "ɝ",
    "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "u",
}
CONSONANTS = {
    "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h", "JH": "dʒ",
    "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "r", "S": "s", "SH": "ʃ",
    "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}
# Les groupes qui ouvrent un mot anglais. Une consonne seule en ouvre
# toujours un, sauf NG.
ONSETS = {tuple(x.split()) for x in (
    "P L|P R|P Y|B L|B R|B Y|T R|T W|T Y|D R|D W|D Y|K L|K R|K W|K Y|G L|G R|G W|G Y|F L|F R|F Y|"
    "TH R|TH W|SH R|HH Y|M Y|N Y|V Y|L Y|S P|S T|S K|S M|S N|S F|S L|S W|"
    "S P L|S P R|S P Y|S T R|S T Y|S K R|S K W|S K Y|S K L").split("|")}
# Deux variantes au plus : le CMUdict en donne de rares.
MAX = 2
# Le CMUdict range les variantes sans dire laquelle est courante.
BY_HAND = {
    "the": ["ðə", "ði"], "a": ["ə", "eɪ"], "read": ["rid", "rɛd"], "lead": ["lid", "lɛd"],
    "record": ["ˈrɛkɚd", "rəˈkɔrd"], "live": ["lɪv", "laɪv"], "to": ["tu", "tə"],
}

# Les mots que le CMUdict n'a pas, écrits à la main, dans sa notation.
MISSING = {
    "aah": "ɑ", "indistinctly": "ˌɪndɪˈstɪŋktli", "ahem": "əˈhɛm", "ew": "iu", "lakh": "læk", "shush": "ʃʌʃ",
    "raja": "ˈrɑdʒə", "whinny": "ˈwɪni", "fa": "fɑ", "crore": "krɔr", "yakuza": "jəˈkuzə", "dork": "dɔrk",
    "turd": "tɝd", "tsk": "tɪsk", "milord": "mɪˈlɔrd", "vocalizing": "ˈvoʊkəˌlaɪzɪŋ", "fatso": "ˈfætsoʊ",
    "bleat": "blit", "mammy": "ˈmæmi", "frat": "fræt", "ladyship": "ˈleɪdiˌʃɪp", "wraith": "reɪθ",
    "vitals": "ˈvaɪtəlz", "shite": "ʃaɪt", "retch": "rɛtʃ", "signora": "sinˈjɔrə", "geezer": "ˈɡizɚ",
    "gramps": "ɡræmps", "jag": "dʒæɡ", "sahib": "ˈsɑˌib", "skank": "skæŋk", "lychee": "ˈlitʃi",
    "durian": "ˈdʊriən", "lemongrass": "ˈlɛmənˌɡræs", "smoothie": "ˈsmuði", "jackfruit": "ˈdʒækˌfrut",
    "pomelo": "ˈpɑməˌloʊ", "rambutan": "ræmˈbutən", "starfruit": "ˈstɑrˌfrut", "tamarind": "ˈtæmɚɪnd",
    "ramen": "ˈrɑmən", "clothesline": "ˈkloʊzˌlaɪn", "dustpan": "ˈdʌstˌpæn", "flatmate": "ˈflætˌmeɪt",
    "captcha": "ˈkæptʃə", "crowdfunding": "ˈkraʊdˌfʌndɪŋ", "smartwatch": "ˈsmɑrtˌwɑtʃ", "earbuds": "ˈɪrˌbʌdz",
    "ebook": "ˈiˌbʊk", "audiobook": "ˈɔdioʊˌbʊk", "esports": "ˈiˌspɔrts", "covid": "ˈkoʊvɪd",
    "preposition": "ˌprɛpəˈzɪʃən", "antonym": "ˈæntəˌnɪm", "semicolon": "ˈsɛmiˌkoʊlən",
    "loanword": "ˈloʊnˌwɝd", "postgraduate": "ˌpoʊstˈɡrædʒuət", "payslip": "ˈpeɪˌslɪp",
    "onboarding": "ˈɑnˌbɔrdɪŋ", "mindfulness": "ˈmaɪndfəlnəs", "clingy": "ˈklɪŋi", "overthink": "ˌoʊvɚˈθɪŋk",
    "overthinking": "ˌoʊvɚˈθɪŋkɪŋ", "heatwave": "ˈhitˌweɪv", "skincare": "ˈskɪnˌkɛr", "toothache": "ˈtuθˌeɪk",
    "stomachache": "ˈstʌməkˌeɪk", "earache": "ˈɪrˌeɪk", "stepbrother": "ˈstɛpˌbrʌðɚ",
    "godparent": "ˈɡɑdˌpɛrənt", "hoodie": "ˈhʊdi", "beanie": "ˈbini", "dragonfly": "ˈdræɡənˌflaɪ",
    "seahorse": "ˈsiˌhɔrs", "whatcha": "ˈwʌtʃə", "sorta": "ˈsɔrtə", "coulda": "ˈkʊdə", "shoulda": "ˈʃʊdə",
    "woulda": "ˈwʊdə", "imma": "ˈaɪmə", "tryna": "ˈtraɪnə", "cuz": "kʌz", "wi-fi": "ˈwaɪˌfaɪ",
    "emoji": "ɪˈmoʊdʒi", "influencer": "ˈɪnfluənsɚ", "chatbot": "ˈtʃætˌbɑt",
    "cybersecurity": "ˌsaɪbɚsəˈkjʊrəti", "cryptocurrency": "ˈkrɪptoʊˌkɝənsi", "powerpoint": "ˈpaʊɚˌpɔɪnt",
    "livestream": "ˈlaɪvˌstrim", "vlog": "vlɑɡ", "unfollow": "ˌʌnˈfɑloʊ", "unfriend": "ˌʌnˈfrɛnd",
    "touchscreen": "ˈtʌtʃˌskrin", "webcam": "ˈwɛbˌkæm",
}
# Les sigles et les mots à majuscules, tels qu'on les dit.
SPELLED = {
    "I": "aɪ", "OK": "ˌoʊˈkeɪ", "Wi-Fi": "ˈwaɪˌfaɪ", "PowerPoint": "ˈpaʊɚˌpɔɪnt", "NASA": "ˈnæsə",
    "AIDS": "eɪdz", "LAN": "læn", "Mr": "ˈmɪstɚ", "Ms": "mɪz", "TV": "ˌtiˈvi", "LA": "ˌɛlˈeɪ",
    "SAT": "ˌɛsˌeɪˈti", "LED": "ˌɛlˌiˈdi", "DNA": "ˌdiˌɛnˈeɪ", "ID": "ˌaɪˈdi", "FBI": "ˌɛfˌbiˈaɪ",
    "CIA": "ˌsiˌaɪˈeɪ", "UK": "ˌjuˈkeɪ", "USA": "ˌjuˌɛsˈeɪ", "UN": "ˌjuˈɛn", "EU": "ˌiˈju", "AI": "ˌeɪˈaɪ",
    "CEO": "ˌsiˌiˈoʊ", "CD": "ˌsiˈdi", "DVD": "ˌdiˌviˈdi", "VIP": "ˌviˌaɪˈpi", "GPS": "ˌdʒiˌpiˈɛs",
    "PC": "ˌpiˈsi", "IQ": "ˌaɪˈkju", "PhD": "ˌpiˌeɪtʃˈdi", "UFO": "ˌjuˌɛfˈoʊ", "ATM": "ˌeɪˌtiˈɛm",
    "HIV": "ˌeɪtʃˌaɪˈvi", "DJ": "ˈdiˌdʒeɪ", "VR": "ˌviˈɑr", "3D": "ˌθriˈdi", "USB": "ˌjuˌɛsˈbi",
    "ICU": "ˌaɪˌsiˈju", "SUV": "ˌɛsˌjuˈvi", "AC": "ˌeɪˈsi", "MRI": "ˌɛmˌɑrˈaɪ", "IP": "ˌaɪˈpi",
    "KO": "ˌkeɪˈoʊ", "PR": "ˌpiˈɑr", "HQ": "ˌeɪtʃˈkju", "ISIS": "ˈaɪsɪs",
}


def starts(cluster):
    return len(cluster) == 0 or (len(cluster) == 1 and cluster != ("NG",)) or cluster in ONSETS


def to_ipa(phones):
    """« AH0 B AW1 T » -> « əˈbaʊt »."""
    phones = phones.split()
    at = [i for i, p in enumerate(phones) if p[-1].isdigit()]
    marks = {}
    for n, i in enumerate(at):
        stress = phones[i][-1]
        if stress == "0" or len(at) == 1:
            continue
        j = i
        floor = at[n - 1] + 1 if n else 0
        while j > floor and starts(tuple(phones[j - 1:i])):
            j -= 1
        marks[0 if n == 0 else j] = "ˈ" if stress == "1" else "ˌ"
    out = []
    for i, p in enumerate(phones):
        out.append(marks.get(i, ""))
        if p[-1].isdigit():
            base, stress = p[:-1], p[-1]
            out.append({"AH": "ə", "ER": "ɚ"}.get(base, VOWELS[base]) if stress == "0" else VOWELS[base])
        else:
            out.append(CONSONANTS[p])
    return "".join(out)


def load():
    sounds = collections.defaultdict(list)
    for line in open(S.CMUDICT, encoding="utf-8"):
        word, _, phones = line.split("#")[0].strip().partition(" ")
        if phones:
            ipa = to_ipa(phones)
            known = sounds[re.sub(r"\(\d+\)$", "", word)]
            # « goin' » n'est pas une seconde prononciation de « going ».
            if ipa not in known and not (ipa.endswith("ɪn") and known and known[0].endswith("ɪŋ")):
                known.append(ipa)
    for word, given in MISSING.items():
        sounds.setdefault(word, [given])
    for word, given in BY_HAND.items():
        sounds[word] = list(given)
    return dict(sounds)


def pronounce(word, sounds):
    """Un mot, ou un composé dont chaque morceau est connu (« ice cream »).
    Un sigle ou un nom propre ne se lit pas comme le mot commun : « US » n'est
    pas « us »."""
    if word in SPELLED:
        return [f"/{SPELLED[word]}/"]
    if word != word.lower():
        capital = word[:1].isupper() and word[1:] == word[1:].lower() and len(word) > 2
        if not capital:
            return []
    word = word.lower()
    if word in sounds:
        return [f"/{x}/" for x in sounds[word][:MAX]]
    parts = re.split(r"[ -]", word)
    if 1 < len(parts) <= 4 and all(p in sounds for p in parts):
        return ["/" + " ".join(sounds[p][0] for p in parts) + "/"]
    return []


def apply(entries):
    """Pose les prononciations. Rend (posées, gardées du Wiktionnaire, sans rien)."""
    own = set()
    edits = S.ROOT / "data" / "edits-en.jsonl"
    if edits.exists():
        for line in open(edits, encoding="utf-8"):
            if line.startswith("{"):
                e = json.loads(line)
                if e.get("ipa"):
                    own.add(e["id"])
    sounds = load()
    new = kept = none = 0
    for id_, entry in entries.items():
        found = [] if id_ in own else pronounce(entry["headword"], sounds)
        if found:
            entry["ipa"] = found
            new += 1
        elif entry.get("ipa"):
            kept += 1
        else:
            none += 1
    return new, kept, none
