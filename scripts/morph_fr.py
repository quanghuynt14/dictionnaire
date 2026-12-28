#!/usr/bin/env python3
"""Verbiste : le paradigme *complet* d'un verbe, engendré depuis un modèle.

Pourquoi il a fallu l'ajouter, alors que Lexique était déjà là. Lexique est une
base d'occurrences : il ne contient que les formes *attestées dans ses corpus*.
Mesuré sur ses 6 399 verbes — 10,1 formes en moyenne là où un paradigme français
en compte environ quarante-cinq, 56 % des verbes sous les dix formes, et huit
verbes seulement au complet. « allions » y est, sous aller ; il n'y est pas sous
allier, et « allier » n'a que treize formes en tout.

Un dictionnaire qu'on interroge en tapant la forme qu'on vient de lire ne peut
pas se contenter de ça. Verbiste, lui, est génératif : un modèle par famille, un
radical par verbe, et les quarante-cinq cases sortent — attestées ou non, ce qui
est exactement ce qu'on veut, puisque la question n'est pas « ce mot est-il
fréquent » mais « qu'est-ce que je viens de lire ».

Règle de partage qui en découle : **les formes verbales viennent de Verbiste et
de lui seul ; Lexique garde les noms, les adjectifs, et la fréquence.** Ce n'est
pas seulement une question de complétude — Lexique porte aussi des erreurs de
lemmatisation sur les verbes (il range la forme « allier » sous le lemme
« aller »), et les mélanger ferait entrer ces erreurs dans l'index.

Les temps composés ne sont pas engendrés : « nous avons allié » fait trois mots,
et d:value n'accepte pas l'espace. Ils ne sont pas perdus pour autant — leurs
deux morceaux, l'auxiliaire et le participe, sont chacun des formes simples.
"""

import collections
import csv
import xml.etree.ElementTree as ET

import sources as S
from lexique import open_lexique

# Le nom Verbiste d'une case -> le code compact que sait lire analyse_verbe().
# L'ordre est celui d'une grammaire : on le garde, il devient celui de la page.
CASES = [
    (("Infinitif", "infinitif-présent"), "inf", None),
    (("Indicatif", "présent"), "ind:pre", 6),
    (("Indicatif", "imparfait"), "ind:imp", 6),
    (("Indicatif", "passé-simple"), "ind:pas", 6),
    (("Indicatif", "futur-simple"), "ind:fut", 6),
    (("Conditionnel", "présent"), "cnd:pre", 6),
    (("Subjonctif", "présent"), "sub:pre", 6),
    (("Subjonctif", "imparfait"), "sub:imp", 6),
    (("Imperatif", "imperatif-présent"), "imp:pre", 3),
    (("Participe", "participe-présent"), "par:pre", None),
    (("Participe", "participe-passé"), "par:pas", 4),
]

PERSONNES_6 = ["1s", "2s", "3s", "1p", "2p", "3p"]
# L'impératif n'a que trois personnes, et ce ne sont pas les trois premières.
PERSONNES_3 = ["2s", "1p", "2p"]
# Verbiste range le participe passé masculin singulier, masculin pluriel,
# féminin singulier, féminin pluriel — pas dans l'ordre des grammaires.
ACCORDS_PP = ["giống đực số ít", "giống đực số nhiều",
              "giống cái số ít", "giống cái số nhiều"]


def load_templates():
    """nom du modèle -> {(mode, temps): [[graphies…] par personne]}."""
    root = ET.parse(S.CONJUGATIONS).getroot()
    out = {}
    for template in root.findall("template"):
        cells = {}
        for mode in template:
            for tense in mode:
                # Un <p> peut porter plusieurs <i> — « paie » et « paye » — ou
                # aucun, quand la case n'existe pas pour ce modèle.
                cells[(mode.tag, tense.tag)] = [
                    [i.text for i in p.findall("i") if i.text]
                    for p in tense.findall("p")
                ]
        out[template.get("name")] = cells
    return out


def load_verbs():
    """infinitif -> (nom du modèle, h aspiré ?)."""
    root = ET.parse(S.VERBS).getroot()
    out = {}
    for v in root.findall("v"):
        i, t = v.find("i"), v.find("t")
        if i is not None and t is not None:
            out[i.text] = (t.text, v.find("aspirate-h") is not None)
    return out


