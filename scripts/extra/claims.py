"""Print every accuracy number that the text of Section 5 quotes, from results/sampling."""
from statistics import fmean, median
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import CASES, DATA, QUERY_FIELDS, ROOT, SEEDS
from summary import rows
from tables import read_rows

archive = read_rows(ROOT / "results/queries.csv", QUERY_FIELDS)
truth = {}
for (ds, case, seed, step), r in archive.items():
    truth.setdefault((ds, case), {})[step] = float(r["truth"])
settings = [(ds, case) for case in CASES[:4] for ds in DATA]
runs = {(ds, c, m): [rows(f"{ds}-{c}-{m}-{s}") for s in SEEDS] for ds, c in settings for m in ("e2", "qt", "uniform")}


def mare(key, col="estimate"):
    c = truth[key[:2]]
    return 100 * fmean(fmean(abs(float(r[s][col]) - c[s]) / c[s] for s in c) for r in runs[key])


L = {(k, m): mare((*k, m)) for k in settings for m in ("e2", "qt", "uniform")}
I = {(k, m): mare((*k, m), "iid") for k in settings for m in ("e2", "qt")}
R = {(k, m): mare((*k, m), "replace") for k in settings for m in ("e2", "qt")}
for m in ("e2", "qt"):
    f = [I[k, m] / L[k, m] for k in settings]
    print(m, "layer < importance:", sum(x > 1 for x in f), f"factor {min(f):.2f} to {max(f):.2f}")
    print(m, "without exact sums: < importance", sum(R[k, m] < I[k, m] for k in settings),
          f"change {min(R[k, m] - L[k, m] for k in settings):+.3f} to {max(R[k, m] - L[k, m] for k in settings):+.3f} points,",
          f"gain kept {min((I[k, m] - R[k, m]) / (I[k, m] - L[k, m]) for k in settings):.3f}",
          f"range {min(R[k, m] for k in settings):.3f} to {max(R[k, m] for k in settings):.3f}")
print("e2 < qt:", sum(L[k, "e2"] < L[k, "qt"] for k in settings), f"max gap {max(abs(L[k, 'e2'] - L[k, 'qt']) for k in settings):.3f}")
print("e2 < qt without exact sums:", sum(R[k, "e2"] < R[k, "qt"] for k in settings))
clean = [k for k in settings if "out" not in k[1]]
print("e2 < uniform on clean:", [k for k in clean if L[k, "e2"] < L[k, "uniform"]])
for m in ("e2", "qt", "uniform"):
    v = [L[k, m] for k in settings if "out" in k[1]]
    print(m, f"outlier MARE {min(v):.3f} to {max(v):.3f}")
for m in ("e2", "qt"):
    drop, ok5, ok1, n5, n1, worst = [], 0, 0, 0, 0, []
    for k in settings:
        c, rr = truth[k], runs[(*k, m)]
        med = {s: median(float(r[s]["estimate"]) for r in rr) for s in c}
        e = 100 * fmean(abs(med[s] - c[s]) / c[s] for s in c)
        worst.append(e); drop.append(1 - e / L[k, m])
        eps = 0.1; scale = (1 + eps / 8) ** 2
        good = lambda y, x: y / scale <= x <= (1 + eps) * y / scale
        ok5 += sum(good(med[s], c[s]) for s in c); n5 += len(c)
        ok1 += sum(good(float(r[s]["estimate"]), c[s]) for r in rr for s in c); n1 += 5 * len(c)
    print(m, f"median lowers MARE by {min(drop):.3f} to {max(drop):.3f}, to {min(worst):.3f} to {max(worst):.3f};",
          f"guarantee {ok5}/{n5}, single {ok1}/{n1} = {ok1 / n1:.4f}")
    exact = 0
print("min C/(|A| rho):", min(min(truth[k].values()) / (1e-4 * max(int(x["size_a"]) for r in runs[(*k, "e2")] for x in r.values())) for k in settings))
for k in settings:
    print(*k, "L e2", max(int(x["depth"]) for r in runs[(*k, "e2")] for x in r.values()),
          "qt", max(int(x["depth"]) for r in runs[(*k, "qt")] for x in r.values()),
          "K", math.ceil(math.log(2 * max(DATA[k[0]][3] + ("out" in k[1]) if "dual" not in k[1] else DATA[k[0]][6][0] + ("out" in k[1]), 1))),
          "distances e2/qt", *(f"{fmean(int(x['dist_layer']) for r in runs[(*k, m)] for x in r.values()):.0f}" for m in ("e2", "qt")))
