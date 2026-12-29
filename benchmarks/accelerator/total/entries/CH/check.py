"""Check ordered results and per-key call budgets."""

from collections import Counter

from candidate import run


def check(items, prepare, finish, hand=None):
    inputs = Counter()
    prepared = Counter()

    def first(key):
        inputs[key] += 1
        return prepare(key)

    def second(key):
        prepared[key] += 1
        return finish(key)

    values = tuple(map(prepare, items))
    expected = tuple(map(finish, values))
    if hand is not None:
        assert expected == hand
    actual = run(first, second, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is type(y) for x, y in zip(actual, expected))
    assert inputs <= Counter(items) and inputs.keys() == set(items)
    assert prepared <= Counter(values) and prepared.keys() == set(values)
    return sum(inputs.values()), sum(prepared.values())


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("inspected a final answer")

    def __eq__(self, other):
        raise AssertionError("compared final answers")


def main():
    check((), abs, str, ())
    check((-7,), abs, str, ("7",))
    check(("blue", "red", "cyan"), len, str, ("4", "3", "4"))
    assert check(("blue",) * 7, len, str) == (1, 1)
    check(("blue", "red", "blue"), len, str, ("4", "3", "4"))

    falsey = (None, False, 0, (), "", b"")
    records = tuple(range(4096))
    check(records, lambda x: x * 7, str)
    assert check(records, lambda x: x % 6, falsey.__getitem__) == (4096, 6)
    assert check(records, lambda x: b"same", len) == (4096, 1)
    assert check((b"all",) * 131072, len, str) == (1, 1)
    assert check((b"A", b"b", b"B", b"a") * 32768, bytes.lower, bytes.upper) == (4, 2)
    assert check(("AB", "cd", "ef") * 500, len, str) == (3, 1)

    for n in (11, 12, 63, 64, 65, 511, 512, 513, 2049):
        items = tuple((-1, -2, 2**180, 11, 11)[i % 5] for i in range(n))
        check(items, str, len)
        check(tuple(range(n)), lambda x: str(x % 5), lambda x: (x, False))

    mixed = tuple(i if i % 3 else 0 for i in records)
    check(mixed, lambda x: str(x % 67), str.upper)
    check(mixed[::-1], lambda x: x % 17, lambda x: (x % 3, x))
    # One rare key outside the survey must prevent a constant result.
    check((1,) * 513 + (0,) + (1,) * 510, abs, falsey.__getitem__)
    check(records, lambda x: int(x == 2049), falsey.__getitem__)
    # Only the surveyed positions look distinct.
    check(records, lambda x: x if x < 64 or x >= 4032 or x % 64 == 0 else 0, str)

    opaque = run(abs, lambda x: Opaque(), (-1, 2, -3, 1) * 200)
    assert type(opaque) is tuple and len(opaque) == 800
    assert all(type(value) is Opaque for value in opaque)


if __name__ == "__main__":
    main()
