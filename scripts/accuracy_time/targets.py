"""Compare E2LSH4C and QT-LAYER at matched error targets, from results/accuracy_time.

  python scripts/accuracy_time/targets.py

A sample size T reaches a target when at least 95% of the queries, pooled over the five
runs, have at most this error. Prints the 95th percentile of the error for every T, and
for each target the smallest tested T that reaches it with its mean query time.
"""
from collections import defaultdict
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "results/accuracy_time"
TARGETS = (2, 2.5, 3, 4, 5)


def curves(folder=FOLDER):
    """Map (dataset, method) to a list of (T, mean query time in ms, 95th percentile in %)."""
    errors = defaultdict(list)
    with (folder / "queries.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            for m in ("e2", "qt"):
                errors[r["ds"], m, r["budget"]].append(100 * abs(float(r[m]) / float(r["truth"]) - 1))
    out = defaultdict(list)
    with (folder / "points.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            e = sorted(errors[r["ds"], r["method"], r["budget"]])
            out[r["ds"], r["method"]].append(
                (int(r["budget"]), float(r["query_ms"]), e[math.ceil(.95 * len(e)) - 1]))
    return {k: sorted(v) for k, v in out.items()}


def main():
    data = curves()
    for (ds, m), points in data.items():
        print(ds, m, *(f"T={t}: {ms:.2f} ms, {p:.2f}%" for t, ms, p in points), sep=" | ")
    fewer = {"equal": 0, "e2": 0, "qt": 0}
    for target in TARGETS:
        for ds in dict.fromkeys(ds for ds, _ in data):
            best = {m: next(((t, ms) for t, ms, p in data[ds, m] if p <= target), None) for m in ("e2", "qt")}
            print(f"target {target}% {ds}", *(f"{m}: T={b[0]}, {b[1]:.2f} ms" if b else f"{m}: none"
                                             for m, b in best.items()), sep=" | ")
            if target >= 2.5:
                (a, _), (b, _) = best["e2"], best["qt"]
                fewer["equal" if a == b else "e2" if a < b else "qt"] += 1
    print("targets from 2.5%: fewer samples needed", fewer)
    ratio = [max(a[1] / b[1], b[1] / a[1]) for ds in dict.fromkeys(ds for ds, _ in data)
             for a, b in zip(data[ds, "e2"], data[ds, "qt"])]
    print(f"largest ratio of the query times at equal T: {max(ratio):.4f}")


if __name__ == "__main__":
    main()
