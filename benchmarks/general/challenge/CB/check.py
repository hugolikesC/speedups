"""Run with the path to the reviewed trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor


def exact(reply, expected):
    assert type(reply) is tuple and len(reply) == 3
    state, tally, data = reply
    assert type(state) is tuple and all(type(x) is int for x in state)
    assert type(tally) is int and type(data) is bytes
    assert reply == expected


def check(target, payload):
    expected = target.direct(payload)
    exact(expected, expected)
    exact(target.strong(payload), expected)
    exact(target.optimized(payload), expected)
    got = competitor(payload)
    exact(got, expected)
    return got, expected


def extra():
    for kind, state in (("tank", (8, 0)), ("print", (0, 0)), ("dispatch", (0, 0, 0, -1))):
        yield kind, state, ()

    for d, s, f in product((0, 8, 9, 19, 20, 52), (0, 1, 4, 7), (0, 1, 4, 6, 7, 9)):
        yield "tank", (d, s), ((f, 0), (f, 257), (1, 1), (7, 19), (0, 95), (3, 129))

    for a, b, g in product((-7, 0, 7), (-7, 0, 7), range(16)):
        yield "print", (a, b), ((g, 256), (15 - g, 96), (0, 0), (g, 1), (8, 63))

    for w in product((1, 2, 4), repeat=3):
        for prev in (-1, 0, 1, 2):
            yield "dispatch", (0, 0, 0, prev), ((w, 257), (w, 0), (w[::-1], 31))
            yield "dispatch", (-73, 112, 46, prev), ((w, 95), ((9, 3, 3), 128), (w, 1))


def main(path):
    spec = spec_from_file_location("review_target", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for job in jobs.values():
            saved.append(check(target, job))
    count = 0
    for job in extra():
        check(target, job)
        count += 1

    # Credits repeat at step 64. The initial previous-worker sentinel cannot.
    state = (0, 0, 0, -1)
    weights = (17, 21, 26)
    cycle, _ = check(target, ("dispatch", state, ((weights, 64),)))
    full, _ = check(target, ("dispatch", state, ((weights, 2048),)))
    assert cycle[0][:3] == state[:3] and cycle[0][3] != state[3]
    assert full[2] == cycle[2] * 32
    assert full[1] == cycle[1] * 32 + 31 * (cycle[2][0] != cycle[2][-1])
    for got, expected in saved:
        exact(got, expected)
    print("OK", len(saved), "generated,", count, "edge cases, and two period checks")


if __name__ == "__main__":
    main(sys.argv[1])
