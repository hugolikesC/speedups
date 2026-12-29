"""Check results and per-argument callback budgets for the two stages."""

from collections import Counter
from sys import hash_info

from candidate import run


def compare(items, prepare, finish, expected=None):
    middles = tuple(map(prepare, items))
    direct = tuple(map(finish, middles))
    if expected is not None:
        assert direct == expected
    first = Counter()
    second = Counter()

    def record_first(key):
        first[key] += 1
        return prepare(key)

    def record_second(key):
        second[key] += 1
        return finish(key)

    actual = run(record_first, record_second, items)
    assert type(actual) is tuple and len(actual) == len(direct)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, direct))
    assert first <= Counter(items) and second <= Counter(middles)
    assert first.keys() == set(items) and second.keys() == set(middles)
    return sum(first.values()), sum(second.values())


def identity(x):
    return x


def tag(x):
    return (False, None, (), 0)[x % 4]


def small_cases():
    compare((), identity, tag, ())
    compare((1,), identity, tag, (None,))
    compare((b"red/4", b"blue/2", b"red/9"), lambda s: s.split(b"/")[0].decode(),
            str.upper, ("RED", "BLUE", "RED"))
    for n in (2, 47, 48, 49, 95, 96, 97, 257):
        compare(tuple(range(n)), identity, tag)
        compare(tuple(i % 7 for i in range(n)), lambda x: x % 4, tag)
    p = hash_info.modulus
    compare((p, 0, -p, 2 * p, -1, -2) * 29, identity, lambda x: (x, ()))
    compare(("x", "xy", "xyz") * 60, len, lambda x: slice(0, x))


def traffic():
    distinct = tuple(range(4096))
    assert compare(distinct, identity, tag) == (4096, 4096)
    repeated = tuple(i % 128 for i in distinct)
    assert compare(repeated, lambda x: bytes([x % 4]), lambda s: tag(s[0])) == (128, 4)
    assert compare(distinct, lambda x: x % 4, tag) == (4096, 4)
    # A four-key cycle can begin late at either stage, or end early.
    for cut in (3072, 3840):
        packed = tuple(i if i < cut else i % 4 for i in distinct)
        for data in (packed, packed[::-1]):
            raw_calls, _ = compare(data, identity, tag)
            assert raw_calls <= cut + 4
            _, final_calls = compare(distinct, data.__getitem__, tag)
            assert final_calls <= cut + 4

    # A single outlier among two popular keys exercises lookup recovery.
    rare = ("thin", "wide") * 1024 + ("other",)
    assert compare(rare, len, tag)[0] == 3
    assert compare(rare, len, lambda x: x + 10)[0] == 3
    # In a 65-column grid only the first two columns have repeating labels.
    grid = tuple(i if i % 65 >= 2 else i % 65 for i in range(65 * 64))
    compare(grid, identity, tag)
    # Opposite sweeps share every key but their sampled positions are disjoint.
    sweep = tuple(range(2080))
    compare(sweep + sweep[::-1], identity, tag)
    compare(tuple(range(4160)), (sweep + sweep[::-1]).__getitem__, tag)

    # The maximum length with a single prepared key and a false-valued result.
    wide = (b"draft",) * 131072
    assert compare(wide, bytes.decode, lambda _: ()) == (1, 1)


if __name__ == "__main__":
    small_cases()
    traffic()
    print("Passed value, exact type, call budget, transition and boundary checks.")
