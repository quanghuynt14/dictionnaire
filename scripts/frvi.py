#!/usr/bin/env python3
"""Pháp–Việt et Việt–Pháp, sans le Wiktionnaire.

Les deux dictionnaires ne contiennent que les entrées écrites dans
data/fr-vi.jsonl et data/vi-fr.jsonl. Rien n'y vient du Wiktionnaire : ni
les vedettes, ni les sens, ni les exemples, ni ce que le rédacteur lit.

Ce script fait tout ce qui n'est pas la rédaction :

  words     classe les vedettes et choisit celles du pilote
              fr : les lemmes de Lexique, par fréquence dans les films
              vi : les mots des sous-titres, segmentés par pyvi
  batches   coupe les vedettes qui restent en lots (petits pour les mots
            fréquents, gros pour les rares)
  evidence  écrit, pour chaque vedette (du pilote, d'un lot, d'une tranche
            de rangs), ce que le rédacteur lit :
            les mots que le corpus aligne avec elle, des paires de phrases
            et des paires de Tatoeba (des preuves, jamais publiées)
  label     calcule l'étiquette de chaque équivalent : attesté dans le
            corpus aligné, ou non. Le rédacteur ne la pose jamais.
  check     vérifie les deux fichiers : forme, aucun exemple pris à
            Tatoeba ni aux sous-titres

Le corpus ne tient pas sur le VPS : words, evidence, label et check (sans
--fast) tournent dans GitHub Actions (.github/workflows/frvi.yml). Le
classement des vedettes y est calculé une fois, puis gardé dans git
(data/frvi-rank-*.tsv) : les lots et les rangs ne bougent plus ensuite.

Les sources (data/sources/, hors de git ; fetch.py --lang frvi) :
  Lexique383.tsv               Lexique 3.83, CC BY-SA 4.0
  opus/OpenSubtitles.fr-vi.*   OPUS OpenSubtitles v2018 : preuve seulement
  opus/Tatoeba.fr-vi.*         OPUS Tatoeba v2023-04-12, CC BY 2.0 FR

`words` demande pyvi (pip install pyvi) ; le reste, Python seul.
"""

import argparse
import csv
import json
import math
import pathlib
import random
import re
import sys
import unicodedata
from array import array
from collections import Counter, defaultdict

import sources as S

OPUS = S.OPUS
SUBS_FR, SUBS_VI = OPUS / "OpenSubtitles.fr-vi.fr", OPUS / "OpenSubtitles.fr-vi.vi"
TATO_FR, TATO_VI = OPUS / "Tatoeba.fr-vi.fr", OPUS / "Tatoeba.fr-vi.vi"
OUT = S.BUILD / "frvi"
FILES = {"fr": S.ROOT / "data" / "fr-vi.jsonl", "vi": S.ROOT / "data" / "vi-fr.jsonl"}
RANKS = {c: S.ROOT / "data" / f"frvi-rank-{c}.tsv" for c in ("fr", "vi")}

# L'étiquette, dans la langue du lecteur : Pháp–Việt est lu par un
# Vietnamien, Việt–Pháp par un francophone.
LABEL = {"fr": "Kho câu ✓", "vi": "Corpus ✓"}

# Une traduction est attestée quand elle revient au moins MIN_PAIRS fois en
# face de la vedette, et MIN_LIFT fois plus souvent qu'ailleurs dans le corpus.
MIN_PAIRS, MIN_LIFT = 3, 2.0

TOP = 10_000


# --- texte ----------------------------------------------------------------------

def nfc(s):
    return unicodedata.normalize("NFC", s)


ELISION = {"j": "je", "l": "le", "d": "de", "n": "ne", "m": "me", "t": "te",
           "s": "se", "c": "ce", "qu": "que", "jusqu": "jusque", "lorsqu": "lorsque",
           "puisqu": "puisque"}
FR_TOKEN = re.compile(r"[a-zàâäçéèêëîïôöûùüÿñæœ]+(?:-[a-zàâäçéèêëîïôöûùüÿñæœ]+)*'?")


def fr_tokens(line):
    out = []
    for t in FR_TOKEN.findall(nfc(line).lower().replace("’", "'")):
        if t.endswith("'"):
            t = ELISION.get(t[:-1], t[:-1])
        out.append(t)
    return out


VI_SYLLABLE = re.compile(r"[^\W\d_]+")


def vi_syllables(line):
    return VI_SYLLABLE.findall(nfc(line).lower())


