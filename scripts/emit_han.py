#!/usr/bin/env python3
"""Reindoo Hán Việt 1.1 : le dictionnaire propre, nos seules entrées.

    data/han-zh.jsonl        Trung–Việt, écrites par Claude, relues
    data/han-vz.jsonl        Việt–Trung, de même
    data/han-hanviet.jsonl   les lectures Hán Việt des vedettes Trung–Việt
  -> build/mongo-zh.ndjson, build/mongo-vz.ndjson

Rien du Wiktionnaire : ni ses vedettes, ni ses sens, ni ses exemples, ni ses
lectures. Ce qui reste autour de nos entrées vient d'ailleurs :

  - le pinyin et la graphie traditionnelle des vedettes : CC-CEDICT
    (CC BY-SA 4.0) ; pour les groupes de mots qu'il n'a pas (很多, 我爱你),
    le pinyin écrit avec les lectures Hán Việt ;
  - la fréquence : FrequencyWords (CC BY-SA 4.0) ;
  - les formes du vietnamien (clé sans accents, ton déplacé) : morph_vi,
    du code.

Les étiquettes de vérification (« Wiktionary ✓ », « Kho câu ✓ ») restent :
elles disent qu'une source confirme l'équivalent, elles n'en copient rien.

Usage : python3 scripts/fetch.py --lang han && python3 scripts/emit_han.py
"""

import collections
import gzip
import json
import re

import emit_mongo as E
import morph_vi
import morph_zh
import sources as S

# Les exemples tirés du Wiktionnaire partent ; ceux de Tatoeba et de Claude
# restent.
DROPPED_SOURCES = {"wiktionary"}

TONES = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def mark(syllable):
    """« xue2 » -> « xué », « lu:4 » -> « lǜ », « r5 » -> « r »."""
    m = re.fullmatch(r"([A-Za-zü:]+)([1-5])", syllable)
    if not m:
        return syllable
    s, tone = m.group(1).replace("u:", "ü").replace("U:", "Ü"), int(m.group(2))
    low = s.lower()
    if tone == 5 or not any(v in low for v in "aeiouü"):
        return s
    for v in ("a", "e"):
        if v in low:
            i = low.index(v)
            break
    else:
        i = low.index("o") if "ou" in low else max(low.rfind(v) for v in "iouü")
    ch = TONES[low[i]][tone - 1]
    return s[:i] + (ch.upper() if s[i].isupper() else ch) + s[i + 1:]


USES = collections.Counter()


