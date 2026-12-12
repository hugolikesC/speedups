"""Independent small cases and exact work checks for the two guarantees."""
from __future__ import annotations

import argparse
from fractions import Fraction as F
from itertools import permutations, product
import json
from pathlib import Path
from random import Random

from guarded import protect
from guard_test.oracle import oracle
from weighted import solve


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def finish(p, order):
    costs = [0] * len(p)
    work = 0
    require(sorted(order) == list(range(len(p))), "plan is not a permutation")
    for i in order:
        work += p[i]
        costs[i] = work
    return costs


def check(p, orders, a, known=None):
    result = protect(iter(p), map(iter, orders), a)
    draw = result.lottery
    computed = (result.deterministic, draw.ratio)
    if known is not None:
        require(computed == known, (p, orders, a, computed, known))
    if len(p) <= 7:
        truth = oracle(p, orders, a)
        require(truth == computed, (p, orders, a, truth, computed))
    times = [finish(p, o) for o in orders]
    best = tuple(map(min, zip(*times)))
    require(result.best == best and result.favorite == tuple(times[0]), "deadlines")
    det = finish(p, result.order)
    mass = F(0)
    prob = [F(0)] * len(p)
    support = list(draw.support())
    require(len(support) <= max(1, len(p)), "too many orders")
    for weight, order in support:
        require(weight > 0, "nonpositive mass")
        mass += weight
        for i, t in enumerate(finish(p, order)):
            prob[i] += weight * t
    require(mass == 1 and tuple(prob) == draw.expected, "expectation")
    for schedule, factor in ((det, result.deterministic), (prob, draw.ratio)):
        require(all(t <= a * f for t, f in zip(schedule, times[0])), "favorite cap")
        require(max((F(t, d) for t, d in zip(schedule, best)), default=1) == factor,
                "solo guarantee")
    if a == 1:
        require(det == prob == times[0], "no slack")
    if a >= len(orders):
        plain = solve(p, orders, include_ascending=False)
        require(plain.ratio == draw.ratio, "inactive cap")
    require(result.passes <= len(p) + 1, "too many feasibility scans")
    return result.passes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    records = Path(__file__).with_name("guard_test") / "vectors.json"
    counts = []
    for row in json.loads(records.read_bytes()):
        counts.append(check(row["costs"], row["orders"], F(row["alpha"]),
                            (F(row["deterministic"]), F(row["expected"]))))
    rng = Random(113358)
    for n in range(1, 4):
        orders = list(permutations(range(n)))
        for p in product(range(1, 3 if args.quick else 4), repeat=n):
            for k in range(1, 1 << (len(orders)-1)):
                family = [orders[0]] + [o for i, o in enumerate(orders[1:]) if k >> i & 1]
                for a in (1, F(11, 10), F(3, 2), 3):
                    counts.append(check(p, family, a))
    for _ in range(25 if args.quick else 350):
        n = rng.randint(3, 6 if args.quick else 7)
        p = [rng.randrange(1, 1000) for _ in range(n)]
        family = [rng.sample(range(n), n) for _ in range(rng.randrange(1, n + 3))]
        a = F(rng.randint(100, 300), 100)
        counts.append(check(p, family, a))
    for n in (17, 64) if args.quick else (17, 64, 127, 257):
        p = [rng.randrange(1, 10**5) for _ in range(n)]
        family = [rng.sample(range(n), n) for _ in range(6)]
        for a in (1, F(1001, 1000), F(5, 4), 6):
            counts.append(check(p, family, a))
    for bad in [([], [], 1), ([0], [[0]], 1), ([1], [[]], 1),
                ([1, 2], [[0, 0]], 1), ([1], [[0]], 1.01), ([1], [[0]], F(1, 2))]:
        try:
            protect(*bad)
        except ValueError:
            continue
        else:
            raise AssertionError("accepted invalid inputs")
    print(f"{len(counts)} guarded cases passed, maximum {max(counts)} feasibility scans")


if __name__ == "__main__":
    main()
