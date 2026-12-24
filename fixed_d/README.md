# Fixed-demand benchmark

Use the [root instructions](../README.md) to extract the data before executing run_final.py. The program verifies the worked examples, checks the pivot enumerator and compares five procedures with exhaustive state enumeration on small networks. The validation log is in data/fixed_d_final_v2 after extraction.

The implementation of Wu retains subgraphs admitting a completion and rejects cyclic flows during traversal. Lin skips pairwise comparisons on acyclic networks. Forghani-elahabad and Bonani map full bounded allocations before checking arc capacities. Huang compares within binding groups when every path is covered. Niu reuses the lower-bound flow in disjoint regions.

Use the root verification command to regenerate summaries in a temporary folder. Running verify.py here directly after extraction rewrites local summaries and the performance profile. The published aggregate tables are overall.csv and by_structure.csv. The group published_example contains all five validation cases.
