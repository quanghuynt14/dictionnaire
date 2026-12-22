#!/usr/bin/env python3
"""Pháp–Việt et Việt–Pháp : le dictionnaire propre, nos seules entrées.

    data/fr-vi.jsonl, data/vi-fr.jsonl   les entrées, et les `skip`
    data/frvi-rank-{fr,vi}.tsv           la fréquence
    data/memo-fr.jsonl                   les notes « pour retenir »
  -> build/lexicon-LL.jsonl, build/forms-LL.json   ce que lisent emit_apple et D1
     build/mongo-LL.ndjson                         ce que lisent l'app iOS et le site

Rien du Wiktionnaire : ni sens, ni exemples, ni API, ni audio, ni lien.
La prononciation française vient de Lexique (ipa_fr.py).
Ce script remplace normalize.py et emit_mongo.py pour ces deux langues.

Un `skip` n'est pas une entrée. S'il dit de quel mot il est la forme, la
graphie, l'abréviation ou la faute de frappe, il devient une clé qui y mène.
Sinon (nom propre, élément de composés, segmentation…) il ne donne rien.

Usage : python3 scripts/fetch.py --lang frvi && python3 scripts/emit_frvi.py [--lang fr|vi]
"""

import collections
import json
import re
import sys

import ipa_fr
import morph_fr
import morph_vi
import normalize
import sources as S
from frvi import spelling_key

FILES = {"fr": S.ROOT / "data" / "fr-vi.jsonl", "vi": S.ROOT / "data" / "vi-fr.jsonl"}
# La langue des équivalents et la clé qui distingue un sens des autres.
OTHER = {"fr": "vi", "vi": "fr"}
ASIDE = {"fr": "hint", "vi": "sense"}
NAMES = {"fr": "french", "vi": "vietnamese"}
GENRE = {"m": "giống đực", "f": "giống cái", "m/f": "giống đực hoặc giống cái"}

# --- les renvois ------------------------------------------------------------

# Le début d'un `skip` qui nomme le mot visé -> l'analyse affichée.
KINDS = [
    (r"(?:forme|participe)(?: élidée)?", "dạng của từ"),
    (r"(?:graphie|variante)(?: (?:fautive|familière|anglaise|euphémique|fantaisiste|ancienne))?",
     "cách viết khác"),
    (r"(?:faute de frappe|erreur d'encodage|lemme tronqué)", "lỗi chính tả"),
    (r"(?:viết tắt|abréviation|ký hiệu)", "viết tắt"),
]
REDIRECT = [(re.compile(rf"{kind} (?:de |d'|pour |của )(.+)"), label) for kind, label in KINDS]
# Après le mot visé : la fin, une ponctuation, ou un de ces mots.
END = re.compile(r"\s*(?:$|[,;:(«»]|(?:dans|ou|et|par|và) )")
# « cái trò » -> trò : un groupe dont la raison cite le mot, contenu dans le groupe.
SEE = re.compile(r"\bvoir ([^,;()]+)$")
# Les raisons dont la syntaxe ne donne pas le mot visé.
BY_HAND = {"vi": {"cái cốc": ["cốc"], "thích hợp nhất": ["thích hợp"]}, "fr": {}}

# Une forme rare qui s'écrit comme un mot courant sans son accent : on tape
# « voila » pour voilà, pas pour le passé simple de voiler.
TYPED_BARE = {"fr": {"voila": "voilà"}, "vi": {}}


def leading_heads(text, heads):
    """Les vedettes en tête de `text` : « voir, vivre », « « hiểu » ou « nhiều » »."""
    out = []
    while True:
        text = text.lstrip(" «")
        words = text.split(" ")
        for n in range(len(words), 0, -1):
            candidate = " ".join(words[:n]).rstrip(" ,;:»")
            if candidate in heads and END.match(text[len(candidate):]):
                break
        else:
            return out
        out.append(candidate)
        rest = text[len(candidate):].lstrip(" »")
        more = re.match(r"(?:,|ou) ?(.+)", rest)
        if not more:
            return out
        text = more.group(1)


def redirect(code, word, reason, heads):
    """(vedettes visées, analyse, nomme-t-il un mot ?) pour un `skip`."""
    if word in BY_HAND[code]:
        return BY_HAND[code][word], "dạng của từ", True
    for pattern, label in REDIRECT:
        m = pattern.match(reason)
        if m:
            return [w for w in leading_heads(m.group(1), heads) if w != word], label, True
    m = SEE.search(reason)
    if m:
        target = m.group(1).strip()
        if target in heads and f" {target} " in f" {word} ":
            return [target], "cụm từ", True
    return [], None, False


# --- les entrées ------------------------------------------------------------