VOYELLES = "aàâeéèêëiîïoôuùûy"


def pronominal(infinitive, aspirate_h):
    """« plaindre » -> « se plaindre », « asseoir » -> « s'asseoir ».

    Le lecteur tape ce qu'il a lu. « se plaindre » et « s'enfuir » sont du
    français courant, et le dictionnaire ne les trouvait pas : le Wiktionnaire
    range le sens pronominal sous l'infinitif nu, quand il le range.

    L'élision se décide sur la voyelle, et sur le h — muet, on élide
    (« s'habiller ») ; aspiré, non (« se hisser »). On ne le devine pas :
    Verbiste marque les cinquante-sept verbes à h aspiré, et c'est lui qui
    tranche.
    """
    first = infinitive[0].lower()
    if first in VOYELLES or (first == "h" and not aspirate_h):
        return f"s'{infinitive}"
    return f"se {infinitive}"


def paradigm(infinitive, template_name, templates):
    """Toutes les formes simples d'un verbe -> [(forme, code d'analyse)].

    Le modèle se nomme « radical:terminaison » — « aim:er » pour allier. La
    terminaison dit combien de lettres retirer de l'infinitif pour obtenir le
    radical : allier moins « er » donne « alli », et « alli » + « ons » donne
    « allions », qui est précisément la forme que Lexique ne connaissait pas.
    """
    template = templates.get(template_name)
    if template is None:
        return []
    ending = template_name.split(":", 1)[1]
    stem = infinitive[:len(infinitive) - len(ending)]

    out = []
    for key, code, n_persons in CASES:
        cells = template.get(key) or []
        for position, spellings in enumerate(cells):
            if n_persons == 6:
                suffix = f":{PERSONNES_6[position]}" if position < 6 else ""
            elif n_persons == 3:
                suffix = f":{PERSONNES_3[position]}" if position < 3 else ""
            else:
                suffix = ""
            for spelling in spellings:
                form = stem + spelling
                if not form:
                    continue
                if code == "par:pas":
                    # Le participe passé s'accorde ; ce n'est pas une personne.
                    out.append((form, "par:pas", ACCORDS_PP[position]
                                if position < 4 else None))
                else:
                    out.append((form, code + suffix, None))
    return out


# --- l'analyse lisible ------------------------------------------------------

MODES = {
    "ind": "indicatif", "sub": "subjonctif", "cnd": "conditionnel",
    "imp": "impératif", "inf": "infinitif", "par": "participe",
}
TEMPS = {
    "pre": "présent", "imp": "imparfait", "pas": "passé simple", "fut": "futur",
}
PERSONNES = {
    "1s": "ngôi 1 số ít", "2s": "ngôi 2 số ít", "3s": "ngôi 3 số ít",
    "1p": "ngôi 1 số nhiều", "2p": "ngôi 2 số nhiều", "3p": "ngôi 3 số nhiều",
}
GENRE = {"m": "giống đực", "f": "giống cái"}
NOMBRE = {"s": "số ít", "p": "số nhiều"}


def de(mot):
    """« de » devant un mot : élision sur voyelle, sinon « du ».

    Sans ça on écrit « présent du impératif », qui n'est pas du français.
    """
    return f"de l'{mot}" if mot[0] in "aeiouâêîôûéèh" else f"du {mot}"


def analyse_verbe(code):
    """« ind:imp:1p » -> « imparfait de l'indicatif · ngôi 1 số nhiều »."""
    parts = code.split(":")
    if not parts:
        return None
    mode = MODES.get(parts[0])
    if mode is None:
        return None
    if parts[0] == "inf":
        return "infinitif"
    # « par:pas » est le participe *passé*, pas le passé simple. Le même code
    # « pas » veut dire deux choses selon le mode, et les confondre donnait
    # « bu : participe passé simple » — une case qui n'existe pas.
    if parts[0] == "par":
        temps = {"pas": "passé", "pre": "présent"}.get(parts[1]) if len(parts) > 1 else None
        return f"participe {temps}" if temps else "participe"
    temps = TEMPS.get(parts[1]) if len(parts) > 1 else None
    label = f"{temps} {de(mode)}" if temps else mode
    personne = PERSONNES.get(parts[2]) if len(parts) > 2 else None
    return f"{label} · {personne}" if personne else label


