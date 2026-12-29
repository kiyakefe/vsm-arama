"""SMART vektörleri ve sütun bazında saklanan seyrek belge matrisi."""
import csv
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = ("ltc.ntc", "nnc.atc")
LOWER = str.maketrans("Iİ", "ıi")


def read_rows(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def tokens(text):
    normalized = unicodedata.normalize("NFC", text).translate(LOWER).lower()
    return re.findall(r"[^\W_]+", normalized)


def vector(counts, idf, scheme):
    """Yalnız sözlükteki pozitif frekansları ağırlıklandır ve L2 ile böl."""
    known = {t: n for t, n in counts.items() if t in idf and n > 0}
    peak = max(known.values(), default=1)
    weights = {}
    for term, n in known.items():
        tf = {"n": n, "l": 1 + math.log10(n), "a": .5 + .5*n/peak}[scheme[0]]
        weight = tf * (idf[term] if scheme[1] == "t" else 1)
        if weight:
            weights[term] = weight
    norm = math.sqrt(sum(x*x for x in weights.values()))
    return {t: x/norm for t, x in weights.items()}


class Engine:
    def __init__(self, rows=None):
        rows = read_rows("documents.tsv") if rows is None else rows
        self.docs = {int(r["id"]): r for r in rows}
        if not rows or len(rows) != len(self.docs):
            raise ValueError("Belge kimlikleri benzersiz ve koleksiyon dolu olmalı.")
        counts = {i: Counter(tokens(r["title"] + " " + r["body"]))
                  for i, r in self.docs.items()}
        df = Counter(t for row in counts.values() for t in row)
        self.idf = {t: math.log10(len(rows)/n) for t, n in df.items()}
        self.nnz = sum(df.values())
        self.index = {}
        for model in MODELS:
            columns = defaultdict(list)
            for i, row in counts.items():
                for term, weight in vector(row, self.idf, model[:3]).items():
                    columns[term].append((i, weight))
            self.index[model] = dict(columns)

    def search(self, query, model, limit=10):
        counts = Counter(tokens(query))
        q = vector(counts, self.idf, model[4:])
        scores = defaultdict(float)
        for term, value in q.items():
            for i, weight in self.index[model].get(term, ()):
                scores[i] += value * weight
        order = sorted(scores, key=lambda i: (-scores[i], i))[:limit]
        return {"weights": q, "unknown": sorted(counts.keys() - self.idf.keys()),
                "hits": [dict(self.docs[i], score=scores[i]) for i in order]}
