"""Correctness and per-key callback budgets for two-stage expansion."""

from collections import Counter
from candidate import run


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared a final answer")


def check(items, prepare, finish):
    intermediates = tuple(map(prepare, items))
    raw = Counter(items)
    ready = Counter(intermediates)

    def first(key):
        assert raw[key] > 0
        raw[key] -= 1
        return prepare(key)

    def second(value):
        assert ready[value] > 0
        ready[value] -= 1
        return finish(value)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for answer, value in zip(actual, intermediates):
        expected = finish(value)
        assert type(answer) is type(expected) and answer == expected
    return len(items) - raw.total(), len(items) - ready.total()


def main():
    assert run(str, len, ()) == ()
    assert run(str, len, (314,)) == (3,)
    cards = (b"ink/blue", b"paper/card", b"ink/red", b"ink/blue") * 16
    assert run(lambda x: x.split(b"/")[0], bytes.upper, cards) == (
        b"INK", b"PAPER", b"INK", b"INK"
    ) * 16
    check(tuple(range(4097)), str, len)
    check(("plain",) * 999, str.encode, lambda _: None)
    check(tuple(-2 if i % 3 else -1 for i in range(111)), int, str)
    check(tuple(10**50 + i % 17 if i % 3 else 0 for i in range(1024)), str, len)

    # Two nested periods, each with a partial final copy.
    sheets = tuple(i % 410 for i in range(2949))
    counts = check(sheets, lambda i: str(i % 37).encode(), lambda x: x * 512)
    assert counts == (410, 37)

    # Changing one interior key must defeat a tempting period.
    almost = tuple(i % 5 if i != 257 else 91 for i in range(513))
    check(almost, str, str.upper)
    # A real but hidden repeat outside the sample is still correct.
    hidden = check(tuple(range(1024)), lambda i: i if i < 32 or i % 32 == 0 else -1, str)
    assert hidden == (1024, 1024)

    # Large immutable answers can be shared without hashing their contents.
    data = tuple(range(4096))

    def large(group):
        return (group, bytes([group]) * 4096)

    assert check(data, lambda i: i % 11, large) == (4096, 11)
    opaque = run(lambda x: x % 11, lambda _: Opaque(), almost)
    assert len(opaque) == len(almost) and all(type(x) is Opaque for x in opaque)

    false_values = (None, False, 0, (), b"", "")
    full = tuple(("red", "red", "blue", "grey", "green", "aa", "x", "")[i % 8]
                 for i in range(131072))
    assert check(full, len, false_values.__getitem__) == (7, 6)
    check(full, str.upper, str.encode)
    for n in (7, 8, 15, 16, 17, 24, 25, 63, 64, 65, 256, 257):
        for period in range(1, n // 2 + 2):
            check(tuple(i % period for i in range(n)), lambda x: x % 3, str)
    print("All expansion checks passed")


if __name__ == "__main__":
    main()
