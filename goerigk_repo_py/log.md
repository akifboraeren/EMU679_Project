# Port log: goerigk_repo (C++/CPLEX) -> goerigk_repo_py (Python/Gurobi)

## Name mapping (C++ -> Python, paper notation)
| C++ | Python | Meaning |
|---|---|---|
| `m` | `n` | dimension = number of arcs (incl. 2 artificial arcs in Chicago) |
| `n` | `num_nodes` | number of graph nodes |
| `k`, `fullk` | `N`, `N_full` | training / all scenarios (test = `c_full[N:]`) |
| `raw`, `fullraw` | `c`, `c_full` | scenario matrices (N x n), (N_full x n) |
| `H` in `solve_minsummin` | `K` | number of solutions |
| `H` in `solve_explainable_minsummin_tree` | `Q` | tree depth, K = 2^Q leaves |
| `cplexx/a/p/bval/z` | `x / a / d / b / z` | x^k, a_j^k, d_i^q, b_q, epigraph z_j |
| `read`, `initgrid`, `solve_*` | same names | |

## Assumptions / differences from the C++ code
1. **Random numbers.** C++ `rand()`/`random_shuffle` are compiler dependent; Python uses `numpy.random.default_rng(seed)`. Grid instances therefore differ from the authors' for the same seed; only statistical comparison with the paper is possible. Seed is stored in `SP.seed`.
2. **Header offset in data-all.csv (kept as in C++).** The C++ code skips the first header token and maps header token i+1 to speed column i. This looks like an off-by-one of the authors; it is reproduced by default. `read(..., fix_header_offset=True)` maps token i to column i. Effect on results not yet measured. 209 of the 1246 distinct `orig_id` values in graph.csv have no speed column; they get speed 20 (as in C++).
3. **Artificial arcs** (weekday, time of day) are self-loops at an extra node, as in C++. Their `orig_id`/length are uninitialised in C++; here -1 / 0 (values are overwritten, so no effect).
4. **Tree leaf labelling (Q=1).** C++ uses a mirrored labelling for Q=1; the port uses one generic rule (leaf index bit = "above threshold"). Equivalent model, only leaf names differ. The port also accepts Q>2 (C++ exits).
5. **Greedy.** G2/G4 are one generic level-wise routine (leaf = 2*parent + [c_d > b]); same candidate order and strict `<` tie rule as C++. Nominal sub-problems reuse one Gurobi model with a replaced objective (C++ rebuilds the model). `BIGNORE` skipping is implemented but unused (0). Edge case: if no split exists the port raises an error (C++ would crash).
6. **Solver settings.** `Threads=1`, `OutputFlag=0`, `TimeLimit` if set (as CPLEX `Threads`, `TiLim`). Timing in `main.py` uses `time.process_time` (like `clock()`); Gurobi runtime/gap/status of the last solve are stored in `SP.last`. Gurobi is not forced to a MIP gap; default tolerance 1e-4.
7. Graph is read with `latin-1`; CSV is not changed. `main_chicago` and `main` are the subcommands `chicago` and `grid` of `main.py`.

## Verification done (`python verify_port.py`, all passed)
- 3x3 grid, N=6 (6 paths): nominal, lb_in, lb_out equal Dijkstra; min-sum-min K=1,2 equal full enumeration of path tuples; tree IP Q=1,2 equal exhaustive tree enumeration (all splits x all path choices) and equal the objective recomputed from the rule; G2 equals the Q=1 optimum, G4 >= Q=2 optimum; all returned solutions are valid s-t flows (checked separately from the model).
- Chicago read: 539 nodes, 1310 arcs, N=2181, N_full=4363; weekday in 1..7, time in [0, 86400); one arc cost recomputed by hand from the raw rows; `solve_average` equals Dijkstra on 8 random pairs.

## Observations (single run, 5x5 grid, N=20, seed 1, `main.py grid 5 20 1 --reps 1`)
- G2 in-sample = IP Q=1 in-sample (140.694), as expected (greedy optimal for one split). IP Q=2 in-sample 134.378 < G4 134.602.
- CPU time of the Q=2 tree IP was 335 s at N=20 (others < 3 s): Gurobi already struggles at this size in this single run. Gap not printed by `main.py` yet; `SP.last['gap']` has it. Not compared to the paper's Fig. 2/3 yet.

## Not done
- Full Chicago greedy run (hours expected), comparison with the paper's figures, `fix_header_offset` impact.
