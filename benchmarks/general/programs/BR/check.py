"""Differential checks for the three reducers and both selection paths."""

from itertools import chain, combinations_with_replacement, product

import trial


def validate(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for item in x:
            validate(item, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert type(x) in (bytes, bool, type(None))


def reference(job):
    kind, data, cuts, widths = job
    rows = []
    for w in widths:
        row = []
        for t in range(len(cuts) - w):
            span = data[cuts[t]:cuts[t + w]]
            if kind == "lines":
                value = span.count("\n")
            elif kind == "stock":
                value = sum(span)
            else:
                value = max(span, default=0)
            row.append(value)
        rows.append(tuple(row))
    return tuple(rows)


def compare(job):
    expected = reference(job)
    for implementation in (trial.direct, trial.strong, trial.optimized):
        output = implementation(job)
        assert output == expected, (implementation.__name__, job[0], job[3])
    return output, expected


def small_jobs():
    # Empty bins, duplicate widths, both orders and windows around half-width.
    data = (("lines", "x\n\n"), ("stock", (-8, 7, -4)), ("peak", (3, 17, 5)))
    for n in range(1, 6):
        for inside in combinations_with_replacement(range(4), n - 1):
            cuts = (0,) + inside + (3,)
            for widths in product(range(1, n + 1), repeat=2):
                for kind, values in data:
                    yield kind, values, cuts, widths
    for kind, values in data:
        yield kind, values[:0], (0,) * 9, (6, 8, 5)
        yield kind, values, (0, 0, 0, 3, 3, 3), (4, 3, 4)
        yield kind, values, (0, 0, 2, 3), (1,)
        yield kind, values, (0, 1, 3), (2,)
    yield "peak", (1, 2, 3, 5, 7, 11, 31, 2, 19, 17), tuple(range(11)), (2, 6, 8, 1, 10)


def main():
    example = ("stock", (2, -3, 7, 1, -5, 4), tuple(range(7)), (5, 4, 6))
    assert compare(example)[0] == ((2, 4), (7, 0, 7), (6,))
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    prior = None
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        for name, job in cases.items():
            if prior is not None:
                assert prior[name] != job
            output, expected = compare(job)
            saved.append((output, expected))
            for value in (job, output):
                validate(value)
                assert len(repr(value)) < 2**20
            _, data, cuts, widths = job
            assert cuts[0] == 0 and cuts[-1] == len(data)
            assert all(i <= j for i, j in zip(cuts, cuts[1:]))
            assert all(1 <= w < len(cuts) for w in widths)
            print(seed, name, "units", len(data), "widths", widths,
                  "replies", sum(map(len, output)), "distinct", len(set(chain.from_iterable(output))))
        assert cases == trial.cases(seed)
        prior = cases

    count = 0
    for job in small_jobs():
        compare(job)
        count += 1
    assert all(actual == expected for actual, expected in saved)
    print("Passed", count, "extra jobs and both generated suites")


if __name__ == "__main__":
    main()
