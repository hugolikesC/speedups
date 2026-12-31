"""Check carousel cues by literal playback and by tracing first revisits."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for index, (pair, want) in enumerate(zip(actual, expected)):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == want, (index, pair, want)


def trace(nxt, cost, start):
    """Follow arbitrary successors until a state repeats, ignoring numbering."""
    first = {}
    visited = []
    totals = [0]
    state = start
    while state not in first:
        first[state] = len(visited)
        visited.append(state)
        totals.append(totals[-1] + cost[state])
        state = nxt[state]
    return visited, totals, first[state]


def by_cycle(nxt, cost, queries):
    result = []
    for start, steps in queries:
        states, totals, tail = trace(nxt, cost, start)
        if steps < tail:
            result.append((states[steps], totals[steps]))
            continue
        laps, rest = divmod(steps - tail, len(states) - tail)
        extra = laps * (totals[-1] - totals[tail])
        result.append((states[tail + rest], totals[tail + rest] + extra))
    return tuple(result)


def check(app):
    literal = 0
    for seed in (-17, 0, 1, 9, 41, 517):
        for i, n in enumerate((1, 2, 3, 7, 17, 33, 64, 125)):
            for j, horizon in enumerate((0, 1, 4, 5, 14, 63)):
                count = (1, 2, 3, 7, 11, 18)[(i + j + seed) % 6]
                args = app.generate(seed, n, count, horizon)
                verify(solve(*args), app.direct(*args))
                literal += 1
    for count in (0, 1, 2, 5, 11, 12, 96):
        args = app.generate(735, 1453, count, 27)
        verify(solve(*args), app.direct(*args))
        literal += 1

    # Approach every jump on both sides, then complete the first lap.
    nxt, cost, _ = app.generate(32, 265, 0, 0)
    cues = []
    for start in range(len(nxt)):
        states, _, tail = trace(nxt, cost, start)
        stops = {0, 1, 4, 5, tail, len(states)}
        for index, state in enumerate(states, 1):
            if nxt[state] != state + 1:
                stops.update((index - 1, index, index + 1))
        cues.extend((start, k) for k in sorted(stops))
    cues = tuple(cues)
    expected = app.direct(nxt, cost, cues)
    verify(by_cycle(nxt, cost, cues), expected)
    verify(solve(nxt, cost, cues), expected)
    for cue, answer in zip(cues, expected):
        verify(solve(nxt, cost, (cue,)), (answer,))

    # Use first revisits to predict huge walks, including a one-photo reel.
    huge = 10**15
    long_batches = 0
    for n in (1, 2, 19, 1453, 2001):
        for count in (1, 2, 8, 128):
            args = app.generate(8194, n, count, huge)
            verify(solve(*args), by_cycle(*args))
            long_batches += 1
    nxt, cost, _ = app.generate(11, 1265, 0, 0)
    mixed = ((0, 0), (1264, huge), (23, 1), (1264, huge - 1), (12, 0))
    mixed = mixed * 4 + mixed[::-1]
    saved = solve(nxt, cost, mixed)
    original = by_cycle(nxt, cost, mixed)
    verify(saved, original)
    verify(solve(nxt, cost, mixed[::-1]), original[::-1])
    verify(saved, original)
    print(literal, "direct batches,", len(cues), "boundary cues,",
          long_batches, "long batches and mixed duplicate checks passed")


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("carousel_workload", sys.argv[1])
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    check(application)
