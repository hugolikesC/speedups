"""Correctness and per-argument callback budgets for the total mapper."""

from collections import Counter

from candidate import run


def _check(items, prepare, finish, expected=None):
    raw = Counter(items)
    prepared = tuple(map(prepare, items))
    middle = Counter(prepared)
    direct = tuple(map(finish, prepared))
    if expected is not None:
        assert direct == expected

    def first(x):
        assert raw[x] > 0
        raw[x] -= 1
        return prepare(x)

    def last(x):
        assert middle[x] > 0
        middle[x] -= 1
        return finish(x)

    result = run(first, last, items)
    assert type(result) is tuple and len(result) == len(direct)
    for got, wanted in zip(result, direct):
        assert type(got) is type(wanted) and got == wanted


def _report(x):
    return (None, False, (), 0, "", b"")[x % 6]


def check():
    _check((), int, _report, ())
    _check((-2,), abs, _report, ((),))
    _check(("red", "sky", "red", "fern"), len, lambda x: x * x, (9, 9, 9, 16))
    for n in (23, 24, 25, 511):
        keys = tuple(range(-n, n))
        _check(keys[:n], lambda x: x, _report)
        _check(keys, lambda x: f"page {x}", str.upper)
        _check(tuple(str(i).encode("ascii") for i in range(n)), len, _report)

    _check((-1, -2, 0, 1, 2, 3) * 100, int, _report)
    _check((b"cream", b"ochre", b"blush") * 192, len, _report)
    # Moderate repetition should call the final stage once per category.
    categories = []

    def final(category):
        categories.append(category)
        return _report(category)

    assert run(lambda x: x % 23, final, tuple(range(256))) == tuple(
        _report(i % 23) for i in range(256)
    )
    assert sorted(categories) == list(range(23))
    _check(tuple(range(256)), lambda x: x % 23, _report)
    _check(tuple(range(8201)), lambda x: bytes((x % 7,)), bytes.hex)
    _check(tuple(range(2048)), lambda x: "same", lambda x: None)
    _check(tuple(i if i < 100 else i % 9 for i in range(700)), str, str.upper)

    # Paired samples can miss almost the entire vocabulary. The retry may
    # reuse answers but must not spend a single extra callback on any key.
    irregular = tuple(0 if i % 17 < 2 else i for i in range(256))
    _check(irregular, lambda x: x + 2**180, _report)
    _check(irregular, lambda x: x % 11, _report)
    _check(tuple(range(256)), irregular.__getitem__, _report)
    _check(("paper",) * 222 + ("board",), len, _report)

    # A fresh job can have a different finish for exactly the same inputs.
    records = tuple(range(512))
    for delta in (1, -1):
        _check(records, lambda x: x // 32, lambda x: x + delta)

    # The upper bound is also a constant-key case.
    visits = []

    def first(key):
        visits.append(key)
        return 1

    result = run(first, _report, ("batch",) * 131072)
    assert visits == ["batch"]
    assert type(result) is tuple and len(result) == 131072
    assert all(x is False for x in result)


if __name__ == "__main__":
    check()
