#!/usr/bin/env python3
"""Les vedettes que les sous-titres ne donnent pas -> data/envi-rank-ecrit.tsv

Les 10 000 premières (envi_rank.py) viennent de films : on y parle, on n'y lit
pas. « plausible », « milestone », « abundance » manquaient, et c'est ce que les
gens cherchent. Ici, un mot est classé par ce qu'il pèse à la fois dans
Wikipédia, sur le web et dans les sous-titres. WordNet dit ce qui est un mot.

  Wikipédia : github.com/IlyaSemenov/wikipedia-word-frequency
  web       : norvig.com/ngrams (Google Web 1T)

Usage : envi_ecrit.py <wiki.txt> <web.txt> <subs.txt> <wordnet.zip> [nombre]
"""
import collections, json, math, pathlib, re, sys, zipfile

ROOT = pathlib.Path(__file__).parent.parent
POS = ("noun", "verb", "adj", "adv")
RULES = {"noun": [("ies", "y"), ("ses", "s"), ("xes", "x"), ("zes", "z"), ("ches", "ch"), ("shes", "sh"), ("s", "")],
         "verb": [("ies", "y"), ("es", "e"), ("es", ""), ("s", ""), ("ied", "y"), ("ed", "e"), ("ed", ""), ("ing", "e"), ("ing", "")],
         "adj": [("ier", "y"), ("iest", "y"), ("er", ""), ("est", ""), ("er", "e"), ("est", "e")], "adv": []}
DOUBLE = re.compile(r"([bdgklmnprtvz])\1(ed|ing|er|est)$")
NAME = re.compile(r"[A-Z]")


def compte(path):
    n = {}
    for l in open(path, encoding="utf-8"):
        w, c = l.split()[:2] if len(l.split()) > 1 else ("", 0)
        if re.fullmatch(r"[a-z]{3,}", w): n[w] = int(c)
    total = sum(n.values())
    return {w: c * 1e6 / total for w, c in n.items()}


def main():
    wiki, web, subs, wn = sys.argv[1:5]; top = int(sys.argv[5]) if len(sys.argv) > 5 else 5000
    lem, exc, maj = collections.defaultdict(set), {p: collections.defaultdict(set) for p in POS}, collections.Counter()
    with zipfile.ZipFile(wn) as z:
        for p in POS:
            for l in z.read(f"wordnet/data.{p}").decode().splitlines():
                if l[0] == " ": continue
                f = l.split(); k = int(f[3], 16)
                inst = " @i " in l
                for i in range(k):
                    w = re.sub(r"\(.*\)", "", f[4 + 2 * i])
                    # Une majuscule, ou une instance : un nom propre.
                    maj[w.lower()] += 1 if NAME.search(w) or inst else -1
                    if not NAME.search(w) and not inst: lem[w].add(p)
            for l in z.read(f"wordnet/{p}.exc").decode().splitlines():
                a, *b = l.split(); exc[p][a] |= set(b)

    def bases(w):
        out = set()
        for p in POS:
            if w in exc[p]: out |= {b for b in exc[p][w] if p in lem.get(b, ())}; continue
            for end, rep in RULES[p]:
                if w.endswith(end) and len(w) > len(end) + 1 and p in lem.get(w[:-len(end)] + rep, ()): out.add(w[:-len(end)] + rep)
            m = DOUBLE.search(w)
            if m and p in lem.get(w[:m.start() + 1], ()): out.add(w[:m.start() + 1])
        return out - {w}

    corpus = [compte(p) for p in (wiki, web, subs)]
    base, score = {}, [collections.Counter() for _ in corpus]
    for w in set().union(*corpus):
        own, b = w in lem, bases(w)
        if b: base[w] = max(b, key=lambda x: sum(c.get(x, 0) for c in corpus))
        for n, s in zip(corpus, score):
            if own: s[w] += n.get(w, 0)
            elif b: s[base[w]] += n.get(w, 0)
    have = set()
    for l in open(ROOT / "build" / "mongo-en.ndjson", encoding="utf-8"):
        r = json.loads(l); have.add((r.get("word") or r["form"]).lower())
    for l in open(ROOT / "data" / "en-vi.jsonl", encoding="utf-8"): have.add(json.loads(l)["word"].lower())
    weigh = lambda w: sum(k * math.log(s[w] + .02) for k, s in zip((1, 1, 1), score))
    rows = sorted((w for w in lem if re.fullmatch(r"[a-z]{3,}", w) and w not in have and maj[w] <= 0 and score[1][w] > .1),
                  key=lambda w: (-weigh(w), w))[:top]
    with open(ROOT / "data" / "envi-rank-ecrit.tsv", "w", encoding="utf-8") as f:
        for i, w in enumerate(rows, 10_001):
            f.write(f"{i}\t{w}\t{base.get(w, '')}\t{','.join(sorted(lem[w]))}\t{score[2][w]:.3f}\n")
    print(len(rows), "vedettes")


main()
