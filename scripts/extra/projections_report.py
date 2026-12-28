"""Compare the error of E2LSH4C for three choices of K, from runs/projections/accuracy.

Prints one CSV row per setting and rule. `default` is K = ceil(ln(2n)) from
results/queries.csv, `proof` and `submitted` are described in projections.py.
`first` columns hold the errors in the logs of the first version, which are
read from the `legacy` branch when it is available.
"""
import csv
from pathlib import Path
from statistics import fmean, median
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from projections import OUT, count
from protocol import CASES, DATA, QUERY_FIELDS, ROOT, SEEDS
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
    print("ds,case,rule,K,runs,depth,layer,iid,median5,first_layer,first_iid")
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
                        path = OUT / "accuracy" / f"{ds}-{case}-{rule}-{seed}"
                        if not path.with_suffix(".json").exists():
                            continue
                        runs += 1
                        with path.with_suffix(".csv").open() as f:
                            for r in csv.DictReader(f):
                                layer[str(seed), r["step"]] = float(r["estimate"])
                                iid[str(seed), r["step"]] = float(r["iid"])
                                depths.add(int(r["depth"]))
                    if not runs:
                        continue
                    depth = f"{min(depths)}-{max(depths)}"
                med = ""
                if runs == 5:
                    med = f"{100 * fmean(abs(median(layer[str(s), t] for s in SEEDS) - c) / c for t, c in truth.items()):.3f}"
                print(ds, case, rule, K, runs, depth, f"{mare(layer):.3f}", f"{mare(iid):.3f}", med,
                      *(first if rule == "original" else ("", "")), sep=",")


if __name__ == "__main__":
    main()
