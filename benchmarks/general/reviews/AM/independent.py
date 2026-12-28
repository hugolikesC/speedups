"""Run standalone, or supply the reviewed experiment.py as the only argument."""

from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv
from typing import NamedTuple


class Row(NamedTuple):
    start: int
    stop: int
    low: int
    high: int
    payload: int


@dataclass
class Work:
    proof_rows: int = 0
    proof_hits: int = 0
    replay_rows: int = 0
    replay_hits: int = 0
    comparisons: int = 0
    bypassed: int = 0
    shifts: int = 0
    seeds: int = 0
    calls: int = 0


def matching(row, keys, work):
    """One binary search, then ranks in descending order. Keep ranks stable."""
    a, b = 0, len(keys)
    while a != b:
        m = (a + b) // 2
        work.comparisons += 1
        if row.stop <= keys[m]:
            b = m
        else:
            a = m + 1
    while a:
        a -= 1
        work.comparisons += 1
        if keys[a] < row.start:
            return
        yield keys[a]


def fold(rows, requests, cap, seed, delta):
    """Competing baseline. Compose the exact clipped suffix in reverse."""
    w = Work()
    keys = sorted(set(requests))
    pending = dict.fromkeys(keys, (0, 0, cap))
    answers = {}
    for j in range(len(rows) - 1, -1, -1):
        if not pending:
            break
        row = rows[j]
        w.proof_rows += 1
        for k in matching(row, keys, w):
            w.proof_hits += 1
            if k not in pending:
                w.bypassed += 1
                continue
            shift, lo, hi = pending[k]
            if shift + row.low >= hi:
                lo = hi
            elif shift + cap + row.high <= lo:
                hi = lo
            else:
                if row.low == row.high:
                    shift += row.low
                else:
                    shift += delta(row, k)
                    w.calls += 1
                lo, hi = min(hi, max(lo, shift)), min(hi, max(lo, cap + shift))
            if lo == hi:
                answers[k] = lo
                del pending[k]
            else:
                pending[k] = shift, lo, hi
    for k, (shift, lo, hi) in pending.items():
        w.seeds += 1
        answers[k] = min(hi, max(lo, seed(k) + shift))
    return [answers[k] for k in requests], w


def peak(rows, requests, cap, seed, delta, budget=64):
    """Find an endpoint of largest guaranteed gain or drop, then replay."""
    w = Work()
    keys = sorted(set(requests))
    n = len(rows)
    pending = dict.fromkeys(keys, (0, n, 0, n))
    starts, values = {}, {}
    for j in range(n - 1, max(0, n - budget) - 1, -1):
        if not pending:
            break
        row = rows[j]
        w.proof_rows += 1
        for k in matching(row, keys, w):
            w.proof_hits += 1
            if k not in pending:
                w.bypassed += 1
                continue
            gain, up, drop, down = pending[k]
            gain += row.low
            drop -= row.high
            if gain < 0:
                gain, up = 0, j
            if drop < 0:
                drop, down = 0, j
            if gain >= cap:
                starts[k], values[k] = up, cap
            elif drop >= cap:
                starts[k], values[k] = down, 0
            else:
                pending[k] = gain, up, drop, down
                continue
            del pending[k]

    for k in pending:
        starts[k], values[k] = 0, seed(k)
        w.seeds += 1
    live = [k for k in keys if starts[k] < n]
    for j in range(min(starts.values(), default=n), n):
        row = rows[j]
        w.replay_rows += 1
        for k in matching(row, live, w):
            w.replay_hits += 1
            if starts[k] > j:
                w.bypassed += 1
                continue
            x = values[k]
            if x + row.low >= cap:
                x = cap
            elif x + row.high <= 0:
                x = 0
            elif row.low == row.high:
                x += row.low
            else:
                x = min(cap, max(0, x + delta(row, k)))
                w.calls += 1
            values[k] = x
    return [values[k] for k in requests], w


def evidence(row, key):
    # One recorded bit per covered sensor selects weak or strong evidence.
    return row.high if (row.payload >> (key - row.start)) & 1 else row.low


def reference(rows, query, cap, seed):
    answer = []
    for key in query:
        x = seed(key)
        for r in rows:
            if r.start <= key < r.stop:
                x = max(0, min(cap, x + evidence(r, key)))
        answer.append(x)
    return tuple(answer)


