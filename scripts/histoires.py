#!/usr/bin/env python3
"""Les histoires de « Parler ». La consigne : data/histoires-brief.md.

    python3 scripts/histoires.py verifier build/histoires/*.json    ne change rien
    python3 scripts/histoires.py lister                             tournures et sujets déjà pris
    python3 scripts/histoires.py plan [id...]                       ce que le plan demande
    python3 scripts/histoires.py poser build/histoires/*.json       ajoute à data/histoires.jsonl

Le script voit la forme. Que la conversation soit drôle, juste et originale,
seul un relecteur peut le dire.
"""

import json
import pathlib
import re
import sys

import sources as S

FILE = S.ROOT / "data" / "histoires.jsonl"
PLAN = S.ROOT / "data" / "histoires-plan.tsv"
# Ce que l'app sait dessiner : `Species` et `Motif`, dans ReindooCore/Sketch.
CAST = {"bear", "hedgehog", "rabbit", "raccoon", "owl", "fox", "koala", "dog",
        "turtle", "beaver", "cat", "panda", "seal", "penguin", "elephant", "goat"}
PLACES = {"dawn", "night", "garden", "rain", "roofs", "rails", "party", "sea", "peaks"}
REGISTERS = {"", "thân mật", "thông tục", "trang trọng"}
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


def words(text):
    return len(WORD.findall(text))


def written():
    if not FILE.exists():
        return []
    return [json.loads(l) for l in open(FILE, encoding="utf-8") if l.strip()]


def plan():
    """id -> (situation, personnages, tournure imposée, tournures réservées)."""
    if not PLAN.exists():
        return {}
    rows = [l.rstrip("\n").split("\t") for l in open(PLAN, encoding="utf-8")][1:]
    return {r[0]: (r[1], r[2].split(","), r[3], [x.strip() for x in r[4].split(";")]) for r in rows}


def fautes(s):
    out = []
    for key in ("id", "by", "added", "title", "vi", "en", "topic", "place", "cast", "lines", "phrases"):
        if not s.get(key):
            out.append(f"il manque {key}")
    if out:
        return out
    if not re.fullmatch(r"[a-z0-9-]+", s["id"]):
        out.append("id : minuscules, chiffres et tirets")
    if len(s["cast"]) != 2 or len(set(s["cast"])) != 2 or not set(s["cast"]) <= CAST:
        out.append(f"cast : deux animaux différents parmi {', '.join(sorted(CAST))}")
    if s["place"] not in PLACES:
        out.append(f"place : {', '.join(sorted(PLACES))}")
    if not 6 <= len(s["lines"]) <= 10:
        out.append(f"{len(s['lines'])} répliques, il en faut 6 à 10")
    if not 3 <= len(s["phrases"]) <= 4:
        out.append(f"{len(s['phrases'])} tournures, il en faut 3 ou 4")
    known = {p.get("fr") for p in s["phrases"]}
    marked = set()
    if {l.get("who") for l in s["lines"]} != {0, 1}:
        out.append("les deux personnages parlent")
    for i, l in enumerate(s["lines"], 1):
        if any(not (l.get(k) or "").strip() for k in ("fr", "vi", "en")):
            out.append(f"réplique {i} : fr, vi et en")
            continue
        if words(l["fr"]) > 14:
            out.append(f"réplique {i} : {words(l['fr'])} mots, 14 au plus")
        for m in l.get("marks") or []:
            if m["text"] not in l["fr"]:
                out.append(f"réplique {i} : « {m['text']} » n'y est pas")
            if m["phrase"] not in known:
                out.append(f"réplique {i} : tournure inconnue « {m['phrase']} »")
            marked.add(m["phrase"])
    for p in s["phrases"]:
        name = p.get("fr")
        if name not in marked:
            out.append(f"« {name} » n'est marquée dans aucune réplique")
        if not p.get("vi") or not p.get("en"):
            out.append(f"« {name} » : vi et en")
        if p.get("register", "") not in REGISTERS:
            out.append(f"« {name} » : registre inconnu")
        ex = p.get("example") or {}
        if not ex.get("fr") or not ex.get("vi"):
            out.append(f"« {name} » : un exemple en fr et vi")
        elif words(ex["fr"]) > 12:
            out.append(f"« {name} » : exemple de {words(ex['fr'])} mots, 12 au plus")
        elif ex["fr"] in {l.get("fr") for l in s["lines"]}:
            out.append(f"« {name} » : l'exemple est une réplique de l'histoire")
    return out


def verifier(paths):
    """Les histoires lues, ou None s'il y a une faute."""
    ids = {s["id"] for s in written()}
    taken = {p["fr"]: s["id"] for s in written() for p in s["phrases"]}
    planned = plan()
    # Une tournure du plan n'appartient qu'à son histoire, même pas encore écrite.
    owner = {p: i for i, (_, _, main, rest) in planned.items() for p in [main, *rest]}
    stories, bad = [], 0
    for path in map(pathlib.Path, paths):
        try:
            s = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            print(f"FAUTE  {path.name} : JSON illisible, {e}")
            bad += 1
            continue
        found = fautes(s)
        if s.get("id") in ids:
            found.append("id déjà pris")
        if s.get("id") in planned:
            _, cast, main, _ = planned[s["id"]]
            if s.get("cast") and set(s["cast"]) != set(cast):
                found.append(f"cast : le plan demande {', '.join(cast)}")
            if main not in [p.get("fr") for p in s.get("phrases") or []]:
                found.append(f"il manque la tournure du plan : « {main} »")
        for p in s.get("phrases") or []:
            if owner.get(p.get("fr"), s.get("id")) != s.get("id"):
                found.append(f"« {p['fr']} » est réservée à {owner[p['fr']]}")
        for p in s.get("phrases") or []:
            if p.get("fr") in taken:
                found.append(f"« {p['fr']} » sert déjà dans {taken[p['fr']]}")
            taken.setdefault(p.get("fr"), s.get("id"))
        ids.add(s.get("id"))
        for f in found:
            print(f"FAUTE  {path.name} : {f}")
        bad += len(found)
        stories.append(s)
    print(f"{len(stories)} histoire(s), {bad} faute(s)")
    return None if bad else stories


def main():
    args = sys.argv[1:]
    if args[:1] == ["lister"]:
        for s in written():
            print(f"{s['id']} · {s['topic']} · {', '.join(p['fr'] for p in s['phrases'])}")
    elif args[:1] == ["plan"]:
        for i, (situation, cast, main, rest) in plan().items():
            if not args[1:] or i in args[1:]:
                print(f"{i} : {situation}. {' et '.join(cast)}. Imposée : « {main} ». Réservées : {', '.join(f'« {x} »' for x in rest)}.")
    elif args[:1] == ["verifier"] and args[1:]:
        sys.exit(0 if verifier(args[1:]) else 1)
    elif args[:1] == ["poser"] and args[1:]:
        stories = verifier(args[1:])
        if not stories:
            sys.exit("Rien n'est écrit.")
        with open(FILE, "a", encoding="utf-8") as f:
            for s in stories:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
