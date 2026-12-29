"""Collect the measurements of runs/ into the CSV files of results/.

  python scripts/extra/pack.py

copies queries.csv and timings.csv, joins the accuracy-time runs out-text, out-fashion, out-sift,
and out-gist, and writes one file per kind of record for the experiments of this folder: results/sampling (batch.py), results/projections
(projections.py), and results/window_size (window_sweep.py). results/robustness is not changed.
The report scripts read these files through `packed`.
"""
import csv
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import CASES, DATA, ROOT, SEEDS

RUNS, RESULTS = ROOT / "runs", ROOT / "results"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, keys, records):
    """Write (key values, row) pairs. The first row that has the most columns sets the header."""
    fields = list(max((r for _, r in records), key=len))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow([*keys, *fields])
        for key, row in records:
            if not set(row) <= set(fields):
                raise ValueError(f"unexpected columns in {key}")
            out.writerow([*key, *(row.get(k, "") for k in fields)])
    print(path.relative_to(ROOT), len(records))


def packed(name, keys):
    """Group the rows of results/<name> by their first `keys` columns."""
    groups = {}
    for row in read(RESULTS / name):
        groups.setdefault(tuple(row.values())[:keys], []).append(row)
    return groups


def join(folder, names, keys, out):
    """Join <folder>/<name>.csv and <name>.json, where a name is the tuple of its key values."""
    rows = [(n, r) for n in names for r in read(folder / f"{'-'.join(map(str, n))}.csv")]
    write(out / "queries.csv", keys, rows)
    stats = [(n, json.loads((folder / f"{'-'.join(map(str, n))}.json").read_text())) for n in names]
    return stats


def main():
    for name in ("queries.csv", "timings.csv"):
        shutil.copyfile(RUNS / name, RESULTS / name)
    for name in ("queries.csv", "timings.csv", "points.csv"):
        rows = [((), r) for ds in DATA for r in read(RUNS / "accuracy_time" / f"out-{ds}" / name)]
        write(RESULTS / "accuracy_time" / name, (), rows)

    settings = [(ds, case) for ds in DATA for case in CASES[:4]]
    keys = ("ds", "case", "method", "seed")
    join(RUNS / "batch", [(*x, m, s) for x in settings for m in ("e2", "qt", "uniform") for s in SEEDS],
         keys, RESULTS / "sampling")

    keys, folder = ("ds", "case", "rule", "seed"), RESULTS / "projections"
    rules = [(*x, rule, s) for x in settings for rule in ("proof", "submitted", "original", "depth")
             if rule in ("proof", "submitted") or not x[1].startswith("dual") for s in SEEDS]
    join(RUNS / "projections" / "accuracy", rules, keys, folder)
    timed = [(*x, "proof", s) for x in settings for s in SEEDS]
    write(folder / "timings.csv", keys, [(n, json.loads((RUNS / "projections" / "timing" /
          f"{'-'.join(map(str, n))}.json").read_text())) for n in timed])

    from window_sweep import WINDOWS, report
    keys, source = ("ds", "w", "method", "seed"), RUNS / "window_sweep"
    names = [(ds, w, m, s) for ds, ws in WINDOWS.items() for w in ws for m in ("e2", "qt") for s in SEEDS]
    write(RESULTS / "window_size" / "timings.csv", keys, join(source, names, keys, RESULTS / "window_size"))
    write(RESULTS / "window_size" / "truth.csv", ("ds", "w"),
          [((ds, w), r) for ds, ws in WINDOWS.items() for w in ws for r in read(source / f"{ds}-{w}-truth.csv")])
    with (RESULTS / "window_size" / "summary.csv").open("w", encoding="utf-8", newline="\n") as f:
        report(f)


if __name__ == "__main__":
    main()
