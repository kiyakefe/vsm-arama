"""Sabit ikili alaka etiketleriyle ilk on sırayı değerlendir."""
import csv
import statistics
import sys

from engine import Engine, MODELS, read_rows

METRICS = ("P", "R", "AP", "RR")


def metrics(ranking, relevant, k=10):
    if not relevant or k <= 0:
        raise ValueError("İlgili küme dolu ve k pozitif olmalı.")
    ranks = [r for r, i in enumerate(ranking[:k], 1) if i in relevant]
    ap = sum(j/r for j, r in enumerate(ranks, 1)) / min(k, len(relevant))
    return dict(P=len(ranks)/k, R=len(ranks)/len(relevant),
                AP=ap, RR=1/ranks[0] if ranks else 0)


def evaluate(engine, dataset="queries.tsv"):
    rows = []
    for case in read_rows(dataset):
        gold = set(map(int, case["relevant"].split()))
        if not gold <= engine.docs.keys():
            raise ValueError(case["id"])
        for model in MODELS:
            hits = engine.search(case["query"], model)["hits"]
            ids = [int(h["id"]) for h in hits]
            rows.append(dict(case, model=model, ranking=" ".join(map(str, ids)),
                             **metrics(ids, gold)))
    means = {m: {key: statistics.mean(r[key] for r in rows if r["model"] == m)
                 for key in METRICS} for m in MODELS}
    return {"means": means, "rows": rows, "documents": len(engine.docs),
            "terms": len(engine.idf), "nnz": engine.nnz}


def export(result, stream):
    writer = csv.DictWriter(stream, fieldnames=list(result["rows"][0]))
    writer.writeheader()
    writer.writerows(result["rows"])


if __name__ == "__main__":
    result = evaluate(Engine(), "extra.tsv" if "--extra" in sys.argv else "queries.tsv")
    if "--csv" in sys.argv:
        sys.stdout.reconfigure(encoding="utf-8", newline="")
        export(result, sys.stdout)
    else:
        for model, values in result["means"].items():
            names = ("Precision", "Recall", "MAP", "MRR")
            print(model, " ".join(f"{name}@10={values[key]:.5f}"
                                  for name, key in zip(names, METRICS)))
