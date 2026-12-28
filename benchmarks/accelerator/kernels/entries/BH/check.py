"""Small exact differential checks for the stream processor."""

from itertools import product
from random import Random

import kernel


_HUGE = 1 << 181
_INITIAL = {"route": 1, "a": 6, "b": -8, "shift": 4, "gain": -3}


def plain(x):
    return x // 3 - 2 * (x % 7)


def watched(x, read):
    if x % 11 == 0:
        return x // 11
    if (x + read("route")) % 2:
        s = read("a") + x + read("a")
    else:
        s = read("b") - x
    if s > 0:
        return s * read("gain")
    return s - read("shift")


def project(raw):
    if abs(raw) > (1 << 100):
        return -raw
    return raw % 9 - 4


def exact(actual, expected):
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected, (actual, expected)


def validate(engine, capacity):
    assert len(engine.values) <= capacity
    assert len(engine.posts) <= capacity
    assert len(engine.keys) == len(engine.page) <= capacity
    assert engine.reads.keys() <= engine.values.keys()
    assert all(engine.values[x] == y for x, y in zip(engine.keys, engine.page))
    for leaders in (engine.forward, engine.backward):
        assert leaders is None or len(leaders) <= capacity


def run(score, post, initial, k, capacity, frames):
    external = None if initial is None else initial.copy()
    engine = kernel.make(score, post, external, k, capacity)
    assert external == initial
    if external:
        external["route"] = _HUGE
    original = None if external is None else external.copy()
    state = None if initial is None else initial.copy()
    saved = []
    count = 0
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if state is None:
            values = [post(score(x)) for x in items]
        else:
            state.update(changes)
            values = [post(score(x, state.__getitem__)) for x in items]
        if k is None:
            expected = tuple(values)
        else:
            assert len(items) >= k
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            expected = tuple(order[:k])
        answer = engine.apply(items, changes)
        exact(answer, expected)
        validate(engine, capacity)
        assert before == (items, changes) and external == original
        saved.append((answer, expected))
        count += len(items)
    for answer, expected in saved:
        exact(answer, expected)
    return count


def examples():
    items = (2, 17, 19, 0) * 2 + (2, 17)
    rank = kernel.make(lambda x: x, lambda x: x // 10, None, 6, 3)
    first = rank.apply(items, {})
    exact(first, (1, 2, 5, 6, 9, 0))
    exact(rank.apply(items[::-1], {}), (0, 3, 4, 7, 8, 1))
    exact(first, (1, 2, 5, 6, 9, 0))
    count = 2 * len(items)
    # All keys have equal scores. Reversing a slice changes which keys
    # take the earliest positions, even with a reusable rank summary.
    base = (7, 12, 19, 33, -1, 17, 100)
    words = (base, base[::-1], (9, 8) + base + (3,), base + (1, 2),
             base[::-1] * 2, base * 2 + (7, 12))
    for k in (None, 1, 3, 7):
        count += run(lambda x, read: x, lambda v: -4, {}, k, 7,
                     tuple((word, {}) for word in words))
    # A change on an empty frame must invalidate later hits.
    count += run(watched, project, _INITIAL, None, _HUGE, (
        ((2, 7, 2), {}), ((), {"route": 0, "b": 42}),
        ((2, 7, 2), {}), ((2, 7, 2), {"route": 0}), ((), {})))
    return count


def periodic():
    count = 0
    for size in (31, 257):
        block = tuple(range(-size // 2, -size // 2 + size))
        rev = block[::-1]
        shifted = (_HUGE,) + block + (-_HUGE,)
        almost = block * 2 + block[:5] + (_HUGE,)
        scans = (block * 3 + block[:7], rev * 3, shifted * 2, block * 2,
                 almost, rev * 2 + rev[:3])
        for cap in (size - 1, size, size + 1):
            for k in (None, 7, size + 2):
                count += run(plain, project, None, k, cap, tuple((w, {}) for w in scans))
        if size == 31:
            changes = ({}, {"route": 0}, {"shift": 4}, {"a": -_HUGE},
                       {"route": 1, "gain": 3}, {"b": _HUGE})
            for cap in (0, 1, 30, 31, 32):
                for k in (None, 13):
                    count += run(watched, project, _INITIAL, k, cap, zip(scans, changes))
    return count


def small_periods():
    slow_start = (11, 11, 11, 11, 12, 13, 14, 15, 16, 17, 18)
    assert kernel._unit(slow_start * 3, 0) == slow_start
    count = 0
    for block in product((-3, 0, 1), repeat=3):
        backwards = block[::-1]
        scans = (block * 3 + block[:1], backwards * 3 + backwards[:2],
                 (8,) + block * 3)
        for cap in (0, 2, 3):
            for k in (1, 3, 5, 10):
                count += run(lambda x: x, abs, None, k, cap, ((x, {}) for x in scans))
    return count


def randomized(seed):
    rng = Random(seed)
    count = 0
    for initial, score in ((None, plain), (_INITIAL, watched)):
        for k in (None, 1, 5):
            for cap in (0, 1, 5, 16, 64):
                frames = []
                current = _INITIAL.copy()
                for i in range(16):
                    lo = 0 if k is None else k
                    n = rng.randrange(lo, 35)
                    if i == 3 and k is None:
                        n = 0
                    if i % 5 == 2:
                        items = frames[-1][0][::-1]
                    elif i % 5 == 4:
                        items = frames[-1][0]
                    else:
                        width = rng.randrange(1, 8) if i % 4 == 0 else max(n, 1)
                        values = [rng.randrange(-13, 15) for _ in range(width)]
                        if i % 7 == 1:
                            values[0] = rng.choice((-_HUGE, _HUGE))
                        items = tuple(values[j % width] for j in range(n))
                    changes = {}
                    if initial is not None:
                        field = rng.choice(tuple(current))
                        if i % 6 == 1:
                            changes[field] = current[field]
                        elif i % 6 == 2:
                            changes = {f: rng.randrange(-8, 10) for f in current}
                        elif i % 6 in (3, 4):
                            changes[field] = rng.choice((_HUGE, -_HUGE, 3, -4, 1))
                        current.update(changes)
                    frames.append((items, changes))
                count += run(score, project, initial, k, cap, frames)
    return count


def main():
    total = examples() + periodic() + small_periods() + randomized(1) + randomized(2)
    assert total < 80000
    return total


if __name__ == "__main__":
    main()
