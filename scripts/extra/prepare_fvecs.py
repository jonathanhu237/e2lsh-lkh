"""Write the four point sets from raw copies in fvecs, HDF5 or flat float32 files.

The output is identical to scripts/prepare.py, which reads the ann-benchmarks files.
"""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import write_points
from protocol import DATA, ROOT


def fvecs(path, dim):
    raw = np.memmap(path, dtype="<f4", mode="r").reshape(-1, dim + 1)
    if not (raw[:, 0].view("<i4") == dim).all():
        raise ValueError(f"unexpected dimension in {path}")
    return raw[:, 1:]


def sources(ds, args, dim):
    if ds == "text":
        return (np.fromfile(args.text / "A.bin", "<f4").reshape(-1, dim),
                np.fromfile(args.text / "B.bin", "<f4").reshape(-1, dim))
    if ds == "fashion":
        import h5py
        h5 = h5py.File(args.fashion, "r")
        return h5["train"][:], h5["test"][:]
    base = args.sift if ds == "sift" else args.gist
    return fvecs(base / f"{ds}_base.fvecs", dim), fvecs(base / f"{ds}_query.fvecs", dim)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in DATA:
        parser.add_argument(f"--{name}", type=Path)
    args = parser.parse_args()
    for ds, (folder, base, dim, na, nb, _, _, large) in DATA.items():
        if getattr(args, ds) is None:
            continue
        a, b = sources(ds, args, dim)
        if a.shape != (na, dim) or b.shape != (nb, dim):
            raise ValueError(f"wrong input shapes for {ds}: {a.shape}, {b.shape}")
        directory = ROOT / "data" / folder
        directory.mkdir(parents=True, exist_ok=True)
        write_points(directory, base, a, True)
        write_points(directory, "query", b, large is not None)
        print(f"Prepared {directory}", flush=True)
