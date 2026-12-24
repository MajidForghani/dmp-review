#!/usr/bin/env python3
"""Reproduce the descriptive corpus figures used in the review.

The script parses the accompanying BibTeX file. Controlled terms are assigned
from title phrases using the transparent rules below; consequently the maps
describe this review corpus, not a database-wide bibliometric search.
"""
from pathlib import Path
import csv, re
from collections import Counter
import itertools
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
BIB = (ROOT / "references_d-MP_review_revised.bib").read_text(encoding="utf-8")

def field(block, name):
    m = re.search(rf"\b{name}\s*=\s*[{{\"](.*?)[}}\"]\s*,?\s*$", block,
                  flags=re.I | re.M)
    return re.sub(r"[{}]", "", m.group(1)).strip() if m else ""

records = []
CONTEXT_ONLY_KEYS = {
    "DolanMore2002",          # performance profile methodology
    "HaoYehTan2021Rework",   # contextual manufacturing model
    "OrlowskiEtAl2010SNDlib", # benchmark-library documentation
    "Xu26052026",             # contextual supplier-selection application
}
for m in re.finditer(r"@(article|inproceedings|incollection)\s*\{([^,]+),(.*?)(?=\n@|\Z)", BIB, re.S | re.I):
    key, block = m.group(2).strip(), m.group(3)
    if key in CONTEXT_ONLY_KEYS:
        continue
    title, year = field(block, "title"), field(block, "year")
    if not year.isdigit():
        continue
    records.append({"key": key, "year": int(year), "title": title, "author": field(block, "author")})

RULES = {
    "path-flow generation": r"d-mp|d-minimal|lower boundary|minimal capacity|minimal path",
    "verification": r"verify|verification|minimality",
    "duplicate control": r"duplicate|without duplic|binding|merge",
    "all-level enumeration": r"all[- ]level|all possible d|all demand|simultaneous",
    "direct state space": r"direct method|state[- ]space|state space|binary-addition|bat",
    "circulation/decomposition": r"circulation|decomposition|grouping",
    "parallel/vectorized": r"parallel|vectorization",
    "generalized boundaries": r"multiple source|multiple sink|multiple demand|multi-commodity|node|budget|cost|time|distance|spoilage|deterioration|loss|emission|supply chain|transport|distribution|railway|freight|shop",
    "dynamic updating": r"resilience|configuration|dynamic",
    "probability evaluation": r"reliability|expected capacity|sum-of-disjoint|probability",
}

def terms_for(title):
    s = title.lower()
    out = [term for term, pattern in RULES.items() if re.search(pattern, s)]
    return out or ["probability evaluation"]

for r in records:
    r["terms"] = terms_for(r["title"])

