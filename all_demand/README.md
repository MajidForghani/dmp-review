# All-demand d-MP experiment, version 2.1

Extract benchmark_data.zip at the repository root before running the solver. The standard library is sufficient. An existing
psutil installation can supply additional hardware information. The
benchmark runs locally and makes no network requests.

## Design

The original 37 networks comprise five validation cases, ten random DAGs,
ten random cyclic networks and twelve SNDlib-derived networks. Each
network is solved for all positive integer demands through its maximum
flow. Together they give 253 network-demand pairs. The zero in each input
file is a placeholder. The network files already include the arcs, their
order and their capacities.

Five complete methods enter the comparison.

- repeated_fb_2017 independently calls the revised Forghani-elahabad and
  Bonani (2017) solver at every level. It repeats MP generation and bound
  calculations. The solver enumerates bounded allocations using the pivot
  rule, maps each allocation before testing arc bounds, uses the numeric
  encoding for duplicate identification and checks cycles.
- repeated_lin_1995 uses Lin's acyclic acceptance and cyclic pairwise marking.
- repeated_niu_2020 uses disjoint circulation search and a shared flow solver.
- yeh_2018 computes feasibility sets for surviving additions after merging.
- bai_2021 uses stable recursive component grouping at level two, then
  the published component-order, rho and feasibility tests.

The sixth method, yeh_zuo_2019, is a separate correctness diagnostic.
It uses the same revised fixed-demand code for the maximum-demand seed.
Its subtraction recurrence has not been repaired. See CORRECTNESS_AUDIT.md.
Only the five complete methods contribute to performance rankings.

## Provenance and checks

The files dmpbench/algorithms.py, model.py and wu_revised.py match the
SHA-256 values recorded in the fixed-demand v2.0.0-fidelity run. The last
file is an import dependency. Wu is not part of this all-demand experiment.
Repeated methods record level checkpoints during timed runs.
The subtraction diagnostic merges sorted lists. A single seed call
remains part of the diagnostic's preprocessing.

The 37 networks were matched to all 94 fixed-demand records by node count,
terminals and exact ordered capacitated arcs. The manifest contains reference
counts and digests from an untimed Bai calculation for all 253 levels.
At 94 levels these agree with the fixed-demand archive. The other 159 levels
have a Bai reference only, so cross-method agreement in the archived runs
matters. These are finite checks, not a general proof of correctness.
The pivot counts in the manifest were computed independently by counting
bounded compositions with dynamic programming.

On every launch, the driver checks source and input hashes, runs the
literature examples, tests the pivot sequence against 2,367 exhaustive
enumerations, and checks the five primary methods on small instances
against exhaustive state enumeration. It deliberately checks that the
documented diagnostic counterexample is detected.

## Measurement

Each algorithm processes one network in a fresh subprocess. The order
rotates over three repetitions. One independent traced-memory run per
algorithm and network follows the timing stage. The study schedules 666
timings and 222 memory measurements. All workers have the original
1,200-second limit per whole network, including checks and startup. This
limit is never reset at a demand change. The leading progress number
identifies the current worker. Large sweeps may reach the limit.

The primary time measures the entire solver call minus checkpoint
reporting. It includes preprocessing, enumeration and output finalization.
Phase totals are secondary and do not cover every operation. The independent checks of
returned vectors, digest comparisons and level partition for auditing are
outside the solver clock and peak-memory tracing. Every returned vector
is checked by the maximum-flow and component-decrement definition.
See RESULTS_GUIDE.txt for the exact analysis rules.

The driver stores one atomic record per finished job. The final ZIP contains
the run records, program sources, frozen inputs, validation log, configuration,
output digests, audit and summary tables. It stores only a fingerprint of
the machine and interpreter for resume checks. Use a new extraction for
a deliberately separate experiment. Keep earlier results unchanged.