def gloss_of(code, sense):
    """(le sens en une ligne, sa note).

    Un sens sans équivalent (mạo từ, classificateur) montre ce qui
    l'explique : sa précision, ou à défaut sa note, qui n'est alors pas
    répétée en dessous. Sans parenthèses : l'app ôte celles qui ouvrent.
    """
    words = ", ".join(e["w"] for e in sense[OTHER[code]])
    aside, note = (sense.get(ASIDE[code]) or "").strip(), (sense.get("note") or "").strip()
    if words:
        return (f"{words} ({aside})" if aside else words), note
    return (aside, note) if aside else (note, "")


def examples_of(code, sense):
    return [{"src": x[code], "tr": x[OTHER[code]]} for x in sense.get("examples") or []]


def translated_of(code, entry):
    """La ligne courte : le premier équivalent des trois premiers sens."""
    out = []
    for sense in entry["senses"]:
        if sense[OTHER[code]]:
            w = sense[OTHER[code]][0]["w"]
            if w not in out:
                out.append(w)
    if out:
        return " / ".join(out[:3])
    # Que de la grammaire : la première phrase de l'explication.
    return re.split(r"(?<=[^.])[.;] | : ", gloss_of(code, entry["senses"][0])[0])[0].rstrip(".")


def explains_of(code, entry):
    """Les sens, dans la forme `explains`. Les registres suivent la catégorie :
    « (Adverbe) [Centre] où ». Le genre d'un nom y est aussi, une fois par
    suite de sens du même genre."""
    out, previous = [], None
    for sense in entry["senses"]:
        gloss, note = gloss_of(code, sense)
        genre = sense.get("genre")
        marks = [GENRE[genre]] if genre and (sense["pos"], genre) != previous else []
        previous = (sense["pos"], genre)
        labels = "".join(f"[{m}] " for m in marks + (sense.get("register") or []))
        out.append({
            "explain": f"({sense['pos']}) {labels}{gloss}",
            "synonyms": [], "antonyms": [],
            "exampleSentences": [{"sourceSentence": x["src"], "targetTranslation": x["tr"]}
                                 for x in examples_of(code, sense)],
            "source": "reindoo",
            **({"note": note} if note else {}),
            # Le même sens en anglais : l'app le montre à qui coche l'anglais.
            **({"en": ", ".join(sense["en"])} if sense.get("en") else {}),
            "by": entry["by"],
        })
    return out


def blocks_of(code, entry):
    """Les sens en blocs par catégorie, la forme canonique de normalize.py."""
    blocks, previous = [], None
    for sense in entry["senses"]:
        genre = sense.get("genre")
        if (sense["pos"], genre) != previous:
            previous = (sense["pos"], genre)
            blocks.append({"pos": sense["pos"],
                           "pos_vi": sense["pos"] + (f" · {GENRE[genre]}" if genre else ""),
                           "gloss_lang": OTHER[code], "tags": [], "by": entry["by"],
                           "senses": []})
        gloss, note = gloss_of(code, sense)
        labels = "".join(f"[{r}] " for r in sense.get("register") or [])
        blocks[-1]["senses"].append({"gloss": labels + gloss, "sub": [], "tags": [],
                                     "examples": examples_of(code, sense),
                                     **({"note": note} if note else {}),
                                     **({"en": ", ".join(sense["en"])} if sense.get("en") else {})})
    return blocks


def ranks(code, words):
    """vedette -> fréquence, celle de data/frvi-rank-*.tsv. Une vedette écrite
    à l'orthographe d'aujourd'hui (hóa thạch) prend celle de l'ancienne."""
    freq = {}
    for line in open(S.ROOT / "data" / f"frvi-rank-{code}.tsv", encoding="utf-8"):
        cols = line.rstrip("\n").split("\t")
        freq[cols[1]] = float(cols[3])
    if code == "vi":
        spelled = {}
        for w, n in freq.items():
            spelled.setdefault(spelling_key(w), n)
        lookup = lambda w: freq.get(w, spelled.get(spelling_key(w)))
    else:
        # galérer, demoiselle : le classement les a rangés sous un autre lemme.
        lexique = morph_fr.frequency()
        lookup = lambda w: freq.get(w, lexique.get(w))
    return {w: lookup(w) or 0.0 for w in words}


def form_ranks(code, sounds):
    """forme -> sa fréquence à elle, dans l'unité des vedettes. L'app s'en sert
    pour choisir entre « cet », forme de ce, et « CET », vedette anglaise."""
    if code == "fr":
        return {w: sum(float(r["freqfilms2"] or 0) for r in rows) for w, rows in sounds.items()}
    out = {}
    for line in open(S.ROOT / "data" / f"frvi-rank-{code}.tsv", encoding="utf-8"):
        cols = line.rstrip("\n").split("\t")
        out[cols[1]] = float(cols[3])
    return out


