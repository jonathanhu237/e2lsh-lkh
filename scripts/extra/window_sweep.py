"""Vary the window size of the large dynamic set B, with A fixed (Figure 4 of the paper).

`truth DS W` computes the exact distances, `run DS` measures both hierarchies one
process at a time, and `report` prints errors, update times and query times.
"""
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
    # The largest window keeps the interval of the `large` scenario of run.py. The others use 60 queries.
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


def report(out=sys.stdout):
    """Print one row per dataset, window, and method from results/window_size."""
    from pack import packed
    truths, runs = packed("window_size/truth.csv", 2), packed("window_size/queries.csv", 4)
    timings = packed("window_size/timings.csv", 3)
    print("ds,w,method,queries,mare_pct,update_us_mean,update_us_median,query_ms,init_ms,peak_mib,depth", file=out)
    for ds, windows in WINDOWS.items():
        for w in windows:
            exact = {r["step"]: float(r["chamfer"]) for r in truths[ds, str(w)]}
            for method in ("e2", "qt"):
                errors = []
                for seed in SEEDS:
                    rows = {r["step"]: float(r["estimate"]) for r in runs[ds, str(w), method, str(seed)]}
                    if rows.keys() != exact.keys():
                        raise ValueError(f"wrong query steps in {ds}-{w}-{method}-{seed}")
                    errors.append(100 * fmean(abs(rows[s] - c) / c for s, c in exact.items()))
                stats = timings[ds, str(w), method]
                mean = lambda field: fmean(float(s[field]) for s in stats)
                update = [1000 * float(s["update_ms_total"]) / int(s["update_ops"]) for s in stats]
                print(ds, w, method, len(exact), f"{fmean(errors):.4f}", f"{fmean(update):.4f}",
                      f"{median(update):.4f}",
                      f"{fmean(float(s['query_ms_total']) / int(s['queries']) for s in stats):.4f}",
                      f"{mean('init_ms'):.3f}", f"{mean('peak_mib'):.2f}", max(int(s["depth"]) for s in stats),
                      sep=",", file=out)


if __name__ == "__main__":
    name, *rest = sys.argv[1:]
    {"truth": lambda ds, w: truth(ds, int(w)), "run": run, "report": report}[name](*rest)
