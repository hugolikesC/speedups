"""Run python3 -B check.py PATH/TO/trial.py after inspecting the target."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random

from competitor import competitor, _summary


def load(path):
    spec = spec_from_file_location("submitted_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    return target


def typed(reply, arity):
    return type(reply) is tuple and all(
        type(row) is tuple and len(row) == arity and all(type(v) is int for v in row)
        for row in reply
    )


def compare(target, payload):
    expected = target.direct(payload)
    arity = 3 if payload[0] == "blend" else 2
    actual = None
    for solve in (target.direct, target.strong, target.optimized, competitor):
        actual = solve(payload)
        if not typed(actual, arity) or actual != expected:
            raise AssertionError((solve.__name__, payload, actual, expected))
    return actual, expected


def tiny():
    for tag, symbols in (
        ("press", ((0, 1, 9), (2, 8, 1), (90, 1, 1))),
        ("wrap", (0, 1, 40)),
        ("blend", ((0, 0, 0, 0), (1, 255, 0, 255), (127, 0, 255, 128))),
    ):
        yield tag, (), ()
        yield tag, (), (0, 0)
        for initial in product(symbols, repeat=3):
            events = [0, 2, 3]
            for i, new in product(range(3), symbols):
                events.extend(((i, new), 0, 1, 2, 3, 3))
            yield tag, initial, tuple(events)


def mixed(seed):
    rng = Random(seed)

    def sample(tag):
        if tag == "press":
            return rng.randrange(700), rng.randrange(25), rng.randrange(25)
        if tag == "wrap":
            return rng.randrange(41)
        return tuple(rng.randrange(256) for _ in range(4))

    for n in (1, 13, 37, 80, 127, 203):
        for tag in ("press", "wrap", "blend"):
            initial = tuple(sample(tag) for _ in range(n))
            events = [(n - 1, sample(tag)), 0, n // 3, n]
            for _ in range(36):
                i = rng.randrange(n)
                events.extend(((i, sample(tag)), (i, sample(tag)),
                               (rng.randrange(n), sample(tag)), i,
                               rng.randrange(n + 1), i + 1, n))
            yield tag, initial, tuple(events)

        # Propagate a large delay, then edit boundaries and read every prefix.
        data = ((0, 5, 2),) * n
        events = [n, (0, (0, 10**24, 1)), 0, n]
        for i in (n - 1, n // 2, 0):
            events.append((i, sample("press")))
            events.extend(range(n, -1, -1))
        yield "press", data, tuple(events)


def summaries(seed):
    rng = Random(seed)
    for _ in range(100):
        data = [(rng.randrange(1000), rng.randrange(30), rng.randrange(30))
                for _ in range(rng.randrange(1, 30))]
        u, v, w, f, g = _summary(data, 0, len(data))
        for p, b in ((0, 0), (0, 10**20), (10**20, 0),
                     (rng.randrange(2000), rng.randrange(2000))):
            x, y = p, b
            for release, printing, binding in data:
                x = max(x, release) + printing
                y = max(y, x) + binding
            if (x, y) != (max(p + u, f), max(b + v, p + w, g)):
                raise AssertionError("incorrect block transfer")


def main(path):
    target = load(path)
    saved = []
    jobs = reads = 0
    for seed in (1, 2):
        summaries(seed)
        cases = target.cases(seed)
        if tuple(cases) != ("first", "second", "third", "adverse"):
            raise AssertionError("unexpected cases")
        for payload in cases.values():
            saved.append(compare(target, payload))
            reads += len(saved[-1][0])
            jobs += 1
        if cases != target.cases(seed):
            raise AssertionError("changed input")
    print(jobs, "supplied jobs,", reads, "complete replies")
    for stream in (tiny(), mixed(1), mixed(2)):
        for payload in stream:
            answer, _ = compare(target, payload)
            jobs += 1
            reads += len(answer)
    if any(a != b for a, b in saved):
        raise AssertionError("prior reply changed")
    print(jobs, "total jobs,", reads, "complete replies and 800 transfer checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
