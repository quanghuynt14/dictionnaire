#!/usr/bin/env python3
"""Anh–Việt, nos seules entrées (data/envi-brief.md).

  lots [taille]          coupe data/envi-rank.tsv et envi-rank-ecrit.tsv en build/envi/in/NNN.txt
  verifier <lot...>      contrôle des lots écrits (build/envi/NNN.txt)
  poser <lot...>         les ajoute à data/en-vi.jsonl, dans l'ordre des rangs
"""
import collections, datetime, json, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).parent.parent
D, OUT = ROOT / "build" / "envi", ROOT / "data" / "en-vi.jsonl"
POS = {"Danh từ", "Động từ", "Trợ động từ", "Tính từ", "Phó từ", "Đại từ", "Giới từ", "Liên từ", "Thán từ",
       "Mạo từ", "Từ hạn định", "Số từ", "Cụm từ"}
REG = {"thân mật", "thông tục", "trang trọng", "cổ", "chuyên ngành", "xúc phạm"}
SKIP = re.compile(r"(dạng|cách viết khác|viết tắt|lỗi chính tả) của (.+)|tên riêng|không phải từ")
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


def rangs():
    return [l.rstrip("\n").split("\t") for name in ("envi-rank.tsv", "envi-rank-ecrit.tsv")
            for l in open(ROOT / "data" / name, encoding="utf-8")]


def lots(size):
    (D / "in").mkdir(parents=True, exist_ok=True)
    rows = rangs()
    for k in range(0, len(rows), size):
        with open(D / "in" / f"{k // size + 1:03}.txt", "w", encoding="utf-8") as f:
            for _, w, base, pos, _ in rows[k:k + size]:
                f.write(w + (f"\t(cũng là dạng của {base})" if base else "") + "\n")


