"""Compare the error of E2LSH4C for several choices of K, from results/projections.

Prints one CSV row per setting and rule. `default` is K = ceil(ln(2n)) from
results/queries.csv, `proof` and `submitted` are described in projections.py.
`update_us` is the mean update time, and the next two columns divide it by the time
of the default K and divide the time of QT-LAYER by it. The `first` columns hold the errors in the logs of the first version, which are
read from the `legacy` branch when it is available.
"""
import csv
from pathlib import Path
from statistics import fmean, median
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack import packed
from projections import count
from protocol import CASES, DATA, QUERY_FIELDS, ROOT, SEEDS, TIMING_FIELDS
from tables import read_rows

LEGACY = dict(text="textemb", fashion="fashion", sift="sift", gist="gist")


def legacy(ds, case):
    if case.startswith("dual"):
        return "", ""
    rows = []
    for seed in SEEDS:
        tag = "no" if case == "clean" else "out"
        path = f"origin/legacy:output/sampling_ablation/{LEGACY[ds]}/{tag}_seed{seed}/compare_cost_log.csv"
        got = subprocess.run(["git", "show", path], cwd=ROOT, capture_output=True, text=True)
        if got.returncode:
            return "", ""
        rows += csv.DictReader(got.stdout.splitlines())
    return tuple(f"{100 * fmean(abs(float(r[c])) for r in rows):.3f}" for c in ("strat_err", "is_err"))


def main():
    archive = read_rows(ROOT / "results/queries.csv", QUERY_FIELDS)
    timings = read_rows(ROOT / "results/timings.csv", TIMING_FIELDS)
    queries, stats = packed("projections/queries.csv", 4), packed("projections/timings.csv", 3)
    per_step = lambda rows: fmean(1000 * float(r["update_ms_total"]) / int(r["update_ops"]) for r in rows)
    print("ds,case,rule,K,runs,depth,layer,iid,median5,update_us,over_default,qt_over_it,first_layer,first_iid")
    for ds in DATA:
        for case in CASES[:4]:
            rows = {k[2:]: r for k, r in archive.items() if k[:2] == (ds, case)}
            truth = {step: float(r["truth"]) for (seed, step), r in rows.items()}
            mare = lambda est: 100 * fmean(abs(v - truth[s]) / truth[s] for (_, s), v in est.items())
            first = legacy(ds, case)
            for rule in ("default", "depth", "submitted", "original", "proof"):
                if rule == "default":
                    layer = {k: float(r["e2"]) for k, r in rows.items()}
                    iid, depth, K = {k: float(r["e2_is"]) for k, r in rows.items()}, "", ""
                    runs = 5
                else:
                    layer, iid, depths, runs, K = {}, {}, set(), 0, count(ds, case, rule)
                    for seed in SEEDS:
                        group = queries.get((ds, case, rule, str(seed)), ())
                        runs += bool(group)
                        for r in group:
                            layer[str(seed), r["step"]] = float(r["estimate"])
                            iid[str(seed), r["step"]] = float(r["iid"])
                            depths.add(int(r["depth"]))
                    if not runs:
                        continue
                    depth = f"{min(depths)}-{max(depths)}"
                cost = ("", "", "")
                own, qt = (per_step([timings[ds, case, m, str(s)] for s in SEEDS]) for m in ("e2", "qt"))
                if rule == "default" or (ds, case, rule) in stats:
                    step = own if rule == "default" else per_step(stats[ds, case, rule])
                    cost = f"{step:.2f}", f"{step / own:.2f}", f"{qt / step:.2f}"
                med = ""
                if runs == 5:
                    med = f"{100 * fmean(abs(median(layer[str(s), t] for s in SEEDS) - c) / c for t, c in truth.items()):.3f}"
                print(ds, case, rule, K, runs, depth, f"{mare(layer):.3f}", f"{mare(iid):.3f}", med, *cost,
                      *(first if rule == "original" else ("", "")), sep=",")


if __name__ == "__main__":
    main()
