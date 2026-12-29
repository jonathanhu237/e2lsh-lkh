# Sampling rules on the same hierarchies

[queries.csv](queries.csv) contains one row per dataset, scenario, method, seed, and query step.
`estimate` uses layer-wise sampling, `iid` uses importance sampling, and `replace` uses layer-wise
sampling without exact sums of small layers. All three use the same hierarchy. `depth` is the depth of the
hierarchy, `layers` is the number of nonempty first-collision layers, `size_a` and `size_b` are the
sizes of the two sets, and the `dist_` columns count the exact distance computations of the three
rules. Uniform has only `estimate`.

The [script](../../scripts/extra/batch.py) also records times, which are not included here,
because its tasks shared the machine.
