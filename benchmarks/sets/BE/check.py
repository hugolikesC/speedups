"""Differential replay against a stable full sort, including saved answers."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def _replay(samples):
    live = [(special(spec), list(spec[0]), spec[1], stream)
            for spec, stream in samples]
    saved = []
    for step in range(max(len(stream) for _, stream in samples)):
        for engine, scores, k, stream in live:
            if step >= len(stream):
                continue
            batch = stream[step]
            assert type(batch) is tuple and len(dict(batch)) == len(batch)
            for pair in batch:
                assert type(pair) is tuple
                i, s = pair
                assert type(i) is int and 0 <= i < len(scores)
                assert type(s) is int and -_LIMIT <= s <= _LIMIT
                scores[i] = s
            # Stable sorting preserves ascending ID order for equal scores.
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            expected = tuple(order[:k])
            answer = engine.apply(batch)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected
            saved.append((answer, expected))
    return saved


def check(*samples):
    saved = _replay(samples)
    # No engine survives the replay. Every earlier reply must still be intact.
    assert all(answer == expected for answer, expected in saved)


def generated(seed):
    data = cases(seed)
    assert data == cases(seed) and list(data) == ["resource-requests"]
    spec, stream = data["resource-requests"]
    scores, k = spec
    n = len(scores)
    assert type(scores) is tuple and 2048 <= n <= 12288
    assert all(type(s) is int and -_LIMIT <= s <= _LIMIT for s in scores)
    assert type(k) is int and 1 <= k <= min(n, 1024)
    assert type(stream) is list and 64 <= len(stream) <= 100
    assert () in stream and 0 < sum(map(len, stream)) <= 160000

    # In each cycle the first pair alternates until its unchanged renewal.
    last = ()
    cuts = set()
    for batch in stream:
        if batch:
            (a, x), (b, y) = batch[:2]
            assert abs(a - b) >= n // 2 and x > y
            if not last:
                assert batch[2][1] == batch[3][1] == (x + y) // 2
                cuts.add(batch[2][1])
            elif batch != last[:2]:
                assert (a, b) == (last[1][0], last[0][0])
        last = batch
    assert min(cuts) < 0 < max(cuts) and 0 in cuts
    return spec, stream


def stress(seed):
    rng = Random(seed)
    n = 512
    values = (-_LIMIT, -9, -8, -1, 0, 1, 8, 9, _LIMIT)
    stream = [(), ((n - 1, _LIMIT), (0, -_LIMIT))]
    for value in (_LIMIT, -_LIMIT, 0):
        stream.append(tuple((i, value) for i in reversed(range(n))))
        stream.append(tuple((i, -_LIMIT) for i in range(193)))
    for step in range(60):
        size = (1, 3, 65, 257, n)[step % 5]
        start = int(rng.random() * n)
        # An odd stride visits each ID once modulo this power of two.
        ids = ((start + 239 * j) % n for j in range(size))
        stream.append(tuple((i, values[int(rng.random() * len(values))]) for i in ids))
    return ((0,) * n, 193), stream


def main():
    first, second = generated(1), generated(2)
    assert first[0] != second[0]
    assert list(map(len, first[1])) != list(map(len, second[1]))
    check(first, second)
    check(stress(1), stress(2))

    spec = ((12, 9, 8, -8, -9, -20), 3)
    check((spec, [(), ((1, 13),), ((5, -10),), ((0, -20), (5, 15)),
                  ((1, -9), (2, -10), (3, -11)), ()]),
          (spec, [((0, 0), (1, 0)), ((3, 1),), ((4, 99),), ()]),
          (((0,), 1), [(), ((0, -_LIMIT),), ((0, _LIMIT),)]))

    # Every transition between three-ID score vectors, including k=N.
    values = (-_LIMIT, 0, _LIMIT)
    vectors = [(a, b, c) for a in values for b in values for c in values]
    stream = [tuple(enumerate(v)) for v in vectors]
    for initial in vectors:
        reset = tuple(enumerate(initial))
        transitions = [()] + [r for change in stream for r in (change, reset)]
        for k in (1, 2, 3):
            check(((initial, k), transitions))
    print("All resource request checks passed.")


if __name__ == "__main__":
    main()
