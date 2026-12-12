"""Compare every reported value with a fresh recursive memo for each frame."""

from workload import cases, special


def reference(values, count, compute, requests):
    memo = {}
    stack = [count]

    def read(i):
        assert type(i) is int and 0 <= i < len(values)
        return values[i]

    def ask(q):
        assert type(q) is int and 0 <= q < stack[-1]
        if q not in memo:
            assert len(stack) <= 24
            stack.append(q)
            memo[q] = compute(q, read, ask)
            stack.pop()
        return memo[q]

    result = tuple(map(ask, requests))
    del ask
    return result, memo


def check(seed):
    cases_for_seed = cases(seed)
    assert list(cases_for_seed) == ["rain-gauge-map"]
    initial, count, compute, frames = cases_for_seed["rain-gauge-map"]
    assert type(initial) is tuple and len(initial) == 16384 and count == 16352
    assert all(v is None or (type(v) is int and 0 <= v <= 10**18) for v in initial)
    assert len(frames) == 128
    engine = special(initial, count, compute)
    values = list(initial)
    page_edits = {}
    seen = set()
    reached = requested = 0

    for step, (edits, page) in enumerate(frames):
        assert type(edits) is dict and type(page) is tuple and len(page) <= 256
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(initial)
            assert v is None or (type(v) is int and 0 <= v <= 10**18)
            values[i] = v
        expected, memo = reference(values, count, compute, page)
        if step % 4 == 0:
            assert len(memo) == 511 and seen.isdisjoint(memo)
        seen.update(memo)
        reached += len(memo)
        requested += len(page)
        page_edits.update(edits)
        got = engine.apply(page_edits, page)
        assert page_edits == edits
        page_edits.clear()
        assert type(got) is tuple and got == expected
        assert all(type(a) is type(b) for a, b in zip(got, expected))

    assert requested == 18668 and reached <= 80000 and len(seen) == count
    print(f"seed {seed} | {requested} answers | {reached} reached pairs | {count} questions")
    return count, compute


def boundaries(count, compute):
    n, tiles = 8192, 2720
    blank = (None,) * (2 * n)
    first = special(blank, count, compute)
    other = special(blank, count, compute)
    # The last region is cached before any of its smaller tiles are queried.
    region = n + tiles - 1
    station = n - 1
    page = (region + 2 * tiles, region, region + tiles, station, region)
    saved = first.apply({station: 79}, page)
    assert saved == ("partial", 79, 1, 79, 79)
    assert first.apply({station + n: 80}, ()) == ()
    assert first.apply({}, page) == saved
    assert first.apply({station: None}, ()) == ()
    assert first.apply({}, page) == ("heavy", 80, 1, 80, 80)
    assert other.apply({}, page) == ("offline", None, 0, None, None)
    assert first.apply({station + n: None, station: 0}, page) == ("partial", 0, 1, 0, 0)
    assert saved == ("partial", 79, 1, 79, 79)

    small = (n, n + tiles, n + 2 * tiles)
    assert first.apply({}, small) == (None, 0, "offline")
    assert first.apply({0: 0, 1: 79, 2: 0}, small) == (79, 3, "normal")
    assert first.apply({0: None}, small) == (79, 2, "partial")
    assert first.apply({1: None, 1 + n: 80}, small) == (80, 2, "heavy")
    assert first.apply({1 + n: None, 2: None}, small) == (None, 0, "offline")


if __name__ == "__main__":
    boundaries(*check(1))
    check(2)
