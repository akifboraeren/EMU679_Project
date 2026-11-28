# Project log

(The port log of the authors' code is in `goerigk_repo_py/log.md`.)

## Section 2.2 project selection example (model (2)) — `src/tree_model.py`, `src/example_projects.py`
- Data: Table 1 of the paper (n=5, p=2, N=10, equal probabilities, Q=2). The PDF text of Table 1 is garbled; it was re-aligned by hand and checked in code: the "costs of solution" columns, the optimal solutions and the interpretability costs of Table 1 are all reproduced from the 10x5 cost matrix and x1..x4 (assertions pass).
- Model (2) with linearisation (3), epsilon = 0.001 for the strict split inequality (as in the authors' code), M = max_j sum_i c_ji, split big-M = max|c|+1, Threads=1.
- **Result does NOT match the paper.** The paper's rule (c2 > 5.5, c3 > 6; x1={2,5}, x2={1,5}, x3={3,5}, x4={2,3}) has expected cost 6.3 (sum 63), which we recompute from Table 1. Gurobi finds expected cost **5.8** (sum 58, gap 0, 0.24 s): splits c3 > 5 and c2 > 7, leaf solutions {2,3}, {3,5}, {2,4}, {1,5}. This was confirmed outside the model: recomputed objective from the solution (5.8), valid p=2 solutions, one leaf per scenario, and exhaustive enumeration of all depth-2 single-feature rules with best solution per leaf (5.8). Sum of per-scenario optima is 53.
- Possible causes (not verified): the paper's example rule was not the optimum of the model (illustrative figure, perhaps hand-made or computed with other data/criterion), or the printed Table 1/rule differs from what the authors computed. The paper's rule is a feasible tree of the required form, so it is strictly worse (6.3 > 5.8) under the stated objective (expected cost, equal probabilities).
- Output: `results/table1_comparison.csv`.

## Experiment 1 (Section 5.1) — `src/experiment1.py`, `results/exp1/`
- 40 instances (N = 5, 10, 15, 20; 10 each), seed = 1000*N + rep, 1000 test scenarios, Gurobi 13, Threads=1, TimeLimit=300 s, 3 instances in parallel on an 8-core laptop (timing noise).
- Performance measure from the paper; scenarios with f_nom = f_opt are excluded (0/0) and counted (`n_excl_*`). The paper does not say how to treat them.
- One IP4 run (N=5, rep 8) first failed on an internal check that was too strict (model objective 1.8e-6 lower than the recomputed cost because of Gurobi's integrality tolerance); tolerance changed to 1e-5 relative, run repeated, no other failures.
- Results: G2 = IP2 on training (max difference 0); IP4 optimal up to N=15, all 10 runs at N=20 stopped at 300 s with gap 9.8 to 18.1 %; at N=20 IP4 was worse than G4 on training in 3 instances (non-optimal incumbents). Test performance is unstable and mostly negative on average because of tiny denominators; not comparable with the paper's figures. Details: `results/results1.md`.
- Not done: comparison with the numbers of paper Fig. 2/3, 100 instances, N = 6..20 in steps of 1.
