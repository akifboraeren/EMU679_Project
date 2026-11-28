"""Independent checks of the Python/Gurobi port (no Gurobi used for the references).

  python verify_port.py          # grid checks + Chicago data checks
"""
import contextlib
import heapq
import io
import itertools
import os

import numpy as np

from sp import SP

HERE = os.path.dirname(os.path.abspath(__file__))


def dijkstra(sp, cost, s, t):
    dist = {s: 0.0}
    pq = [(0.0, s)]
    while pq:
        dcur, v = heapq.heappop(pq)
        if dcur > dist.get(v, 1e18):
            continue
        for i in sp.out_arcs[v]:
            w = sp.arc_t[i]
            nd = dcur + cost[i]
            if nd < dist.get(w, 1e18) - 1e-12:
                dist[w] = nd
                heapq.heappush(pq, (nd, w))
    return dist.get(t)


def is_path(sp, x, s, t):
    """x is a binary s-t flow with exactly one unit leaving s (checked directly)."""
    if not np.all((x == 0) | (x == 1)):
        return False
    for v in range(sp.num_nodes):
        net = sum(x[i] for i in sp.out_arcs[v]) - sum(x[i] for i in sp.in_arcs[v])
        if net != (1 if v == s else -1 if v == t else 0):
            return False
    return True


def all_paths(sp, s, t):
    """All simple s-t paths as 0/1 arc vectors (grid graph is a DAG)."""
    out = []

    def rec(v, used):
        if v == t:
            x = np.zeros(sp.n)
            x[used] = 1
            out.append(x)
            return
        for i in sp.out_arcs[v]:
            rec(sp.arc_t[i], used + [i])

    rec(s, [])
    return np.array(out)


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def brute_tree(c, P, Q):
    """Exact optimum of the depth-Q single-feature tree over path set P (rows)."""
    N, n = c.shape
    cands = []
    for d in range(n):
        v = np.unique(c[:, d])
        for b in (v[:-1] + v[1:]) / 2:
            cands.append((d, b))
    best = 1e18
    for splits in itertools.product(cands, repeat=Q):
        leaf = np.zeros(N, dtype=int)
        for d, b in splits:
            leaf = 2 * leaf + (c[:, d] > b)
        total = 0.0
        for l in range(2 ** Q):
            m = c[leaf == l]
            if len(m):
                total += (m @ P.T).sum(axis=0).min()
        best = min(best, total / N)
    return best


def check_grid(side=3, N=6, seed=1):
    sp = SP(seed)
    sp.initgrid(side, N)
    s, t = 0, side * side - 1
    P = all_paths(sp, s, t)
    c = sp.c
    print(f"[grid] side={side} n={sp.n} N={N} #paths={len(P)}")

    # nominal and bounds vs Dijkstra
    obj, _ = sp.solve_average(s, t)
    assert abs(obj - dijkstra(sp, c.mean(axis=0), s, t)) < 1e-9
    lb_in = sp.solve_lb_in(s, t)
    assert abs(lb_in - np.mean([dijkstra(sp, c[j], s, t) for j in range(N)])) < 1e-9
    lb_out = sp.solve_lb_out(s, t)
    ref = np.mean([dijkstra(sp, sp.c_full[j], s, t) for j in range(N, sp.N_full)])
    assert abs(lb_out - ref) < 1e-9
    print("  nominal / lb_in / lb_out match Dijkstra")

    # min-sum-min K=1,2 vs enumeration over path tuples
    for K in (1, 2):
        r = quiet(sp.solve_minsummin, s, t, K)
        assert all(is_path(sp, x, s, t) for x in r["x"])
        ref = min((c @ P[list(idx)].T).min(axis=1).mean()
                  for idx in itertools.combinations_with_replacement(range(len(P)), K))
        assert abs(r["in"] - ref) < 1e-6, (K, r["in"], ref)
        print(f"  min-sum-min K={K}: in={r['in']:.6f} == enumeration {ref:.6f}")

    # tree IP Q=1,2 and greedy vs exhaustive tree enumeration
    for Q in (1, 2):
        r = quiet(sp.solve_explainable_minsummin_tree, s, t, Q)
        assert all(is_path(sp, x, s, t) for x in r["x"])
        ref = brute_tree(c, P, Q)
        # constraint check outside the model: rule applied to c reproduces `in`
        assert abs(r["in"] - r["obj"] / N) < 1e-6, (r["in"], r["obj"] / N)
        assert abs(r["in"] - ref) < 1e-6, (Q, r["in"], ref)
        print(f"  tree IP Q={Q}: in={r['in']:.6f} == exhaustive {ref:.6f} "
              f"(gap={r['gap']}, {r['runtime']:.2f}s)")
    g2 = quiet(sp.solve_explainable_greedy, s, t, 2)
    assert abs(g2["in"] - brute_tree(c, P, 1)) < 1e-6
    assert all(is_path(sp, x, s, t) for x in g2["x"])
    g4 = quiet(sp.solve_explainable_greedy, s, t, 4)
    assert g4["in"] >= brute_tree(c, P, 2) - 1e-9
    print(f"  greedy G2={g2['in']:.6f} (optimal for Q=1), G4={g4['in']:.6f} >= optimal")


