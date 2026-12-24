# Exact d-minimal-path enumeration in multistate flow networks

Computational materials for *The d-Minimal-Path Problem in Multistate Flow Networks: A Critical Review of Models, Exact Algorithms, and Computational Evidence* by Majid Forghani-elahabad, Mingjian Zuo and Guanghan Bai.

The programs independently implement published algorithms in Python. Each solver returns explicit boundary vectors. Probability evaluation is outside the timed task. The comparisons describe these implementations and these networks.

## Find the data

- [Networks.csv](Networks.csv) lists the 94 cases, terminals, demands, maximum flows, output counts and corresponding all-demand networks. [Arcs.csv](Arcs.csv) lists arcs in vector order. Join on the case name. Nodes start at zero and arc positions at one. Each directed arc admits every integer capacity from zero to its listed maximum.
- [Fixed demand](fixed_d/) contains the five implementations and summaries for Section 6.4. [All demands](all_demand/) covers Section 6.5, including the three independent sweeps and the separate downward diagnostic.
- [Results](RESULTS.md) links each table and the performance profile to its data. [Provenance](PROVENANCE.md) documents inputs and measurement conventions.
- [benchmark_data.zip](benchmark_data.zip) contains all solver inputs, manifests, raw measurements, validation logs and archived checks. Paths in Networks.csv refer to files after extraction.
- [Corpus](corpus/) contains the 101 records and plotting script for Figures 1–3. The original search and screening audit is in [literature_search](literature_search/).

## Check the published measurements

Download the repository and open a terminal in its root directory. Use Python 3.10 or newer with assertions enabled.

    python -m pip install -r requirements.txt
    python verify_release.py

Verification uses a temporary directory and requires no manual extraction. It checks input and program hashes, job coverage, phase accounting and archived output agreement. It rebuilds the fixed-demand summaries and checks the all-demand rankings and phase shares. The expected diagnostic omissions and five recorded timeouts are described in RESULTS.md.

## Run the algorithms on a new machine

From the root of a fresh copy, extract the inputs and run the short tests first.

    python -m zipfile -e benchmark_data.zip .
    python fixed_d/run_final.py --smoke
    python all_demand/run_final.py --smoke

To repeat the full studies, run these commands separately. Allow several hours.

    python fixed_d/run_final.py
    python all_demand/run_final.py

New measurements go into the results directory of each experiment. The drivers print the location of the resulting archives. They run locally and no upload is required. Use a fresh copy for a separate experiment. Compare output counts and digests across machines. Times will vary.

To regenerate the figures from the supplied records, run these commands in a working copy. They overwrite the corresponding local plots and corpus metadata.

    python corpus/generate_corpus_figures.py
    python fixed_d/plot_fixed.py

## Citation and license

Please cite the review and the repository revision used. See [CITATION.cff](CITATION.cff) and [LICENSE](LICENSE). The topology sources are credited in [sndlib_native](sndlib_native/README.txt).
