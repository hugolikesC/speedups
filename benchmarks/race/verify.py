"""Compare the schedule to its closed form and test interruption and cleanup."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from speedups import WorkLimitExceeded, race


def verify(rounds=20_000):
    rng = Random(405721)
    interrupted = 0
    for iteration in range(rounds):
        candidates = rng.randint(1, 7)
        q = rng.randint(1, 8)
        labels = [f"m{i}" for i in range(candidates)]
        weights = {k: rng.randint(1, 12) for k in labels}
        if iteration % 3 == 0:
            weights = dict.fromkeys(labels, weights[labels[0]])
        times = {k: rng.randint(1, 240) for k in labels}
        costs = {}
        prior = 0
        for k in labels:
            complete, last = divmod(times[k] - 1, q * weights[k])
            costs[k] = complete * q * sum(weights.values()) + q * prior + last + 1
            prior += weights[k]
        if len(set(weights.values())) == 1:
            block = q * weights[labels[0]]
            bound = candidates * min(times.values()) + (candidates - 1) * (block - 1)
            if min(costs.values()) > bound:
                raise AssertionError("equal share bound")
        first = min(costs, key=costs.get)
        finish = costs[first]
        limit = (None, finish - 1, finish, finish + 1, rng.randrange(finish + 1))[iteration % 5]
        calls = Counter()
        closed = Counter()

        def task(k):
            try:
                for i in range(1, times[k]):
                    calls[k] += 1
                    yield
                calls[k] += 1
                return 42
            finally:
                closed[k] += 1

        factories = {k: (lambda k=k: task(k)) for k in labels}
        try:
            result = race(factories, weights=weights, quantum=q, limit=limit)
        except WorkLimitExceeded as err:
            interrupted += 1
            if limit is None or limit >= finish or sum(calls.values()) != limit:
                raise AssertionError("unexpected interruption")
            record = err.counts
        else:
            if result.value != 42 or first != result.winner or result.total != finish:
                raise AssertionError("wrong winner or exact cost")
            if limit is not None and result.total > limit:
                raise AssertionError("budget overrun")
            if result.total * weights[labels[0]] > times[labels[0]] * sum(weights.values()):
                raise AssertionError("first method bound")
            record = result.counts
        if record != tuple((k, calls[k]) for k in labels):
            raise AssertionError("accounting")
        if set(calls) != set(closed) or any(n != 1 for n in closed.values()):
            raise AssertionError("cleanup")
    print(f"PASS {rounds:,} schedules, {interrupted:,} stopped at the requested budget")


if __name__ == "__main__":
    verify()
