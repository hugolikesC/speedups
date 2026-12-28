"""Check exactness, bounded state and the interval guarantees."""

from itertools import product

from experiment import Reuse, render


def check(keys):
    calls = 0

    def value(key):
        return None if key == 0 else (key, -key)

    def counted(key):
        nonlocal calls
        calls += 1
        return value(key)

    cache = Reuse(counted)
    trace = [(0, 0, 0)]
    for key in keys:
        active = cache.credit >= 0
        before = calls
        assert cache(key) == value(key)
        hit = calls == before
        assert calls - before in (0, 1)
        assert -16 <= cache.credit <= 4
        assert len(cache.recent) == len(cache.older) == 8
        assert any(entry is cache.anchor for entry in cache.recent)
        m, h, _ = trace[-1]
        trace.append((m + (active and not hit), h + hit, calls))

    # Every contiguous interval, including those entering with a full budget
    # or partway through a pause.
    for i, (m0, h0, c0) in enumerate(trace):
        seen = set()
        fits = True
        for j in range(i + 1, len(trace)):
            m, h, c = trace[j]
            assert m - m0 <= 4 + (j - i + 16) // 17 + h - h0
            key = keys[j - 1]
            if key not in seen:
                seen.add(key)
                fits &= sum((k & 7) == (key & 7) for k in seen) <= 2
            if fits:
                assert c - c0 <= 16 + 17 * len(seen)
            if len(seen) == 1:
                assert c - c0 <= 17


def main():
    for word in product((0, 8, 16), repeat=6):
        check((1, 2, 3, 4) + word)
    check(list(range(69)) + [0] * 40 + list(range(16)) * 3)
    check([0, 8, 16] * 20 + [2**32 - 1, 7, 15] * 20)
    check([1, 2, 3, 4] + [x for i in range(5, 10) for x in [i] + [0] * 16])
    contexts = []

    def finish(value, context):
        contexts.append(context)
        return context, value

    a, b = Reuse(lambda k: k + 1), Reuse(lambda k: -k)
    assert render([], a, finish) == []
    saved = []
    for i in range(60):
        k = 8 * (i % 3)
        saved += render([(k, i)], a if i % 2 else b, finish)
    del a, b
    assert contexts == list(range(60))
    assert saved == [(i, 8 * (i % 3) + 1 if i % 2 else -8 * (i % 3)) for i in range(60)]
    print("Passed 729 colliding continuations, switch traces and ordered interleaving.")


if __name__ == "__main__":
    main()
