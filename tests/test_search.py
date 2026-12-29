import math
import unittest
from collections import Counter

from engine import Engine, MODELS, tokens, vector, read_rows
from evaluate import evaluate, metrics


class SearchTests(unittest.TestCase):
    def test_turkish(self):
        self.assertEqual(tokens("IŞIK, İNDEKS_İ! 42"), ["ışık", "indeks", "i", "42"])

    def test_weights(self):
        counts = Counter(x=10, y=1)
        idf = dict(x=1, y=2)
        for scheme, ratio in [("ltc", 1), ("ntc", 5), ("nnc", 10), ("atc", 1/1.1)]:
            v = vector(counts, idf, scheme)
            self.assertAlmostEqual(v["x"]/v["y"], ratio)
            self.assertAlmostEqual(sum(x*x for x in v.values()), 1)

    def test_zero(self):
        engine = Engine([dict(id="1", title="ortak", body="")])
        for m in MODELS:
            for query in ("", "ortak", "bilinmiyor"):
                self.assertEqual(engine.search(query, m)["hits"], [])

    def test_tie(self):
        e = Engine([dict(id=str(i), title=t, body="") for i,t in
                    [(2,"a"),(1,"a"),(3,"b")]])
        for m in MODELS:
            self.assertEqual([h["id"] for h in e.search("a", m)["hits"]], ["1","2"])

    def test_metrics(self):
        r = metrics([5, 1, 7, 3], {1, 3, 9})
        self.assertEqual(r, dict(P=.2, R=2/3, AP=1/3, RR=.5))
        self.assertEqual(metrics([], {1})["RR"], 0)
        self.assertEqual(metrics(list(range(20)), set(range(20)))["AP"], 1)
        self.assertEqual(metrics(list(range(11)), {10})["R"], 0)

    def test_dataset(self):
        cases = read_rows("queries.tsv")
        self.assertEqual(len(set(r["id"] for r in cases)), len(cases))
        results = evaluate(Engine())
        self.assertEqual(len(results["rows"]), 2*len(cases))

    def test_dense_reference(self):
        # Ters indeksi kullanmadan her belgeyi tüm sözlük üzerinde karşılaştır.
        e = Engine()
        docs = {i: tokens(d["title"]+" "+d["body"]) for i,d in e.docs.items()}
        terms = sorted(e.idf)
        idf = [math.log10(len(docs)/sum(t in d for d in docs.values())) for t in terms]

        def dense(words, scheme):
            freq = [words.count(t) for t in terms]
            if scheme.startswith("l"):
                freq = [1+math.log10(n) if n else 0 for n in freq]
            if scheme.startswith("a"):
                freq = [(1+n/max(freq))/2 if n else 0 for n in freq]
            if scheme[1] == "t":
                freq = [x*y for x,y in zip(freq,idf)]
            return freq

        for model in MODELS:
            matrix = {i: dense(d, model[:3]) for i,d in docs.items()}
            for case in read_rows("queries.tsv"):
                q = dense(tokens(case["query"]), model[4:])
                scores = {}
                for i,d in matrix.items():
                    dot = sum(x*y for x,y in zip(q,d))
                    if dot:
                        scores[i] = dot/(math.hypot(*q)*math.hypot(*d))
                hits = e.search(case["query"], model)["hits"]
                self.assertEqual(len(hits), min(10,len(scores)))
                for hit, score in zip(hits, sorted(scores.values(), reverse=True)):
                    self.assertAlmostEqual(hit["score"], score)
                    self.assertAlmostEqual(hit["score"], scores[int(hit["id"])])
