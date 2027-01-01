#!/usr/bin/env python3
"""Des vedettes de plus pour Pháp–Việt et Việt–Pháp (data/frvi-brief.md).

  verifier <lot...>   contrôle des lots écrits (build/nouveaux/fr-NNN.txt, vi-NNN.txt)
  poser <lot...>      les ajoute à la fin de data/fr-vi.jsonl ou data/vi-fr.jsonl ;
                      un mot déjà là est remplacé, à sa place

La liste d'un lot est build/nouveaux/in/<lot>.txt. Le format d'une entrée :

  # canicule
  - Danh từ f [registre] | đợt nắng nóng | précision | heat wave
  > La canicule a duré dix jours. = Đợt nắng nóng kéo dài mười ngày. = The heat wave lasted ten days.
  ! note
  # mot ~ raison

Côté Việt–Pháp, la nature est en français et sans genre : « - Nom | canicule | | heat wave »,
« > vietnamien = français = anglais ».
"""
import datetime, json, os, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).parent.parent
DIR = ROOT / "build" / "nouveaux"
OUT = {"fr": ROOT / "data" / "fr-vi.jsonl", "vi": ROOT / "data" / "vi-fr.jsonl"}
OTHER = {"fr": "vi", "vi": "fr"}
ASIDE = {"fr": "hint", "vi": "sense"}
POS = {"fr": {"Danh từ", "Động từ", "Tính từ", "Phó từ", "Đại từ", "Giới từ", "Liên từ", "Thán từ", "Từ hạn định",
              "Số từ", "Cụm từ", "Mạo từ"},
       "vi": {"Nom", "Verbe", "Adjectif", "Adverbe", "Pronom", "Déterminant", "Préposition", "Conjonction",
              "Interjection", "Particule", "Classificateur", "Numéral", "Locution"}}
REG = {"fr": {"thân mật", "thông tục", "trang trọng", "cổ", "chuyên ngành"},
       "vi": {"familier", "vulgaire", "soutenu", "vieilli", "Nord", "Sud", "Centre", "technique"}}
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


def split(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def lire(path):
    path = pathlib.Path(path); code = path.name[:2]
    bad, entries, e = [], [], None
    def fault(m, n=""): bad.append(f"{path.name}:{n} {e and e['word']}: {m}")
    for n, l in enumerate(open(path, encoding="utf-8"), 1):
        l = unicodedata.normalize("NFC", l.strip())
        if not l: continue
        k, rest = l[0], l[1:].strip()
        if k == "#":
            w, _, why = rest.partition(" ~ ")
            e = {"word": w.strip()}; entries.append(e)
            if why: e["skip"] = why.strip()
            else: e.update(by="claude", added=datetime.date.today().isoformat(), senses=[])
        elif e is None or "skip" in e: fault("ligne hors d'une entrée", n)
        elif k == "-":
            c = [x.strip() for x in rest.split("|")]
            m = re.fullmatch(r"(.+?)(?: (m/f|m|f))?(?: \[([^\]]+)\])?", c[0])
            if len(c) != 4: fault("il faut quatre cases", n); continue
            pos, genre, reg = m[1], m[2], split(m[3] or "")
            s = {"pos": pos}
            if genre: s["genre"] = genre
            if pos not in POS[code]: fault(f"nature inconnue : {pos}", n)
            if code == "fr" and (pos == "Danh từ") != bool(genre): fault("un nom a un genre, et lui seul", n)
            if set(reg) - REG[code]: fault(f"registre inconnu : {reg}", n)
            own, en = split(c[1]), split(c[3])
            if len(own) > 4 or len(en) > 3: fault("trop d'équivalents", n)
            if len(set(own)) < len(own) or len(set(en)) < len(en): fault("deux fois le même équivalent", n)
            if any(set("()/;") & set(x) for x in own + en): fault("un équivalent n'a ni parenthèse, ni barre", n)
            if not c[2] and any(x["pos"] == pos for x in e["senses"]): fault("deuxième sens de même nature sans précision", n)
            s[OTHER[code]] = [{"w": x, "labels": [], "corpus": {"pairs": 0, "lift": 0.0}} for x in own]
            s[ASIDE[code]] = c[2]
            if reg: s["register"] = reg
            s.update(examples=[], note="")
            if en: s["en"] = en
            e["senses"].append(s)
        elif k == ">" and e["senses"]:
            a, sep, b = rest.partition(" = ")
            if not sep or not b.strip(): fault("exemple sans traduction", n); continue
            b, _, anglais = b.partition(" = ")
            if not anglais.strip(): fault("exemple sans sa phrase anglaise", n)
            if len(WORD.findall(a if code == "fr" else b)) > 12: fault("exemple de plus de douze mots", n)
            x = {code: a.strip(), OTHER[code]: b.strip(), "source": "claude"}
            if anglais: x["en"] = anglais.strip()
            e["senses"][-1]["examples"].append(x)
        elif k == "!" and e["senses"]:
            if e["senses"][-1]["note"]: fault("deux notes", n)
            e["senses"][-1]["note"] = rest
        else: fault(f"illisible : {l[:50]}", n)
    old = [json.loads(l) for l in open(OUT[code], encoding="utf-8") if l.strip()]
    heads = {x["word"] for x in old}
    taken = {x[code] for o in old if o["word"] not in {y["word"] for y in entries} for s in o.get("senses", []) for x in s["examples"]}
    for e in entries:
        if "skip" in e: continue
        if not e["senses"]: fault("aucun sens")
        for s in e["senses"]:
            if not s[OTHER[code]] and not s["note"]: fault("ni équivalent ni note")
            if not 1 <= len(s["examples"]) <= 2: fault("un ou deux exemples par sens")
            for x in s["examples"]:
                if x[code] in taken: fault(f"phrase déjà prise : {x[code]}")
                taken.add(x[code])
    want = [l.strip() for l in open(DIR / "in" / path.name, encoding="utf-8") if l.strip()]
    got = [e["word"] for e in entries]
    if want != got:
        bad.append(f"liste : manquent {[w for w in want if w not in got][:15]}, en trop {[w for w in got if w not in want][:15]}")
    return code, entries, bad, heads


def main():
    cmd, *args = sys.argv[1:]
    for p in args:
        code, entries, bad, heads = lire(p)
        full = [e for e in entries if "senses" in e]
        print("\n".join(bad[:60]))
        print(f"{p}: {len(full)} entrées, {sum(len(e['senses']) for e in full)} sens, "
              f"{sum('en' not in s for e in full for s in e['senses'])} sens sans anglais, {len(entries) - len(full)} écartés, {len(bad)} fautes")
        if cmd != "poser": continue
        if bad: raise SystemExit("des fautes : rien n'est écrit")
        rows = [json.loads(l) for l in open(OUT[code], encoding="utf-8") if l.strip()]
        new = {e["word"]: e for e in entries}
        # Un mot corrigé garde sa place, son jour d'entrée et ce qu'on sait de
        # chaque équivalent qui reste.
        for r in rows:
            e = new.get(r["word"])
            if not e or "senses" not in e or "senses" not in r: continue
            e["added"] = r.get("added", e["added"])
            known = {w["w"]: w for s in r["senses"] for w in s[OTHER[code]]}
            for s in e["senses"]: s[OTHER[code]] = [known.get(w["w"], w) for w in s[OTHER[code]]]
        old = {r["word"] for r in rows}
        rows = [new.get(r["word"], r) for r in rows] + [e for e in entries if e["word"] not in old]
        temp = OUT[code].with_suffix(".tmp")
        temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        temp.replace(OUT[code])
        print(len(rows), "lignes dans", OUT[code].name)


main()
