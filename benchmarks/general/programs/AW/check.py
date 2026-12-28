"""Run the benchmark cases and independent small-domain oracles."""

from itertools import product

import trial


def validate(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for item in x:
            validate(item, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert x is None or type(x) in (bytes, bool)


def verify(payload, expected):
    validate(payload)
    assert len(repr(payload)) < 2**20
    for implementation in (trial.direct, trial.strong, trial.optimized):
        saved = implementation(payload)
        assert saved == expected
        validate(saved)
        assert len(repr(saved)) < 2**20
        kind, rows, requests = payload
        assert implementation((kind, rows, requests[::-1])) == expected[::-1]
        assert saved == expected


def check_rows(kind, rows, oracle):
    scores = tuple(map(oracle, rows))
    exact, bounds = trial._operations(kind)
    assert tuple(map(exact, rows)) == scores
    for row, score in zip(rows, scores):
        lo, hi = bounds(row)
        assert lo <= score <= hi
    requests = tuple((cap, quota) for cap in range(-1, max(scores, default=1) + 2)
                     for quota in (2, 0, 1, len(rows) + 1))
    expected = tuple(tuple(i for i, x in enumerate(scores) if x <= cap)[:quota]
                     for cap, quota in requests)
    verify((kind, rows, requests), expected)
    verify((kind, rows, ()), ())
    verify((kind, rows, ((0, 0),)), ((),))


def purchase(row):
    need, packs = row
    choices = (range(1 + (need + size - 1) // size) for size, _ in packs)
    return min(sum(num * price for num, (_, price) in zip(counts, packs))
               for counts in product(*choices)
               if sum(num * size for num, (size, _) in zip(counts, packs)) >= need)


def path(grid, i=0, j=0):
    continuations = []
    if i + 1 < len(grid):
        continuations.append(path(grid, i + 1, j))
    if j + 1 < len(grid[0]):
        continuations.append(path(grid, i, j + 1))
    return grid[i][j] + min(continuations, default=0)


def wrap(card):
    width, text = card
    lines, used = 1, 0
    for word in text.split():
        if used + len(word) > width:
            lines += 1
            used = 0
        used += len(word) + 1
    return lines


def examples(seed):
    cases = trial.cases(seed)
    assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
    assert cases == trial.cases(seed)
    for name, payload in cases.items():
        kind, rows, requests = payload
        expected = trial.direct(payload)
        verify(payload, expected)
        exact, bounds = trial._operations(kind)
        remains = {cap: max(k for c, k in requests if c == cap) for cap, _ in requests}
        static = live = visits = 0
        for row in rows:
            score = exact(row)
            lo, hi = bounds(row)
            assert lo <= score <= hi
            static += any(lo <= cap < hi for cap in remains)
            visits += any(remains.values())
            live += any(k and lo <= cap < hi for cap, k in remains.items())
            for cap, k in remains.items():
                if k and score <= cap:
                    remains[cap] -= 1
        print(seed, name, "rows / visited / static splits / live splits / ordered IDs",
              len(rows), visits, static, live, sum(map(len, expected)))
    return cases


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    a, b = examples(1), examples(2)
    assert all(a[name] != b[name] for name in a)
    offers = tuple((n, packs) for n in range(1, 13) for packs in
                   (((1, 3),), ((2, 5), (3, 7)), ((3, 3), (5, 6), (6, 5))))
    grids = tuple((bits[:3], bits[3:]) for bits in product((1, 4), repeat=6))
    grids += (((7,),), ((1, 3, 8),), ((2,), (4,), (1,)))
    cards = tuple((w, " ".join("x" * length for length in lengths))
                  for w in (12, 13, 19) for lengths in product((1, 6, 12), repeat=3))
    for kind, rows, oracle in (("packs", offers, purchase), ("roads", grids, path),
                               ("text", cards, wrap)):
        check_rows(kind, (), oracle)
        check_rows(kind, rows, oracle)
        check_rows(kind, rows[::-1], oracle)
    print("All comparisons passed.")


if __name__ == "__main__":
    main()
