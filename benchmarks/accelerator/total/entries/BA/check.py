"""Check both expansion paths and the callback budgets."""

from collections import Counter

from candidate import run


def same(x):
    return x


class Token:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("unexpected truth test on an answer")


def verify(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    sources = Counter(items)
    codes = Counter(prepared)
    calls = [0, 0]

    def first(x):
        assert sources[x] > 0
        sources[x] -= 1
        calls[0] += 1
        return prepare(x)

    def second(v):
        assert codes[v] > 0
        codes[v] -= 1
        calls[1] += 1
        return finish(v)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    return tuple(calls)


def main():
    assert verify((), same, same) == (0, 0)
    assert verify(("box",), str.upper, len) == (1, 1)
    assert run(abs, str, (-3, 1, -3)) == ("3", "1", "3")
    for n in (7, 8, 9, 63, 64, 65, 255, 256, 257, 4097):
        assert verify(tuple(range(n)), str, len) == (n, n)

    assert hash(-1) == hash(-2)
    verify((-1, -2, 2**180, -1, -2**180) * 83, same, same)
    verify(tuple(str(i * i % 41) for i in range(809)), str.encode, bytes.upper)

    # Both cycles end with partial copies. Some final results are falsy.
    inputs = tuple(i % 211 for i in range(1009))
    answers = (None, False, 0, (), b"", "")
    assert verify(inputs, lambda i: i % 30, lambda x: answers[x % 6]) == (211, 30)
    assert verify(inputs, lambda i: i // 10, str) == (211, 22)
    assert verify((b"same",) * 150, len, lambda _: None) == (1, 1)
    assert verify(tuple(range(1025)), lambda _: b"", lambda _: False) == (1025, 1)

    # Wide gaps with opposing orders, a long period and a broken last copy.
    row = tuple(range(2048))
    assert verify(row + row[::-1], str, len) == (2048, 2048)
    assert verify(row + row[::-1], lambda _: "fixed", lambda _: None) == (2048, 1)
    assert verify(row + row[::-1], lambda i: i % 31, str) == (2048, 31)
    # Both dictionaries expand in order. The final values cannot be hashed.
    tokens = (Token(), Token())
    assert verify(row + row[::-1], lambda i: i // 32,
                  lambda x: tokens[x % 2]) == (2048, 64)
    assert verify(tuple(range(4099)), lambda i: i % 1291, str) == (4099, 1291)
    # The last index here falls between stride multiples. Exercise every gap.
    line = tuple(range(263))
    for period in range(1, len(line)):
        assert verify(line, lambda i: i % period, same) == (len(line), period)
    broken = tuple(range(31)) * 17 + (999,)
    assert verify(broken, same, str) == (32, 32)

    # At this length the sample spacing is 32. Every sampled key is
    # distinct, hiding the heavily repeated intermediate between samples.
    def hidden(i):
        return i if i < 32 or i >= 4064 or i % 32 == 0 else -1

    assert verify(tuple(range(4096)), hidden, str) == (4096, 4096)
    assert run(str.encode, len, ("tray",) * 131072) == (4,) * 131072


if __name__ == "__main__":
    main()
    print("Passed value, type, callback budget and boundary checks")