with (ROOT / "corpus_metadata.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["bibkey", "year", "title", "controlled_terms"])
    for r in sorted(records, key=lambda x: (x["year"], x["key"])):
        w.writerow([r["key"], r["year"], r["title"], "; ".join(r["terms"])])

years = Counter(r["year"] for r in records)
lo, hi = min(years), max(years)
xs = list(range(lo, hi + 1))
fig, ax = plt.subplots(figsize=(10.4, 3.6))
ax.bar(xs, [years[x] for x in xs], color="#386890", width=.82)
ax.set(xlabel="Publication year", ylabel="Records in review corpus")
ax.spines[["top", "right"]].set_visible(False)
ax.set_xticks(xs[::2]); ax.tick_params(axis="x", rotation=45)
fig.tight_layout(); fig.savefig(ROOT / "annual_publications.pdf", bbox_inches="tight")
fig.savefig(ROOT / "annual_publications.png", dpi=220, bbox_inches="tight"); plt.close(fig)

node_count = Counter(); node_years = {}
edge_count = Counter()
for r in records:
    for t in r["terms"]:
        node_count[t] += 1; node_years.setdefault(t, []).append(r["year"])
    for a, b in itertools.combinations(sorted(set(r["terms"])), 2):
        edge_count[(a, b)] += 1
nodes = sorted(node_count, key=node_count.get, reverse=True)
angles = np.linspace(0, 2 * np.pi, len(nodes), endpoint=False)
pos = {n: (np.cos(a), np.sin(a)) for n, a in zip(nodes, angles)}
edges = [(a, b, w) for (a, b), w in edge_count.items() if w >= 2]
fig, axes = plt.subplots(2, 1, figsize=(9.2, 11.6))
for ax, overlay in zip(axes, [False, True]):
    for a, b, w in edges:
        ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]],
                color="#52606d", alpha=.22, lw=.4 + .38 * w, zorder=1)
    sizes = [120 + 30 * node_count[n] for n in nodes]
    if overlay:
        colors = [np.mean(node_years[n]) for n in nodes]
        dots = ax.scatter([pos[n][0] for n in nodes], [pos[n][1] for n in nodes],
                          s=sizes, c=colors, cmap="viridis", edgecolors="white", linewidths=.7, zorder=2)
        fig.colorbar(dots, ax=ax, orientation="horizontal", fraction=.055, pad=.09, aspect=32, label="Mean publication year")
        ax.set_title("Time overlay")
    else:
        ax.scatter([pos[n][0] for n in nodes], [pos[n][1] for n in nodes],
                   s=sizes, c="#4d87ad", edgecolors="white", linewidths=.7, zorder=2)
        ax.set_title("Controlled-term co-occurrence")
    for n in nodes:
        ax.text(pos[n][0], pos[n][1], n, ha="center", va="center", fontsize=11, fontweight="medium", zorder=3,bbox=dict(facecolor="white",alpha=.83,edgecolor="none",pad=1.7))
    ax.set_xlim(-1.32,1.32); ax.set_ylim(-1.12,1.12); ax.axis("off")
fig.tight_layout(); fig.savefig(ROOT / "keyword_maps.pdf", bbox_inches="tight")
fig.savefig(ROOT / "keyword_maps.png", dpi=220, bbox_inches="tight"); plt.close(fig)

boundary = ["fixed demand", "all levels", "generalized", "dynamic/direct context"]
mechanism = ["MP-flow", "duplicate/merge", "direct state", "circulation/decomp.", "parallel/vector"]
M = np.zeros((len(boundary), len(mechanism)), dtype=int)
for r in records:
    s = (r["title"] + " " + " ".join(r["terms"])).lower()
    bi = 1 if "all-level" in s or "all demand" in s or "all possible d" in s else 2 if "generalized boundaries" in s else 3 if "dynamic updating" in s or "direct state space" in s else 0
    mis = []
    if "path-flow" in s or "minimal path" in s or "d-mp" in s: mis.append(0)
    if "duplicate" in s or "merge" in s or "binding" in s: mis.append(1)
    if "direct state" in s or "state space" in s or "bat" in s: mis.append(2)
    if "circulation" in s or "decomposition" in s: mis.append(3)
    if "parallel" in s or "vectorized" in s or "vectorization" in s: mis.append(4)
    for mi in set(mis or [0]): M[bi, mi] += 1
fig, ax = plt.subplots(figsize=(8.6, 4.2))
im = ax.imshow(M, cmap="Blues")
ax.set_xticks(range(len(mechanism)), mechanism, rotation=25, ha="right")
ax.set_yticks(range(len(boundary)), boundary)
for i in range(M.shape[0]):
    for j in range(M.shape[1]): ax.text(j, i, str(M[i, j]), ha="center", va="center", color="black")
ax.set(xlabel="Primary enumeration mechanism", ylabel="Boundary problem")
fig.colorbar(im, ax=ax, fraction=.035, pad=.03, label="Corpus records (multi-label)")
fig.tight_layout(); fig.savefig(ROOT / "taxonomy_matrix.pdf", bbox_inches="tight")
fig.savefig(ROOT / "taxonomy_matrix.png", dpi=220, bbox_inches="tight"); plt.close(fig)

print(f"Wrote metadata and figures for {len(records)} BibTeX records.")