def contains(seq, sub):
    n = len(sub)
    return any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))


def ngrams(seq, n_max=3):
    out = set()
    for n in range(1, n_max + 1):
        for i in range(len(seq) - n + 1):
            out.add(" ".join(seq[i:i + n]))
    return out


def lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n")


def pairs(fr_path, vi_path):
    return zip(lines(fr_path), lines(vi_path))


# --- lexique ---------------------------------------------------------------------

POS_FR = {"NOM": "nom", "VER": "verbe", "AUX": "verbe", "ADJ": "adjectif",
          "ADV": "adverbe", "PRE": "préposition", "CON": "conjonction",
          "ONO": "interjection", "PRO:per": "pronom", "PRO:dem": "pronom",
          "PRO:ind": "pronom", "PRO:int": "pronom", "PRO:pos": "pronom",
          "PRO:rel": "pronom", "ART:def": "article", "ART:ind": "article",
          "ADJ:num": "numéral", "ADJ:dem": "déterminant", "ADJ:ind": "déterminant",
          "ADJ:int": "déterminant", "ADJ:pos": "déterminant"}


# Lexique range certaines formes sous leur propre lemme. Un dictionnaire les
# met sous un seul : « la », « les », « l' » sous « le ».
MERGE = {"l'": "le", "la": "le", "les": "le", "une": "un", "d'": "de", "j'": "je",
         "m'": "me", "t'": "te", "s'": "se", "n'": "ne", "c'": "ce", "qu'": "que",
         "celles": "celui", "celle": "celui", "ceux": "celui", "lui": "il",
         "elles": "elle", "ils": "il", "tous": "tout",
         # Lexique écrit aussi l'élision sans apostrophe.
         "l": "le", "d": "de", "j": "je", "m": "me", "t": "te", "s": "se",
         "n": "ne", "c": "ce", "qu": "que", "jusqu": "jusque", "lorsqu": "lorsque",
         "puisqu": "puisque", "quoiqu": "quoique", "parce qu": "parce que"}

# Les noms de lettres (« q », « b ») et les morceaux de locution (« parce »)
# ne sont pas des vedettes.
KEEP_SHORT = {"à", "y", "ô"}
DROP = {"parce"}

# Lexique écrit « oe » pour « œ » : « coeur », « oeil », « chef-d'oeuvre ».
# « moelle » et « coefficient » gardent leur « oe ».
OE = re.compile(r"oeu|oeil|^oe(?=[csdn])|(?<=f)oet")


def ligature(word):
    return OE.sub(lambda m: "œ" + m.group()[2:], word)


