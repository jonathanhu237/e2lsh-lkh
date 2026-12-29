# Window size

[Figure](../figures/window_size.pdf) · [Script](../../scripts/extra/window_sweep.py)

A is fixed and contains one outlier. B advances by FIFO updates with the window sizes of Figure 4.
Each run has 60 queries, and each configuration uses seeds 1 through 5. The largest window of each
dataset has the setup of the `large` scenario of [run.py](../../scripts/run.py).

| File | Contents |
| --- | --- |
| [truth.csv](truth.csv) | Exact distance by dataset, window size `w`, and step |
| [queries.csv](queries.csv) | Estimates by dataset, window size, method, seed, and step |
| [timings.csv](timings.csv) | Initialization time, update time, query time, and peak memory per run |
| [summary.csv](summary.csv) | Means over the five seeds, printed by `window_sweep.py report` |
