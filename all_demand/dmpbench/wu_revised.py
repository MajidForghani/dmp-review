"""Wu (2025), valid-subgraph decomposition and DFS (Tables 3--5, Figs 1--4).

A separately named reimplementation, not a change to the archived comparator.
The original network order, integer-flow transitions, cycle check and canonical
output routine are shared. Completed valid subgraphs alone are memoized.
"""
from __future__ import annotations

from time import perf_counter
from .algorithms import AlgorithmResult, Clock, _bfs_edge_order, _materialize_output
from .model import Network, has_directed_cycle


def wu_2025_revised(net: Network, demand: int, max_paths: int | None = None) -> AlgorithmResult:
    del max_paths
    c = Clock()
    ctr: dict[str, int | float | str] = {}
    order = c.run("pre", _bfs_edge_order, net)
    m = len(order)
    last = [-1] * net.n
    for level, ei in enumerate(order):
        e = net.edges[ei]
        last[e.u] = last[e.v] = level
    start = [0] * net.n
    start[net.source] = demand
    target = [0] * net.n
    target[int(net.sink)] = demand
    expected = tuple(target)

    # Each level determines the remaining edges and boundary vertex set.
    # A full tuple of balances represents the same state, with entries for
    # forgotten vertices fixed to their terminal values. No negative caching.
    memo: list[dict[tuple[int, ...], int]] = [{} for _ in range(m + 1)]
    dag: list[list[tuple[int, int]]] = []
    hits = calls = invalid = 0

    def build(level: int, state: tuple[int, ...]) -> int | None:
        nonlocal hits, calls, invalid
        calls += 1
        found = memo[level].get(state)
        if found is not None:
            hits += 1
            return found
        if level == m:
            if state != expected:
                invalid += 1
                return None
            node = len(dag)
            dag.append([])
            memo[level][state] = node
            return node

        e = net.edges[order[level]]
        # The branched edge rule: the last remaining incident edge of its
        # tail must carry that tail's remaining balance. Otherwise try every
        # permitted integer state. Stack-equivalent descending visitation.
        values = (state[e.u],) if last[e.u] == level else range(e.capacity, -1, -1)
        children = []
        for z in values:
            if not 0 <= z <= e.capacity:
                continue
            b = list(state)
            b[e.u] -= z
            b[e.v] += z
            if any(last[v] == level and b[v] != target[v] for v in (e.u, e.v)):
                continue
            child = build(level + 1, tuple(b))
            if child is not None:
                children.append((child, z))
        # AbsorbNode: add links to valid children; store a subgraph in
        # the per-layer hash table iff it has a valid completion.
        if not children:
            invalid += 1
            return None
        node = len(dag)
        dag.append(children)
        memo[level][state] = node
        return node

    def decompose():
        root = build(0, tuple(start))
        ctr.update(dd_nodes=len(dag), dd_arcs=sum(map(len, dag)),
                   dd_peak_width=max((len(x) for x in memo[1:]), default=0),
                   dd_valid_hits=hits, dd_state_calls=calls,
                   dd_invalid_subproblems=invalid)
        # Wu needs the decomposition graph, not its state lookup tables,
        # during extraction (the paper discusses releasing this storage).
        memo.clear()
        return root

    root = c.run("search", decompose)

    # DFS of the valid graph: an assignment has a unique root-to-terminal
    # path, hence no candidate deduplication pass is required. Preserve all
    # candidates for the count, but store only accepted d-MP vectors.
    vectors: list[tuple[int, ...]] = []
    current = [0] * m
    candidates = rejected = 0

    def dfs(level: int, node: int):
        nonlocal candidates, rejected
        if level == m:
            x = tuple(current)
            candidates += 1
            start_verify = perf_counter()
            cyclic = has_directed_cycle(net, x)
            c.t["verify"] += perf_counter() - start_verify
            if cyclic:
                rejected += 1
            else:
                vectors.append(x)
            return
        for child, z in dag[node]:
            current[order[level]] = z
            dfs(level + 1, child)

    if root is not None:
        c.run("map", dfs, 0, root)
        # Exclude nested verification time from map to avoid double counting.
        c.t["map"] -= c.t["verify"]
    ctr.update(d_flow_candidates=candidates, cycle_rejections=rejected)
    digest, nbytes = c.run("output", _materialize_output, vectors)
    ctr.update(output_digest_timed=digest, output_bytes=nbytes)
    return AlgorithmResult("wu_2025", vectors, c.t, ctr).finalize()
