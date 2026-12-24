# Benchmark provenance

The two studies use fixed-demand version 2.0.0-fidelity and all-demand version 2.1.0. The v2.0 name in the all-demand input manifest identifies the unchanged network collection. The run configuration identifies the solver version. The hashed Python files retain their original bytes, including local messages about saving or sending results. No transfer is needed.

The 94 instances collapse to 37 distinct ordered networks when demand is removed. Both terminals and all ordered arcs and capacities must agree. Random directed networks use seeds 20–24 and capacities 3–7. Abilene, Polska and Nobel-US use bidirected physical links with capacities 1–2 and seeds 40–41. See the [topology provenance](sndlib_native/README.txt). The benchmark uses synthetic capacities and selected terminal pairs. It does not use the original traffic demands. The zero demand in the all-demand JSON files is a placeholder.

## Archived observations

Extract benchmark_data.zip at the repository root to inspect these directories.

| Path | Contents |
|---|---|
| fixed_d/study | Input JSON files and selection manifests |
| fixed_d/data/fixed_d_final_v2 | Timing and memory CSVs, configuration, validation log and audits |
| all_demand/study/all_demand_final | Network JSON files, terminal selection and reference results |
| all_demand/observations | Individual job records, raw CSVs, summaries, validation log and audit |

The release omits local identifiers, duplicate source snapshots and superseded timings. Archived numerical measurements and digests are unchanged. Counts and digests summarize the sorted output sets. The programs generate the actual vectors during execution. These finite checks do not prove correctness on arbitrary networks.

## Measurement

Fixed-demand timing sums preprocessing, search, mapping, duplicate handling, verification and output. Lin, Forghani-elahabad and Bonani, and Huang include binary-MP generation on each call. Niu and Wu do not require the list. The worker limit is 600 seconds.

All-demand timing measures the solver call less progress logging, including work between phase timers and finalization. Repeated methods start each level afresh. Each worker receives 1,200 seconds for the entire sweep. Process startup and independent output checks are outside the solver clock but count toward the worker limit. Peak traced Python allocations are measured separately in decimal MB.

## Literature

The descriptive figures use the 101 analytical records in corpus/corpus_metadata.csv. Contextual references, including the paper on performance profiles, are excluded from the corpus plots. The search and screening materials are maintained separately.
