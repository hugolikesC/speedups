"""Synthetic first-call map checks, including sparse coverage failures."""

from collections import Counter

from candidate import run


def exact(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            exact(x, y)
    else:
        assert a == b


def verify(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    source_calls = Counter()
    final_calls = Counter()

    def first(x):
        source_calls[x] += 1
        return prepare(x)

    def second(y):
        final_calls[y] += 1
        return finish(y)

    exact(run(first, second, items), expected)
    for used, allowed in ((source_calls, Counter(items)), (final_calls, Counter(prepared))):
        assert used.keys() == allowed.keys()
        assert all(0 < count <= allowed[value] for value, count in used.items())
    return source_calls, final_calls


def same(x):
    return x


def main():
    # Four tiles in a row, with labels numbered from one.
    assert run(lambda x: x // 4, lambda n: "Row " + str(1 + n),
               (2, 8, 3, 7, 2)) == ("Row 1", "Row 3", "Row 1", "Row 2", "Row 1")
    verify((), same, same)
    verify((b"k",), bytes.upper, lambda b: (b, None))
    for n in (2, 31, 32, 33, 97, 2049):
        verify(tuple(range(n)), str, str.upper)
        verify(tuple(str(i % 5) for i in range(n)), int,
               (None, False, 0, (), b"").__getitem__)

    # Unique raw values, repeated intermediate byte strings.
    items = tuple(range(4096))
    before, after = verify(items, lambda x: bytes((x // 16,)), lambda b: (b, False))
    assert len(before) == len(items) and all(n == 1 for n in after.values())
    verify(items[::-1], lambda x: x % 17, lambda n: str(n).encode("ascii"))

    # Long runs, scattered frequencies, equal integer hashes and reordered inputs.
    runs = tuple(str(i // 8) for i in range(1024))
    verify(runs, len, lambda n: (n, ()))
    verify(runs[::2] + runs[1::2][::-1], str.encode, bytes.upper)
    uneven = tuple(i if i % 19 == 0 else i % 3 for i in range(2048))
    verify(uneven, lambda x: x % 7, lambda y: None if y else False)
    verify((-1, -2, 1 << 170, -1) * 128, same, lambda x: (x, -x))

    # The first exceptional key comes late, between the spaced representatives.
    almost = tuple(i // 32 for i in range(1024))
    almost = almost[:1001] + (5000,) + almost[1002:]
    for prepare, finish in ((same, str), (lambda x: x % 11, same)):
        verify(almost, prepare, finish)
    verify(tuple(range(len(almost))), almost.__getitem__, lambda x: (x, None))

    # A hidden input and a hidden intermediate require independent repairs.
    layered = tuple(i // 16 if i != 8097 else 901 for i in range(8192))
    verify(layered, lambda x: x // 16 if x != 421 else 700, lambda y: ((), y))

    # A few long runs can disguise a mostly distinct interior.
    deceptive = (-1,) * 16 + tuple(range(800)) + (-2,) * 16
    verify(deceptive, str, str.encode)
    verify(tuple(i // 4 for i in range(1024)), same, same)
    verify(tuple(i % 64 for i in range(4096)), lambda i: i % 7, str)

    # One sampled value hides many distinct keys in the interior.
    holes = tuple(0 if i < 16 or i >= 496 or i % 16 == 0 else i for i in range(512))
    verify(holes, same, lambda x: x % 9)
    a, b = verify((b"repeat",) * 131072, bytes.upper, len)
    assert a == {b"repeat": 1} and b == {b"REPEAT": 1}
    verify((b"repeat",) * 64, bytes.lower, lambda x: (x, 1))


if __name__ == "__main__":
    main()
    print("Two-stage mapping checks passed.")
