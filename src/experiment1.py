"""Experiment 1 (Section 5.1): 5x5 grid shortest path, IP2, IP4, G2, G4.

Examples:
  python src/experiment1.py --Ns 5 10 15 20 --reps 2 --out results/exp1_trial   # trial
  python src/experiment1.py --Ns 5 10 15 20 --reps 10 --out results/exp1        # full
Rerunning the same command resumes: finished (N, rep) tasks are skipped.

Performance of a rule in scenario w:  1 - (f(w)-f_opt(w)) / (f_nom(w)-f_opt(w)),
averaged over scenarios.  Scenarios with f_nom = f_opt (0/0) are excluded and
counted (columns n_excl_*).  Instance seed = 1000*N + rep.
"""
import argparse
import contextlib
import io
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "goerigk_repo_py"))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sp import SP                                    # noqa: E402
from tree_model import assign_leaves, solve_model2   # noqa: E402

SIDE, N_TEST = 5, 1000
METHODS = ["G2", "G4", "IP2", "IP4"]


def is_path(sp, x, s, t):
    if not np.all((x == 0) | (x == 1)):
        return False
    for v in range(sp.num_nodes):
        net = sum(x[i] for i in sp.out_arcs[v]) - sum(x[i] for i in sp.in_arcs[v])
        if net != (1 if v == s else -1 if v == t else 0):
            return False
    return True


def performance(f, f_nom, f_opt):
    den = f_nom - f_opt
    ok = den > 1e-9
    return float(np.mean(1 - (f[ok] - f_opt[ok]) / den[ok])), int((~ok).sum())


def midpoint_thresholds(c, d, b):
    """Move each threshold to the middle of the gap between training values."""
    b = list(b)
    for q, dq in enumerate(d):
        v = np.unique(c[:, dq])
        for j in range(len(v) - 1):
            if v[j] < b[q] < v[j + 1]:
                b[q] = (v[j] + v[j + 1]) / 2
                break
    return b


def run_task(args):
    N, rep, time_limit = args
    seed = 1000 * N + rep
    sp = SP(seed)
    sp.initgrid(SIDE, N)
    s, t = 0, SIDE * SIDE - 1
    c, c_test = sp.c, sp.c_full[N:]
    assert len(c_test) == N_TEST
    ps = SP._PathSolver(sp, s, t)
    f_opt = np.array([ps.solve(cj)[1] for cj in c])
    f_opt_test = np.array([ps.solve(cj)[1] for cj in c_test])
    x_nom, _ = ps.solve(c.mean(axis=0))
    f_nom, f_nom_test = c @ x_nom, c_test @ x_nom

    def feasible_set(model, xk):
        for v in range(sp.num_nodes):
            expr = sum(xk[i] for i in sp.out_arcs[v]) - sum(xk[i] for i in sp.in_arcs[v])
            model.addConstr(expr == (1 if v == s else -1 if v == t else 0))

    rows = []
    for method in METHODS:
        row = {"N": N, "rep": rep, "seed": seed, "method": method,
               "time_limit": time_limit, "gap": np.nan, "bound": np.nan, "status": ""}
        try:
            Q = 1 if method.endswith("2") else 2
            if method[0] == "G":
                t0 = time.perf_counter()
                with contextlib.redirect_stdout(io.StringIO()):
                    r = sp.solve_explainable_greedy(s, t, 2 ** Q)
                row["time"] = time.perf_counter() - t0
                xs = r["x"]
                d = [dd for dd, _ in r["splits"]]
                b = [bb for _, bb in r["splits"]]
                row["status"] = "greedy"
            else:
                r = solve_model2(c, feasible_set, Q, time_limit=time_limit)
                row.update(time=r["runtime"], gap=r["gap"], bound=r["bound"],
                           status=r["status"])
                xs, d = r["x"], r["d"]
                leaf_a = r["a"].argmax(axis=0)
                assert (assign_leaves(c, d, r["b"]) == leaf_a).all()  # rule == model
                b = midpoint_thresholds(c, d, r["b"])
            assert all(is_path(sp, x, s, t) for x in xs)
            leaf, leaf_t = assign_leaves(c, d, b), assign_leaves(c_test, d, b)
            f = np.einsum("ji,ji->j", c, xs[leaf])
            f_t = np.einsum("ji,ji->j", c_test, xs[leaf_t])
            if method[0] == "G":
                assert abs(f.mean() - r["in"]) < 1e-6 and abs(f_t.mean() - r["out"]) < 1e-6
            else:
                assert f.mean() <= r["obj"] + 1e-5 * max(1.0, abs(r["obj"]))  # z_j >= cost of assigned leaf (Gurobi tolerances)
            row["perf_train"], row["n_excl_train"] = performance(f, f_nom, f_opt)
            row["perf_test"], row["n_excl_test"] = performance(f_t, f_nom_test, f_opt_test)
            row.update(obj_train=f.mean(), obj_test=f_t.mean(),
                       nominal_train=f_nom.mean(), nominal_test=f_nom_test.mean(),
                       d=str(d), b=str([round(v, 6) for v in b]))
        except Exception as e:  # keep the experiment going, record the failure
            row["status"] = f"FAILED: {e}"
        rows.append(row)
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--Ns", type=int, nargs="+", default=[5, 10, 15, 20])
    p.add_argument("--reps", type=int, default=10)
    p.add_argument("--time-limit", type=float, default=300.0)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--out", default=os.path.join(ROOT, "results", "exp1"))
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "raw.csv")
    done = set()
    if os.path.exists(path):
        old = pd.read_csv(path)
        done = {(int(n), int(r)) for (n, r), g in old.groupby(["N", "rep"])
                if len(g) == len(METHODS)}
    tasks = [(N, rep, a.time_limit) for N in sorted(a.Ns, reverse=True)
             for rep in range(a.reps) if (N, rep) not in done]
    print(f"{len(tasks)} tasks, {len(done)} already done, workers={a.workers}", flush=True)
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        for k, rows in enumerate(pool.imap_unordered(run_task, tasks), 1):
            pd.DataFrame(rows).to_csv(path, mode="a", index=False,
                                      header=not os.path.exists(path))
            print(f"[{k}/{len(tasks)}] N={rows[0]['N']} rep={rows[0]['rep']} "
                  f"elapsed {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
