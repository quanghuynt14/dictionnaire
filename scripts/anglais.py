#!/usr/bin/env python3
"""L'anglais de chaque sens de Pháp–Việt et de Việt–Pháp, écrit par lots.

    python3 scripts/anglais.py lister fr 1-300     les mots sans anglais, à traduire
    python3 scripts/anglais.py verifier build/en/fr-012.txt    ne change rien
    python3 scripts/anglais.py poser build/en/*.txt

Un lot est un fichier `fr-NNN.txt` ou `vi-NNN.txt`, une ligne par mot : le mot,
une tabulation, puis ses sens dans l'ordre, séparés par « | ». Dans un sens, une
virgule sépare deux équivalents ; « - » dit qu'il n'y en a pas (un article, une
particule). Le nombre de sens doit tomber juste : c'est ce qui empêche un
équivalent de glisser d'un sens à l'autre.
"""

import json
import pathlib
import sys

import sources as S

FILES = {"fr": S.ROOT / "data" / "fr-vi.jsonl", "vi": S.ROOT / "data" / "vi-fr.jsonl"}
SIDE = {"fr": ("vi", "hint"), "vi": ("fr", "sense")}


def lister(code, ranks):
    first, last = (int(x) for x in ranks.split("-"))
    side, aside = SIDE[code]
    entries = [json.loads(l) for l in open(FILES[code], encoding="utf-8") if l.startswith("{")]
    entries = [e for e in entries if "senses" in e][first - 1:last]
    for e in entries:
        if any(s.get("en") for s in e["senses"]):
            continue
        print(e["word"] + " | " + " ; ".join(
            f"{i}.{s['pos']} {', '.join(x['w'] for x in s[side])}" + (f" ({s[aside]})" if s.get(aside) else "")
            for i, s in enumerate(e["senses"], 1)))


def fautes(text):
    """Ce que `frvi.py check` refuserait, dit au rédacteur avant la pose."""
    if text == "-":
        return None
    words = [x.strip() for x in text.split(",")]
    if not 1 <= len(words) <= 3 or len(set(words)) != len(words) or not all(words):
        return "un à trois équivalents différents"
    if any(set("();/") & set(w) or len(w.split()) > 7 for w in words):
        return "un équivalent, pas une explication"
    return None


def verifier(paths):
    bad = 0
    for path in map(pathlib.Path, paths):
        code = path.name[:2]
        known = {}
        for line in open(FILES[code], encoding="utf-8"):
            if line.startswith("{"):
                e = json.loads(line)
                if "senses" in e:
                    known[e["word"]] = e["senses"]
        n = 0
        for line in open(path, encoding="utf-8"):
            if not line.strip():
                continue
            word, tab, rest = line.rstrip("\n").partition("\t")
            senses, given = known.get(word), [x.strip() for x in rest.split("|")]
            found = []
            if not tab or senses is None:
                found.append("pas d'entrée, ou pas de tabulation")
            elif len(given) != len(senses):
                found.append(f"{len(given)} pour {len(senses)} sens")
            else:
                for i, (sense, text) in enumerate(zip(senses, given), 1):
                    if fautes(text):
                        found.append(f"sens {i} : {fautes(text)} : {text}")
                    if text == "-" and sense[SIDE[code][0]]:
                        print(f"  à revoir  {word} : sens {i} a un équivalent, mais pas d'anglais")
            n += 1
            bad += len(found)
            for f in found:
                print(f"  FAUTE  {word} : {f}")
        print(f"{path.name} : {n} mots")
    print(f"{bad} faute(s)")
    sys.exit(1 if bad else 0)


def poser(paths):
    given = {"fr": {}, "vi": {}}
    for path in map(pathlib.Path, paths):
        for line in open(path, encoding="utf-8"):
            if line.strip():
                word, _, senses = line.rstrip("\n").partition("\t")
                given[path.name[:2]][word] = [x.strip() for x in senses.split("|")]
    for code, words in given.items():
        if not words:
            continue
        out, n = [], 0
        for line in open(FILES[code], encoding="utf-8"):
            if line.startswith("{"):
                e = json.loads(line)
                senses = words.pop(e["word"], None)
                if senses and "senses" in e:
                    if len(senses) != len(e["senses"]):
                        sys.exit(f"{code} {e['word']} : {len(senses)} pour {len(e['senses'])} sens. Rien n'est écrit.")
                    for sense, text in zip(e["senses"], senses):
                        if text != "-":
                            sense["en"] = [x.strip() for x in text.split(",")]
                            n += 1
                    line = json.dumps(e, ensure_ascii=False) + "\n"
            out.append(line)
        if words:
            sys.exit(f"{code} : pas d'entrée pour {', '.join(list(words)[:9])}. Rien n'est écrit.")
        # D'un seul geste : un relecteur peut lire le fichier au même moment.
        temp = FILES[code].with_suffix(".tmp")
        temp.write_text("".join(out), encoding="utf-8")
        temp.replace(FILES[code])
        print(f"{code} : {n:,} sens ont leur anglais")


if __name__ == "__main__":
    if sys.argv[1:2] == ["lister"] and len(sys.argv) == 4:
        lister(sys.argv[2], sys.argv[3])
    elif sys.argv[1:2] == ["verifier"] and len(sys.argv) > 2:
        verifier(sys.argv[2:])
    elif sys.argv[1:2] == ["poser"] and len(sys.argv) > 2:
        poser(sys.argv[2:])
    else:
        sys.exit(__doc__)
