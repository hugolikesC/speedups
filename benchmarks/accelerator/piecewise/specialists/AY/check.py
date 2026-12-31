"""Compare against the direct loop and an independent cumulative fee ledger."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def ledger(expr):
    # Build only the changing prefix. The latest deadline is day 33 and
    # even the smallest increment reaches the largest cap by late day 20.
    _, (_, passes, prices), fee = expr
    _, _, _, _, _, accrued, cap = fee[6]
    deadline = accrued[2][1][2]
    step = 2 * accrued[1]
    totals = [0]
    surcharge = increment = 0
    for day in range(54):
        price = prices[5] if day + prices[4] < 0 else prices[6]
        if day > deadline:
            increment += step
            surcharge += increment
        if surcharge >= cap:
            assert price == prices[6]
            return totals, passes * price + cap, surcharge == cap
        totals.append(totals[-1] + passes * price + surcharge)
    raise AssertionError("expected a capped invoice by day 53")


def main(workload):
    short = long = 0
    modes = set()
    for seed in (*range(40), -857, 10**30):
        _, tree = workload.generate(seed, 10**15)
        totals, daily, exact = ledger(tree)
        modes.add(exact)
        prefix = len(totals) - 1
        for n in range(57):
            size, expr = workload.generate(seed, n)
            assert size == n and expr == tree
            literal = workload.direct(size, expr)
            ledger_total = totals[n] if n <= prefix else totals[-1] + daily * (n - prefix)
            actual = solve(size, expr)
            assert type(actual) is int and actual == literal == ledger_total, (seed, n)
            short += 1
        for n in (10**12 + 17, 10**15 - 1, 10**15):
            size, expr = workload.generate(seed, n)
            assert size == n and expr == tree
            actual = solve(size, expr)
            assert type(actual) is int and actual == totals[-1] + (n - prefix) * daily
            assert actual - solve(size - 1, expr) == daily
            long += 1
    assert modes == {False, True}
    print(f"Passed {short} short and {long} long checks with ties and overshoots.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    spec = importlib.util.spec_from_file_location("renewals", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    main(workload)
