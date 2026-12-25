#!/usr/bin/env python3
"""Việt–Anh pour Dictionary.app : data/vi-fr.jsonl -> build/lexicon-va.jsonl.

Chaque sens de vi-fr.jsonl porte ses équivalents anglais, et chaque exemple sa
phrase anglaise. L'app choisit la langue à montrer ; Dictionary.app ne sait pas
choisir, donc l'anglais y a son propre dictionnaire et Việt–Pháp reste français.

Les précisions et les notes sont écrites en français : elles ne passent pas ici.
Un sens sans équivalent anglais (classificateur, particule) ne disait que ça, il
tombe donc aussi, et avec lui la quarantaine de mots qui n'ont pas d'autre sens.

Les vedettes, leur rang et leurs formes sont ceux de Việt–Pháp :
`make normalize LANG=vi` d'abord (le Makefile s'en charge).

Usage :  python3 scripts/emit_va.py
"""

import json

import sources as S

POS = {"Nom": "Noun", "Verbe": "Verb", "Adjectif": "Adjective", "Adverbe": "Adverb",
       "Locution": "Phrase", "Interjection": "Interjection", "Pronom": "Pronoun",
       "Préposition": "Preposition", "Particule": "Particle", "Conjonction": "Conjunction",
       "Classificateur": "Classifier", "Numéral": "Number", "Déterminant": "Determiner"}
REGISTER = {"familier": "informal", "soutenu": "formal", "technique": "technical",
            "vulgaire": "vulgar", "vieilli": "dated",
            "Nord": "Northern", "Centre": "Central", "Sud": "Southern"}


def blocks_of(entry):
    """Les sens en blocs par catégorie. Deux sens que seul le français séparait
    donnent la même glose anglaise : on n'en fait qu'un, avec les exemples des deux."""
    blocks, known = [], {}
    for sense in entry["senses"]:
        if not sense.get("en"):
            continue
        pos = POS[sense["pos"]]
        gloss = "".join(f"[{REGISTER[r]}] " for r in sense.get("register") or []) + ", ".join(sense["en"])
        examples = [{"src": x["vi"], "tr": x["en"]} for x in sense.get("examples") or [] if x.get("en")]
        if (pos, gloss) in known:
            known[pos, gloss]["examples"] += examples
            continue
        if not blocks or blocks[-1]["pos"] != pos:
            blocks.append({"pos": pos, "pos_vi": pos, "gloss_lang": "en", "tags": [],
                           "by": entry["by"], "senses": []})
        known[pos, gloss] = {"gloss": gloss, "sub": [], "tags": [], "examples": examples}
        blocks[-1]["senses"].append(known[pos, gloss])
    return blocks


def main():
    data = {}
    for line in open(S.ROOT / "data" / "vi-fr.jsonl", encoding="utf-8"):
        row = json.loads(line) if line.strip() else {}
        if "senses" in row:
            data[row["word"]] = row

    kept, dropped = [], []
    for line in open(S.BUILD / "lexicon-vi.jsonl", encoding="utf-8"):
        entry = json.loads(line)
        blocks = blocks_of(data[entry["headword"]])
        if not blocks:
            dropped.append(entry["headword"])
            continue
        kept.append({**entry, "id": f"va:{entry['headword']}", "lang": "va", "blocks": blocks})
    if not kept:
        raise SystemExit("lexicon-vi.jsonl est vide")

    heads = {x["headword"] for x in kept}
    forms = {}
    for form, targets in json.load(open(S.BUILD / "forms-vi.json", encoding="utf-8")).items():
        left = [t for t in targets if t["lemma"] in heads]
        if left:
            forms[form] = left

    with open(S.BUILD / "lexicon-va.jsonl", "w", encoding="utf-8") as f:
        for entry in kept:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    (S.BUILD / "forms-va.json").write_text(json.dumps(forms, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"  Việt–Anh : {len(kept):,} vedettes + {len(forms):,} formes ; "
          f"sans anglais : {', '.join(dropped)}")


if __name__ == "__main__":
    main()
