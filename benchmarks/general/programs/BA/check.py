"""Independent semantic checks and condition counts. No timing."""

from itertools import product

import trial


def validate(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            validate(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def holds(kind, record, cond):
    if kind == "calendar":
        a, b = cond
        return not any(a <= t < b for t in record)
    if kind == "kits":
        i, count = cond
        return count <= record[i]
    return record.find(cond) >= 0


def verify(payload, report=False):
    kind, checks, rules, records = payload
    expected = tuple(bytes(all(holds(kind, r, checks[i]) for i in rule)
                           for rule in rules) for r in records)
    for fn in (trial.direct, trial.strong, trial.optimized):
        result = fn(payload)
        assert type(result) is tuple and all(type(row) is bytes for row in result)
        assert result == expected
    validate(expected)
    assert len(repr(expected)) < 2**20

    calls = 0

    def counted(record, check):
        nonlocal calls
        calls += 1
        return holds(kind, record, check)

    # Also force the shared algorithm on tiny inputs that take the fallback.
    assert trial._batch(counted, checks, rules, records) == expected
    if report:
        each = len(set().union(*rules))
        print(kind, len(records), len(rules), sum(map(len, rules)),
              each * len(records), calls, sum(map(sum, expected)))
        assert calls <= each * len(records)
    return expected


def synthetic():
    # Exercise every three-bit input and every subset, with permutations,
    # duplicate profiles, repeated conditions and missing consumers.
    rows = tuple(product((0, 1), repeat=3))
    ids = tuple(tuple(i for i in range(3) if m & (1 << i)) for m in range(8))
    rules = ids + ((2, 1, 0), (0, 2, 0), (), (0,), (1,)) * 17
    parts = ((0, 1), (1, 1), (2, 1))
    verify(("kits", parts, rules, rows + rows[::-1]))
    verify(("kits", parts, rules[:2], rows))
    verify(("kits", parts, (), rows))
    verify(("kits", parts, rules, ()))
    verify(("kits", parts, rules, rows[:1]))
    verify(("kits", (), ((),) * 7, ((),) * 4))

    # A failed check must never imply a failure on the next record.
    verify(("search", (b"aa", b"b", b"", b"\x00", b"aa"),
            ((0,), (0, 1), (2,), (4, 2), (3, 1), (1,), (1, 3)),
            (b"", b"aaa", b"aaab\x00", b"b", b"aa", b"\x00b")))
    verify(("calendar", ((0, 1), (1, 2), (3, 5), (6, 9)),
            ((0,), (0, 1), (2, 3), (1, 2, 3), (0, 3)),
            ((), (0,), (1, 1), (2, 5, 9), (0, 1, 4, 7), ())))

    # Several successive swaps into an already visited prefix, then a
    # complete change in which conditions are false.
    rules = tuple((i, (i + 3) % 9, (i + 5) % 9) for i in range(9))
    records = tuple(tuple((bits >> i) & 1 for i in range(9))
                    for bits in range(512))
    verify(("kits", tuple((i, 1) for i in range(9)), rules, records))


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    synthetic()
    first, second = trial.cases(1), trial.cases(2)
    assert all(first[k] != second[k] for k in first)
    saved = []
    print("seed case kind records rules edges strong_tests shared_tests matches")
    for seed, samples in ((1, first), (2, second)):
        assert type(samples) is dict and samples == trial.cases(seed)
        assert tuple(samples) == ("first", "second", "third", "adverse")
        assert len(repr(samples)) < 2**20
        for name, job in samples.items():
            validate(job)
            print(seed, name, end=" ")
            expected = verify(job, True)
            saved.append((job, trial.optimized(job), expected))
    for job, answer, expected in reversed(saved):
        assert answer == expected == trial.optimized(job)
    print("All checks passed.")


if __name__ == "__main__":
    main()
