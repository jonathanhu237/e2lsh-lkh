# E2LSH4C

Reproduction code and measurements for *E2LSH4C: A Fully Dynamic
Algorithm for ℓ₂ Chamfer Distance*. E2LSH4C maintains sampling weights with
nested Euclidean locality-sensitive hashing and estimates directed Chamfer
distance by sampling from first-collision layers.

## Environment

The included measurements were collected on

- Ubuntu 26.04 x86-64, Intel Xeon E7-4820 v3, 499 GB RAM, one thread per run
- C++17, GCC 15.2.0 (`-O3 -march=native`), CMake 3.20+, Ninja
- Python 3.14, NumPy 2.5.5 (NumPy 2.3.2, which the setup below installs, gives the same errors)

The timing runs reserved a whole CPU socket, so that no other process shared the L3 cache
([whole_socket.sh](scripts/extra/whole_socket.sh)). Only the timings in `results/robustness/`
come from another machine, which its README describes.

Run the commands at the repository root.

## Rebuild the tables and figures from the included measurements

The tables need only Python. The figures also need Matplotlib.

| Part of the paper | Command | Measurements |
| --- | --- | --- |
| Tables 2, 3, and 4 | `python scripts/tables.py` | `results/queries.csv`, `results/timings.csv` |
| Figures 3 and 4 | `python scripts/figures.py` | `results/accuracy_time/`, `results/window_size/` |
| Error targets of Figure 3 | `python scripts/accuracy_time/targets.py` | `results/accuracy_time/` |
| Table 2 (depth *L*), errors without exact sums, distances per query | `python scripts/extra/summary.py` | `results/sampling/` |
| Accuracy numbers in the text, medians over five hierarchies | `python scripts/extra/claims.py` | `results/sampling/` |
| Larger numbers of projections *K* | `python scripts/extra/projections_report.py` | `results/projections/` |
| Additional outliers | [separate instructions](scripts/robustness/README.md) | `results/robustness/` |

## Prepare data and build

Place the following files in `downloads/`. Keep the text archive zipped
and decompress the two Fashion-MNIST image files.

| Source                                                                                                                                    | Files                                                                                          |
| ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| [Text Embedding](https://proceedings.neurips.cc/paper_files/paper/2023/file/d2fe3a5711a6d488da9e9a78b84ee24c-Supplemental-Conference.zip) | `NeurIPS-2023-near-linear-time-algorithm-for-the-chamfer-distance-Supplemental-Conference.zip` |
| [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist/tree/master/data/fashion)                                                | `train-images-idx3-ubyte`, `t10k-images-idx3-ubyte`                                            |
| [SIFT](https://ann-benchmarks.com/sift-128-euclidean.hdf5)                                                                                | `sift-128-euclidean.hdf5`                                                                      |
| [GIST](https://ann-benchmarks.com/gist-960-euclidean.hdf5)                                                                                | `gist-960-euclidean.hdf5`                                                                      |

```bash
python -m pip install numpy==2.3.2 h5py==3.16.0
python scripts/prepare.py
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
```

## Run the experiments

Run all 19 scenarios and print the tables from the new measurements.

```bash
python scripts/run.py
python scripts/tables.py runs
```

`run.py` automatically combines the measurements into `runs/queries.csv` and
`runs/timings.csv` using the same columns and row order as the files in
`results/`. The included measurements in `results/` stay unchanged.

To run a single dataset or scenario, use `text`, `fashion`, `sift`, or `gist`.
The static scenarios are `clean` and `out`. The dual-dynamic scenarios are
`dual` and `dual_out`. The scenario `large` runs the largest window of Figure 4 on
Fashion-MNIST, SIFT, and GIST.
Each scenario is saved in `runs/<dataset>/<scenario>/`. Once all 19 scenarios
are present, rerunning any of them also refreshes both combined files.

```bash
python scripts/prepare.py text
python scripts/run.py text
python scripts/run.py gist clean
python scripts/run.py fashion large
```

## Run the additional experiments

Each script describes its arguments in its first lines.

```bash
# Errors with importance sampling and without exact sums, one task per run
for k in $(seq 0 $(($(python scripts/extra/batch.py count) - 1))); do python scripts/extra/batch.py run $k; done
# Window sizes (Figure 4), for fashion, sift, and gist
python scripts/extra/window_sweep.py truth sift 1000   # once for every dataset and window
python scripts/extra/window_sweep.py run sift
# Number of projections
python scripts/extra/projections.py list               # prints the number of tasks
python scripts/extra/projections.py run 0
python scripts/extra/projections.py time sift
```

To replace the CSV files in `results/`, first complete the runs for all datasets, tasks, and
windows, including `run.py` and the accuracy-time experiment. Give the accuracy-time runs one folder per dataset with
`python scripts/accuracy_time/experiment.py --datasets sift --tag sift`, and likewise for the
other datasets. Then run

```bash
python scripts/extra/pack.py   # overwrites results/, except results/robustness
```

`timing.sh DATASET` runs all timing experiments of one dataset in sequence, except the one with
more projections.

## Accuracy vs. query time

See the [experiment and plotting commands](scripts/accuracy_time/README.md)
and the [measurements and figure](results/accuracy_time/README.md).

## Robustness to multiple outliers

See the [experiment and plotting commands](scripts/robustness/README.md)
and the [protocol, measurements and table](results/robustness/README.md).
