"""Differential and call-bound checks for the two-stage map."""

from collections import Counter
from itertools import product
from sys import hash_info

from candidate import run


class Label(tuple):
    __hash__ = None


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    source_calls, finish_calls = Counter(), Counter()

    def first(x):
        source_calls[x] += 1
        return prepare(x)

    def second(x):
        finish_calls[x] += 1
        return finish(x)

    got = run(first, second, items)
    assert type(got) is tuple and len(got) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))
    assert source_calls <= Counter(items)
    assert finish_calls <= Counter(middle)
    assert source_calls.keys() == set(items)
    assert finish_calls.keys() == set(middle)
    return sum(source_calls.values()), sum(finish_calls.values())


def false_values(key):
    return (False, None, (), 0, "", b"")[key % 6]


def main():
    assert check((), str, str.upper) == (0, 0)
    assert check((0,), str, lambda s: None) == (1, 1)
    assert check((b"x", b"x"), bytes.upper, len) == (1, 1)
    assert check(("red", "RED"), str.upper, len) == (2, 1)
    assert check(("a", "ab"), len, str) == (2, 2)
    assert run(str.lower, str.title, ("RED", "blue", "Red")) == ("Red", "Blue", "Red")

    # All equality patterns over three symbols for short tuples.
    for n in range(3, 9):
        for items in product((0, 1, 2), repeat=n):
            calls = check(items, lambda x: x % 2, false_values)
            assert calls == (len(set(items)), len({x % 2 for x in items}))

    check(tuple(range(-3000, 3001)), lambda x: x * 2, str)
    check(tuple(range(56)), lambda x: x, false_values)
    assert check(tuple(range(90)), lambda x: x % 3, false_values) == (90, 3)
    assert check(tuple(range(4099)), lambda x: x % 7, str) == (4099, 7)
    assert check(tuple(range(90)), lambda x: b"same", bytes.upper) == (90, 1)
    check((b"a", b"b", b"c", b"d") * 333, lambda b: b[0] % 2, false_values)
    check(("cap", "hat", "pen", "box", "bar", "pin", "cup", "fig", "leg") * 100,
          str.encode, lambda b: Label((b,)))
    check((3, 4, 5, 1, 3, 3, 6, 4, 1, 6, 1, 5), lambda n: n % 3, false_values)
    assert check((0, 1, 2, 3, 1, 0, 2, 3, 1), lambda n: n % 2, str) == (4, 2)
    # The first and middle keys match, but the second half is different.
    check((0, 1, 2, 3, 4, 0, 5, 6, 7, 8), str, lambda s: Label((s,)))
    check(("oak", "pine", "x", "y", "oak", "elm", "x", "x", "pine",
           "y", "elm", "x", "pine"), len, lambda n: Label((n,)))
    check((3, 3, 3, 3, 99, 5, 5, 5, 5), abs, false_values)
    check(tuple(hash_info.modulus * i for i in (1, 2, 3, 1, 3, 2, 2, 3, 2)),
          lambda x: -x, str)
    check((b"large",) * 131072, bytes.upper, len)
    assert check(tuple(range(16)) * 8192, lambda i: i % 4, false_values) == (16, 4)


if __name__ == "__main__":
    main()
