"""Run with python3 -B check.py."""

from random import Random

from workload import cases, special


def replay(initial, k, batches):
    # Keep a second copy at a different point in the stream.
    engines = (special(initial, k), special(initial, k))
    scores = (list(initial), list(initial))
    saved = []
    for forward, backward in zip(batches, reversed(batches)):
        for board, current, batch in zip(engines, scores, (forward, backward)):
            for i, score in batch:
                current[i] = score
            # Stable sort preserves ascending ID on every tie.
            ordered = sorted(range(len(current)), key=current.__getitem__, reverse=True)
            want = tuple(ordered[:k])
            got = board.apply(batch)
            assert type(got) is tuple and all(type(i) is int for i in got)
            assert got == want, (k, got[:10], want[:10])
            saved.append((got, want))
    del board, engines
    assert all(got == want for got, want in saved)


def valid_score(value):
    return type(value) is int and -(10**12) <= value <= 10**12


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1
    label, = data
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
    assert all(c.isalnum() or c in " -" for c in label)
    payload = data[label]
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(valid_score(s) for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert 0 < sum(map(len, batches)) <= 60000 and () in batches
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, score in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n and valid_score(score)
    assert len(set(initial)) < n
    replay(initial, k, batches)
    assert data == cases(seed)
    print(seed, n, k, len(batches), batches.count(()), sum(map(len, batches)))
    return label, payload


def boundaries():
    hi = 10**12
    lo = -hi
    initial = (lo,) * 256
    batches = ((), ((200, hi), (180, hi), (5, hi)), ((1, hi),),
               ((191, hi), (200, hi)), ((1, lo), (180, lo), (5, lo)),
               ((191, lo), (200, lo)), tuple((i, hi - i) for i in reversed(range(256))),
               tuple((i, lo) for i in range(256)), ())
    for k in (1, 3, 256):
        replay(initial, k, batches)
    # A previously ignored change becomes visible when leading scores fall.
    replay((8, 8, 8, 0) + (lo,) * 252, 2,
           (((3, 7),), ((0, 6), (1, 6)), ((0, 8),), (), ((2, lo),)))
    replay(tuple(range(8192)), 8192,
           ((), ((0, hi),), tuple((i, 1) for i in range(8192)), ()))


def stress(seed):
    draw = Random(seed).random
    n = 319
    values = (-10**12, -21, -1, 0, 1, 2, 10**12)
    initial = tuple(int(draw() * 1000) - 500 for _ in range(n))
    batches = []
    ids = list(range(n))
    for t in range(42):
        changes = []
        for j in range((0, 1, 8, 45, n, 7)[t % 6]):
            p = j + int(draw() * (n - j))
            ids[j], ids[p] = ids[p], ids[j]
            x = values[int(draw() * len(values))] if t % 3 else int(draw() * 2000) - 1000
            changes.append((ids[j], x))
        batches.append(tuple(changes))
    for k in (1, 17, n - 1):
        replay(initial, k, tuple(batches))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for these checks.")
    print("seed records k batches empty replacements")
    first, second = sample(1), sample(2)
    assert first[0] == second[0] and first[1] != second[1]
    boundaries()
    for seed in (1, 2):
        stress(seed)
    print("All checks passed.")
