"""Small differential and representation checks for trial.py."""

from itertools import product

import trial


def legal(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            legal(item, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert value is None or type(value) in (bytes, bool)


def oracle(payload):
    kind, rule, initial, writes = payload
    a = list(initial)

    def matches():
        if kind == "quote":
            return (x >= rule[0] and y <= rule[1] for x, y in a)
        if kind == "room":
            return (q[0] - p[1] < rule for p, q in zip(a, a[1:]))
        return (sum(row) > rule for row in zip(a, a[1:], a[2:]))

    expected = []
    for turn in range(len(writes) + 1):
        if turn:
            i, x = writes[turn - 1]
            a[i] = x
        expected.append(next((j for j, ok in enumerate(matches()) if ok), -1))
    return tuple(expected)


def verify(payload):
    expected = oracle(payload)
    for func in (trial.direct, trial.strong, trial.optimized):
        actual = func(payload)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (func.__name__, actual, expected)
        legal(actual)
    return expected


def samples():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    first, second = trial.cases(1), trial.cases(2)
    assert all(first[k] != second[k] for k in first)
    saved = []
    for seed, cases in ((1, first), (2, second)):
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        for payload in cases.values():
            legal(payload)
            expected = verify(payload)
            assert len(repr(payload)) < 2**20 and len(repr(expected)) < 2**20
            saved.append((trial.optimized(payload), expected))
        assert cases == trial.cases(seed)
    return saved


def edges():
    # Both new and disappearing matches can lie entirely beyond the first hit.
    verify(("quote", (1, 5), ((2, 1), (0, 1), (2, 9), (2, 3)),
            ((3, (1, 7)), (2, (1, 5)), (0, (0, 1)), (2, (0, 1)), (1, (1, 4)))))
    verify(("room", 2, ((0, 9), (10, 15), (20, 30), (32, 40)),
            ((2, (16, 31)), (0, (0, 8)), (1, (10, 14)), (2, (16, 30)))))
    verify(("quota", 12, (5, 5, 3, 4, 5, 4), ((5, 0), (0, 1), (1, 4), (5, 5))))
    for kind, rule in (("quote", (2, 3)), ("room", 1), ("quota", 4)):
        verify((kind, rule, (), ()))
    verify(("room", 0, ((2, 4),), ((0, (1, 3)),)))
    verify(("quota", 10, (1,), ((0, 11),)))
    verify(("quota", 10, (9, 9, 9), ()))


def exhaustive():
    factories = (
        ("quote", (2, 3), lambda j, bit: (bit + 1, 3)),
        ("room", 0, lambda j, bit: (10 * j + 2 * bit, 10 * j + 8 + 4 * bit)),
        ("quota", 1, lambda j, bit: bit),
    )
    for kind, rule, make in factories:
        for bits in product(range(2), repeat=5):
            initial = tuple(make(j, bit) for j, bit in enumerate(bits))
            for i, k in product(range(5), repeat=2):
                state = list(bits)
                writes = []
                for j in (i, k, k, i):
                    state[j] ^= 1
                    writes.append((j, make(j, state[j])))
                verify((kind, rule, initial, tuple(writes)))


if __name__ == "__main__":
    replies = samples()
    edges()
    exhaustive()
    assert all(old == expected for old, expected in replies)
    print("ok")
