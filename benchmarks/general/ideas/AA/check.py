"""Independent full replay and bounded differential tests."""

from itertools import product
from random import Random

from experiment import Update, example, initial, points, solve


def oracle(rows, query, cap, seed, delta):
    answers = []
    for k in query:
        x = seed(k)
        for row in rows:
            if row.start <= k < row.stop:
                d = delta(row, k)
                assert row.low <= d <= row.high
                x = min(cap, max(0, x + d))
        answers.append(x)
    return answers


def compare(rows, query, cap, seed, delta):
    expected = oracle(rows, query, cap, seed, delta)
    direct_calls = None
    for method, budget in (("direct", 0), ("bounds", 0), ("tail", 2), ("tail", 64),
                           ("pull", 0), ("pull", 1), ("pull", 2), ("pull", 64)):
        seeds, decodes = [], []

        def load(k):
            seeds.append(k)
            return seed(k)

        def read(row, k):
            decodes.append(k)
            return delta(row, k)

        actual, c = solve(rows, query, cap, load, read, method=method, budget=budget)
        assert actual == expected, (method, budget, rows, query, actual, expected)
        assert len(seeds) == len(set(seeds)) == c.seeds
        assert len(decodes) == c.calls <= c.replay_hits - c.bypassed
        assert c.certified + c.checkpoints <= c.distinct == len(set(query))
        if method == "direct":
            direct_calls = c.calls
        elif method != "bounds":
            assert c.proof_rows <= budget
        assert c.calls <= direct_calls


def payload(row, k):
    return row.payload


def main():
    # Includes exact updates, ambiguous directions, overflows and underflows.
    atoms = [Update(0, 1, *triple) for triple in
             ((-5, -3, -4), (-2, 0, -1), (-1, 1, 1), (-1, 1, -1),
              (0, 0, 0), (0, 2, 0), (1, 2, 2), (4, 5, 4))]
    cases = 0
    for length in range(4):
        for rows in product(atoms, repeat=length):
            for x in range(4):
                compare(rows, [0, 0], 3, lambda k: x, payload)
                cases += 1

    # A seed cannot discharge a requirement through an unvisited prefix.
    compare([Update(0, 1, -8, -8, -8), Update(0, 1, 3, 4, 3)],
            [0], 10, lambda k: 8, payload)
    # An impossible top requirement must stay impossible through the first row.
    compare([Update(0, 1, 3, 3, 3), Update(0, 1, -1, -1, -1)],
            [0], 2, lambda k: 0, payload)
    cases += 2

    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(160):
            cap = rng.randint(1, 30)
            query = [rng.randint(-8, 8) for _ in range(rng.randrange(18))]
            rows = []
            for _ in range(rng.randrange(80)):
                a, b = sorted((rng.randint(-9, 9), rng.randint(-9, 9)))
                low = rng.randint(-2 * cap, cap)
                high = low + rng.randint(0, cap)
                rows.append(Update(a, b, low, high, rng.randint(low, high)))
            compare(rows, query, cap, lambda k: k % (cap + 1), payload)
            cases += 1

    for case in ("split", "partial", "mixed", "uncertain", "long"):
        for rev in range(3):
            rows, query = example(case, rev)
            compare(rows, query, 100, initial, points)
            cases += 1

    def forbidden(*args):
        raise AssertionError("certified result forced an evaluation")

    rows, query = example("split", 0)
    _, c = solve(rows, query, 100, forbidden, forbidden)
    assert c.proof_rows == 10 and c.certified == 8
    print(cases, "cases against full replay, 8 configurations each")


if __name__ == "__main__":
    main()
