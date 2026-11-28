# Experiment 1 (paper Section 5.1) — results

All numbers below come from `results/exp1/raw.csv` and `results/exp1/summary.csv` (produced by `src/experiment1.py`, `src/plot_exp1.py`).

## Setup
- 5x5 grid, 40 arcs, shortest path from corner (0) to opposite corner (24). Instance generator as in the paper (5 scenario types, midpoints U[10,30], deviations U[0,0.25]).
- N = 5, 10, 15, 20 training scenarios, 10 instances each (seed = 1000*N + instance no.), 1000 test scenarios per instance. 40 instances, 160 runs.
- Methods: IP2, IP4 (model (2) with linearisation (3), Gurobi 13, `Threads=1`, `TimeLimit=300` s), G2, G4 (greedy).
- Performance of a rule in a scenario: `1 - (f - f_opt) / (f_nom - f_opt)`; mean over scenarios. Scenarios where `f_nom = f_opt` (0/0) are left out.
- Three instances were run in parallel on an 8-core laptop, so times are slightly noisier than single-process times.
- All 160 runs finished without error (one run first failed on a too strict internal check, tolerance fixed, run repeated).

## Table (means over 10 instances; time = median)

| Method | N | Train perf. | Test perf. | Median time (s) | Max time (s) | Mean gap | Stopped at limit |
|---|---|---|---|---|---|---|---|
| G2 | 5 | 0.400 | -0.675 | 0.32 | 0.36 | – | – |
| G2 | 10 | 0.314 | -0.182 | 0.76 | 0.90 | – | – |
| G2 | 15 | 0.279 | -1.427 | 1.06 | 1.17 | – | – |
| G2 | 20 | 0.421 | -0.473 | 1.52 | 1.79 | – | – |
| IP2 | 5 | 0.400 | -0.809 | 0.18 | 0.26 | 0 | 0/10 |
| IP2 | 10 | 0.314 | 0.062 | 0.46 | 0.95 | 0.0000 | 0/10 |
| IP2 | 15 | 0.279 | -1.697 | 1.43 | 2.22 | 0 | 0/10 |
| IP2 | 20 | 0.421 | -0.419 | 2.11 | 3.97 | 0 | 0/10 |
| G4 | 5 | 0.663 | -0.760 | 0.99 | 1.06 | – | – |
| G4 | 10 | 0.882 | -0.011 | 2.20 | 2.27 | – | – |
| G4 | 15 | 0.653 | -0.676 | 3.18 | 3.45 | – | – |
| G4 | 20 | 0.741 | -0.616 | 4.43 | 5.34 | – | – |
| IP4 | 5 | 0.768 | -0.972 | 0.23 | 0.32 | 0 | 0/10 |
| IP4 | 10 | 0.897 | 0.132 | 35.2 | 48.7 | 0.0001 | 0/10 |
| IP4 | 15 | 0.836 | -0.803 | 217.5 | 247.2 | 0.0001 | 0/10 |
| IP4 | 20 | 0.685 | 0.251 | 300.0 | 300.0 | 0.145 | **10/10** |

(Performance 1 = optimal in every scenario, 0 = no better than the nominal solution. Full-precision values: `summary.csv`.)

## Figures
- `exp1/fig2_performance.png`: average performance, (a) training, (b) test (like paper Fig. 2).
- `exp1/fig3_time.png`: median time, log axis (like paper Fig. 3).
- `exp1/fig_gap.png`: mean Gurobi gap of IP2/IP4 when stopped.

## What the numbers show
- **G2 = IP2 on training data.** The training objective of G2 and IP2 is identical in all 40 instances (max difference 0.0). This is expected: greedy places a single split optimally (as the paper says). Test performance differs, because optimal rules are not unique.
- **IP4 vs G4 on training data.** IP4 is better than G4 in 18 of 40 instances, equal in the rest except 3 instances (all N=20) where IP4 is worse; there IP4 stopped at the time limit with a non-optimal incumbent. Mean training performance: IP4 is above G4 for N = 5, 10, 15 and below for N = 20 (0.685 vs 0.741).
- **Time.** Greedy grows slowly (G2 0.3 to 1.5 s, G4 1.0 to 4.4 s); G4 takes about 3 times as long as G2 at every N (2.9 to 3.0), as the paper reports. IP2 stays below 4 s. IP4 grows quickly: median 0.23 s (N=5), 35 s (N=10), 218 s (N=15), 300 s limit (N=20).
- **Where Gurobi struggles.** IP4 (K=4, Q=2): optimal in all runs up to N=15 (max 247 s), but at **N=20 all 10 runs hit the 300 s limit** with a gap of 9.8 % to 18.1 % (mean 14.5 %). IP2 had no difficulty up to N=20.
- **Test performance is very unstable.** Mean test performance is negative in most cells (worst single instance -12.35, G2, N=15). Reason: in many instances the nominal solution is already optimal (or almost optimal) in many test scenarios. Scenarios with exactly `f_nom = f_opt` are left out (at least one such test scenario in 8, 7, 10, 10 of 10 instances for N = 5, 10, 15, 20), but scenarios with a very small positive denominator stay and make the ratio explode when the rule is slightly worse. The mean is therefore dominated by a few scenarios. The training average (N small, few scenarios) is not affected as much. Per-instance medians (median over 10 instances) are less extreme but are still mixed: test performance G2 / G4 / IP2 / IP4 = 0.05 / -0.05 / 0.09 / -0.26 (N=5), -0.01 / 0.21 / 0.09 / 0.48 (N=10), -0.08 / 0.09 / -0.31 / -0.37 (N=15), 0.32 / 0.43 / 0.28 / 0.35 (N=20).
- We cannot say from these runs that test performance improves with N or that IP4 beats G4 on test data: with 10 instances per N the differences are within the noise.

## Differences from the paper
- Paper: N = 5..20 (16 values), 100 instances each (1600). Here: N = 5, 10, 15, 20 and 10 instances each (40), so averages are noisier.
- Paper: C++ and CPLEX 22.1.1, single thread on a server. Here: Python and Gurobi 13, single thread per run, 3 runs in parallel on a laptop. Times are not directly comparable.
- Different random number generator, so the instances are not the authors' instances (only the same distribution).
- Time limit 300 s per IP run; the time limit of the paper's Experiment 1 was not stated in the part we read, so we cannot compare how often it was reached.
- Big-M as in the authors' code (not tightened); IP thresholds moved to the midpoint of the gap between training values as in the authors' code.
- The paper's performance measure has no rule for `f_nom = f_opt`; we leave such scenarios out and count them (`n_excl_*` in `raw.csv`).
- We did not compare numerically with the values in the paper's Fig. 2 and 3 (only the verbal statements: G2 = IP2 on training, IP4 better than G4 on training, G4 about 3 times slower than G2, IP much slower for larger N). The paper reports that IP4 is about two orders of magnitude slower than G4 at N=20; here the median ratio at N=20 is about 68 (300 s / 4.4 s), and the limit cuts IP4 off.
