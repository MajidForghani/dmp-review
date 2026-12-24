"""Exercise intermediate published counts, independent pivot and oracle checks."""
from itertools import product
from dmpbench.algorithms import (ALGORITHMS, _fb_pivot_flows, _map_path_flow,
                                _bfs_edge_order, _binding_groups, _path_caps)
from dmpbench.fixtures import LIN_EX1, WU_FIG2, NIU_FIG1, HUANG_FIG3, WU_FIG2_D3
from dmpbench.model import Network, enumerate_simple_paths
from dmpbench.oracle import exhaustive_oracle
from dmpbench.generators import random_directed_network, demand_levels
from validate import main as validate_all


def assert_counts(method, net, d, **expected):
    r = ALGORITHMS[method](net, d)
    for k, v in expected.items():
        assert r.counters.get(k, 0) == v, (method, net.name, d, k, r.counters.get(k), v)
    print(f"{method} / {net.name} / d={d}: {expected} exact match")
    return r


def main():
    validate_all()
    assert_counts("lin_1995", LIN_EX1, 2, raw_path_flows=4, output_count=4,
                  acyclic_verification_skipped=1)
    lin = assert_counts("lin_1995", WU_FIG2, 3, raw_path_flows=4,
                        distinct_candidates=4, minimality_rejections=1, output_count=3)
    assert set(lin.vectors) == WU_FIG2_D3
    # FB Fig. 2 (physical bidirectional middle link, shared arc index).
    # Validate Algorithm 1 at the paper's MP-system level, not by silently
    # replacing the shared arc with independent directed copies.
    paths = [(0,3),(0,2,4),(1,2,3),(1,4)]
    caps = (2,1,1,1)
    L, M = (2,0,0,1,1), (3,1,1,2,2)
    got = []
    for f in _fb_pivot_flows(caps, 3):
        x = _map_path_flow(paths, f, 5)
        if all(l<=z<=u for l,z,u in zip(L,x,M)):
            got.append((f,x))
    assert got == [((1,1,0,1),(2,1,1,1,2)),
                   ((2,0,0,1),(2,1,0,2,1)),
                   ((2,1,0,0),(3,0,1,2,1))]
    print("Forghani--Bonani Example 1: exact three candidate vectors and FFVs, in published order")
    # Test a directed analogue of the paper, with reverse central arc
    # omitted (none of the published feasible solutions uses it).
    fb = Network.from_tuples(4, [(0,1,3),(0,2,1),(1,2,1),(1,3,2),(2,3,2)],0,3,"fb_fig2_directed_analogue")
    r = assert_counts("forghani_bonani_2017",fb,3,output_count=3,raw_candidates=3)
    assert set(r.vectors)=={x for _,x in got}==set(exhaustive_oracle(fb,3))
    # Exact bound-composition sequence for many small capacity arrays.
    trials = 0
    for h in range(1,6):
        for caps in product(range(3),repeat=h):
            for d in range(sum(caps)+2):
                expect=[f for f in product(*(range(c+1) for c in caps)) if sum(f)==d]
                assert list(_fb_pivot_flows(caps,d))==expect
                trials+=1
    print(f"FB pivot: {trials} exhaustive composition tests passed")
    h = assert_counts("huang_2020",HUANG_FIG3,4,binding_groups=2,
                      binding_flow_vectors=2,raw_path_flows=13,output_count=6,
                      beta_complete=1)
    assert_counts("niu_2020",NIU_FIG1,3,initial_boxes=6,output_count=4,
                  duplicate_candidates_removed=0,boxes_examined=8)
    assert_counts("wu_2025",WU_FIG2,3,dd_nodes=12,dd_arcs=14,d_flow_candidates=4,
                  cycle_rejections=1,output_count=3)
    fig5=Network.from_tuples(8,[(u,v,7) for u,v in [(0,1),(0,2),(1,2),(1,4),(1,3),
                        (2,4),(4,3),(4,5),(4,6),(3,5),(5,6),(5,7),(6,7)]],0,7,"wu_fig5")
    assert _bfs_edge_order(fig5)==list(range(13))
    for d,hits,nodes,arcs,count in [(6,111,170,280,8442),(7,147,210,356,17382),
      (8,144,215,358,17752),(9,138,214,351,15323),(10,129,207,335,11328),
      (11,117,194,310,7057),(12,102,175,276,3516),(13,84,150,233,1232)]:
        assert_counts("wu_2025",fig5,d,dd_valid_hits=hits,dd_nodes=nodes,dd_arcs=arcs,output_count=count)
    # Additional independently generated networks: check exact vectors.
    count = 0
    for acyclic in (True,False):
        for seed in range(40,60):
            net=random_directed_network(5,7 if acyclic else 8,1,2,seed,acyclic)
            for d in demand_levels(net,(0.25,0.5,0.75)):
                expected=set(exhaustive_oracle(net,d))
                for name, fn in ALGORITHMS.items():
                    result=fn(net,d)
                    assert set(result.vectors)==expected,(name,seed,acyclic,d)
                count+=1
    print(f"Additional 40 random networks, {count} demand cases: all five agree with oracle")
    print("ALL FIDELITY VALIDATIONS PASSED")


if __name__=="__main__":
    main()
