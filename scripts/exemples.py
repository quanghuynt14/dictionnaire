#!/usr/bin/env python3
"""Les phrases d'exemple dans la troisième langue, écrites par lots : l'anglais
de Việt–Pháp et de Pháp–Việt, le français d'Anh–Việt.

    python3 scripts/exemples.py couper 5              les cinq lots suivants, dans build/exemples/in/
    python3 scripts/exemples.py verifier 001 002      ne change rien
    python3 scripts/exemples.py poser 001 002
    python3 scripts/exemples.py fr couper 5           de même pour Pháp–Việt, dans build/exemples-fr/
    python3 scripts/exemples.py en couper 5           le français d'Anh–Việt, dans build/exemples-en/

Un lot tient 300 phrases, dans l'ordre du fichier : les mots courants d'abord.
Ligne donnée : clé, phrase à traduire, sa traduction (française ou vietnamienne), sens du mot
dans la langue à écrire, séparés par des tabulations. Ligne rendue, dans build/exemples/NNN.txt : la clé, une
tabulation, la phrase écrite. La clé est « mot·sens·exemple ».
"""

import json
import re
import sys

import sources as S

SIDE = sys.argv[1] if sys.argv[1:2] in (["fr"], ["en"]) else "vi"
OTHER = {"vi": "fr", "fr": "vi", "en": "vi"}[SIDE]
THIRD = {"vi": "en", "fr": "en", "en": "fr"}[SIDE]
FILE = S.ROOT / "data" / f"{SIDE}-{OTHER}.jsonl"
DIR = S.ROOT / "build" / ("exemples" if SIDE == "vi" else f"exemples-{SIDE}")
SIZE = 300
VIETNAMESE = re.compile(r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


def rows():
    return [json.loads(l) for l in open(FILE, encoding="utf-8") if l.strip()]


def sentences(entries):
    for e in entries:
        for i, sense in enumerate(e.get("senses", []), 1):
            for j, x in enumerate(sense["examples"], 1):
                yield f"{e['word']}·{i}·{j}", sense, x


def read(path):
    return [l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8") if l.strip()]


def couper(n):
    (DIR / "in").mkdir(parents=True, exist_ok=True)
    cut = sorted((DIR / "in").glob("*.txt"))
    taken = {r[0] for p in cut for r in read(p)}
    left = [(k, s, x) for k, s, x in sentences(rows()) if not x.get(THIRD) and k not in taken]
    for i in range(n):
        lot = left[i * SIZE:(i + 1) * SIZE]
        if not lot:
            break
        name = f"{len(cut) + i + 1:03d}"
        (DIR / "in" / f"{name}.txt").write_text("".join(
            "\t".join([k, x[SIDE], x[OTHER], ", ".join(s.get(THIRD, []))]) + "\n" for k, s, x in lot), encoding="utf-8")
        print(name, len(lot), "phrases, de", lot[0][0], "à", lot[-1][0])
    print(max(0, len(left) - n * SIZE), "phrases restent à couper")


def verifier(names):
    bad, given = [], {}
    for name in names:
        asked, got = read(DIR / "in" / f"{name}.txt"), read(DIR / f"{name}.txt")
        if [r[0] for r in asked] != [r[0] for r in got]:
            keys = {r[0] for r in got}
            bad.append(f"{name} : clés manquantes ou en désordre : {[r[0] for r in asked if r[0] not in keys][:10]}")
        source = {r[0]: r for r in asked}
        for r in got:
            fault = lambda m: bad.append(f"{name} {r[0]} : {m}")
            if len(r) != 2 or not r[1].strip():
                fault("il faut une clé et une phrase")
                continue
            out = r[1].strip()
            given[r[0]] = out
            if r[0] not in source:
                continue
            src, tr = source[r[0]][1:3]
            vi = src if SIDE == "vi" else tr
            if len(out.split()) > (22 if THIRD == "en" else 26):
                fault("phrase trop longue")
            if out in (src, tr) and len(out.split()) > 2:
                fault("la phrase n'est pas traduite")
            names_vi = {w.strip(".,!?«»\"") for w in vi.split()}
            if any(VIETNAMESE.search(w) and w.strip(".,!?\"'").removesuffix("'s") not in names_vi for w in out.split()):
                fault("du vietnamien dans la phrase")
            if THIRD == "en" and re.search("[«»]", out):
                fault("guillemets anglais : \" \"")
            if THIRD == "fr" and re.search(r'[’"“”]|\S[?!;:](\s|$)', out):
                fault("écrire « ' », les guillemets « », et une espace avant ? ! ; :")
            if (src[-1] == "?") != (out.rstrip("\"» ")[-1] == "?"):
                print(f"  à revoir  {r[0]} : question d'un seul côté : {src} / {out}")
        print(name, len(got), "phrases")
    print("\n".join(bad[:60]))
    print(len(bad), "faute(s)")
    return given, bad


def poser(names):
    given, bad = verifier(names)
    if bad:
        sys.exit("Rien n'est écrit.")
    entries, n = rows(), 0
    # Une entrée corrigée depuis la coupe peut avoir changé de phrase.
    asked = {r[0]: r[1] for name in names for r in read(DIR / "in" / f"{name}.txt")}
    for key, _, x in sentences(entries):
        if key in given and asked[key] == x[SIDE]:
            x[THIRD] = given.pop(key)
            n += 1
    for key in given:
        print("  passée, la phrase a changé :", key)
    temp = FILE.with_suffix(".tmp")
    temp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8")
    temp.replace(FILE)
    print(n, "phrases posées")


if __name__ == "__main__":
    argv = sys.argv[1 if SIDE == "vi" else 2:] + [""]
    cmd, args = argv[0], argv[1:-1]
    if cmd == "couper" and len(args) == 1:
        couper(int(args[0]))
    elif cmd == "verifier" and args:
        sys.exit(1 if verifier(args)[1] else 0)
    elif cmd == "poser" and args:
        poser(args)
    else:
        sys.exit(__doc__)
