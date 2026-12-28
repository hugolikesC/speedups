"""Deterministic differential and boundary checks for engine.py."""

from random import Random

import engine

MAX = 2**63 - 1
LIMIT = 10**9


def verify(machine, request, expected):
    answer = machine.apply(request)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (request, answer, expected)
    return answer


def reference(spec, request):
    # Independent oracle: direct steps for small counts, doubling for large ones.
    nexts, costs = spec
    state, runs = request
    total = 0
    for b, n in runs:
        if n <= 128:
            for _ in range(n):
                total += costs[state][b]
                state = nexts[state][b]
            continue
        jumps = [(row[b], fees[b]) for row, fees in zip(nexts, costs)]
        while n:
            if n & 1:
                state, delta = jumps[state]
                total += delta
            n >>= 1
            if n:
                jumps = [(jumps[s][0], d + jumps[s][1]) for s, d in jumps]
    return state, total


def tail_and_cycle():
    spec = (((1,), (2,), (3,), (4,), (2,)), ((7,), (-11,), (5,), (-9,), (1,)))
    machine = engine.make(spec)
    verify(machine, (3, ()), (3, 0))
    verify(machine, (0, ((0, 0), (0, 1))), (1, 7))
    for n in (*range(2, 16), MAX - 2, MAX - 1, MAX):
        turns, r = divmod(n - 2, 3)
        expected = 2 + r, -4 - 3 * turns + (0, 5, -4)[r]
        verify(machine, (0, ((0, n),)), expected)
    for s in range(5):
        request = s, ((0, MAX), (0, 0), (0, MAX - 1), (0, 11))
        verify(machine, request, reference(spec, request))


def eviction_and_isolation():
    nexts = ((0, 0),)
    a = engine.make((nexts, ((LIMIT, -LIMIT),)))
    b = engine.make((nexts, ((-1, 0),)))
    run = (0, MAX)
    saved = verify(a, (0, (run, run)), (0, 2 * LIMIT * MAX))
    verify(a, (0, ((1, MAX), run)), (0, 0))
    for n in range(2, 2 * engine._RESULTS + 5):
        request = (0, ((0, n),))
        verify(a, request, (0, LIMIT * n))
        verify(b, request, (0, -n))
    assert len(a.results) == len(a.fifo) == engine._RESULTS
    assert (0, 0, MAX) not in a.results
    verify(a, (0, (run,)), (0, LIMIT * MAX))
    del a, b
    assert saved == (0, 2 * LIMIT * MAX)


def long_paths():
    size = 4096
    last = size - 1
    # One maximal chain into a fixed point and four full-length cycles.
    nexts = tuple((min(s + 1, last),) + ((s + 1) % size,) * 4 for s in range(size))
    costs = tuple((1, -1, 0, 2, -3) for _ in range(size))
    machine = engine.make((nexts, costs))
    verify(machine, (0, ((0, last),)), (last, last))
    for b in (0, 1, 2, 3, 4, 0):
        for s, n in ((0, MAX - b), (1, 11), (last, MAX), (0, size), (5, MAX - 8)):
            end = min(s + n, last) if b == 0 else (s + n) % size
            verify(machine, (s, ((b, n),)), (end, costs[0][b] * n))
        assert machine.used <= engine._ORBIT_STATES
    verify(machine, (0, ((0, MAX - 7),)), (last, MAX - 7))
    # Highest legal symbol.
    wide = engine.make((((0,) * 255 + (1,), (0,) * 256), ((-3,) * 256, (5,) * 256)))
    verify(wide, (0, ((255, MAX),)), (1, 2 * (MAX // 2) - 3))


def merging_paths():
    # Two tails enter the same 13-cycle at different positions.
    edges = tuple(range(1, 27)) + (14, 19)
    spec = tuple((s,) for s in edges), tuple((s - 17,) for s in range(len(edges)))
    machine = engine.make(spec)
    for start in (0, 27, 1, 19, 26, 0):
        for count in (MAX, 9, 13, 14, 26, 27, MAX - 4):
            request = start, ((0, count),)
            verify(machine, request, reference(spec, request))


def differential(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    size, width = 13 + pick(18), 3 + pick(5)
    nexts = tuple(tuple(pick(size) for _ in range(width)) for _ in range(size))
    costs = tuple(tuple(pick(2 * LIMIT + 1) - LIMIT for _ in row) for row in nexts)
    spec = nexts, costs
    machine = engine.make(spec)
    for _ in range(60):
        counts = (0, 1, 2, 8, 9, pick(120), MAX - pick(1000), 1 << pick(63))
        runs = tuple((pick(width), counts[pick(len(counts))]) for _ in range(pick(16)))
        request = pick(size), runs
        expected = reference(spec, request)
        verify(machine, request, expected)
        verify(machine, request, expected)


def main():
    tail_and_cycle()
    eviction_and_isolation()
    long_paths()
    merging_paths()
    for seed in (1, 2):
        differential(seed)
    print("All checks passed.")


if __name__ == "__main__":
    main()
