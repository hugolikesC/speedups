"""Check exact results and per-key call budgets."""

from collections import Counter

from candidate import run


def identity(x):
    return x


def flags(number):
    return (False, None, (), 0, b"", "available")[number % 6]


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    wanted = tuple(map(finish, middle))
    first, last = Counter(), Counter()

    def observed_prepare(item):
        first[item] += 1
        return prepare(item)

    def observed_finish(key):
        last[key] += 1
        return finish(key)

    actual = run(observed_prepare, observed_finish, items)
    assert type(actual) is tuple and len(actual) == len(wanted)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, wanted))
    assert first.keys() == set(items) and first <= Counter(items)
    assert last.keys() == set(middle) and last <= Counter(middle)
    return sum(first.values()), sum(last.values())


def periods():
    # Include intervals that do not line up with either stage's boundaries.
    for n in (64, 129):
        unique = tuple(range(n))
        for period in range(1, 7 * n // 8 + 1):
            cycle = tuple(i % period for i in unique)
            assert check(cycle, identity, flags)[0] == period
            assert check(unique, cycle.__getitem__, flags)[1] == period
    cycle = tuple(i % 1009 for i in range(4096))
    assert check(cycle, identity, flags)[0] == 1009
    assert check(tuple(range(4096)), cycle.__getitem__, flags)[1] == 1009


def main():
    assert run(identity, identity, ()) == ()
    assert run(str.lower, str.upper, ("hall",)) == ("HALL",)
    assert run(abs, flags, (-1, -2, -3, -4, 0)) == (None, (), 0, b"", False)
    for n in (0, 1, 7, 8, 63, 64, 65, 1023, 1024, 1025, 8193):
        check(tuple(range(n)), str, str.encode)
        check((b"box",) * n, bytes.upper, len)
    check(("A", "a", "J", "j", "X", "x") * 400, str.lower, str.encode)
    check((-1, -2, 1 << 190, -(1 << 160)) * 30, abs, flags)
    check(tuple(range(500)) + (3,) * 3000 + tuple(range(1000)), str, len)
    periods()

    # A rare key between sampled boundaries forces a partial table repair.
    values = list(range(6)) * 682 + [0, 1, 2, 3]
    values[1025] = 71
    values[3015] = 72
    values = tuple(values)
    assert check(values, identity, flags) == (8, 8)
    assert check(tuple(range(4096)), values.__getitem__, flags) == (4096, 8)
    check(values, lambda key: key % 2 - 2, flags)
    check(values[::-1], str, len)

    # All repeats deliberately miss the samples at both stages.
    hidden = tuple(i if i < 64 or i >= 4032 or i % 32 == 0 else -1 for i in range(4096))
    assert check(hidden, identity, flags) == (4096, 4096)
    check((1, 2, 3, 4) * 32768, identity, flags)


if __name__ == "__main__":
    main()