def lexique():
    """Les lemmes : fréquence dans les films, catégories, formes. Et pour
    chaque forme, son lemme le plus fréquent, pour lemmatiser le corpus."""
    freq, pos, forms = defaultdict(float), defaultdict(set), defaultdict(set)
    seen, best = set(), {}
    with open(S.LEXIQUE, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            lemma, cg, form = nfc(r["lemme"]), r["cgram"], nfc(r["ortho"])
            original, lemma = lemma, ligature(MERGE.get(lemma, lemma))
            # Une fréquence de lemme par (lemme d'origine, catégorie) : « j »
            # et « je » s'additionnent, chacun une fois.
            if (original, cg) not in seen:
                seen.add((original, cg))
                freq[lemma] += float(r["freqlemfilms2"] or 0)
            pos[lemma].add(POS_FR.get(cg, cg.lower()))
            ff = float(r["freqfilms2"] or 0)
            # Les sous-titres écrivent « coeur » comme « cœur » : on garde les deux.
            for f in {form, ligature(form)}:
                forms[lemma].add(f)
                if f not in best or ff > best[f][1]:
                    best[f] = (lemma, ff)
    for lemma in [l for l in freq if (len(l) == 1 and l not in KEEP_SHORT) or l in DROP]:
        del freq[lemma]
    return freq, pos, forms, {k: v[0] for k, v in best.items()}


# --- words -----------------------------------------------------------------------

V = "aàáảãạăằắẳẵặâầấẩẫậeèéẻẽẹêềếểễệiìíỉĩịoòóỏõọôồốổỗộơờớởỡợuùúủũụưừứửữựyỳýỷỹỵ"
VI_SYLLABLE_SHAPE = re.compile(
    rf"^(ngh|ng|nh|ch|gh|gi|kh|ph|th|tr|qu|[bcdđghklmnpqrstvx])?[{V}]{{1,3}}(ch|ng|nh|[cmnpt])?$")


def vietnamese(word):
    """Chaque syllabe a la forme d'une syllabe vietnamienne : « marion »,
    « down », « vest » n'en ont pas."""
    return all(VI_SYLLABLE_SHAPE.match(s) for s in word.split("_"))


# Des sous-titres en vietnamien, mais pas des mots vietnamiens : de l'anglais
# laissé tel quel, des noms coréens romanisés, du vietnamien tapé sans
# accents (« khong », « tai sao »), de l'abréviation de chat (« ko »), des
# paires de pronoms collées par la segmentation (« cha anh »). Ils ont tous
# la forme d'une syllabe vietnamienne ; la liste est faite à la main, sur les
# 618 mots sans diacritique des 10 000 premiers rangs. « to », « pin »,
# « run », « son », « gym », « ti vi » sont vietnamiens et restent.
VI_NOISE = set("""
i hey you the um it my on that man go yo be he re de not up at by they out get
let but got bye him see guy then too top going boy doing chat aye hot mean boom
keep been try ding thing them hop sun soon much hip true set bit bet sit ain
room bee key min met each die hat ring rain gee cut lot gum goo git yet soup
goat ouch eep yep yup yay hee hoo hu ya pa ka ki ku kai kan kit am ang en ne le
nu oi ui oa mu ri bo ke bu xy rum pia mom bem mo tong boo ky bam ty bai gin te
sin tru hit nhe dum gun hooc pao pum pop nic tun hup tap goi bin et hec liu ngo
nhac chon tae sae yun soo hyung yeon geum gyeon yi kung trym chuy qu vy thy rap
net ten hi toi khong ko pho
""".split()) | {"tai sao", "ko sao", "ha ha", "ha ha ha", "em em", "ai ai", "be be",
                "cha anh", "cha em", "cha ta", "xem tay", "cho xong", "tha ma", "ve been"}


def vi_ranking(sample):
    """Les mots vietnamiens des sous-titres, segmentés par pyvi. Un mot écrit
    surtout avec une majuscule hors du début de phrase est un nom propre."""
    from pyvi import ViTokenizer
    all_lines = list(lines(SUBS_VI))
    random.seed(0)
    picked = random.sample(all_lines, min(sample, len(all_lines)))
    count, capital = Counter(), Counter()
    word = re.compile(r"^[^\W\d_]+(?:_[^\W\d_]+)*$")
    for line in picked:
        for i, t in enumerate(ViTokenizer.tokenize(nfc(line)).split()):
            if not word.match(t):
                continue
            w = t.lower()
            count[w] += 1
            if i > 0 and t[0].isupper():
                capital[w] += 1
    ranked = [(w.replace("_", " "), c) for w, c in count.most_common()
              if capital[w] <= c / 2 and vietnamese(w)
              and w.replace("_", " ") not in VI_NOISE]
    return ranked[:TOP]


def pilot_ranks():
    """Les 50 premiers rangs, puis 50 rangs étalés jusqu'à 10 000 : le
    pilote doit voir les mots-outils et les mots rares."""
    return list(range(1, 51)) + [51 + i * 199 for i in range(50)]


def cmd_words(args):
    OUT.mkdir(parents=True, exist_ok=True)
    freq, pos, _, _ = lexique()
    fr = sorted(freq.items(), key=lambda kv: -kv[1])[:TOP]
    with open(RANKS["fr"], "w", encoding="utf-8") as f:
        for i, (w, c) in enumerate(fr, 1):
            f.write(f"{i}\t{w}\t{','.join(sorted(pos[w]))}\t{c:.2f}\n")
    vi = vi_ranking(args.sample)
    with open(RANKS["vi"], "w", encoding="utf-8") as f:
        for i, (w, c) in enumerate(vi, 1):
            f.write(f"{i}\t{w}\t\t{c}\n")
    for code, ranked in (("fr", fr), ("vi", vi)):
        picked = [(r, ranked[r - 1][0]) for r in pilot_ranks() if r <= len(ranked)]
        with open(OUT / f"pilot-{code}.tsv", "w", encoding="utf-8") as f:
            f.writelines(f"{r}\t{w}\n" for r, w in picked)
        print(f"{code}: {len(ranked):,} ranked, {len(picked)} in the pilot")


def read_rank(code):
    out = {}
    for line in lines(RANKS[code]):
        r, w, pos, _ = line.split("\t")
        out[w] = (int(r), pos)
    return out


def read_pilot(code):
    path = OUT / f"pilot-{code}.tsv"
    return [line.split("\t")[1] for line in lines(path)] if path.exists() else []


# --- corpus ----------------------------------------------------------------------

class Corpus:
    """Les sous-titres alignés, lus une fois, indexés en une passe.

    `build` pose une liste de paires (les numéros de ligne) pour chaque clé
    demandée : des lemmes français (toutes leurs formes, « allions » compte
    pour aller et pour allier), des mots vietnamiens d'une à quatre syllabes.
    Les comptes sont exacts, sur tout le corpus, sans échantillon.
    """

    def __init__(self):
        self.freq, self.pos, self.forms, self.lemma_of = lexique()
        self.lemmas_of = defaultdict(set)
        for lemma, forms in self.forms.items():
            for f in forms:
                self.lemmas_of[f].add(lemma)
        self.fr = list(lines(SUBS_FR))
        self.vi = list(lines(SUBS_VI))
        self.n = len(self.vi)
        self.post_fr, self.post_vi = {}, {}
        self._bg = None

    def fr_lemmas(self, line):
        out = set()
        for t in fr_tokens(line):
            out |= self.lemmas_of.get(t) or {t}
        return out

    def lemmas(self, line):
        return [self.lemma_of.get(t, t) for t in fr_tokens(line)]

    def build(self, fr_keys=(), vi_keys=()):
        fr_keys = {nfc(k) for k in fr_keys} - set(self.post_fr)
        vi_keys = {" ".join(vi_syllables(k)) for k in vi_keys} - set(self.post_vi)
        vi_keys.discard("")
        if not fr_keys and not vi_keys:
            return
        pf = {k: array("I") for k in fr_keys}
        pv = {k: array("I") for k in vi_keys}
        n_max = max((k.count(" ") + 1 for k in vi_keys), default=1)
        for i in range(self.n):
            if pf:
                for lem in self.fr_lemmas(self.fr[i]) & fr_keys:
                    pf[lem].append(i)
            if pv:
                syl = vi_syllables(self.vi[i])
                seen = set()
                for n in range(1, n_max + 1):
                    for j in range(len(syl) - n + 1):
                        g = " ".join(syl[j:j + n])
                        if g in pv and g not in seen:
                            seen.add(g)
                            pv[g].append(i)
        self.post_fr.update(pf)
        self.post_vi.update(pv)

    def hits(self, code, word):
        if code == "fr":
            return self.post_fr.get(nfc(word), array("I"))
        return self.post_vi.get(" ".join(vi_syllables(word)), array("I"))

    def background(self, size=300_000):
        """Un échantillon de fond, pour le lift des n-grammes que l'index
        n'a pas : ceux que le dossier de preuves découvre."""
        if self._bg is None:
            random.seed(1)
            idx = random.sample(range(self.n), min(size, self.n))
            bv, bf = Counter(), Counter()
            for i in idx:
                bv.update(ngrams(vi_syllables(self.vi[i])))
                bf.update(set(self.lemmas(self.fr[i])))
            self._bg = (len(idx), bv, bf)
        return self._bg

    def associated(self, code, hit_ids, n=20, sample=600, min_pairs=MIN_PAIRS):
        """Les mots de l'autre langue qui reviennent en face de la vedette,
        sur un échantillon des paires."""
        if not len(hit_ids):
            return []
        random.seed(3)
        ids = list(hit_ids) if len(hit_ids) <= sample else random.sample(list(hit_ids), sample)
        c = Counter()
        for i in ids:
            if code == "fr":
                c.update(ngrams(vi_syllables(self.vi[i])))
            else:
                c.update(set(self.lemmas(self.fr[i])))
        bg_n, bv, bf = self.background()
        bg = bv if code == "fr" else bf
        floor = max(min_pairs, 2) if len(ids) < len(hit_ids) else min_pairs
        scored = []
        for g, k in c.items():
            if k < floor:
                continue
            lift = (k / len(ids)) / ((bg[g] + 1) / bg_n)
            if lift >= MIN_LIFT:
                scored.append((k * math.log(lift), g, k, lift))
        scored.sort(reverse=True)
        scale = len(hit_ids) / len(ids)
        return [(g, round(k * scale), lift) for _, g, k, lift in scored[:n]]

    def eq_keys(self, code, equivalent):
        """Ce que l'index doit connaître pour un équivalent."""
        if code == "fr":
            return " ".join(vi_syllables(equivalent))
        want = set(self.lemmas(equivalent)) - FR_STOP
        return want or set(self.lemmas(equivalent))

    def attested(self, code, hit_set, equivalent):
        """Combien de paires portent la vedette et l'équivalent, et le lift :
        combien de fois plus souvent qu'au hasard."""
        if not hit_set:
            return 0, 0.0
        if code == "fr":
            post = self.post_vi.get(self.eq_keys(code, equivalent), ())
            other = set(post)
        else:
            sets = [set(self.post_fr.get(k, ())) for k in self.eq_keys(code, equivalent)]
            other = set.intersection(*sets) if sets else set()
        k = len(hit_set & other)
        lift = (k / len(hit_set)) / ((len(other) + 1) / self.n)
        return k, lift


FR_STOP = {"le", "de", "un", "à", "se", "en", "que", "qui", "ce", "il", "elle",
           "être", "avoir", "faire", "pour", "par", "sur", "dans", "ne", "pas"}


def tatoeba():
    # Les lignes d'OPUS finissent parfois par une espace : elle ne compte pas.
    return [(nfc(f).strip(), nfc(v).strip()) for f, v in pairs(TATO_FR, TATO_VI)]


# --- evidence --------------------------------------------------------------------

_C = _T = None   # le corpus et Tatoeba, partagés avec les processus par fork


def wanted(code, args):
    """Les vedettes d'une commande : un lot, une tranche de rangs, ou le pilote."""
    if getattr(args, "batch", None):
        return [l.split("\t")[1] for l in lines(args.batch)]
    if getattr(args, "ranks", None):
        a, b = map(int, args.ranks.split("-"))
        return [w for w, (r, _) in read_rank(code).items() if a <= r <= b]
    return read_pilot(code)


# Quand plus de la moitié des paires d'un lemme ne le contiennent que sous une
# forme qu'un autre lemme, plus fréquent, revendique (« tu » pour taire,
# « maintenant » pour maintenir, « fils » pour fil), la preuve parle de
# l'autre mot. On garde alors les seules paires sans ambiguïté, s'il y en a
# assez.
SHARED, OWN_MIN = 0.5, 20


def shared_forms(corpus, code, word, hit_ids):
    """(part ambiguë, autres lemmes, paires sans ambiguïté ou None), ou None."""
    if code != "fr":
        return None
    forms = corpus.forms.get(word, set()) | {word}
    shared = {f for f in forms if corpus.lemma_of.get(f, word) != word}
    if not shared:
        return None
    mine = forms - shared
    own = array("I", (i for i in hit_ids if mine & set(fr_tokens(corpus.fr[i]))))
    share = 1 - len(own) / max(len(hit_ids), 1)
    if share <= SHARED:
        return None
    others = Counter(corpus.lemma_of[f] for f in shared).most_common(3)
    return share, [o for o, _ in others], own if len(own) >= OWN_MIN else None


def evidence_one(job):
    code, word, r, pos = job
    corpus, tato = _C, _T
    hit_ids = corpus.hits(code, word)
    warn = shared_forms(corpus, code, word, hit_ids)
    if warn and warn[2]:
        hit_ids = warn[2]
    md = [f"# {word}", "", f"Rang {r:,}." + (f" Catégories (Lexique) : {pos}." if pos else ""),
          f"Paires de sous-titres qui le contiennent : {len(hit_ids):,}.", ""]
    if warn:
        share, others, own = warn
        md += [f"**Attention : {share:.0%} des paires ne contiennent « {word} » que sous une "
               f"forme partagée avec {', '.join(f'« {o} »' for o in others)}.** "
               + ("La preuve ci-dessous ne garde que les paires où la forme est sans ambiguïté."
                  if own else "La preuve parle surtout de l'autre mot : écrire l'entrée de "
                  "sa propre connaissance, et ne se fier à une paire Tatoeba que si elle "
                  "montre bien ce mot."), ""]
    md += ["## Ce que le corpus aligne en face (n-gramme, paires, lift)", ""]
    for g, k, lift in corpus.associated(code, hit_ids):
        md.append(f"- {g} — {k} — ×{lift:.1f}")
    md += ["", "## Sous-titres : preuve seulement, ne pas recopier", ""]
    random.seed(sum(map(ord, word)))
    for i in random.sample(list(hit_ids), min(8, len(hit_ids))):
        md.append(f"- FR: {corpus.fr[i]}\n  VI: {corpus.vi[i]}")
    md += ["", "## Tatoeba : preuve seulement, ne pas recopier", ""]
    if code == "fr":
        forms = corpus.forms.get(word, set()) | {word}
        if warn:
            forms = {f for f in forms if corpus.lemma_of.get(f, word) == word}
        found = [(f, v) for f, v, ft, _ in tato if forms & ft][:10]
    else:
        target = vi_syllables(word)
        found = [(f, v) for f, v, _, vs in tato if contains(vs, target)][:10]
    md += [f"- FR: {f}\n  VI: {v}" for f, v in found] or ["(aucune)"]
    (OUT / "evidence" / code / f"{safe(word)}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return word


def cmd_evidence(args):
    import multiprocessing as mp
    global _C, _T
    codes = [args.code] if args.code else ["fr", "vi"]
    jobs = []
    for code in codes:
        rank = read_rank(code)
        (OUT / "evidence" / code).mkdir(parents=True, exist_ok=True)
        for w in wanted(code, args):
            if args.force or not (OUT / "evidence" / code / f"{safe(w)}.md").exists():
                r, pos = rank.get(w, (0, ""))
                jobs.append((code, w, r, pos))
    if not jobs:
        print("nothing to do")
        return
    _C = Corpus()
    _C.build(fr_keys=[w for c, w, *_ in jobs if c == "fr"],
             vi_keys=[w for c, w, *_ in jobs if c == "vi"])
    _C.background()
    _T = [(f, v, set(fr_tokens(f)), vi_syllables(v)) for f, v in tatoeba()]
    with mp.get_context("fork").Pool(args.jobs) as pool:
        for n, _ in enumerate(pool.imap_unordered(evidence_one, jobs, chunksize=20), 1):
            if n % 500 == 0:
                print(f"  {n:,}/{len(jobs):,}", flush=True)
    print(f"evidence for {len(jobs):,} headwords")


# --- batches ---------------------------------------------------------------------

def batch_size(rank):
    """Les mots fréquents ont beaucoup de sens : petits lots. Les rares, gros."""
    return 40 if rank <= 500 else 60 if rank <= 2000 else 100


def cmd_batches(args):
    folder = OUT / "batches"
    folder.mkdir(parents=True, exist_ok=True)
    for code in ("fr", "vi"):
        done = {e["word"] for e in read_entries(code)} | set(read_pilot(code))
        todo = sorted((r, w) for w, (r, _) in read_rank(code).items() if w not in done)
        n, i = 0, 0
        while i < len(todo):
            size = batch_size(todo[i][0])
            chunk = todo[i:i + size]
            n += 1
            with open(folder / f"{code}-{n:03}.tsv", "w", encoding="utf-8") as f:
                f.writelines(f"{r}\t{w}\n" for r, w in chunk)
            i += size
        print(f"{code}: {len(todo):,} headwords left, {n} batches")


def safe(word):
    return re.sub(r"[^\w-]+", "_", word)


# --- label -----------------------------------------------------------------------

def read_entries(code):
    path = FILES[code]
    if not path.exists():
        return []
    return [json.loads(l) for l in lines(path) if l.strip() and not l.startswith("//")]


def header(code):
    path = FILES[code]
    return [l for l in lines(path) if l.startswith("//")] if path.exists() else []


def write_entries(code, entries):
    with open(FILES[code], "w", encoding="utf-8") as f:
        for l in header(code):
            f.write(l + "\n")
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def equivalents(code, sense):
    return sense["vi"] if code == "fr" else sense["fr"]


def cmd_label(args):
    corpus = Corpus()
    per = {c: read_entries(c) for c in ("fr", "vi")}
    fr_keys, vi_keys = set(), set()
    for code, entries in per.items():
        for e in entries:
            if "skip" in e:
                continue
            (fr_keys if code == "fr" else vi_keys).add(e["word"])
            for sense in e["senses"]:
                for eq in equivalents(code, sense):
                    k = corpus.eq_keys(code, eq["w"])
                    if code == "fr":
                        vi_keys.add(k)
                    else:
                        fr_keys |= k
    corpus.build(fr_keys=fr_keys, vi_keys=vi_keys)
    for code, entries in per.items():
        done = total = 0
        for e in entries:
            if "skip" in e:
                continue
            hit_set = set(corpus.hits(code, e["word"]))
            for sense in e["senses"]:
                for eq in equivalents(code, sense):
                    k, lift = corpus.attested(code, hit_set, eq["w"])
                    eq["labels"] = [LABEL[code]] if k >= MIN_PAIRS and lift >= MIN_LIFT else []
                    eq["corpus"] = {"pairs": k, "lift": round(lift, 1)}
                    total += 1
                    done += bool(eq["labels"])
        write_entries(code, entries)
        print(f"{code}: {done}/{total} equivalents attested in the corpus")


# --- merge -----------------------------------------------------------------------

TONES = "\u0300\u0301\u0303\u0309\u0323"


def spelling_key(word):
    """La même pour « hoà » et « hòa », « kí » et « ký », « tỉ » et « tỷ » :
    chaque syllabe sans son ton, y lu comme i, puis le ton à part."""
    out = []
    for syl in word.lower().split(" "):
        d = unicodedata.normalize("NFD", syl)
        tone = "".join(c for c in d if c in TONES)
        base = unicodedata.normalize("NFC", "".join(c for c in d if c not in TONES))
        out.append(base.replace("y", "i") + tone)
    return " ".join(out)


def cmd_merge(args):
    """Les brouillons relus rejoignent data/, dans l'ordre des rangs. Une
    vedette n'y entre qu'une fois : ce qui est déjà dans data/ l'emporte."""
    for code in ("fr", "vi"):
        rank = {w: r for w, (r, _) in read_rank(code).items()}
        entries = read_entries(code)
        have = {e["word"] for e in entries}
        added = 0
        for path in sorted((OUT / "drafts").glob(f"{code}-[0-9][0-9][0-9].jsonl")):
            if not (OUT / "reviews" / f"{path.stem}.md").exists() and not args.unreviewed:
                print(f"  {path.name}: not reviewed yet, left out")
                continue
            for line in lines(path):
                if not line.strip():
                    continue
                e = json.loads(line)
                if e["word"] not in have:
                    have.add(e["word"])
                    entries.append(e)
                    added += 1
        # Règle 9 : une entrée écrite sous la graphie moderne (« hóa thạch »)
        # prend le rang de la graphie de la liste (« hoá thạch »).
        loose = {spelling_key(w): r for w, r in rank.items()}
        entries.sort(key=lambda e: rank.get(e["word"], loose.get(spelling_key(e["word"]), 10**6)))
        write_entries(code, entries)
        print(f"{code}: {added:,} added, {len(entries):,} lines in {FILES[code].name}")


# --- check -----------------------------------------------------------------------

REQUIRED = {"fr": ("word", "by", "added", "senses"), "vi": ("word", "by", "added", "senses")}
# Huy, 2026-12-21 : plus aucun exemple de Tatoeba, tous sont écrits pour ici.
SOURCES_OK = {"claude", "huy"}
# Une phrase courte et banale (« J'ai faim. » → « Tôi đói. ») est la traduction
# que tout le monde écrit. On ne compte comme copie que la paire alignée d'au
# moins PAIR_WORDS mots, ou une phrase seule d'au moins LONG mots.
PAIR_WORDS, LONG = 6, 10
HINT = {"fr": "hint", "vi": "sense"}
# Les étiquettes de registre que l'application sait afficher. Le côté fr-vi
# n'a pas de région : la région va dans la note.
REGISTERS = {
    "fr": {"thân mật", "thông tục", "trang trọng", "cổ", "chuyên ngành"},
    "vi": {"familier", "vulgaire", "soutenu", "vieilli", "technique", "Nord", "Sud", "Centre"},
}
# Règle 3 : un exemple a douze mots au plus. On compte la phrase française :
# une syllabe vietnamienne n'est pas un mot.
MAX_WORDS = 12
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


def cmd_check(args):
    tato = set(tatoeba())
    # Une copie, c'est la paire alignée reprise, ou une longue réplique mot
    # pour mot. « J'ai faim. » est dans les sous-titres parce que tout le
    # monde le dit : la réécrire n'est pas copier.
    subs_pairs = long_lines = None
    if not args.fast:
        subs_pairs, long_lines = set(), set()
        for f, v in pairs(SUBS_FR, SUBS_VI):
            f, v = nfc(f).strip(), nfc(v).strip()
            subs_pairs.add((f, v))
            for side in (f, v):
                if len(side.split()) >= LONG:
                    long_lines.add(side)
    errors = []
    if args.file:
        # Un brouillon de lot : build/frvi/drafts/fr-012.jsonl
        path = pathlib.Path(args.file)
        targets = [(path.name.split("-")[0], path)]
    else:
        targets = [(code, FILES[code]) for code in ("fr", "vi")]
    for code, path in targets:
        seen = set()
        entries = [json.loads(l) for l in lines(path) if l.strip() and not l.startswith("//")]
        for n, e in enumerate(entries, 1):
            where = f"{path.name}:{e.get('word', n)}"
            if e.get("word") in seen:
                errors.append(f"{where}: duplicate headword")
            seen.add(e.get("word"))
            if "skip" in e:
                if set(e) != {"word", "skip"}:
                    errors.append(f"{where}: a skipped headword carries only word and skip")
                continue
            for k in REQUIRED[code]:
                if k not in e:
                    errors.append(f"{where}: missing {k}")
            pos_seen = set()
            for i, s in enumerate(e.get("senses", []), 1):
                if not s.get("pos"):
                    errors.append(f"{where}: sense without pos")
                # Le premier sens d'une nature peut se passer de précision ;
                # un second sens de même nature doit dire ce qui le distingue.
                if s.get("pos") in pos_seen and not s.get(HINT[code]):
                    errors.append(f"{where}: sense {i} has the same pos as an earlier one "
                                  f"and an empty {HINT[code]}")
                pos_seen.add(s.get("pos"))
                for r in s.get("register", []):
                    if r not in REGISTERS[code]:
                        errors.append(f"{where}: unknown register {r!r}")
                if not equivalents(code, s) and not s.get("note"):
                    errors.append(f"{where}: no equivalent and no note to say why")
                en = s.get("en")
                if en is not None and (
                        not isinstance(en, list) or not 1 <= len(en) <= 3
                        or any(not isinstance(w, str) or not w.strip() or w != w.strip() for w in en)
                        or len(set(en)) != len(en)):
                    errors.append(f"{where}: sense {i}: `en` is one to three different English equivalents")
                for w in en or []:
                    if isinstance(w, str) and (set("(),;/") & set(w) or len(w.split()) > 7):
                        errors.append(f"{where}: `en` is an equivalent, not an explanation: {w}")
                for ex in s.get("examples", []):
                    src = ex.get("source")
                    pair = (nfc(ex.get("fr", "")).strip(), nfc(ex.get("vi", "")).strip())
                    if src not in SOURCES_OK:
                        errors.append(f"{where}: example source {src!r}")
                    if pair in tato and len(pair[0].split()) >= PAIR_WORDS:
                        errors.append(f"{where}: example copied from Tatoeba: {pair[0]}")
                    if len(WORD.findall(pair[0])) > MAX_WORDS:
                        errors.append(f"{where}: example over {MAX_WORDS} words: {pair[0]}")
                    if src == "claude" and subs_pairs is not None and (
                            (pair in subs_pairs and len(pair[0].split()) >= PAIR_WORDS)
                            or pair[0] in long_lines or pair[1] in long_lines):
                        errors.append(f"{where}: example copied from the subtitles: {pair[0]}")
    for err in errors:
        print(err)
    print(f"{len(errors)} problem(s)")
    sys.exit(1 if errors else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("words")
    w.add_argument("--sample", type=int, default=600_000, help="sous-titres segmentés")
    e = sub.add_parser("evidence")
    e.add_argument("--code", choices=("fr", "vi"))
    e.add_argument("--ranks", help="une tranche de rangs, par exemple 1-10000")
    e.add_argument("--batch", help="un fichier de lot (rang<TAB>mot)")
    e.add_argument("--jobs", type=int, default=4)
    e.add_argument("--force", action="store_true", help="refaire les dossiers existants")
    sub.add_parser("batches")
    m = sub.add_parser("merge")
    m.add_argument("--unreviewed", action="store_true", help="prendre aussi les lots non relus")
    sub.add_parser("label")
    c = sub.add_parser("check")
    c.add_argument("--fast", action="store_true", help="sans comparer aux sous-titres")
    c.add_argument("--file", help="un seul fichier, par exemple un brouillon de lot")
    args = p.parse_args()
    {"words": cmd_words, "evidence": cmd_evidence, "batches": cmd_batches, "merge": cmd_merge, "label": cmd_label,
     "check": cmd_check}[args.cmd](args)


if __name__ == "__main__":
    main()