def analyse_code(code, accord=None):
    label = analyse_verbe(code)
    return f"{label} · {accord}" if label and accord else label


def analyse_lexique(row):
    """La ligne Lexique -> ses analyses, une par élément.

    Une liste et non une phrase : Lexique répartit les analyses d'une même forme
    sur plusieurs lignes homographes, et joindre trop tôt donnait deux lignes
    dont l'une répétait l'autre.
    """
    bits = [GENRE.get(row["genre"]), NOMBRE.get(row["nombre"])]
    joined = " ".join(b for b in bits if b)
    return [joined] if joined else []


# --- Lexique : les noms, les adjectifs, et la fréquence ---------------------

def load_lexique():
    """(formes non verbales, fréquence par lemme).

    Les formes *verbales* n'en sortent pas. Lexique n'atteste que ce que ses
    corpus contiennent — 10,1 formes par verbe sur les ~45 d'un paradigme, 56 %
    des verbes sous les dix formes — et il range en prime la forme « allier »
    sous le lemme « aller ». Verbiste les engendre toutes, et justes.
    """
    forms = collections.defaultdict(list)
    freq = {}
    with open_lexique() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            ortho, lemme = row["ortho"].strip(), row["lemme"].strip()
            if not ortho or not lemme:
                continue
            try:
                f2 = float(row["freqlemfilms2"] or 0)
                fl = float(row["freqlemlivres"] or 0)
            except ValueError:
                f2 = fl = 0.0
            # La fréquence est prise sur toutes les lignes, verbes compris :
            # c'est elle qui ordonne le dictionnaire, et elle est bonne.
            freq[lemme] = max(freq.get(lemme, 0.0), (f2 + fl) / 2)
            if row["cgram"] in ("VER", "AUX"):
                continue
            if ortho != lemme:
                forms[ortho].append((lemme, analyse_lexique(row)))
    # Lexique écrit « oeil », « coeur », « soeur » sans ligature ; le
    # Wiktionnaire, « œil », « cœur », « sœur ». Sans pont, ces mots-là
    # n'avaient pas de fréquence et tombaient en queue du dictionnaire. On
    # ajoute la graphie liée à côté, sans remplacer : « poème » et
    # « moelle » s'écrivent bien « oe », et une clé « mœlle » ne mène à
    # aucune vedette.
    for lemme in [l for l in freq if "oe" in l]:
        freq.setdefault(lemme.replace("oe", "œ"), freq[lemme])
    for ortho in [o for o in forms if "oe" in o]:
        forms.setdefault(ortho.replace("oe", "œ"), [
            (l.replace("oe", "œ"), a) for l, a in forms[ortho]])
    return forms, freq


def frequency():
    return load_lexique()[1]