def emit(code):
    rows = [json.loads(l) for l in open(FILES[code], encoding="utf-8") if l.strip()]
    written = [r for r in rows if "senses" in r]
    skips = {r["word"]: r["skip"] for r in rows if "skip" in r}
    heads = {r["word"] for r in written}
    rank = ranks(code, heads)

    sounds = ipa_fr.load() if code == "fr" else None
    ipa = {r["word"]: ipa_fr.pronunciations(r, sounds) if sounds else [] for r in written}

    index = collections.defaultdict(dict)
    morph = {"fr": morph_fr, "vi": morph_vi}[code]
    built, _ = morph.build({h: [] for h in heads})
    pronominal = {}
    for form, lemma, analysis in built:
        if form != lemma:
            index[form].setdefault(lemma, analysis)
            if analysis == "forme pronominale":
                pronominal[lemma] = form

    for form, target in TYPED_BARE[code].items():
        index[form].setdefault(target, "không dấu")

    n_redirects, silent, unresolved = 0, 0, []
    for word, reason in skips.items():
        targets, label, names_one = redirect(code, word, reason, heads)
        # « mou,mol » : une ligne de Lexique qui tient deux graphies.
        for form in word.split(","):
            for target in targets:
                if form != target:
                    index[form].setdefault(target, label)
        n_redirects += bool(targets)
        if names_one and not targets:
            unresolved.append(f"{word} ({reason})")
        silent += not names_one

    index = {form: [{"lemma": l, "analysis": a} for l, a in
                    sorted(targets.items(), key=lambda t: (-rank[t[0]], t[0]))]
             for form, targets in index.items()}
    by_lemma = collections.defaultdict(list)
    for form, targets in index.items():
        for t in targets:
            by_lemma[t["lemma"]].append(form)

    entries = {f"{code}:{r['word']}": {
        "id": f"{code}:{r['word']}", "lang": code, "headword": r["word"],
        "wiki": None, "wikis": [], "rank": rank[r["word"]], "ipa": ipa[r["word"]], "audio": None,
        "blocks": blocks_of(code, r),
        "derived": [], "related": [], "synonyms": [], "antonyms": [],
        "forms": sorted(by_lemma[r["word"]], key=str.lower),
        **({"pronominal": pronominal[r["word"]]} if r["word"] in pronominal else {}),
    } for r in written}
    n_memos, orphans = normalize.apply_memos(entries, code)
    n_senses = sum(len(r["senses"]) for r in written)
    n_en = sum(bool(s.get("en")) for r in written for s in r["senses"])

    S.BUILD.mkdir(parents=True, exist_ok=True)
    with open(S.BUILD / f"lexicon-{code}.jsonl", "w", encoding="utf-8") as f:
        for e in sorted(entries.values(), key=lambda e: -e["rank"]):
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    (S.BUILD / f"forms-{code}.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=0), encoding="utf-8")

    of_form = form_ranks(code, sounds)
    out = S.BUILD / f"mongo-{code}.ndjson"
    n_forms = 0
    with open(out, "w", encoding="utf-8") as f:
        for r in written:
            memo = entries[f"{code}:{r['word']}"].get("memo")
            f.write(json.dumps({
                "_collection": "dictionary", "word": r["word"],
                "sourceLanguage": NAMES[code], "targetLanguage": NAMES[OTHER[code]],
                "translated": translated_of(code, r), "explains": explains_of(code, r),
                "rank": rank[r["word"]], "by": r["by"],
                **({"ipa": ipa[r["word"]]} if ipa[r["word"]] else {}),
                **({"memo": memo} if memo else {}),
            }, ensure_ascii=False) + "\n")
        for form, targets in index.items():
            n_forms += 1
            seen = round(of_form.get(form.replace("oe", "œ"), 0), 2)
            f.write(json.dumps({
                "_collection": "dictionary_forms", "form": form,
                "sourceLanguage": NAMES[code], "lemmas": [t["lemma"] for t in targets],
                "analysis": targets[0]["analysis"],
                **({"rank": seen} if seen else {}),
            }, ensure_ascii=False) + "\n")

    print(f"  {S.lang(code)['name']} : {len(written):,} vedettes + {n_forms:,} formes "
          f"→ {out.relative_to(S.ROOT)}")
    print(f"    {len(skips):,} skips : {n_redirects:,} renvois, {silent:,} sans rien, "
          f"{len(unresolved):,} dont le mot visé n'a pas d'entrée")
    for line in unresolved:
        print(f"      {line}")
    print(f"    {n_en:,} sens sur {n_senses:,} ont leur anglais")
    if n_memos:
        print(f"    {n_memos:,} notes pour retenir, {len(orphans):,} dont le mot n'a pas d'entrée")
    mute = [w for w in ipa if not ipa[w]]
    if sounds and mute:
        print(f"    sans prononciation : {', '.join(mute)}")
    unranked = sorted(w for w in heads if not rank[w])
    if unranked:
        print(f"    sans fréquence : {', '.join(unranked)}")


def main():
    argv = sys.argv[1:]
    codes = [argv[argv.index("--lang") + 1]] if "--lang" in argv else list(FILES)
    for code in codes:
        if code not in FILES:
            raise SystemExit(f"emit_frvi.py ne connaît que {', '.join(FILES)}, pas « {code} »")
        emit(code)


if __name__ == "__main__":
    main()
