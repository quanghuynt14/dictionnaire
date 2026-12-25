#!/usr/bin/env python3
"""La fréquence des vedettes que les sous-titres de films n'ont pas.

« bún », « khẩu trang » et « smartphone » sont courants, mais absents de
data/frvi-rank-{fr,vi}.tsv : sans fréquence, la recherche les mettrait en
dernier. On leur donne la moitié de celle qu'a, dans leur langue, un mot du même rang
que le plus courant de ceux qu'ils traduisent ; un mot sans traduction classée compte pour le 3 000e.

  python3 scripts/rangs.py   -> data/frvi-rank-ecrit-{fr,vi}.tsv

À relancer après scripts/nouveaux.py poser.
"""
import json

import morph_fr
import sources as S
from frvi import spelling_key

DATA = S.ROOT / "data"
FLOOR = 3000


def read(name):
    return [e for e in map(json.loads, open(DATA / name, encoding="utf-8")) if "senses" in e]


def ranked(name):
    """[(mot, fréquence)] du plus courant au plus rare."""
    rows = [l.rstrip("\n").split("\t") for l in open(DATA / name, encoding="utf-8")]
    return sorted(((r[1], float(r[3])) for r in rows), key=lambda r: -r[1])


def main():
    sides = {"fr": read("fr-vi.jsonl"), "vi": read("vi-fr.jsonl")}
    english = read("en-vi.jsonl")
    en_freq = [l.split("\t") for l in open(DATA / "envi-rank.tsv", encoding="utf-8")]
    place = {"en": {r[1]: i for i, r in enumerate(sorted(en_freq, key=lambda r: -float(r[4])))}}
    ranks = {c: ranked(f"frvi-rank-{c}.tsv") for c in sides}
    for c in sides:
        place[c] = {w: i for i, (w, _) in enumerate(ranks[c])}
    lexique = morph_fr.frequency()
    for code, other in (("fr", "vi"), ("vi", "fr")):
        best = {}
        def seen(word, at):
            best[word] = min(best.get(word, FLOOR), at)
        for e in sides[other]:
            for x in e["senses"][0][code][:1]:
                seen(x["w"], place[other].get(e["word"], FLOOR))
        for e in english:
            first = e["senses"][0]
            for w in ([x["w"] for x in first["vi"]] if code == "vi" else first.get("fr", []))[:1]:
                seen(w, place["en"].get(e["word"].lower(), FLOOR))
        known = set(place[code])
        spelled = {spelling_key(w) for w in known} if code == "vi" else set()
        out = []
        for e in sides[code]:
            w = e["word"]
            if w in known or (spelling_key(w) in spelled if code == "vi" else lexique.get(w)):
                continue
            out.append((w, round(ranks[code][best.get(w, FLOOR)][1] / 2, 2)))
        path = DATA / f"frvi-rank-ecrit-{code}.tsv"
        path.write_text("".join(f"{w}\t{n}\n" for w, n in sorted(out, key=lambda r: (-r[1], r[0]))), encoding="utf-8")
        print(len(out), "vedettes dans", path.name)


main()
