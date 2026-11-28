"""Section 2.2 of the paper: project selection (n=5, p=2, N=10, Q=2).
Solves model (2) with Gurobi, compares with Table 1, checks by enumeration.

  python src/example_projects.py
"""
import itertools
import os

import numpy as np
import pandas as pd

from tree_model import assign_leaves, solve_model2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n, N, Q, P = 5, 10, 2, 2  # projects, scenarios, depth, projects to select

# ---- data copied from Table 1 of the paper (1-based project numbers) --------
c = np.array([[4, 7, 8, 6, 4], [6, 7, 3, 10, 2], [3, 8, 1, 10, 4], [7, 1, 7, 3, 7],
              [2, 9, 8, 10, 3], [1, 3, 4, 8, 6], [10, 3, 3, 9, 10], [8, 4, 7, 2, 3],
              [10, 4, 2, 10, 5], [8, 9, 5, 6, 1]], dtype=float)
paper_x = {1: (2, 5), 2: (1, 5), 3: (3, 5), 4: (2, 3)}             # x1..x4
paper_cost_of_x = np.array([[11, 8, 12, 15], [9, 8, 5, 10], [12, 7, 5, 9],
                            [8, 14, 14, 8], [12, 5, 11, 17], [9, 7, 10, 7],
                            [13, 20, 13, 6], [7, 11, 10, 11], [9, 15, 7, 6],
                            [10, 9, 6, 14]])
paper_alloc = [2, 3, 3, 1, 2, 4, 4, 1, 4, 3]                        # index of x_k
paper_opt = [(1, 5), (3, 5), (1, 3), (2, 4), (1, 5), (1, 2), (2, 3), (4, 5), (2, 3), (3, 5)]
paper_interp = [0, 0, 1, 4, 0, 3, 0, 2, 0, 0]
paper_rule = [(1, 5.5), (2, 6.0)]  # c2 > 5.5, c3 > 6 (0-based feature index)


def vec(proj):
    v = np.zeros(n)
    v[[i - 1 for i in proj]] = 1
    return v


def add_feasible_set(model, xk):
    model.addConstr(sum(xk) == P)  # X = {x binary : sum x = p}


def cost(j, proj):
    return float(c[j] @ vec(proj))


def main():
    # 0. transcription check: Table 1 cost columns recomputed from c
    for j in range(N):
        for k in range(4):
            assert cost(j, paper_x[k + 1]) == paper_cost_of_x[j, k], (j, k)
    all_sets = list(itertools.combinations(range(1, n + 1), P))
    opt_cost = [min(cost(j, s) for s in all_sets) for j in range(N)]
    for j in range(N):  # Table 1: optimal solution, allocated, interpretability cost
        assert cost(j, paper_opt[j]) == opt_cost[j]
        assert cost(j, paper_x[paper_alloc[j]]) - opt_cost[j] == paper_interp[j]
    paper_obj = np.mean([cost(j, paper_x[paper_alloc[j]]) for j in range(N)])
    print(f"Table 1 transcription OK; paper rule expected cost = {paper_obj}")

    # 1. paper's rule applied to the data reproduces its allocated solutions
    leaf4 = assign_leaves(c, [d for d, _ in paper_rule], [b for _, b in paper_rule])
    # leaf = 2*[c2>5.5] + [c3>6]; (>,>)->x2, (<=,>)->x1, (>,<=)->x3, (<=,<=)->x4
    leaf_to_x = {3: 2, 1: 1, 2: 3, 0: 4}
    assert [leaf_to_x[l] for l in leaf4] == paper_alloc

    # 2. Gurobi: model (2)
    r = solve_model2(c, add_feasible_set, Q)
    xs, ds, bs = r["x"], r["d"], r["b"]
    leaf = assign_leaves(c, ds, bs)
    # 3. checks outside the model
    assert all(row.sum() == P and set(row) <= {0, 1} for row in xs)
    assert (r["a"].argmax(axis=0) == leaf).all() and (r["a"].sum(axis=0) == 1).all()
    alloc_cost = np.array([c[j] @ xs[leaf[j]] for j in range(N)])
    obj_re = alloc_cost.mean()
    assert abs(obj_re - r["obj"]) < 1e-6, (obj_re, r["obj"])
    # enumeration of all depth-2 rules x all solutions per leaf
    cand = [(i, (u + v) / 2) for i in range(n) for u, v in
            zip(np.unique(c[:, i])[:-1], np.unique(c[:, i])[1:])]
    best = 1e18
    for (d0, b0), (d1, b1) in itertools.product(cand, repeat=2):
        lf = assign_leaves(c, [d0, d1], [b0, b1])
        tot = 0.0
        for k in range(4):
            idx = lf == k
            if idx.any():
                tot += min((c[idx] @ vec(s)).sum() for s in all_sets)
        best = min(best, tot / N)
    assert abs(best - r["obj"]) < 1e-6, (best, r["obj"])
    print(f"Gurobi objective {r['obj']:.6f} == recomputed {obj_re:.6f} "
          f"== enumeration {best:.6f}; time {r['runtime']:.2f}s gap {r['gap']}")
    print(f"paper rule value {paper_obj:.6f}")

    # 4. comparison table
    sol = {k: tuple(int(i) + 1 for i in np.where(xs[k] == 1)[0]) for k in range(4)}
    print("Gurobi rule: splits", [(f"c{d + 1}", round(b, 3)) for d, b in zip(ds, bs)],
          "leaf solutions", sol)
    rows = []
    for j in range(N):
        rows.append({
            "scenario": j + 1, **{f"c{i + 1}": int(c[j, i]) for i in range(n)},
            "paper_alloc": f"x{paper_alloc[j]}={paper_x[paper_alloc[j]]}",
            "paper_cost": cost(j, paper_x[paper_alloc[j]]),
            "gurobi_alloc": sol[leaf[j]], "gurobi_cost": alloc_cost[j],
            "optimal_cost": opt_cost[j], "paper_optimal_set": paper_opt[j],
            "paper_interp_cost": paper_interp[j],
            "gurobi_interp_cost": alloc_cost[j] - opt_cost[j]})
    df = pd.DataFrame(rows)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out = os.path.join(ROOT, "results", "table1_comparison.csv")
    df.to_csv(out, index=False)
    print(df.to_string(index=False))
    print(f"sum paper {df.paper_cost.sum()}  sum gurobi {df.gurobi_cost.sum()}  "
          f"sum optimal {df.optimal_cost.sum()}")
    print("saved", out)


if __name__ == "__main__":
    main()
