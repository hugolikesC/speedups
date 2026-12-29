"""Order, multiplicity and type checks for both stages."""

from collections import Counter
import sys

from candidate import run


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared a final answer")

    def __bool__(self):
        raise AssertionError("tested a final answer")


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw_budget = Counter(items)
    middle_budget = Counter(prepared)

    def first(item):
        assert raw_budget[item] > 0
        raw_budget[item] -= 1
        return prepare(item)

    def last(value):
        assert middle_budget[value] > 0
        middle_budget[value] -= 1
        return finish(value)

    result = run(first, last, items)
    assert type(result) is tuple and len(result) == len(items)
    for got, wanted in zip(result, expected):
        assert type(got) is type(wanted) and got == wanted
    return len(items) - sum(raw_budget.values()), len(items) - sum(middle_budget.values())


def digits(n):
    return str(n).encode("ascii")


def check_all():
    assert run(abs, str, ()) == ()
    assert run(abs, digits, (-8,)) == (b"8",)
    assert run(int, abs, ("-6", "2", "-6")) == (6, 2, 6)
    check((), int, str)
    check((b"12",), int, digits)
    for n in (1, 2, 15, 31, 32, 33, 63, 64, 65, 257):
        check(tuple(range(n)), digits, int)
        check(("6",) * n, int, str)
        check(tuple(i % 5 for i in range(n)), str, int)

    # A distant cycle, a repeated first key inside a cycle, and a short tail.
    block = tuple(f"stock-{i}" for i in range(1009))
    data = block * 4 + block[:73]
    assert check(data, str.encode, bytes.upper) == (1009, 1009)
    pattern = (9, 9, 4, 9, 3, 7, 3)
    assert check(pattern * 111 + pattern[:4], str, int) == (7, 7)
    assert check((b"5",) * 4097, int, str) == (1, 1)

    # Fully distinct inputs can produce a much shorter output cycle.
    unique = tuple(range(4097))
    assert check(unique, lambda i: i % 37, digits) == (4097, 37)
    assert check(unique, lambda i: b"x", bytes.upper) == (4097, 1)

    answers = (None, False, (), 0, "", b"", (1, 2))
    numbers = tuple(i % 13 if i % 7 else i for i in range(1301))
    for raw in (int, str, digits):
        data = tuple(map(raw, numbers))
        for middle in (int, str, digits):
            check(data, lambda x: middle(int(x) % 7), lambda x: answers[int(x)])
            check(data[::-1], lambda x: middle(int(x)), lambda x: answers[int(x) % 7])

    # An exception near the end lies outside the samples and both end checks.
    rare = (0, 1) * 65520 + (2, 1) + (0, 1) * 15
    assert len(rare) == 131072
    assert check(rare, int, answers.__getitem__) == (3, 3)
    check(tuple(range(3031)), lambda i: 33 if i == 3009 else i % 3, str)
    markers = tuple(Opaque((i,)) for i in range(3))
    uneven = (0,) * 120 + (1, 2) + (0,) * 70
    result = run(int, markers.__getitem__, uneven)
    assert type(result) is tuple and len(result) == len(uneven)
    assert all(value is markers[key] for value, key in zip(result, uneven))
    check((0, 0) + tuple(range(1, 3000)), abs, str)
    modulus = sys.hash_info.modulus
    keys = (0, modulus, 2 * modulus, -modulus, -1, -2, 1 << 230)
    check(keys * 41 + keys[::-1], lambda x: x * 3, abs)
    check(tuple(range(2048)), lambda i: keys[(i * i + i // 13) % len(keys)], str)


if __name__ == "__main__":
    check_all()
    print("First-call mapping checks passed.")
