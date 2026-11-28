"""Python/Gurobi port of the C++/CPLEX code of Goerigk & Hartisch (sp.cpp, sp.h).

Notation (paper):  N training scenarios, n dimension (= number of arcs),
Q tree depth, K = 2^Q leaves, c_j scenario, x^k leaf solution, d_i^q split
variable, b_q threshold, a_j^k assignment.  The C++ names map as follows:
  C++ m -> n,  C++ n -> num_nodes,  C++ k/fullk -> N/N_full,
  C++ raw/fullraw -> c/c_full,  C++ H -> K (min-sum-min) or Q (tree).
"""
import math
import re
import time

import gurobipy as gp
import numpy as np
from gurobipy import GRB

INF_COST = 999999.0  # same sentinel as the C++ code


def _atoi(s):
    """C atoi: leading integer, 0 if none."""
    m = re.match(r"\s*[-+]?\d+", s)
    return int(m.group()) if m else 0


class SP:
    # Parameters that are `const int` in sp.h
    MIGNORE = 0  # number of trailing arcs excluded from objectives
    BIGNORE = 0  # percentage of split candidates the greedy skips

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.timelimit = -1.0
        self.last = {}  # info of last Gurobi solve: runtime, gap, status
        # graph
        self.num_nodes = 0
        self.n = 0
        self.arc_s = []
        self.arc_t = []
        self.arc_orig_id = []
        self.arc_length = []
        self.in_arcs = []
        self.out_arcs = []
        # scenarios
        self.N = 0
        self.N_full = 0
        self.c = None
        self.c_full = None

    # ------------------------------------------------------------------ aux
    def set_timelimit(self, tl):
        self.timelimit = tl

    def get_N(self):
        return self.N

    def get_N_full(self):
        return self.N_full

    def get_num_nodes(self):
        return self.num_nodes

    def _build_adjacency(self):
        self.in_arcs = [[] for _ in range(self.num_nodes)]
        self.out_arcs = [[] for _ in range(self.num_nodes)]
        for i in range(self.n):
            self.out_arcs[self.arc_s[i]].append(i)
            self.in_arcs[self.arc_t[i]].append(i)

    def _new_model(self):
        model = gp.Model()
        model.Params.OutputFlag = 0
        model.Params.Threads = 1
        return model

    def _add_path_constraints(self, model, x, s, t):
        """Flow conservation: out - in = 1 at s, -1 at t, 0 elsewhere.
        x is a gurobi tupledict indexed by arc."""
        for v in range(self.num_nodes):
            expr = gp.quicksum(x[i] for i in self.out_arcs[v]) - gp.quicksum(
                x[i] for i in self.in_arcs[v])
            rhs = 1 if v == s else (-1 if v == t else 0)
            model.addConstr(expr == rhs)

    def _apply_timelimit(self, model):
        if self.timelimit > -0.5:
            model.Params.TimeLimit = self.timelimit

    def _record(self, model, t0):
        gap = model.MIPGap if model.IsMIP and model.SolCount > 0 else None
        self.last = {"runtime": time.perf_counter() - t0, "status": model.Status,
                     "gap": gap, "sol_count": model.SolCount}

    # --------------------------------------------- nominal shortest path
    class _PathSolver:
        """Shortest path model built once; only the objective is replaced.
        (C++ rebuilds the model for every nominal problem; results are the same.)"""

        def __init__(self, sp, s, t):
            self.sp = sp
            self.model = sp._new_model()
            self.x = self.model.addVars(sp.n, vtype=GRB.BINARY)
            sp._add_path_constraints(self.model, self.x, s, t)
            self.model.update()

        def solve(self, cost):
            n = self.sp.n
            self.model.setObjective(
                gp.quicksum(cost[i] * self.x[i] for i in range(n - self.sp.MIGNORE)),
                GRB.MINIMIZE)
            self.model.optimize()
            if self.model.SolCount == 0:
                return None, None
            xv = np.zeros(n)
            for i in range(n - self.sp.MIGNORE):
                if self.x[i].X > 0.5:
                    xv[i] = 1
            return xv, self.model.ObjVal

    def solve_average(self, s, t):
        """Shortest path w.r.t. the mean training scenario.
        Returns (objective, number of arcs); (-1,-1) if infeasible."""
        ps = SP._PathSolver(self, s, t)
        xv, obj = ps.solve(self.c.mean(axis=0))
        if xv is None:
            return -1, -1
        return obj, int(xv[:self.n - self.MIGNORE].sum())

    def solve_lb_in(self, s, t):
        """Mean over training scenarios of the per-scenario optimum."""
        ps = SP._PathSolver(self, s, t)
        total = 0.0
        for j in range(self.N):
            _, obj = ps.solve(self.c[j])
            total += obj / self.N
        return total

    def solve_lb_out(self, s, t):
        """Mean over test scenarios of the per-scenario optimum."""
        ps = SP._PathSolver(self, s, t)
        total = 0.0
        for j in range(self.N, self.N_full):
            _, obj = ps.solve(self.c_full[j])
            total += obj / (self.N_full - self.N)
        return total

    # ------------------------------------------------- min-sum-min (no tree)
    def solve_minsummin(self, s, t, K):
        """K solutions, each scenario takes its best one (no decision tree)."""
        c, n, N = self.c, self.n, self.N
        bigM = float(c.sum(axis=1).max())

        model = self._new_model()
        x = model.addVars(K, n, vtype=GRB.BINARY)
        a = model.addVars(K, N, vtype=GRB.BINARY)
        z = model.addVars(N, lb=0.0, vtype=GRB.CONTINUOUS)
        for k in range(K):
            xk = {i: x[k, i] for i in range(n)}
            self._add_path_constraints(model, xk, s, t)
        for k in range(K):
            for j in range(N):
                model.addConstr(
                    gp.quicksum(c[j, i] * x[k, i] for i in range(n))
                    <= z[j] + bigM * (1 - a[k, j]))
        for j in range(N):
            model.addConstr(gp.quicksum(a[k, j] for k in range(K)) == 1)
        model.setObjective(z.sum(), GRB.MINIMIZE)
        self._apply_timelimit(model)

        t0 = time.perf_counter()
        model.optimize()
        self._record(model, t0)
        if model.SolCount == 0:
            raise RuntimeError("min-sum-min: no feasible solution found")

        xs = np.array([[round(x[k, i].X) for i in range(n)] for k in range(K)],
                      dtype=float)
        avperf = self._minleaf_average(self.c, xs, bigM)
        outavperf = self._minleaf_average(self.c_full[self.N:], xs, bigM)
        print(f"msm;{K};vals;{avperf};{outavperf}")
        return {"K": K, "x": xs, "in": avperf, "out": outavperf, **self.last}

    @staticmethod
    def _minleaf_average(scen, xs, init=INF_COST):
        """Mean over scenarios of min_k c_j . x^k (the min-sum-min value)."""
        vals = scen @ xs.T
        return float(np.minimum(vals.min(axis=1), init).mean())

    # ------------------------------------------------------------- greedy
    def solve_explainable_greedy(self, s, t, K):
        """Greedy decision tree with K = 2 or 4 leaves."""
        if K == 2:
            return self._greedy(s, t, 1)
        if K == 4:
            return self._greedy(s, t, 2)
        print("Choice of K not implemented.")

    def _split_candidates(self, d):
        """Midpoints between consecutive distinct training values of arc d."""
        vals = np.unique(self.c[:, d])
        if len(vals) == 1:
            return []
        return list((vals[:-1] + vals[1:]) / 2)

    def _greedy(self, s, t, Q):
        """Level-wise greedy (greedy2: Q=1, greedy4: Q=2).  At every level the
        split (d, b) minimising the in-sample average value is chosen; the
        earlier levels stay fixed.  A leaf index is 2*parent + [c_d > b]."""
        c, c_full, n, N = self.c, self.c_full, self.n, self.N
        ps = SP._PathSolver(self, s, t)
        splits = []
        train_leaf = np.zeros(N, dtype=int)
        test_leaf = np.zeros(self.N_full - N, dtype=int)
        c_test = c_full[N:]

        for q in range(Q):
            K = 2 ** (q + 1)
            best = {"in": INF_COST, "out": INF_COST}
            for d in range(n):
                for b in self._split_candidates(d):
                    if (d < n - self.MIGNORE and self.BIGNORE > 0
                            and self.rng.integers(0, 100) < self.BIGNORE):
                        continue
                    leaf = 2 * train_leaf + (c[:, d] > b)
                    avcost = np.zeros((K, n))
                    exists = np.zeros(K, dtype=bool)
                    for l in range(K):
                        mask = leaf == l
                        exists[l] = mask.any()
                        avcost[l] = c[mask].sum(axis=0)
                    for l in range(K):
                        if not exists[l]:  # take overall scenario sum
                            avcost[l] = c.sum(axis=0)
                    xs = np.zeros((K, n))
                    for l in range(K):
                        xs[l], _ = ps.solve(avcost[l])
                    cur_in = float(np.einsum("ji,ji->", c, xs[leaf])) / N
                    if cur_in < best["in"]:
                        leaf_t = 2 * test_leaf + (c_test[:, d] > b)
                        best = {"in": cur_in, "d": d, "b": b, "x": xs,
                                "out": float(np.einsum("ji,ji->", c_test, xs[leaf_t]))
                                / len(c_test)}
            if "d" not in best:
                raise RuntimeError("greedy: no split candidate available")
            splits.append((best["d"], best["b"]))
            train_leaf = 2 * train_leaf + (c[:, best["d"]] > best["b"])
            test_leaf = 2 * test_leaf + (c_test[:, best["d"]] > best["b"])
            print(f"g{2 ** Q}d{q + 1};{best['d']};{best['b']}")

        xs = best["x"]
        inmm = self._minleaf_average(c, xs)
        outmm = self._minleaf_average(c_test, xs)
        print(f"ex;{K};vals;{best['in']};{best['out']};{inmm};{outmm}")
        return {"K": K, "splits": splits, "x": xs, "in": best["in"],
                "out": best["out"], "in_minsummin": inmm, "out_minsummin": outmm}

    # --------------------------------------------- explainable IP (model (2))
    def solve_explainable_minsummin_tree(self, s, t, Q):
        """Mixed-integer program for a depth-Q single-feature tree.
        Leaf l is reached by bits: split q is "above" iff bit (Q-1-q) of l is
        set (the C++ code uses a mirrored labelling for Q=1; equivalent)."""
        c, c_full, n, N = self.c, self.c_full, self.n, self.N
        K = 2 ** Q
        S = [[l for l in range(K) if (l >> (Q - 1 - q)) & 1] for q in range(Q)]
        EPS = 0.001

        bigM = float(c.sum(axis=1).max())
        bigE = float(c.max()) + 1

        model = self._new_model()
        x = model.addVars(K, n, vtype=GRB.BINARY)
        a = model.addVars(K, N, vtype=GRB.BINARY)
        b = model.addVars(Q, lb=-bigE, ub=bigE, vtype=GRB.CONTINUOUS)
        d = model.addVars(Q, n, vtype=GRB.BINARY)
        z = model.addVars(N, lb=0.0, vtype=GRB.CONTINUOUS)

        for k in range(K):
            self._add_path_constraints(model, {i: x[k, i] for i in range(n)}, s, t)
        for k in range(K):
            for j in range(N):
                model.addConstr(
                    gp.quicksum(c[j, i] * x[k, i] for i in range(n))
                    <= z[j] + bigM * (1 - a[k, j]))
        for q in range(Q):
            for j in range(N):
                ysum = gp.quicksum(c[j, i] * d[q, i] for i in range(n))
                asum = gp.quicksum(a[l, j] for l in S[q])
                model.addConstr(ysum <= b[q] - EPS + (bigE + 1) * asum)
                model.addConstr(b[q] + EPS - (bigE + 1) * (1 - asum) <= ysum)
        for j in range(N):
            model.addConstr(gp.quicksum(a[k, j] for k in range(K)) == 1)
        for q in range(Q):
            model.addConstr(gp.quicksum(d[q, i] for i in range(n)) == 1)
        model.setObjective(z.sum(), GRB.MINIMIZE)
        self._apply_timelimit(model)

        t0 = time.perf_counter()
        model.optimize()
        self._record(model, t0)
        if model.SolCount == 0:
            raise RuntimeError("tree IP: no feasible solution found")

        bvals = [b[q].X for q in range(Q)]
        dsel = [int(np.argmax([d[q, i].X for i in range(n)])) for q in range(Q)]
        # move each threshold to the midpoint of the gap between training values
        for q in range(Q):
            vv = np.unique(c[:, dsel[q]])
            for j in range(len(vv) - 1):
                if vv[j] < bvals[q] < vv[j + 1]:
                    bvals[q] = (vv[j] + vv[j + 1]) / 2
                    print(f"exip{Q}d{q + 1};{dsel[q]};{bvals[q]}")
                    break
        xs = np.array([[round(x[k, i].X) for i in range(n)] for k in range(K)],
                      dtype=float)

        def leaf_of(scen):
            leaf = np.zeros(len(scen), dtype=int)
            for q in range(Q):
                leaf = 2 * leaf + (scen[:, dsel[q]] > bvals[q])
            return leaf

        c_test = c_full[N:]
        inav = float(np.einsum("ji,ji->", c, xs[leaf_of(c)])) / N
        outav = float(np.einsum("ji,ji->", c_test, xs[leaf_of(c_test)])) / len(c_test)
        inmm = self._minleaf_average(c, xs)
        outmm = self._minleaf_average(c_test, xs)
        print(f"exip;{K};vals;{inav};{outav};{inmm};{outmm}")
        return {"K": K, "d": dsel, "b": bvals, "x": xs, "in": inav, "out": outav,
                "in_minsummin": inmm, "out_minsummin": outmm, "obj": model.ObjVal,
                **self.last}

    # ------------------------------------------------------ data: grid
    def initgrid(self, side, N):
        """Random side x side grid graph with N training and 1000 test scenarios."""
        self.num_nodes = side * side
        self.arc_s, self.arc_t = [], []
        for i in range(side):
            for j in range(side):
                if j + 1 < side:
                    self.arc_s.append(i * side + j)
                    self.arc_t.append(i * side + j + 1)
                if i + 1 < side:
                    self.arc_s.append(i * side + j)
                    self.arc_t.append((i + 1) * side + j)
        self.n = len(self.arc_s)
        self._build_adjacency()

        self.N = N
        self.N_full = N + 1000
        T = 5  # number of center scenarios
        mu = self.rng.integers(0, 201, size=(T, self.n)) / 10.0 + 10.0   # 10-30
        delta = self.rng.integers(0, 101, size=(T, self.n)) / 400.0      # 0-0.25
        centers = np.arange(self.N_full) % T
        u = self.rng.integers(0, 101, size=(self.N_full, self.n)) / 100.0
        c_all = 2 * delta[centers] * mu[centers] * u + (1 - delta[centers]) * mu[centers]
        self.c_full = c_all
        self.c = self.rng.permutation(c_all[:N])  # shuffled training set

    # ---------------------------------------------- data: Chicago (CSV)
    def read(self, graph_file, scen_file, fix_header_offset=False):
        """Read graph.csv and data-all.csv.  Two artificial arcs (weekday, time
        of day, self-loops at an extra node) are appended; they let the tree
        split on those meta features.

        fix_header_offset=False reproduces the C++ code, which maps the speed
        in column i to the arc id found in header token i+1 (first token is
        skipped).  True maps column i to header token i."""
        max_node = 0
        with open(graph_file, encoding="latin-1") as f:
            for line in f:
                line = line.rstrip("\r\n")
                if line == "" or line[0] == "#":
                    continue
                f_ = line.split(",")
                orig, s, t = _atoi(f_[1]), _atoi(f_[2]), _atoi(f_[3])
                s_lon, s_lat, e_lon, e_lat = (float(v) for v in f_[4:8])
                max_node = max(max_node, s, t)
                self.arc_s.append(s)
                self.arc_t.append(t)
                self.arc_orig_id.append(orig)
                # length in miles
                self.arc_length.append(math.sqrt((69.0 * (e_lon - s_lon)) ** 2
                                                 + (51.0 * (e_lat - s_lat)) ** 2))
        ext = max_node + 1
        for _ in range(2):  # weekday and time arcs
            self.arc_s.append(ext)
            self.arc_t.append(ext)
            self.arc_orig_id.append(-1)
            self.arc_length.append(0.0)
        self.num_nodes = ext + 1
        self.n = len(self.arc_s)
        print(f"{self.num_nodes} nodes and {self.n} edges including extension")
        self._build_adjacency()

        with open(scen_file, encoding="latin-1") as f:
            lines = f.read().split("\n")
        header = lines[0].rstrip("\r").split(",")
        ids = {}
        for i in range(len(header) - 1):
            tok = header[i if fix_header_offset else i + 1]
            ids[_atoi(tok)] = i
        col = np.array([ids.get(o, -1) for o in self.arc_orig_id[:self.n - 2]])
        length = np.array(self.arc_length[:self.n - 2])

        rows, meta = [], []
        for line in lines[1:]:
            line = line.rstrip("\r")
            if line == "" or line[0] == "#":
                continue
            f_ = line.split(",")
            orig_m = len(f_) - 3
            speed = np.array([float(v) if v.strip() else 0.0 for v in f_[:orig_m]])
            cost = np.empty(self.n)
            has = col >= 0
            adapted = np.maximum(speed[np.where(has, col, 0)], 3.0)
            cost[:self.n - 2] = np.where(has, length / adapted, length / 20.0)
            weekday, tsec = self._date_time_to_val(f_[-3], f_[-2], f_[-1])
            cost[self.n - 2], cost[self.n - 1] = weekday, tsec
            rows.append(cost)
        c_full = np.array(rows)
        self.N_full = len(c_full)
        self.c_full = self.rng.permutation(c_full)
        self.N = self.N_full // 2
        self.c = self.c_full[:self.N].copy()

    @staticmethod
    def _date_time_to_val(day, month, tstr):
        """(weekday 1..7, seconds since 7:00) of a record; same as C++."""
        parts = tstr.strip().split("_")
        hour, minute, second = (_atoi(p) for p in parts[:3])
        time_in_sec = second + 60 * minute + 3600 * hour
        dayminus = 0
        if time_in_sec < 25200:  # 7 hours time difference
            dayminus = 1
            time_in_sec += 86400
        time_in_sec -= 25200
        iday = _atoi(day) - dayminus
        if month[1] == "r":      # March: 7 March 2017 = Tue
            iday = (iday + 1) % 7 + 1
        elif month[0] == "A":    # April: 7 April 2017 = Fri
            iday = (iday + 4) % 7 + 1
        else:                    # May: 7 May 2017 = Sun
            iday = (iday + 6) % 7 + 1
        return float(iday), float(time_in_sec)
