"""Compare both results and per-argument use against the logical nested map."""

from collections import Counter

from candidate import run


class Record(tuple):
    __slots__ = ()
    __hash__ = None


def check(items, prepare, finish, hand=None):
    before = tuple(list(items))
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    if hand is not None:
        assert expected == hand
    raw_calls = Counter()
    final_calls = Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def last(x):
        final_calls[x] += 1
        return finish(x)

    result = run(first, last, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    assert raw_calls <= Counter(items)
    assert final_calls <= Counter(prepared)
    assert items == before
    return raw_calls, final_calls


def false_values(x):
    return (None, False, (), 0, b"", "", Record((x,)))[x % 7]


def main():
    pages = lambda s: int(s.split()[1])
    sheets = lambda n: (n + 1) // 2
    check((), pages, sheets, ())
    check(("cover 3",), pages, sheets, (2,))
    records = ("map 7", "index 0", "chart 7", "cover 2")
    check(records * 12, pages, sheets, (4, 0, 4, 1) * 12)

    check(tuple(range(3127)), lambda i: str(i), lambda t: Record((t, len(t))))
    check((-1, -2, 2**113, 0, 1, 2, 3, 4, 5, 6) * 75, abs, false_values)
    check((b"panel",) * 305, len, false_values)
    for n in (2, 7, 8, 9, 15, 16, 17, 63, 64, 65, 257):
        check(tuple(str(i) for i in range(n)), lambda s: s.encode("ascii"), len)

    # All full-sequence periods with at least one quarter repeated positions.
    for n in (8, 17, 32, 65, 129):
        for d in range(1, 3 * n // 4 + 1):
            raw, _ = check(tuple(i % d for i in range(n)), int, false_values)
            assert raw == Counter(range(d))

    # Widely separated repetitions at the raw level and then only after preparation.
    raw, _ = check(tuple(range(997)) * 5, lambda i: str(i % 199), len)
    assert len(raw) == 997 and max(raw.values()) == 1
    _, final = check(tuple(range(3957)), lambda i: str(i % 1319).encode("ascii"), len)
    assert len(final) == 1319 and max(final.values()) == 1

    # The initial dictionary can miss rare values at either stage.
    block = [0] * 256
    block[41], block[97], block[213] = 1, 2, 6
    block = tuple(block)
    raw, _ = check(block, int, false_values)
    assert raw == Counter({0: 1, 1: 1, 2: 1, 6: 1})
    _, projected = check(block, lambda x: x % 2, false_values)
    assert projected == Counter({0: 1, 1: 1})
    _, final = check(tuple(range(256)), block.__getitem__, false_values)
    assert final == raw

    # Repair both dictionaries in one call. One late input reuses the result
    # of an earlier repair and the other needs a fresh final value.
    wave = list(range(128)) * 64
    wave[521], wave[522] = 145, 146
    project = lambda x: 17 if x in (17, 145) else 18 if x == 146 else x % 3
    raw, final = check(tuple(wave), project, false_values)
    assert len(raw) == 130 and max(raw.values()) == 1
    assert final == Counter((0, 1, 2, 17, 18))

    # Dense repetition hidden between distinct endpoints and grid positions.
    hidden = tuple(i if i < 16 or i >= 240 or i % 16 == 0 else -1 for i in range(256))
    assert hidden.count(-1) == 210
    check(hidden, lambda i: i, false_values)
    check(tuple(range(256)), hidden.__getitem__, false_values)
    check(tuple(range(1729)) + (0,), lambda i: -i, str)
    check(tuple(range(256)) * 512, lambda x: x % 7, false_values)


if __name__ == "__main__":
    main()