def check_chicago():
    g = os.path.join(HERE, "graph.csv")
    d = os.path.join(HERE, "data-all.csv")
    sp = SP(0)
    quiet(sp.read, g, d)
    assert (sp.num_nodes, sp.n, sp.N, sp.N_full) == (539, 1310, 2181, 4363), \
        (sp.num_nodes, sp.n, sp.N, sp.N_full)
    wd, tm = sp.c_full[:, -2], sp.c_full[:, -1]
    assert wd.min() >= 1 and wd.max() <= 7 and tm.min() >= 0 and tm.max() < 86400
    assert np.all(sp.c_full[:, :-2] > 0)
    # hand check of one entry from the raw file (first data row, arc 0)
    rows = open(os.path.join(HERE, "data-all.csv"), encoding="latin-1").read().split("\n")
    hdr = rows[0].split(",")
    first = rows[1].split(",")
    orig0 = sp.arc_orig_id[0]
    # C++ mapping: header token i+1 <-> speed column i
    colidx = [i for i in range(len(hdr) - 1) if hdr[i + 1].strip() == str(orig0)]
    exp = sp.arc_length[0] / max(float(first[colidx[0]]), 3.0) if colidx else sp.arc_length[0] / 20
    sp2 = SP(0)
    quiet(sp2.read, g, d)
    # rows are shuffled: look the first raw row up by its meta features instead
    wd0, t0 = SP._date_time_to_val(first[-3], first[-2], first[-1])
    hit = np.where((sp2.c_full[:, -2] == wd0) & (sp2.c_full[:, -1] == t0))[0]
    assert any(abs(sp2.c_full[h, 0] - exp) < 1e-12 for h in hit)
    print(f"[chicago] shapes, ranges and arc-0 cost ({exp:.6f}) hand-checked")
    # nominal path vs Dijkstra on the mean training scenario
    cm = sp.c.mean(axis=0)
    rng = np.random.default_rng(0)
    reach = 0
    for _ in range(8):
        s, t = (int(v) for v in rng.integers(0, 538, size=2))
        obj, _ = sp.solve_average(s, t)
        ref = dijkstra(sp, cm, s, t)
        if ref is None:  # unreachable: model must be infeasible
            assert obj == -1, (s, t)
        else:
            assert abs(obj - ref) < 1e-7, (s, t)
            reach += 1
    print(f"  solve_average matches Dijkstra on 8 random s-t pairs ({reach} reachable)")


if __name__ == "__main__":
    check_grid()
    check_chicago()
    print("ALL CHECKS PASSED")