def cedict():
    """simplifié -> [(traditionnel, pinyin)], dans l'ordre du fichier.

    USES compte, pour chaque caractère traditionnel, les mots de CC-CEDICT
    qui l'écrivent : 幹 et 乾 en ont des centaines, 乹 presque aucun."""
    out = collections.defaultdict(list)
    with gzip.open(S.CEDICT, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            m = re.match(r"(\S+) (\S+) \[([^\]]*)\]", line)
            if not m:
                continue
            trad, simp, pin = m.groups()
            USES.update(trad)
            pair = (trad, " ".join(mark(s) for s in pin.split()))
            if pair not in out[simp]:
                out[simp].append(pair)
    return out


def readings(pairs, fallback):
    """Les pinyin d'une vedette. Ceux d'un nom propre (« Wáng ») ne passent
    que si le mot n'en a pas d'autre."""
    common, proper = [], []
    for _, p in pairs:
        (proper if p[:1].isupper() else common).append(p)
    out = []
    for p in common or proper:
        if p.lower() not in (o.lower() for o in out):
            out.append(p)
    return out[:4] or ([fallback] if fallback else [])


def clean(entry):
    """L'entrée sans rien du Wiktionnaire : exemples, étymon."""
    entry = json.loads(json.dumps(entry))
    entry.pop("etymon", None)
    for sense in entry["senses"]:
        sense["examples"] = [x for x in sense.get("examples") or []
                             if x.get("source") not in DROPPED_SOURCES]
    return entry


def record(entry, source, target, rank, extra):
    return {
        "_collection": "dictionary",
        "word": entry["word"],
        "sourceLanguage": source,
        "targetLanguage": target,
        "translated": E.own_translated(entry),
        "explains": E.own_explains(entry),
        "rank": rank,
        "by": entry.get("by"),
        **extra,
    }


def own(code):
    return [clean(json.loads(l)) for l in open(S.own_path(code), encoding="utf-8") if l.strip()]


def add_examples(entries):
    """Les exemples écrits par Claude (data/han-zh-examples.jsonl), chacun
    rattaché à son sens par numéro, nature et premier équivalent : un sens
    qui a changé depuis ne reçoit rien."""
    if not S.HAN_ZH_EXAMPLES.exists():
        return 0, 0
    by = {e["word"]: e for e in entries}
    added = stale = 0
    for x in map(json.loads, open(S.HAN_ZH_EXAMPLES, encoding="utf-8")):
        e = by.get(x["word"])
        senses = e["senses"] if e else []
        if not 1 <= x["sense"] <= len(senses):
            stale += 1
            continue
        s = senses[x["sense"] - 1]
        if s["pos"] != x["pos"] or not s["vi"] or s["vi"][0]["w"] != x["first"]:
            stale += 1
            continue
        s["examples"].append({k: x[k] for k in ("zh", "pinyin", "vi", "source")})
        added += 1
    return added, stale


def emit_zh():
    ce = cedict()
    hv = {}
    if S.HAN_HANVIET.exists():
        hv = {r["word"]: r for r in map(json.loads, open(S.HAN_HANVIET, encoding="utf-8"))}
    freq = morph_zh.frequency()
    entries = own("zh")
    added, stale = add_examples(entries)
    if added or stale:
        print(f"  exemples de Claude : {added:,} (sens changés : {stale})")
    heads = {e["word"] for e in entries}
    forms = collections.defaultdict(list)
    out = S.BUILD / "mongo-zh.ndjson"
    n = no_pinyin = no_hv = 0
    with open(out, "w", encoding="utf-8") as f:
        for e in entries:
            w = e["word"]
            pairs = ce.get(w, [])
            trads = []
            for t, _ in pairs:
                if t != w and t not in trads:
                    trads.append(t)
            # La graphie la plus écrite d'abord : 幹, pas 乹, pour 干.
            trads.sort(key=lambda t: -min(USES[c] for c in t))
            h = hv.get(w, {})
            pinyin = readings(pairs, h.get("pinyin"))
            no_pinyin += not pinyin
            no_hv += not h.get("hanviet")
            extra = {"pinyin": pinyin,
                     **({"hanviet": h["hanviet"]} if h.get("hanviet") else {}),
                     **({"traditional": trads[0], "variants": trads} if trads else {})}
            f.write(json.dumps(record(e, "chinese", "vietnamese", freq.get(w), extra),
                               ensure_ascii=False) + "\n")
            n += 1
            for t in trads:
                if t not in heads and w not in forms[t]:
                    forms[t].append(w)
        for form, lemmas in forms.items():
            f.write(json.dumps({"_collection": "dictionary_forms", "form": form,
                                "sourceLanguage": "chinese", "lemmas": lemmas,
                                "analysis": "phồn thể"}, ensure_ascii=False) + "\n")
    print(f"  Trung–Việt : {n:,} vedettes + {len(forms):,} formes → {out.relative_to(S.ROOT)}")
    print(f"    sans pinyin : {no_pinyin:,}, sans Hán Việt : {no_hv:,}")
    return n


def emit_vz():
    freq = morph_vi.frequency()
    entries = own("vz")
    heads = [e["word"] for e in entries]
    forms = collections.defaultdict(list)
    built, _ = morph_vi.build(heads)
    for form, head, analysis in built:
        if form not in heads:
            forms[form].append((head, analysis))
    out = S.BUILD / "mongo-vz.ndjson"
    with open(out, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(record(e, "vietnamese", "chinese", freq.get(e["word"]), {}),
                               ensure_ascii=False) + "\n")
        for form, targets in forms.items():
            f.write(json.dumps({"_collection": "dictionary_forms", "form": form,
                                "sourceLanguage": "vietnamese",
                                "lemmas": [h for h, _ in targets],
                                "analysis": targets[0][1]}, ensure_ascii=False) + "\n")
    print(f"  Việt–Trung : {len(entries):,} vedettes + {len(forms):,} formes → {out.relative_to(S.ROOT)}")
    return len(entries)


def main():
    S.BUILD.mkdir(parents=True, exist_ok=True)
    emit_zh()
    emit_vz()


if __name__ == "__main__":
    main()
