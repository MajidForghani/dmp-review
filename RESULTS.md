# Results for Sections 6.4 and 6.5

Each case contributes the median of three timing runs per method. First place means the lowest such median on that case. The median and mean below summarize case medians in seconds.

## One demand

[Table 12](fixed_d/overall.csv) · [Table 13](fixed_d/by_structure.csv) · [Individual cases](fixed_d/case_details.csv) · [Figure 4](fixed_d/fixed_d_profile_v2.pdf) · [Profile data](fixed_d/fixed_d_medians.csv)

| Method | First out of 94 | Median | Mean |
|---|---:|---:|---:|
| Lin et al. | 43 | 0.0216 | 0.9024 |
| Forghani-elahabad and Bonani | 38 | 0.0077 | 0.8372 |
| Huang et al. | 2 | 0.0306 | 1.8085 |
| Niu et al. | 7 | 0.0643 | 0.5318 |
| Wu | 4 | 0.4012 | 3.2283 |

All 1,410 timing runs and 470 memory runs completed and matched their reference counts and digests. The four groups comprise 30 cyclic, 30 acyclic, 29 SNDlib-derived and five validation cases. Wu led on three acyclic cases and one validation case. Lin led on 17 of the 20 cases with winning times below one millisecond.

## Every positive feasible demand

[Table 14](all_demand/primary_summary.csv) · [Per-network results](all_demand/case_summary.csv) · [Repeated calls](all_demand/repeated_by_demand.csv) · [Diagnostic](all_demand/diagnostic_only.csv)

| Method | First out of 37 | Median | Mean |
|---|---:|---:|---:|
| Bai et al. | 20 | 0.0671 | 0.6921 |
| Yeh | 10 | 0.0719 | 1.3991 |
| Repeated Lin et al. | 7 | 0.2298 | 6.5229 |
| Repeated Forghani-elahabad and Bonani | 0 | 0.6294 | 37.6058 |
| Repeated Niu et al. | 0 | 0.5233 | 4.9451 |

The sweeps represent the most first places, lowest median and lowest mean and maximum, respectively, at fixed demand. All five ranked procedures agreed across all 253 network–demand pairs in 555 timed runs. Repeated Lin led on seven of ten random DAGs. The two shortest median times differed by less than one millisecond on 11 networks.

The literal Yeh–Zuo recurrence missed valid vectors on 24 of 36 completed networks and is excluded from rankings. On the eight-node DAG with seed 22 its three timing runs and one memory run timed out. The memory run for repeated Forghani-elahabad and Bonani also timed out there, leaving 36 observed peaks for that method. No replacement times were assigned.

## Table 15

[One demand](fixed_d/phase_percentages.csv) · [All demands](all_demand/phase_percentages.csv)

All columns after the method identifier are percentages. For each case, divide each median phase time by the median total, then take the median of that ratio across cases. The columns need not sum to 100%. Other_pct measures elapsed work outside the six timers. The diagnostic row covers 36 networks.
