"""Model (2) of Goerigk & Hartisch (2023) with the linearisation (3).

Notation: N scenarios, n dimension, Q tree depth, K = 2^Q leaves,
c[j] scenario c_j, x[k] leaf solution x^k, d[q][i] split variable d_i^q,
b[q] threshold b_q, a[k][j] assignment a_j^k, z[j] cost of scenario j.
All indices are 0-based in the code (leaf k, split q), the paper is 1-based.

Leaf k is reached by the binary digits of k (0-based, Table 2 of the paper):
digit q (q = 0 most significant) is 1 iff scenario value c_j,i(q) > b_q.
So S_q = { k : digit q of k is 1 }; e.g. Q=2: S_0 = {2,3}, S_1 = {1,3}.
"""
import time

import gurobipy as gp
import numpy as np
from gurobipy import GRB


def leaf_sets(Q):
    """S_q for q = 0..Q-1 (0-based leaves)."""
    K = 2 ** Q
    return [[k for k in range(K) if (k >> (Q - 1 - q)) & 1] for q in range(Q)]


def solve_model2(c, add_feasible_set, Q, p=None, big_m=None, eps=1e-3,
                 time_limit=None, threads=1, output=False):
    """Minimise the expected cost F(a) = sum_j p_j z_j over trees of depth Q.

    c                : (N, n) array of scenarios.
    add_feasible_set : function(model, xk) adding x^k in X; xk is a list of n vars.
    p                : scenario probabilities (default 1/N).
    big_m            : upper bound M of constraint (3) (default: max_j sum_i c_ji,
                       valid for nonnegative costs).
    eps              : margin that turns the strict inequality of the split into
                       a non-strict one (same trick as in the authors' code).
    """
    c = np.asarray(c, dtype=float)
    N, n = c.shape
    K = 2 ** Q
    p = np.full(N, 1.0 / N) if p is None else np.asarray(p, dtype=float)
    M = float(c.sum(axis=1).max()) if big_m is None else big_m
    E = float(np.abs(c).max()) + 1  # bound for thresholds and split constraints
    S = leaf_sets(Q)

    m = gp.Model()
    m.Params.OutputFlag = 1 if output else 0
    m.Params.Threads = threads
    if time_limit is not None:
        m.Params.TimeLimit = time_limit

    x = [[m.addVar(vtype=GRB.BINARY, name=f"x_{k}_{i}") for i in range(n)]
         for k in range(K)]
    a = m.addVars(K, N, vtype=GRB.BINARY, name="a")
    d = m.addVars(Q, n, vtype=GRB.BINARY, name="d")
    b = m.addVars(Q, lb=-E, ub=E, name="b")
    z = m.addVars(N, lb=0.0, name="z")

    for k in range(K):
        add_feasible_set(m, x[k])                                   # x^k in X
    for j in range(N):
        m.addConstr(gp.quicksum(a[k, j] for k in range(K)) == 1)    # (2b)
    for q in range(Q):
        m.addConstr(gp.quicksum(d[q, i] for i in range(n)) == 1)    # (2c)
    for q in range(Q):                                              # (2d),(2e)
        for j in range(N):
            y = gp.quicksum(c[j, i] * d[q, i] for i in range(n))
            s = gp.quicksum(a[k, j] for k in S[q])
            m.addConstr(y <= b[q] - eps + (E + 1) * s)
            m.addConstr(b[q] + eps - (E + 1) * (1 - s) <= y)
    for k in range(K):                                              # (3)
        for j in range(N):
            m.addConstr(gp.quicksum(c[j, i] * x[k][i] for i in range(n))
                        <= z[j] + M * (1 - a[k, j]))
    m.setObjective(gp.quicksum(p[j] * z[j] for j in range(N)), GRB.MINIMIZE)

    t0 = time.perf_counter()
    m.optimize()
    runtime = time.perf_counter() - t0
    if m.SolCount == 0:
        raise RuntimeError(f"no solution, status {m.Status}")

    xs = np.array([[round(x[k][i].X) for i in range(n)] for k in range(K)])
    ds = [int(np.argmax([d[q, i].X for i in range(n)])) for q in range(Q)]
    bs = [b[q].X for q in range(Q)]
    return {"x": xs, "d": ds, "b": bs, "obj": m.ObjVal, "runtime": runtime,
            "gap": m.MIPGap, "bound": m.ObjBound, "status": m.Status, "M": M, "eps": eps,
            "a": np.array([[round(a[k, j].X) for j in range(N)] for k in range(K)])}


def assign_leaves(c, d, b):
    """Leaf of every scenario from the rule (d_q, b_q): digit q = [c_j,d_q > b_q]."""
    c = np.asarray(c, dtype=float)
    leaf = np.zeros(len(c), dtype=int)
    for dq, bq in zip(d, b):
        leaf = 2 * leaf + (c[:, dq] > bq)
    return leaf
