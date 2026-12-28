"""Exercise real containers as well as instrumented plans."""

from experiment import Labels, Layout, Tones, compare


def replay(kind, data, batches, oracle):
    plan = kind(data)
    saved = []
    for q in batches:
        expected = oracle(q)
        got = plan.apply(q)
        assert got == expected == plan.direct(q)
        saved.append((got, expected))
    del plan
    assert all(got == expected for got, expected in saved)
    return compare(kind, data, [(i % 3, q) for i, q in enumerate(batches)])


def main():
    # Exactly one unit short, then cross. Tiny intervals stay cheap afterwards.
    heights = (10**12, 1, 2, 0, 4, 7, 1, 8)
    intervals = [(0, 6)] * 4 + [(0, 0), (2, 5)]
    intervals += [(i, j) for i in range(9) for j in range(i, 9)]
    replay(Layout, heights, intervals, lambda q: sum(heights[q[0]:q[1]]))
    assert replay(Layout, (), [(0, 0)], lambda q: 0)[-1] == 0

    # Layers do not commute. Promotion depends on bytes, not batch boundaries.
    layers = (tuple(min(255, 2 * x) for x in range(256)), tuple(range(255, -1, -1)))
    pixels = tuple(range(256)) * 4
    for sizes in ((1024,), (0, 767, 0, 1, 256), (128,) * 8):
        batches = [pixels[:n] for n in sizes]
        replay(Tones, layers, batches,
               lambda q: tuple(255 - min(255, 2 * x) for x in q))
    assert replay(Tones, layers[:1], [pixels],
                  lambda q: tuple(min(255, 2 * x) for x in q))[-1] == 0

    # Reach each cap in 1..4, then hit before, on or after it, or miss.
    rows = ((1, "a"), (2, "b"), (3, "c"), (1, "shadowed"))
    words = {1: "a", 2: "b", 3: "c"}
    for cap in range(1, 5):
        for key in (1, 2, 3, 63):
            batches = [(2,) * (72 - cap), (key,), (), (63, 63, 1, 3, 1)]
            report = replay(Labels, rows, batches,
                            lambda q: tuple(words.get(x) for x in q))
            assert report[-1] == 64
    assert replay(Labels, rows[:1], [(63,) * 100],
                  lambda q: (None,) * len(q))[-1] == 0
    print("Boundary checks passed")


if __name__ == "__main__":
    main()
