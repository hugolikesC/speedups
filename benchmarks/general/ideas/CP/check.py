"""Independent full filtering oracle and per-prefix work checks."""

from itertools import product
from random import Random

from experiment import Adaptive, direct, eager


def label(row):
    return row[0]


def verify(rows, requests):
    visits = 0

    def counted(row):
        nonlocal visits
        visits += 1
        return label(row)

    index = Adaptive(rows, counted)
    plain, full = direct(rows, label), eager(rows, label)
    depths, saved = [0, 0], []
    for value, limit in requests:
        positions = [i for i, row in enumerate(rows) if row[0] == value]
        want = tuple(rows[i] for i in positions[:limit])
        if limit == 0:
            depth = 0
        elif limit is None or limit > len(positions):
            depth = len(rows)
        else:
            depth = positions[limit - 1] + 1
        prior_b = sorted(depths)[-2]
        depths.append(depth)
        h, b = sorted(depths, reverse=True)[:2]
        before = visits
        got = index(value, limit)
        assert visits - before == max(0, depth - prior_b)
        assert type(got) is tuple and got == want == plain(value, limit) == full(value, limit)
        assert all(x is y for x, y in zip(got, want))
        assert visits == h + b and (index.seen, index.built) == (h, b)
        groups = {}
        for row in rows[:b]:
            groups.setdefault(row[0], []).append(row)
        assert groups == index.groups
        saved.append((got, want))
    del index
    assert all(got == want for got, want in saved)


def main():
    choices = ((0, 0), (0, 1), (0, 2), (1, 1), (1, None), (2, 1))
    traces = 0
    for n in range(5):
        for labels in product(range(2), repeat=n):
            rows = tuple((v, i) for i, v in enumerate(labels))
            for requests in product(choices, repeat=3):
                verify(rows, requests)
                traces += 1

    limits = (0, 1, 3, 10**40, None)
    for seed in (1, 2):
        rng = Random(seed)
        rows = tuple((int(rng.random() * 9), i) for i in range(97))
        requests = [(int(rng.random() * 11), limits[int(rng.random() * 5)])
                    for _ in range(64)]
        verify(rows, requests)
    verify(tuple((i, i) for i in range(128)), [(i, 1) for i in range(128)])
    a, b = Adaptive((1, 1, 2)), Adaptive((2, 1, 2))
    old = a(1, 1)
    assert b(2) == (2, 2) and a(1) == (1, 1)
    assert b(1, 1) == (1,) and a(2, 1) == (2,)
    assert b(1) == (1,) and a(1) == (1, 1)
    del a, b
    assert old == (1,)
    print(traces, "exhaustive traces plus mixed limits, ascending depths and interleaving passed.")


if __name__ == "__main__":
    main()
