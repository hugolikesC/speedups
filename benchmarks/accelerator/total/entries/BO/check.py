"""Deterministic value, order and callback budget checks."""

from collections import Counter
from itertools import product

from candidate import run


def identity(x):
    return x


def check(prepare, finish, items):
    prepared = tuple(map(prepare, items))
    wanted = tuple(map(finish, prepared))
    raw_left = Counter(items)
    mid_left = Counter(prepared)

    def first(x):
        assert raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def second(x):
        assert mid_left[x] > 0
        mid_left[x] -= 1
        return finish(x)

    got = run(first, second, items)
    assert type(got) is tuple and len(got) == len(wanted)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, wanted))
    return len(items) - sum(raw_left.values()), len(items) - sum(mid_left.values())


def main():
    assert check(identity, identity, ()) == (0, 0)
    assert check(identity, lambda x: None, (b"solo",)) == (1, 1)
    assert run(lambda n: n // 10, lambda n: f"Bin {n}", (25, 28, 72, 25)) == (
        "Bin 2", "Bin 2", "Bin 7", "Bin 2"
    )

    false_values = (None, False, (), 0, "", b"")
    check(lambda n: n % 6, false_values.__getitem__, tuple(range(319)))
    check(identity, lambda n: false_values[n], (5, 3, 0, 3, 1, 2, 4, 0, 5, 2, 2))
    check(identity, lambda x: (), (b"same",) * 131072)
    check(identity, lambda x: False, (1 << 160,) * 101)
    check(str, str.upper, tuple(range(1021)))

    # Distant repeats of prepared keys, with no duplicate raw items.
    inputs = tuple(range(12347))
    calls = check(lambda n: str(n % 4097), str.encode, inputs)
    assert calls == (len(inputs), 4097)
    assert check(lambda n: b"fixed", lambda x: None, inputs) == (len(inputs), 1)

    period = tuple(str(i).encode() for i in range(173))
    raw = period * 5 + period[:39]
    assert check(int, lambda n: n * n, raw) == (173, 173)
    check(int, lambda x: x % 3, (b"-2", b"-1") + raw)
    check(int, identity, raw[:-12] + (b"1000",) + raw[-11:])
    check(lambda n: n % 5, str, tuple(range(41)) + (66,) * 60)
    check(identity, str, tuple(range(99)) + tuple(range(54)))

    # The only exceptional key sits at the sampled position.
    check(lambda i: 2 if i == 25 else i % 2, str, tuple(range(100)))

    # Irregular, colliding and repeated inputs across both stages.
    mixed = (-1, -2, 13, -1, 5, 13, -2, 4, 3, 7, 14, 16, -1, 20, 5, -2)
    check(lambda x: str(x % 4), lambda text: (text, len(text)), mixed)
    check(str.lower, str.encode, ("A", "B", "b", "a", "B", "C", "D", "A", "a", "C"))
    check(lambda n: bytes((n % 9,)), bytes.hex, inputs[::3] + inputs[::5])

    # Every short binary pattern tests partial cycles and near matches.
    for n in range(2, 10):
        for row in product((-1, -2), repeat=n):
            check(identity, lambda x: x + 2, row)
            check(row.__getitem__, lambda x: x * 3, tuple(range(n)))


if __name__ == "__main__":
    main()
