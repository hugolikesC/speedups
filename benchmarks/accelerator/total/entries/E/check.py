"""Exact results and per-value callback budgets for the two stages."""

from collections import Counter

from candidate import run


def verify(items, prepare, finish):
    intermediate = tuple(map(prepare, items))
    expected = tuple(map(finish, intermediate))
    raw_calls = Counter()
    final_calls = Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def last(x):
        final_calls[x] += 1
        return finish(x)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    assert raw_calls <= Counter(items)
    assert final_calls <= Counter(intermediate)
    return raw_calls.total(), final_calls.total()


def main():
    assert verify((), int, str) == (0, 0)
    assert verify((b"23",), int, str) == (1, 1)
    assert run(str.lower, str.upper, ("Oak", "PINE", "oak")) == ("OAK", "PINE", "OAK")
    assert verify(("same",) * 131072, str.encode, lambda _: False) == (1, 1)

    outputs = (None, False, (), 0, b"", "", frozenset(), True, 1)
    for n in (2, 15, 16, 17, 63, 64, 65, 1024):
        verify(tuple(range(n)), str, str.encode)
        verify(tuple(range(n)), lambda i: i % len(outputs), outputs.__getitem__)
        records = tuple(str(i % 11 if i % 7 else i) for i in range(n))
        verify(records, lambda s: int(s) % len(outputs), outputs.__getitem__)

    # One late key is absent from the initial sample, at either stage.
    few = (b"a", b"b") * 127 + (b"a", b"c")
    assert verify(few, bytes.decode, str.upper) == (3, 3)
    assert verify(tuple(range(256)), few.__getitem__, bytes.decode) == (256, 3)
    repeated = tuple(i % 20 for i in range(256))
    assert verify(repeated, lambda x: x % 5, outputs.__getitem__) == (20, 5)
    assert verify(tuple(range(1024)), lambda _: b"x", lambda _: None) == (1024, 1)

    # A concentrated prefix with a diverse tail can force two levels of repair.
    mixed = tuple(i % 2 if i < 32 or i % 32 == 0 else i for i in range(1024))
    assert verify(mixed, lambda x: 2 if x == 1022 else x % 2, outputs.__getitem__) == (963, 5)
    nearly_unique = (0, 0, 0) + tuple(range(3, 256))
    assert verify(nearly_unique, str, str.encode) == (256, 256)

    # Negative case. Every sampled value differs, concealing 225 equal keys.
    hidden = tuple(i if i < 16 or i % 16 == 0 else -1 for i in range(256))
    assert len(set(hidden)) == 32 and hidden.count(-1) == 225
    assert verify(tuple(range(256)), hidden.__getitem__, str) == (256, 256)
    print("PASS exact ordered outputs, callback budgets, repair and missed reuse")


if __name__ == "__main__":
    main()
