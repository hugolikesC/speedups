"""Small exhaustive and boundary checks for windowed intermediate reuse."""

from collections import Counter
from itertools import product

from experiment import Counts, Deferred, LRU, direct


def payload(k):
    return None if k == 0 else (k, k + 1)


def emit(value, arg):
    return arg, -1 if value is None else sum(value)


def trace(pages, k, b, limit):
    engine = Deferred(k, b, limit)
    baseline = LRU(k)
    order, saved = [], []
    c = Counts()
    for page in pages:
        rows = [(key, j) for j, key in enumerate(page)]
        expected = direct(rows, payload, emit)
        misses, actual = Counter(), Counter()

        def derive(key):
            actual[key] += 1
            return payload(key)

        # Plain recency list, independent of both ordered maps.
        for key in page:
            if key in order:
                order.remove(key)
            else:
                misses[key] += 1
                if len(order) == k:
                    del order[0]
            order.append(key)
        got = engine.apply(rows, derive, emit, c)
        assert got == expected == baseline.apply(rows, payload, emit)
        assert all(actual[key] <= misses[key] for key in actual)
        target = [(key, payload(key)) for key in order]
        assert list(engine.cache.items()) == list(baseline.cache.items()) == target
        assert c.peak_heads <= b and c.peak_victims <= k
        saved.append((got, expected))
    return saved


def exhaustive():
    trials = 0
    for keys in product(range(3), repeat=6):
        for k, b, limit in ((1, 1, 8), (1, 2, 3), (2, 1, 8), (2, 2, 8), (2, 3, 2)):
            for cut in (0, 1, 2, 3, 4, 5):
                pairs = trace((keys[:cut], (), keys[cut:]), k, b, limit)
                assert all(old == expected for old, expected in pairs)
                trials += 1
    return trials


def cycle(k, b, width):
    calls = 0

    def counted(key):
        nonlocal calls
        calls += 1
        return payload(key)

    rows = [(key, p) for p in range(9) for key in range(width)]
    got = Deferred(k, b).apply(rows, counted, emit)
    assert got == direct(rows, payload, emit)
    return calls


def boundaries():
    for k in range(1, 7):
        for b in (k, k + 1, k + 4):
            w = k + b
            assert cycle(k, b, w) == w
            assert cycle(k, b, w + 1) == 9 * (w + 1)
            assert cycle(k, b + 1, w + 1) == w + 1
    # Restore the same victims repeatedly, with multiple commits and None.
    pages = (range(3), [3, 2, 4, 1, 0, 5, 6, 3] * 13, [5] * 2100, range(7))
    saved = trace(pages, 3, 4, 17)
    assert all(got == expected for got, expected in saved)


if __name__ == "__main__":
    print("Exhaustive cases", exhaustive())
    boundaries()
    print("Boundary, state, call and retained-output checks passed.")
