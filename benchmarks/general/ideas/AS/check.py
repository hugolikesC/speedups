"""Small differential checks against independently updated scalar cells."""

from random import Random

from experiment import Direct, HISTORY, Pull, SLOTS, Tiles, WIDTH


def _test(initial, fn, requests):
    state = list(initial)
    engines = (Direct(initial, fn), Pull(initial, fn), Tiles(initial, fn),
               Tiles(initial, fn, guard=False))
    saved = []
    for step, (mode, edits, lo, hi) in enumerate(requests):
        for key, value in edits:
            state[key] = value
        expected = tuple(fn(i, mode, state.__getitem__) for i in range(lo, hi))
        for engine in engines:
            actual = engine.apply(mode, edits, lo, hi)
            assert type(actual) is tuple and actual == expected, (step, actual, expected)
            if step in (0, 2, 5, 7):
                saved.append((actual, expected))
    w = engines[2].w
    assert w.calls == w.installs + w.bypass
    assert w.sliced + w.bypass == w.rows
    assert w.added <= w.tiles * SLOTS * WIDTH
    del engine, engines
    assert all(old == expected for old, expected in saved)
    return w


def boundaries():
    # First warm exactly one tile. Read a spill-only key from its final row.
    def wide(i, mode, read):
        return tuple(read(i * 5 + j) for j in range(5))

    end = WIDTH * 5
    requests = [
        (0, (), 0, WIDTH),
        (0, ((0, 5), (end - 1, 9)), 1, 2),
        (0, ((5, 3),), 1, 2),
        (0, ((5, 4),), 1, 2),
        (0, ((5, 1),), 1, 2),
        (0, (), 0, WIDTH),
    ]
    w = _test((0,) * end, wide, requests)
    assert w.spills == 4 and w.bypass == 2

    # A cursor exactly one ring behind must still see its oldest edit.
    for gap in (HISTORY, HISTORY + 1):
        edits = ((0, 7),) + tuple((2, j) for j in range(1, gap))
        stream = [(0, (), 0, 2), (1, edits, 0, 0), (0, (), 1, 2), (0, (), 0, 1)]
        w = _test((0, 0, 0), lambda i, m, r: r(i), stream)
        assert w.wraps == int(gap > HISTORY)
        assert w.probes == (gap if gap == HISTORY else 0)


def changing(i, mode, read):
    if i == 2:
        return None
    key = 2 + (i * 7 + read(0) + mode) % 90
    if read(1) % 3:
        return (i, mode, read(key), read(key))
    return (read(1), read(2 + read(key) % 90))


def random_stream(seed):
    rng = Random(seed)
    for step in range(180):
        n = (0, 1, 2, 5, 0, 1, 3, 0, 1, 2, 33)[step % 11]
        edits = tuple((int(rng.random() * 92), int(rng.random() * 31) - 15)
                      for _ in range(n))
        if step % 6 == 0:
            edits += ((0, step), (1, step // 6), (0, step + 1))
        lo = int(rng.random() * 42)
        hi = lo + int(rng.random() * (42 - lo))
        if step % 7 == 0:
            lo, hi = 0, 41
        yield int(3 * rng.random()), edits, lo, hi


if __name__ == "__main__":
    boundaries()
    for seed in (1, 2):
        _test(tuple(range(92)), changing, random_stream(seed))
    print("ok")
