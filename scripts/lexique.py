#!/usr/bin/env python3
"""Lexique 3.83, réduit aux colonnes qu'on lit : data/lexique-383.tsv.gz.

Le fichier complet venait de lexique.org à chaque build. Le jour où le site a
répondu 503, plus rien ne se construisait. La copie réduite est dans git :
toutes les lignes, neuf colonnes sur trente-cinq, telles quelles.

Lexique est de Boris New et Christophe Pallier (lexique.org), sous CC BY-SA 4.0.
La copie réduite garde cette licence.

Usage :  python3 scripts/lexique.py Lexique383.tsv     (pour la refaire)
"""

import gzip
import hashlib
import sys

import sources as S

COLUMNS = ["ortho", "lemme", "cgram", "genre", "nombre", "freqlemfilms2",
           "freqlemlivres", "freqfilms2", "syll"]


def open_lexique():
    """Le texte de la copie réduite, à lire comme l'était Lexique383.tsv."""
    return gzip.open(S.LEXIQUE, "rt", encoding="utf-8")


def slim(path):
    raw = open(path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != S.LEXIQUE_SHA256:
        sys.exit(f"{path} : ce n'est pas Lexique 3.83 ({S.LEXIQUE_URL})")
    lines = raw.decode("utf-8").splitlines()
    head = lines[0].split("\t")
    keep = [head.index(c) for c in COLUMNS]
    text = "".join("\t".join(cells[i] for i in keep) + "\n"
                   for cells in (line.split("\t") for line in lines))
    # mtime à 0 et pas de nom : le même fichier donne les mêmes octets.
    with open(S.LEXIQUE, "wb") as f, gzip.GzipFile("", "wb", 9, f, mtime=0) as z:
        z.write(text.encode("utf-8"))
    print(f"  {S.LEXIQUE.name} : {len(lines) - 1:,} lignes, "
          f"{S.LEXIQUE.stat().st_size / 1e6:.1f} Mo")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    slim(sys.argv[1])
