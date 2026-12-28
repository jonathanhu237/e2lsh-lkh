"""Compare one paired run per seed with the archived estimates in results/queries.csv."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import QUERY_FIELDS, ROOT, SEEDS
from run import trial
from tables import read_rows

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("dataset")
parser.add_argument("case")
args = parser.parse_args()
archive = read_rows(ROOT / "results/queries.csv", QUERY_FIELDS)
(ROOT / "runs").mkdir(exist_ok=True)
with TemporaryDirectory(dir=ROOT / "runs") as work:
    for method in ("e2", "qt"):
        for seed in SEEDS:
            rows, _ = trial(Path(work), args.dataset, args.case, method, seed, paired=True)
            worst = {"layer": 0, "iid": 0}
            for r in rows:
                old = archive[args.dataset, args.case, str(seed), r["step"]]
                for name, field, new in (("layer", method, "estimate"), ("iid", method + "_is", "iid")):
                    x, y = float(old[field]), float(r[new])
                    worst[name] = max(worst[name], abs(x - y) / x)
            print(args.dataset, args.case, method, seed, worst, {k: rows[-1][k] for k in
                  ("depth", "layers", "dist_layer", "dist_iid", "dist_replace")}, flush=True)
