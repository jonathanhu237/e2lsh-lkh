"""Summarize runs/batch: agreement with results/queries.csv, errors with and without
exact sums, medians over the five hierarchies, distance counts, and hierarchy depths.
"""
import csv
import sys
from pathlib import Path
from statistics import fmean, median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import DATA, EXPERIMENTS, QUERY_FIELDS, ROOT, SEEDS
from tables import read_rows

BATCH = ROOT / "runs" / "batch"


def rows(name):
    path = BATCH / f"{name}.csv"
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig") as f:
        return {r["step"]: r for r in csv.DictReader(f)}


def main():
    archive = read_rows(ROOT / "results/queries.csv", QUERY_FIELDS)
    truth = {}
    for (ds, case, seed, step), r in archive.items():
        truth.setdefault((ds, case), {})[step] = float(r["truth"])
    print("ds,case,method,runs,truth_gap,archive_gap,mare,mare_archive,mare_iid,mare_replace,mare_median5,"
          "depth,layers,T,dist_layer,dist_iid,dist_replace")
    for ds, case in EXPERIMENTS:
        exact, brute = truth[ds, case], rows(f"{ds}-{case}-brute-0")
        gap = "" if brute is None else f"{max(abs(float(brute[s]['chamfer']) - c) / c for s, c in exact.items()):.1e}"
        T = DATA[ds][{"clean": 5, "out": 5, "dual": 6, "dual_out": 6, "large": 7}[case]][2]
        for m in ("e2", "qt") + (() if case == "large" else ("uniform",)):
            runs = [(s, rows(f"{ds}-{case}-{m}-{s}")) for s in SEEDS]
            runs = [(s, r) for s, r in runs if r is not None]
            if not runs:
                continue
            def err(col, r):
                return 100 * fmean(abs(float(r[s][col]) - c) / c for s, c in exact.items())
            worst = max(abs(float(r[s]["estimate"]) - (old := float(archive[ds, case, str(k), s][m]))) / old
                        for k, r in runs for s in exact)
            old = 100 * fmean(abs(float(archive[ds, case, str(k), s][m]) - c) / c for k in SEEDS for s, c in exact.items())
            out = [ds, case, m, len(runs), gap, f"{worst:.1e}", f"{fmean(err('estimate', r) for _, r in runs):.4f}", f"{old:.4f}"]
            sample = runs[0][1][next(iter(exact))]
            paired = "iid" in sample
            out += [f"{fmean(err(c, r) for _, r in runs):.4f}" for c in ("iid", "replace")] if paired else ["", ""]
            out.append(f"{100 * fmean(abs(median(float(r[s]['estimate']) for _, r in runs) - c) / c for s, c in exact.items()):.4f}"
                       if len(runs) == 5 else "")
            if paired:
                for c in ("depth", "layers"):
                    v = [int(r[s][c]) for _, r in runs for s in exact]
                    out.append(f"{min(v)}-{max(v)}")
                out.append(T)
                out += [f"{fmean(int(r[s][c]) for _, r in runs for s in exact):.0f}" for c in ("dist_layer", "dist_iid", "dist_replace")]
            print(*out, sep=",")


if __name__ == "__main__":
    main()
