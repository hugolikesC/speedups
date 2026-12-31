"""Differential checks against the assigned printer schema."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load(path):
    spec = spec_from_file_location("printer_reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_repetition(nxt, cost, start, steps):
    # Trace the state IDs from this particular start. This needs no
    # knowledge of the phase order, cost ranges or setup structure.
    seen = {}
    path = []
    state = start
    while state not in seen:
        seen[state] = len(path)
        path.append(state)
        state = nxt[state]
    cut = seen[state]
    if steps < cut:
        return path[steps], sum(cost[s] for s in path[:steps])
    period = path[cut:]
    laps, rest = divmod(steps - cut, len(period))
    total = sum(cost[s] for s in path[:cut])
    total += laps * sum(cost[s] for s in period)
    total += sum(cost[s] for s in period[:rest])
    return period[rest], total


def verify(nxt, cost, requests, expected):
    got = solve(nxt, cost, requests)
    assert type(got) is tuple and len(got) == len(requests) == len(expected)
    for i, (answer, target) in enumerate(zip(got, expected)):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is int and type(answer[1]) is int
        assert answer == target, (len(nxt), i, requests[i], answer, target)


def check(app):
    # Compressed printers, partial final blocks and multiple printers.
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 19, 57, 60, 68, 123, 193)
    for seed in (-82, 0, 1, 47):
        for n in sizes:
            for m, horizon in ((0, 21), (8, 0), (1, 1), (9, 6), (12, 9), (15, 111)):
                inputs = app.generate(seed, n, m, horizon)
                verify(*inputs, app.direct(*inputs))

    # Exercise every possible entry phase on both sides of the shortcut,
    # with nonmonotone lengths, duplicates and transitions across the wrap.
    for n in (1, 2, 3, 4, 5, 6, 7, 11, 35, 68, 157):
        nxt, cost, _ = app.generate(207, n, 0, 0)
        requests = tuple((i, k) for i in reversed(range(n))
                         for k in (7, 6, 1, 13, 2, 0, 3, 8, 66, 67, 7))
        verify(nxt, cost, requests, app.direct(nxt, cost, requests))

    # The largest legal batch wraps from phase 65 to phase zero.
    for seed in range(128):
        nxt, cost, _ = app.generate(seed, 68, 0, 0)
        if nxt[65] == 0:
            requests = tuple((i, k) for i in (0, 1, 2, 63, 64, 65, 66, 67)
                             for k in (65, 66, 67, 132, 133))
            verify(nxt, cost, requests, app.direct(nxt, cost, requests))
            break
    else:
        raise AssertionError("maximum batch absent")

    nxt, cost, _ = app.generate(16, 1109, 0, 0)
    requests = ((0, 76), (1, 77), (0, 123), (1108, 7), (1107, 49), (0, 76))
    verify(nxt, cost, requests, app.direct(nxt, cost, requests))

    huge = 10**15
    for seed, n, m in ((4, 1, 11), (5, 2, 11), (6, 3, 11), (1, 7, 30),
                       (73, 4097, 12), (257, 1733, 255), (-41, 2009, 1)):
        nxt, cost, requests = app.generate(seed, n, m, huge)
        requests += ((n - 1, huge), (0, huge - 1), (n - 1, 0), (1 % n, 1),
                     (0, 2), (n - 1, huge - 2), requests[0])
        expected = tuple(by_repetition(nxt, cost, *request) for request in requests)
        verify(nxt, cost, requests, expected)


if __name__ == "__main__":
    check(load(sys.argv[1]))
