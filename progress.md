# Progress

## Done
1. **Port of the authors' code** (C++/CPLEX to Python/Gurobi): `goerigk_repo_py/` (`sp.py`, `main.py`). Checked against Dijkstra, full enumeration, and path checks (`verify_port.py`, all pass). Differences listed in `goerigk_repo_py/log.md`.
2. **Section 2.2 example with model (2)** (`src/tree_model.py`, `src/example_projects.py`). Result does **not** match the paper: Gurobi finds expected cost 5.8, the paper's rule has 6.3. Confirmed by enumeration. Details in `log.md`.
3. **Experiment 1 (Section 5.1)** (`src/experiment1.py`, `src/plot_exp1.py`): N = 5, 10, 15, 20, 10 instances each, 1000 test scenarios, IP2, IP4, G2, G4, 300 s limit. 160 runs, no failures. Results, figures, and where Gurobi struggles (IP4 at N=20: all 10 runs hit the limit, gap 10 to 18 %): `results/results1.md`.
4. **File guide** (English and Turkish): `results/files_en.md`, `results/files_tr.md`.

## Open points / not done
- Paper has 100 instances and N = 5..20; we ran 10 instances and 4 values of N. More instances would make the test averages less noisy.
- Test-performance measure is unstable when the nominal solution is almost optimal (see `results/results1.md`). Decide how to report it (e.g. also medians, or a tolerance on the denominator).
- Reason for the Section 2.2 mismatch is unknown.
- Impact of the header off-by-one in `data-all.csv` (`fix_header_offset`) not measured.
- Chicago data (Experiment 3) and Experiment 2 (10x10 grid) not run.
- Greedy vs IP on larger N with a tighter big-M not tried.
- Choice of the project path (a to e) and the 2-page first report: not started here.

## Notes for the report
- Use only numbers from `results/exp1/summary.csv` and `raw.csv`; seeds are in `raw.csv` (seed = 1000*N + instance).
- State the differences from the paper listed in `results/results1.md` and `log.md`.