# Les étiquettes de Lexique, dans la langue du lecteur (voir GENRE, NOMBRE).
FS, MP, FP, PL = "giống cái số ít", "giống đực số nhiều", "giống cái số nhiều", "số nhiều"
GRAMMAR = {
    "la": ("le", FS), "les": ("le", PL), "l'": ("le", "rút gọn"),
    "une": ("un", FS), "des": ("un", PL), "d'": ("de", "rút gọn"),
    "au": ("à", "à + le"), "aux": ("à", "à + les"), "du": ("de", "de + le"),
    "ma": ("mon", FS), "mes": ("mon", PL), "ta": ("ton", FS), "tes": ("ton", PL),
    "sa": ("son", FS), "ses": ("son", PL), "nos": ("notre", PL), "vos": ("votre", PL),
    "leurs": ("leur", PL), "cet": ("ce", "giống đực, trước nguyên âm"),
    "cette": ("ce", FS), "ces": ("ce", PL),
    "quelle": ("quel", FS), "quels": ("quel", MP), "quelles": ("quel", FP),
    "quelques": ("quelque", PL), "toute": ("tout", FS), "tous": ("tout", MP),
    "toutes": ("tout", FP), "aucune": ("aucun", FS),
    "telle": ("tel", FS), "tels": ("tel", MP), "telles": ("tel", FP),
    "certaine": ("certain", FS), "certains": ("certain", MP), "certaines": ("certain", FP),
    "celle": ("celui", FS), "ceux": ("celui", MP), "celles": ("celui", FP),
    "celle-ci": ("celui-ci", FS), "ceux-ci": ("celui-ci", MP), "celles-ci": ("celui-ci", FP),
    "celle-là": ("celui-là", FS), "ceux-là": ("celui-là", MP), "celles-là": ("celui-là", FP),
    "laquelle": ("lequel", FS), "lesquels": ("lequel", MP), "lesquelles": ("lequel", FP),
    "auquel": ("lequel", "à + lequel"), "auxquels": ("lequel", "à + lesquels"),
    "auxquelles": ("lequel", "à + lesquelles"), "duquel": ("lequel", "de + lequel"),
    "mienne": ("mien", FS), "miens": ("mien", MP), "miennes": ("mien", FP),
    "tienne": ("tien", FS), "tiens": ("tien", MP), "tiennes": ("tien", FP),
    "sienne": ("sien", FS), "siens": ("sien", MP), "siennes": ("sien", FP),
    "nôtres": ("nôtre", PL), "vôtres": ("vôtre", PL), "chacune": ("chacun", FS),
    "nulle": ("nul", FS),
    "ils": ("il", MP), "elles": ("elle", FP),
    "j'": ("je", "rút gọn"), "m'": ("me", "rút gọn"), "t'": ("te", "rút gọn"),
    "s'": ("se", "rút gọn"), "c'": ("ce", "rút gọn"), "qu'": ("que", "rút gọn"),
    "jusqu'": ("jusque", "rút gọn"), "lorsqu'": ("lorsque", "rút gọn"),
    "puisqu'": ("puisque", "rút gọn"), "quoiqu'": ("quoique", "rút gọn"),
    "desquels": ("lequel", "de + lesquels"), "desquelles": ("lequel", "de + lesquelles"),
    "d'autres": ("autre", "de + autres"), "l'une": ("l'un", FS), "uns": ("un", MP),
    "unes": ("un", FP),
}


def build(entries_by_head):
    """{vedette: [lignes kaikki]} -> ([(forme, lemme, analyse)], compteurs).

    On ne fabrique que ce qui mène quelque part : le paradigme d'un verbe absent
    du dictionnaire produirait des clés vers une page qui n'existe pas.
    """
    heads = set(entries_by_head)
    out = []
    merged = collections.defaultdict(lambda: collections.defaultdict(dict))

    # 1. Verbiste : les paradigmes complets.
    templates = load_templates()
    verbs = load_verbs()
    n_verbs = n_pron = 0
    for infinitive, (template_name, aspirate_h) in verbs.items():
        if infinitive not in heads:
            continue
        n_verbs += 1
        for form, code, accord in paradigm(infinitive, template_name, templates):
            if form != infinitive:
                merged[form][infinitive].update(
                    dict.fromkeys([analyse_code(code, accord)]))

        # La forme pronominale mène au même verbe. Toujours juste — c'est le
        # même mot — et souvent la seule que le lecteur ait vue.
        merged[pronominal(infinitive, aspirate_h)][infinitive].update(
            dict.fromkeys(["forme pronominale"]))
        n_pron += 1

    # 2. Lexique : les noms et les adjectifs.
    lexique_forms, _ = load_lexique()
    n_lexique = 0
    for form, targets in lexique_forms.items():
        for lemme, labels in targets:
            if lemme in heads:
                n_lexique += 1
                merged[form][lemme].update(dict.fromkeys(labels))

    # 3. Les mots grammaticaux : Lexique range « cette », « ses », « aux »
    # sous eux-mêmes, et ces formes, parmi les plus fréquentes du français,
    # ne menaient à aucune page. Une classe fermée : on l'écrit.
    n_grammar = 0
    for form, (lemme, label) in GRAMMAR.items():
        # Même quand la forme a sa page (« la », la note ; « des »),
        # elle mène aussi à son lemme, comme « went » mène à « go ».
        if lemme in heads:
            n_grammar += 1
            merged[form][lemme].update(dict.fromkeys([label]))

    for form, targets in merged.items():
        for lemme, labels in targets.items():
            out.append((form, lemme, ", ".join(l for l in labels if l) or None))

    return out, {"verbiste": n_verbs, "pronominaux": n_pron, "lexique": n_lexique,
                 "grammaticaux": n_grammar}
