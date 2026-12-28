"""Run with a path to the reviewed trial.py as the only argument."""

import importlib.util
from random import Random
import sys

from competitor import competitor


def same(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert type(a) is int and a == b


def check(trial, payload):
    answer = competitor(payload)
    truth = trial.direct(payload)
    same(answer, truth)
    same(answer, trial.strong(payload))
    same(answer, trial.optimized(payload))
    same(competitor(payload), truth)
    return answer, truth


def extra(seed):
    rng = Random(seed)
    for n in (0, 1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 65):
        jobs = tuple((rng.randrange(-100, 101), rng.randrange(1, 11),
                      rng.randrange(-70, 900)) for _ in range(n))
        values = tuple(rng.randrange(-50, 31) for _ in range(n))
        ops = tuple((rng.getrandbits(64), rng.getrandbits(64)) for _ in range(n))
        for kind, data in (("schedule", jobs), ("peak", values), ("stencil", ops)):
            yield kind, data, ()
            if not n:
                continue
            def context():
                if kind == "peak":
                    return None
                if kind == "schedule":
                    return rng.randrange(-500, 501)
                return rng.getrandbits(64)

            one = (n - 1, n - 1, context())
            full = (0, n - 1, context())
            # All inclusive intervals, scrambled with duplicates. Lead with
            # long intervals to engage the index, then bias toward the scan.
            every = [(lo, hi, context()) for lo in range(n) for hi in range(lo, n)]
            rng.shuffle(every)
            yield kind, data, (full,) * 12 + tuple(every) + (one, full, one)
            yield kind, data, (one,) * 12 + tuple(every[:40]) + (full, one)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    count = 0
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            saved.append(check(trial, payload))
        for payload in extra(seed):
            check(trial, payload)
            count += 1

    mask = (1 << 64) - 1
    requests = ((0, 2, mask), (2, 2, 0), (0, 1, mask), (0, 2, mask))
    same(competitor(("stencil", ((0, 1), (mask, 1), (mask, 7)), requests)), (7, 7, 0, 7))
    same(competitor(("peak", (-3, -2), ((0, 1, None),))), (0,))
    same(competitor(("schedule", ((3, 2, 20), (0, 1, 21)), ((0, 1, 0),))), ((6, -15),))
    for a, b in saved:
        same(a, b)
    print("Passed 8 supplied jobs,", count, "extra batches and explicit edge cases.")


if __name__ == "__main__":
    main(sys.argv[1])
