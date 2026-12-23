#!/usr/bin/env python3
"""Les vedettes d'Anh–Việt, sans le Wiktionnaire -> data/envi-rank.tsv

Les sous-titres anglais (FrequencyWords) comptent des formes ; WordNet dit
quelles formes sont des mots et de quel mot une forme vient. La fréquence d'une
vedette est celle de ses formes. Une forme qui est aussi un mot à elle
(« left », « better ») reste dans la liste, avec son mot de base dans la
troisième colonne : le rédacteur décide.

Usage : envi_rank.py <en_full.txt> <wordnet.zip> [nombre]
"""
import collections, pathlib, re, sys, zipfile

ROOT = pathlib.Path(__file__).parent.parent
POS = ("noun", "verb", "adj", "adv")
RULES = {"noun": [("ies", "y"), ("ses", "s"), ("xes", "x"), ("zes", "z"), ("ches", "ch"), ("shes", "sh"), ("s", "")],
         "verb": [("ies", "y"), ("es", "e"), ("es", ""), ("s", ""), ("ied", "y"), ("ed", "e"), ("ed", ""), ("ing", "e"), ("ing", "")],
         "adj": [("ier", "y"), ("iest", "y"), ("er", ""), ("est", ""), ("er", "e"), ("est", "e")], "adv": []}
# WordNet ne contient que des noms, verbes, adjectifs et adverbes.
OUTILS = set("""the of and to with from into onto upon without within through throughout during against among amongst between
beyond despite except until till unless although though because since whether while whereas if than that this these those
what which who whom whose whoever whatever whichever whenever wherever how when where why i you he she it we they me him her
us them my your his its our their mine yours hers ours theirs myself yourself himself herself itself ourselves yourselves
themselves each every either neither both any some such many much more most few several all another other others anybody
anyone anything everybody everyone everything somebody someone something nobody nothing none and or but nor so for at by on
in off out up down over under above below behind beside besides toward towards along across around about after before near
per via like as could would should might must shall can will may ought cannot okay ok hey hi hello yes yeah yep nope oh ah wow
ouch oops hmm huh uh um ugh please thanks bye goodbye damn gonna wanna gotta kinda dunno ain't can't don't won't let's
a an no not""".split())
DOUBLE = re.compile(r"([bdgklmnprtvz])\1(ed|ing|er|est)$")


def main():
    freq, wn = sys.argv[1:3]; top = int(sys.argv[3]) if len(sys.argv) > 3 else 10_000
    lem, exc = collections.defaultdict(set), {p: collections.defaultdict(set) for p in POS}
    with zipfile.ZipFile(wn) as z:
        noms = set()
        for p in POS:
            for l in z.read(f"wordnet/index.{p}").decode().splitlines():
                if l[0] != " ":
                    f = l.split(); w = f[0]
                    # Un nom qui n'a que des sens d'instance (@i) est un nom propre.
                    n = int(f[3]); ptr = f[4:4 + n]
                    if p == "noun" and "@i" in ptr and "@" not in ptr: noms.add(w); continue
                    lem[w].add(p)
            for l in z.read(f"wordnet/{p}.exc").decode().splitlines():
                a, *b = l.split(); exc[p][a] |= set(b)

    def bases(w):
        out = set()
        for p in POS:
            if w in exc[p]: out |= {b for b in exc[p][w] if p in lem.get(b, ())}; continue
            for end, rep in RULES[p]:
                if w.endswith(end) and len(w) > len(end) + 1:
                    b = w[:-len(end)] + rep
                    if p in lem.get(b, ()): out.add(b)
            m = DOUBLE.search(w)
            if m and p in lem.get(w[:m.start() + 1], ()): out.add(w[:m.start() + 1])
        return out - {w}

    n = {}
    for l in open(freq, encoding="utf-8"):
        w, c = l.rsplit(" ", 1); c = int(c)
        if c < 40: break
        n[w] = c
    score, base = collections.Counter(), {}
    for w, c in n.items():
        if not re.fullmatch(r"[a-z]+(?:['-][a-z]+)*", w) or (len(w) == 1 and w not in "ai"): continue
        own = w in lem or w in OUTILS
        b = set() if w in OUTILS else bases(w)
        if own: score[w] += c
        if b:
            # Les occurrences vont au mot de base le plus fréquent.
            best = max(b, key=lambda x: n.get(x, 0)); base[w] = best
            if not own: score[best] += c
    rows = [(w, c) for w, c in score.most_common() if len(w) > 1 or w in "ai"][:top]
    with open(ROOT / "data" / "envi-rank.tsv", "w", encoding="utf-8") as f:
        for i, (w, c) in enumerate(rows, 1):
            f.write(f"{i}\t{w}\t{base.get(w, '')}\t{','.join(sorted(lem.get(w, ())) or ['outil'])}\t{c}\n")
    print(len(rows), "vedettes,", sum(w in base for w, _ in rows), "aussi forme d'un autre mot")


main()
