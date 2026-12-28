"""Run every accuracy measurement as an independent task, for a Slurm array.

`batch.py count` prints the number of tasks and `batch.py run K` executes task K.
Each task saves runs/batch/<name>.csv, and <name>.json with the timing record.
Times from these runs are not used, because tasks share the machine.
"""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import DATA, EXPERIMENTS, ROOT, SEEDS
from run import command

OUT = ROOT / "runs" / "batch"


def tasks():
    # Long tasks first, so that the array ends evenly.
    order = {"gist": 0, "sift": 1, "fashion": 2, "text": 3}
    settings = sorted(EXPERIMENTS, key=lambda x: order[x[0]])
    for ds, case in settings:
        yield ds, case, "brute", 0
    for ds, case in settings:
        for method in ("e2", "qt") + (() if case == "large" else ("uniform",)):
            for seed in SEEDS:
                yield ds, case, method, seed


def run(k):
    ds, case, method, seed = list(tasks())[k]
    OUT.mkdir(parents=True, exist_ok=True)
    name = OUT / f"{ds}-{case}-{method}-{seed}"
    if name.with_suffix(".csv").exists():
        return
    args = command(ds, case, method, seed)
    if case != "large" and method in ("e2", "qt"):
        args.append("--paired-sampling")
    if (case, method) != ("large", "brute"):
        args += ["--timing-out", name.with_suffix(".json").relative_to(ROOT)]
    partial = name.with_suffix(".part")
    subprocess.run([*map(str, args), "--out", str(partial.relative_to(ROOT))], cwd=ROOT, check=True)
    partial.rename(name.with_suffix(".csv"))
    print("done", name.name, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "count":
        print(len(list(tasks())))
    else:
        run(int(sys.argv[2]))
