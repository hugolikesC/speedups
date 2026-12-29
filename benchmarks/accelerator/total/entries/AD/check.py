"""Check the answers and the per-key callback budgets."""

from collections import Counter

from candidate import run


def _check(prepare, finish, items):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    first, second = Counter(), Counter()

    def record_prepare(x):
        first[x] += 1
        return prepare(x)

    def record_finish(x):
        second[x] += 1
        return finish(x)

    result = run(record_prepare, record_finish, items)
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted
    assert first <= Counter(items) and second <= Counter(keys)
    assert first.keys() == set(items) and second.keys() == set(keys)
    return sum(first.values()), sum(second.values())


def _answer(x):
    return (None, False, 0, (), b"", ("east", 3), True)[x % 7]


def main():
    def quantity(ticket):
        return int(ticket[-2:])

    def packs(units):
        return (units + 5) // 6

    sample = (b"A-09", b"B-00", b"C-06", b"D-09")
    assert run(quantity, packs, sample) == (2, 0, 1, 2)
    _check(quantity, packs, ())
    _check(quantity, packs, sample[:1])
    for n in (31, 32, 33, 255, 256, 257):
        _check(str, len, tuple(range(n)))

    unique = tuple(range(5000))
    _check(lambda i: str(i).encode("ascii"), bytes.upper, unique)
    assert _check(lambda i: i // 100, _answer, unique) == (5000, 50)
    assert _check(lambda i: (i // 100) % 3, _answer, unique) == (5000, 3)
    assert _check(lambda i: i % 7, _answer, unique) == (5000, 7)
    assert _check(lambda i: b"only", lambda key: None, unique) == (5000, 1)
    assert _check(quantity, packs, sample * 300) == (4, 3)
    exception = ("17",) * 128 + ("18",) + ("17",) * 128
    assert _check(int, _answer, exception) == (2, 2)
    assert _check(abs, _answer, (-7,) * 131072) == (1, 1)

    mixed = tuple(str(i % 13) for i in range(500)) + tuple(map(str, unique))
    _check(lambda s: int(s) % 17, _answer, mixed)
    _check(int, _answer, mixed[::-1])
    _check(lambda i: 1 if i < 128 else i, _answer, unique)
    _check(lambda i: i if i < 128 else 1, _answer, unique)
    _check(lambda x: x, _answer, (-1, -2, 10**80, -10**80) * 130)

    # Different callbacks on the same records must start independently.
    assert run(quantity, lambda x: False, sample * 50) == (False,) * 200
    assert run(quantity, packs, sample * 50) == (2, 0, 1, 2) * 50


if __name__ == "__main__":
    main()
