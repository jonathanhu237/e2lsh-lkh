"""Vary the window size of the large dynamic set B, with A fixed (setup of Table 6).

`truth DS W` computes the exact distances, `run DS` measures both hierarchies one
process at a time, and `report` prints errors, update times and query times.
"""
import csv
import json
from pathlib import Path
from statistics import fmean, median
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import DATA, ROOT, SEEDS

OUT = ROOT / "runs" / "window_sweep"
WINDOWS = {"fashion": (1000, 3000, 10000, 30000, 54000),
           "sift": (1000, 10000, 100000, 300000, 900000),
           "gist": (1000, 10000, 50000, 200000, 400000)}


def config(ds, w):
    folder, stem, dim, na, _, _, _, (w0, u0, budget) = DATA[ds]
    # Keep Table 6 unchanged at its window, and use 60 queries elsewhere.
    u = u0 if w == w0 else (na - w) // 60
    data = Path("data") / folder
    return dim, budget, ["--a", data / "query_with_outlier.f32bin", "--b", data / f"{stem}.f32bin",
                         "--window", w, "--interval", u]


def call(exe, args):
    subprocess.run([str(ROOT / "build" / exe), *map(str, args)], cwd=ROOT, check=True)


def truth(ds, w):
    OUT.mkdir(parents=True, exist_ok=True)
    call("large_truth", [*config(ds, w)[2], "--out", OUT / f"{ds}-{w}-truth.csv"])


def run(ds):
    OUT.mkdir(parents=True, exist_ok=True)
    for w in WINDOWS[ds]:
        dim, budget, args = config(ds, w)
        for seed in SEEDS:
            for method in ("e2", "qt"):
                name = OUT / f"{ds}-{w}-{method}-{seed}"
                call(f"large_{dim}", [*args, "--mode", method, "--T", budget, "--seed", seed, "--out",
                                      name.with_suffix(".csv"), "--timing-out", name.with_suffix(".json")])
                print(name.name, flush=True)


def report():
    print("ds,w,method,queries,mare_pct,update_us_mean,update_us_median,query_ms,init_ms,peak_mib,depth")
    for ds, windows in WINDOWS.items():
        for w in windows:
            with (OUT / f"{ds}-{w}-truth.csv").open() as f:
                exact = {r["step"]: float(r["chamfer"]) for r in csv.DictReader(f)}
            for method in ("e2", "qt"):
                errors, stats = [], []
                for seed in SEEDS:
                    name = OUT / f"{ds}-{w}-{method}-{seed}"
                    with name.with_suffix(".csv").open() as f:
                        rows = {r["step"]: float(r["estimate"]) for r in csv.DictReader(f)}
                    if rows.keys() != exact.keys():
                        raise ValueError(f"wrong query steps in {name}")
                    errors.append(100 * fmean(abs(rows[s] - c) / c for s, c in exact.items()))
                    stats.append(json.loads(name.with_suffix(".json").read_text()))
                update = [1000 * s["update_ms_total"] / s["update_ops"] for s in stats]
                print(ds, w, method, len(exact), f"{fmean(errors):.4f}", f"{fmean(update):.4f}",
                      f"{median(update):.4f}",
                      f"{fmean(s['query_ms_total'] / s['queries'] for s in stats):.4f}",
                      f"{fmean(s['init_ms'] for s in stats):.3f}",
                      f"{fmean(s['peak_mib'] for s in stats):.2f}", max(s["depth"] for s in stats),
                      sep=",")


if __name__ == "__main__":
    name, *rest = sys.argv[1:]
    {"truth": lambda ds, w: truth(ds, int(w)), "run": run, "report": report}[name](*rest)