def compare(target, rows, query, cap, seed, budget, saved):
    expected = reference(rows, query, cap, seed)
    reports = {}
    methods = ["fold", "peak"]
    if target:
        methods += ["direct", "pull", "tail", "bounds"]
    for name in methods:
        loads = calls = 0

        def counted_seed(k):
            nonlocal loads
            loads += 1
            return seed(k)

        def counted_delta(r, k):
            nonlocal calls
            calls += 1
            return evidence(r, k)

        args = rows, query, cap, counted_seed, counted_delta
        if name == "fold":
            answer, w = fold(*args)
        elif name == "peak":
            answer, w = peak(*args, budget)
        else:
            answer, w = target.solve(*args, method=name, budget=budget)
        assert tuple(answer) == expected, (name, rows, query, cap, expected, answer)
        assert (loads, calls) == (w.seeds, w.calls)
        reports[name] = w
        if saved is not None:
            saved.append((answer, expected))
    return reports


def streams():
    q = (7, 2, 0, 1, 5, 0, 7, 4, 6, 3)
    base = [Row(0, 8, -1, 1, 85 if t % 2 else 170) for t in range(512)]
    run = [Row(0, 8, 1, 2, 85 if t % 2 else 170) for t in range(7)]
    seed = lambda k: (3*k) % 8
    yield "clear", base[:-7] + run, q, 7, seed
    yield "noise", base[:-10] + run + base[:3], q, 7, seed
    yield "striped", base[:-7] + [Row(0, 8, -1, 1, 85)]*7, q, 7, seed
    yield "alternating", base, q, 7, seed
    yield "pinned", [Row(0, 9, 0, 1, 256)]*512, q, 7, lambda k: 7
    # Resolving the smallest outstanding key first maximizes list shifts.
    yield "sparse", [Row(k, k+1, 7, 8, 0) for k in reversed(range(64))], \
        tuple(reversed(range(64))) + (5, 2), 7, seed


def small(target):
    # Include disjoint ranges, a zero-net tie, a forced limit and both signs.
    alphabet = (Row(-1, 1, -2, -1, 0), Row(0, 2, 1, 3, 2),
                Row(-1, 2, -1, 1, 5), Row(-1, 2, -1, -1, 0),
                Row(-1, 2, 3, 4, 3), Row(1, 2, 0, 1, 1))
    cases = 0
    for n in range(5):
        for rows in product(alphabet, repeat=n):
            for budget in (0, 2, 4):
                compare(target, rows, (1, -1, 0, 1), 3, lambda k: k + 1,
                        budget, None)
                cases += 1
    compare(target, alphabet, (), 3, lambda k: 0, 1, None)
    return cases + 1


def sweep(target):
    # Compare with both a fixed tail and one picked with hindsight.
    label, clear, q, cap, seed = next(streams())
    print("noise-length peak-rows peak-calls fixed-tail-rows tuned-tail-rows")
    for t in (2, 3, 7, 15, 31, 57, 58):
        noise = [Row(0, 8, -1, 1, 85 if j % 2 else 170) for j in range(t)]
        rows = clear[t:] + noise
        args = rows, q, cap, seed, evidence
        answer, w = peak(*args)
        assert tuple(answer) == reference(rows, q, cap, seed)
        visits = w.proof_rows + w.replay_rows
        assert visits == (7 + 2*t if t <= 57 else 576)
        controls = []
        if target:
            for budget in (64, t + 7):
                reply, c = target.solve(*args, method="tail", budget=budget)
                assert reply == answer
                controls.append(c.proof_rows + c.replay_rows)
        print(t, visits, w.calls, *controls)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    target = None
    if len(argv) == 2:
        spec = spec_from_file_location("reviewed", argv[1])
        target = module_from_spec(spec)
        spec.loader.exec_module(target)
    saved = []
    print("family method rows pairs skipped comparisons calls seeds shifts")
    for label, rows, q, cap, seed in streams():
        reports = compare(target, rows, q, cap, seed, 64, saved)
        for name, w in reports.items():
            print(label, name, w.proof_rows + w.replay_rows,
                  w.proof_hits + w.replay_hits, w.bypassed, w.comparisons,
                  w.calls, w.seeds, w.shifts)
    print("small cases", small(target))
    sweep(target)
    assert all(tuple(a) == expected for a, expected in saved)
    print("retained answers", len(saved))


if __name__ == "__main__":
    main()
