# What each file does (English)

Turkish copy: `files_tr.md`.

## 1. `goerigk_repo_py/` — port of the authors' C++/CPLEX code to Python/Gurobi

| File | What it does | Input | Output |
|---|---|---|---|
| `sp.py` | Main code: grid instance generator, Chicago data reader, nominal and lower-bound solves, min-sum-min, greedy (G2/G4), tree IP | seed (grid) or the two CSV files (Chicago) | Python dicts, console lines like `ex;4;vals;...` |
| `main.py` | Command-line entry: `grid` and `chicago` experiments of the authors | command-line arguments | console lines with values and times |
| `verify_port.py` | Independent checks of the port (own Dijkstra, enumeration, path checks) | the two CSV files | `ALL CHECKS PASSED` or an error |
| `graph.csv` (table) | Chicago road network, 1308 arcs: id, original id, from node, to node, start/end longitude and latitude | — | read by `sp.py` |
| `data-all.csv` (table) | Chicago traffic: 4363 rows = scenarios; 1045 speed columns (one per road segment), then day, month, time. Header = road segment ids. | — | read by `sp.py`; speed becomes cost = length / speed |
| `README.md`, `log.md` | Authors' readme; our name mapping and differences from the C++ code | — | — |

The authors' original code is in `goerigk_repo/` (not modified).

## 2. `src/` — our code (paper notation)

| File | What it does | Input | Output |
|---|---|---|---|
| `tree_model.py` | Model (2) with linearisation (3) in Gurobi. The feasible set X is passed in, so it fits any problem. Also `assign_leaves` (leaf of a scenario). | scenario matrix `c`, a function that adds X, depth Q | dict: leaf solutions `x`, splits `d`, thresholds `b`, objective, time, gap, bound |
| `example_projects.py` | Section 2.2 project-selection example; solves it, checks by enumeration, compares with Table 1 | Table 1 data typed in the file | `results/table1_comparison.csv`, console summary |
| `experiment1.py` | Experiment 1 (Section 5.1): 5x5 grid, IP2, IP4, G2, G4, training and 1000 test scenarios. Parallel, resumes if stopped. | generated from seed 1000*N + rep | `<out>/raw.csv` |
| `plot_exp1.py` | Summarises `raw.csv`, draws figures like Fig. 2 and 3 | `<out>/raw.csv` | `<out>/summary.csv` and 3 figures |

## 3. `results/` — tables, logs, figures

**Tables**
- `table1_comparison.csv`: Section 2.2 example, one row per scenario. `c1..c5` project costs; `paper_alloc`/`paper_cost`: solution and cost chosen by the paper's rule; `gurobi_alloc`/`gurobi_cost`: same for the rule found by model (2); `optimal_cost`: best possible cost in that scenario; `*_interp_cost`: cost minus optimal cost (cost of interpretability).
- `exp1/raw.csv`: one row per (instance, method). `N` training scenarios, `rep` instance no., `seed`, `method` (G2, G4, IP2, IP4), `time` (s), `gap` and `bound` (Gurobi, IP only), `status` (Gurobi code: 2 = optimal, 9 = stopped at the time limit; `greedy` for G2/G4), `perf_train`/`perf_test` (average performance: 1 = optimal in every scenario, 0 = as good as the nominal solution), `n_excl_*` (scenarios left out because nominal is already optimal, 0/0), `obj_*` (average cost of the rule), `nominal_*` (average cost of the nominal solution), `d`, `b` (arcs and thresholds of the splits).
- `exp1/summary.csv`: `raw.csv` averaged per method and N: mean performance, median and max time, mean and max gap, `hit_limit` = IP runs that stopped at the time limit instead of proving optimality.

**Figures** (`exp1/`)
- `fig2_performance.png`: average performance vs number of training scenarios, (a) training (b) test (like Fig. 2 of the paper).
- `fig3_time.png`: median solution time, log axis (like Fig. 3).
- `fig_gap.png`: mean Gurobi gap of IP2/IP4 at stop.

**Logs and notes**
- `exp1.log`: console log of the full run (progress only).
- `results1.md`: written summary of Experiment 1.
- `log.md` (project root) and `goerigk_repo_py/log.md`: assumptions, differences from the paper, negative results. `progress.md` (project root): progress notes.
