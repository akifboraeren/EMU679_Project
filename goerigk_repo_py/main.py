"""Entry points of the C++ main.cpp.

  python main.py grid SIDE N SEED [--reps 10]   (Experiments 1 and 2)
  python main.py chicago GRAPH_CSV SCEN_CSV SEED (Experiment 3)
"""
import argparse
import random
import time

import numpy as np

from sp import SP


def run_grid(side, N, seed, reps):
    sp = SP(seed)
    for _ in range(reps):
        sp.initgrid(side, N)
        s, t = 0, side * side - 1
        sp.set_timelimit(-1)
        times = []

        t0 = time.process_time()
        sp.solve_minsummin(s, t, 1)
        times.append(time.process_time() - t0)

        t0 = time.process_time()
        print(f"lbin;{sp.solve_lb_in(s, t)}")
        times.append(time.process_time() - t0)

        t0 = time.process_time()
        print(f"lbout;{sp.solve_lb_out(s, t)}")
        times.append(time.process_time() - t0)

        for K in (2, 4):
            t0 = time.process_time()
            sp.solve_explainable_greedy(s, t, K)
            times.append(time.process_time() - t0)

        for Q in (1, 2):
            t0 = time.process_time()
            sp.solve_explainable_minsummin_tree(s, t, Q)
            times.append(time.process_time() - t0)

        print("times;" + ";".join(str(v) for v in times), flush=True)


def run_chicago(graph_file, scen_file, seed):
    rnd = random.Random(seed)
    sp = SP(seed)
    sp.read(graph_file, scen_file)
    print(f"N={sp.get_N()}")
    print(f"N_full={sp.get_N_full()}")
    sp.set_timelimit(-1)
    nv = sp.get_num_nodes() - 1
    s, t = rnd.randrange(nv), rnd.randrange(nv)
    while True:
        pathlength = sp.solve_average(s, t)[1]
        if pathlength > 50:
            print(f"nomedges;{pathlength}")
            break
        s, t = rnd.randrange(nv), rnd.randrange(nv)
    print(f"path;{s};{t}", flush=True)

    times = []
    t0 = time.process_time()
    sp.solve_minsummin(s, t, 1)
    times.append(time.process_time() - t0)
    for K in (2, 4):
        t0 = time.process_time()
        sp.solve_explainable_greedy(s, t, K)
        times.append(time.process_time() - t0)
        sp.set_timelimit(times[-1])
    print("times;" + ";".join(str(v) for v in times))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid")
    g.add_argument("side", type=int)
    g.add_argument("N", type=int)
    g.add_argument("seed", type=int)
    g.add_argument("--reps", type=int, default=10)
    ch = sub.add_parser("chicago")
    ch.add_argument("graph_csv")
    ch.add_argument("scen_csv")
    ch.add_argument("seed", type=int)
    a = p.parse_args()
    if a.cmd == "grid":
        run_grid(a.side, a.N, a.seed, a.reps)
    else:
        run_chicago(a.graph_csv, a.scen_csv, a.seed)
