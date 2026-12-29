"""Check complete replies and per-argument callback budgets."""

from collections import Counter

from candidate import run


def compare(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    calls, finishes = Counter(), Counter()

    def first(x):
        calls[x] += 1
        return prepare(x)

    def second(y):
        finishes[y] += 1
        return finish(y)

    result = run(first, second, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    assert calls <= Counter(items)
    assert finishes <= Counter(prepared)
    return sum(calls.values()), sum(finishes.values())


def main():
    assert run(abs, str, ()) == ()
    assert run(abs, str, (-7,)) == ("7",)
    assert run(len, str, (b"xx", b"abc", b"xx")) == ("2", "3", "2")
    for n in (0, 1, 15, 16, 17, 63, 256, 513, 4096):
        compare(tuple(range(n)), str, str.encode)

    # A fixed cycle with a partial last copy and then a broken cycle.
    raw = (-1, -2, 0, 8, 5) * 101 + (-1, -2)
    assert compare(raw, abs, str) == (5, 5)
    compare(raw[:-1] + (0,), abs, str)
    # A prepared cycle need not divide the raw period.
    cycle = tuple(range(11)) * 9 + (0, 1, 2)
    assert compare(cycle, lambda x: x % 3, str) == (11, 3)
    mixed = tuple(str(i if i % 3 else 1) for i in range(1901))
    compare(mixed, str.encode, len)
    compare(mixed[::-1], len, lambda x: (None, False, (), 0)[x % 4])
    assert compare(mixed, lambda x: b"common", len) == (len(set(mixed)), 1)
    pairs = tuple(i // 2 for i in range(2050))
    assert compare(pairs, lambda x: x // 1024, str) == (1025, 2)
    assert compare((b"fixed",) * 500, len, str) == (1, 1)

    distinct = tuple(range(4096))
    assert compare(distinct, lambda x: str(x % 7), len) == (4096, 7)
    compare(distinct, lambda x: x % 7 if x != 2200 else 0, str)
    for boundary in (256, 767, 768, 769, 4095):
        counts = compare(distinct, lambda x: b"a" if x < boundary else b"b",
                         lambda y: None if y == b"a" else False)
        assert counts == (4096, 2)
    # Unique prefix hides the later recurrence.
    assert compare(distinct, lambda x: x if x < 256 else 0, str) == (4096, 4096)

    class Opaque(tuple):
        __slots__ = ()
        __hash__ = None

        def __eq__(self, other):
            raise AssertionError("compared a final answer")

    result = run(len, lambda x: Opaque((x,)), mixed)
    assert len(result) == len(mixed)
    assert all(type(x) is Opaque and x[0] == len(item) for x, item in zip(result, mixed))

    seen = []

    def blank(key):
        seen.append(key)
        return ()

    assert run(lambda x: "one", blank, tuple(range(131072))) == ((),) * 131072
    assert seen == ["one"]
    print("PASS direct comparison, order, types, call limits and maximum batch")


if __name__ == "__main__":
    main()