def lire(path):
    bad, entries, e = [], [], None
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    for n, l in enumerate(open(path, encoding="utf-8"), 1):
        l = unicodedata.normalize("NFC", l.strip())
        fault = lambda m: bad.append(f"{pathlib.Path(path).name}:{n} {e and e['word']}: {m}")
        if not l: continue
        k, rest = l[0], l[1:].strip()
        if k == "#":
            w, _, why = rest.partition(" ~ ")
            e = {"word": w.strip()}; entries.append(e)
            if why:
                e["skip"] = why.strip()
                if not SKIP.fullmatch(e["skip"]): fault(f"raison inconnue : {why}")
            else: e.update(by="claude", added=datetime.date.today().isoformat(), senses=[])
        elif e is None or "skip" in e: fault("ligne hors d'une entrée")
        elif k == "-":
            c = [x.strip() for x in rest.split("|")]
            m = re.fullmatch(r"([^\[]+?)(?: \[([^\]]+)\])?", c[0])
            if len(c) != 4 or not m: fault("il faut quatre cases"); continue
            s = {"pos": m[1], "vi": [{"w": x} for x in split(c[1])], "hint": c[2], "examples": [], "note": ""}
            if m[2]: s["register"] = split(m[2])
            if c[3]: s["fr"] = split(c[3])
            if m[1] not in POS: fault(f"nature inconnue : {m[1]}")
            if set(s.get("register", [])) - REG: fault(f"registre inconnu : {m[2]}")
            if len(s["vi"]) > 4 or len(s.get("fr", [])) > 3: fault("trop d'équivalents")
            if any(set("()/;") & set(x["w"]) for x in s["vi"]) or any(set("()/;") & set(x) for x in s.get("fr", [])):
                fault("un équivalent n'a ni parenthèse, ni barre, ni point-virgule")
            # « bão tuyết, trận bão tuyết » : le même mot, avec son classificateur (règle 35).
            nu = [re.sub(r"^(con|cái|chiếc|cây|quả|trận|cơn|cuộc|câu|bệnh|sự|việc) (?=.)", "", x["w"]) for x in s["vi"]]
            if len(set(nu)) < len(nu): fault(f"deux fois le même équivalent : {c[1]}")
            if not c[2] and any(x["pos"] == m[1] for x in e["senses"]): fault("deuxième sens de même nature sans précision")
            e["senses"].append(s)
        elif k == ">" and e["senses"]:
            a, sep, b = rest.partition(" = ")
            b, _, fr = b.partition(" = ")
            if not sep or not b.strip() or not fr.strip(): fault("exemple sans ses deux traductions"); continue
            if len(WORD.findall(a)) > 12: fault(f"exemple de plus de douze mots : {a}")
            e["senses"][-1]["examples"].append({"en": a.strip(), "vi": b.strip(), "source": "claude", "fr": fr.strip()})
        elif k == "!" and e["senses"]:
            if e["senses"][-1]["note"]: fault("deux notes")
            e["senses"][-1]["note"] = rest
        else: fault(f"illisible : {l[:50]}")
    seen = {}
    for e in entries:
        if "skip" in e: continue
        name = pathlib.Path(path).name
        if not e["senses"]: bad.append(f"{name} {e['word']}: aucun sens")
        for s in e["senses"]:
            if not s["vi"] and not s["note"]: bad.append(f"{name} {e['word']}: ni équivalent ni note")
            if not 1 <= len(s["examples"]) <= 2: bad.append(f"{name} {e['word']}: un ou deux exemples par sens")
            for x in s["examples"]:
                if x["en"] in seen: bad.append(f"{name} {e['word']}: phrase déjà prise par {seen[x['en']]}")
                seen[x["en"]] = e["word"]
    known = {l.split("\t")[0].strip().lower() for f in (D / "in").glob("*.txt") for l in open(f, encoding="utf-8")}
    for e in entries:
        m = re.search(r"dạng của (.+)$|cách viết khác của (.+)$", e.get("skip", ""))
        if known and m and (m[1] or m[2]).strip().lower() not in known:
            bad.append(f"{pathlib.Path(path).name} {e['word']}: le renvoi mène à {m[1] or m[2]}, qui n'est dans aucune liste : écrire une entrée")
    src = D / "in" / pathlib.Path(path).name
    if src.exists():
        want = [l.split("\t")[0].strip().lower() for l in open(src, encoding="utf-8")]
        got = [e["word"].lower() for e in entries]
        if want != got:
            bad.append(f"liste : manquent {[w for w in want if w not in got][:15]}, en trop {[w for w in got if w not in want][:15]}"
                       + ("" if set(want) ^ set(got) else ", ordre différent ou doublon"))
    return entries, bad


def main():
    cmd, *args = sys.argv[1:]
    if cmd == "lots": return lots(int(args[0]) if args else 150)
    everything, faults = [], 0
    for p in args:
        entries, bad = lire(p); everything += entries; faults += len(bad)
        print("\n".join(bad[:60]))
        w = [e for e in entries if "senses" in e]
        print(f"{p}: {len(w)} entrées, {sum(len(e['senses']) for e in w)} sens, {len(entries) - len(w)} renvois, {len(bad)} fautes")
    if cmd == "poser":
        if faults: raise SystemExit("des fautes : rien n'est écrit")
        old = [json.loads(l) for l in open(OUT, encoding="utf-8")] if OUT.exists() else []
        d = {e["word"]: e for e in old}
        for e in everything:
            # Reposer un lot ne change pas le jour où le mot est entré.
            if d.get(e["word"], {}).get("added") and "added" in e: e["added"] = d[e["word"]]["added"]
            d[e["word"]] = e
        order = {r[1].lower(): int(r[0]) for r in rangs()}
        with open(OUT, "w", encoding="utf-8") as f:
            for e in sorted(d.values(), key=lambda e: order.get(e["word"].lower(), 10**9)): f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(len(d), "lignes dans", OUT.name)


main()
