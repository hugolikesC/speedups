"""Differential checks, the one-step budget invariant and an adversarial trace."""

from random import Random

from experiment import Minimum, direct, labels, patches, pipelines, N


def potential(b):
    return b if b < 0 else 15 * b


def check(selector, values, floors):
    n = len(values)
    expected = min(((v, i) for i, v in enumerate(values)), default=None)
    assert direct(n, values.__getitem__, None) == expected
    seen, probes = [], []

    def score(i):
        seen.append(i)
        return values[i]

    def lower(i):
        probes.append(i)
        return floors[i]

    before = potential(selector.balance)
    assert selector(n, score, lower) == expected
    assert len(set(seen)) == len(seen) and len(set(probes)) == len(probes)
    assert set(seen).union(probes) == set(range(n))
    assert not seen or seen[0] not in probes
    assert -15 <= selector.balance <= 8
    eligible = max(0, n - 1)
    saved = n - len(seen)
    assert 16 * len(probes) - 30 * saved <= eligible + before - potential(selector.balance)
    assert selector.runs <= 2 + (eligible + 15) // 16
    return len(seen), len(probes)


def main():
    # All possible balance transitions, both seed indices, ties and strict wins.
    for b in range(-15, 9):
        for last in (0, 1):
            for v in (-1, 0, 1):
                for lb in (-2, v):
                    m = Minimum()
                    m.last, m.balance = last, b
                    check(m, [0, v], [0, lb])

    for seed in (1, 2):
        rng = Random(seed)
        m = Minimum()
        for _ in range(500):
            values = [rng.randrange(-8, 9) for _ in range(rng.randrange(81))]
            slack = rng.choice((0, 1, 10, 100))
            floors = [v - rng.randrange(slack + 1) for v in values]
            check(m, values, floors)
        for build in (patches, labels, pipelines):
            for target in (None, 0, N - 1):
                full, lower = build(rng, target)(0)
                assert all(lower(i) <= full(i)[0] for i in range(N))

    # Drain eight credits. Make only the six scheduled probes inconclusive.
    # All 90 unprobed candidates could have been excluded.
    m = Minimum()
    assert check(m, [0] + [1] * 8, [0] + [-1] * 8) == (9, 8)
    values = [0] + [1] * 96
    floors = [0] + ([-1] + [1] * 15) * 6
    assert check(m, values, floors) == (97, 6)
    assert check(m, values, values) == (1, 96)
    print("PASS: 288 transitions, 1000 random queries, 576 bounds and periodic trap")


if __name__ == "__main__":
    main()
