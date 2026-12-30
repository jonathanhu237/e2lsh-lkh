"""Run E2LSH4C with more projections than the default K = ceil(ln(2n)).

`proof` uses the smallest K that the proof of Theorem 1 accepts, which solves
n^2 exp(-cK) <= 1/16 for the constant c of Lemma 6. `submitted` uses the K of the
first version, ceil(4 ln(8 m^2)), with the size bounds m in its logs. These two keep
the depth rule K Delta_L >= R_A + R_B. The first version stopped at Delta_L >= 2R, and
R is the larger radius. `depth` uses this rule with the default K, and `original` uses
both the rule and the K of the first version.

  projections.py list                 number of tasks
  projections.py run I                task I (one setting, one K, one seed), untimed
  projections.py time DS              all proof tasks of one dataset, for timing
"""
import json
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import CASES, DATA, ROOT, SEEDS
from run import command

OUT = ROOT / "runs" / "projections"
C = math.sqrt(2 / math.pi) * (1 - math.exp(-0.5))  # E[|G| 1{|G| <= 1}]
SUBMITTED = {"text": 98, "fashion": 98, "sift": 120, "gist": 119}


def size(ds, case):
    _, _, _, na, _, static, dual, _ = DATA[ds]
    extra = case.endswith("out")
    return dual[0] + extra if case.startswith("dual") else max(na + extra, static[0])


def count(ds, case, rule):
    if rule in ("default", "depth"):
        return math.ceil(math.log(2 * size(ds, case)))
    if rule == "proof":
        return math.ceil((2 * math.log(size(ds, case)) + math.log(16)) / C)
    return 98 if case.startswith("dual") else SUBMITTED[ds]


def tasks():
    order = ("gist", "sift", "fashion", "text")
    first = [(ds, case, rule, seed) for ds in order for case in CASES[:4]
             for rule in ("proof", "submitted") for seed in SEEDS]
    return first + [(ds, case, rule, seed) for ds in order for case in CASES[:2]
                    for rule in ("original", "depth") for seed in SEEDS]


def run(ds, case, rule, seed, paired, folder):
    folder.mkdir(parents=True, exist_ok=True)
    name = folder / f"{ds}-{case}-{rule}-{seed}"
    if name.with_suffix(".json").exists() and name.with_suffix(".csv").exists():
        return
    args = command(ds, case, "e2", seed)
    if rule != "depth":
        args += ["--projections", count(ds, case, rule)]
    if rule in ("original", "depth"):
        args.append("--diameter-depth")
    args = [*args, "--out", name.with_suffix(".csv").relative_to(ROOT),
            "--timing-out", name.with_suffix(".json").relative_to(ROOT)]
    if paired:
        args.append("--paired-sampling")
    subprocess.run([*map(str, args)], cwd=ROOT, check=True)
    print(name.name, count(ds, case, rule), json.loads(name.with_suffix(".json").read_text()), flush=True)


if __name__ == "__main__":
    what, *rest = sys.argv[1:]
    if what == "list":
        print(len(tasks()))
        for ds in DATA:
            print(ds, *(f"{case}: {count(ds, case, 'proof')}" for case in CASES[:4]))
    elif what == "run":
        run(*tasks()[int(rest[0])], True, OUT / "accuracy")
    else:
        for ds, case, rule, seed in tasks():
            if ds == rest[0] and rule == "proof":
                run(ds, case, rule, seed, False, OUT / "timing")
