"""Differential checks with per-argument call budgets."""
from collections import Counter

from candidate import run


def exact(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            exact(x, y)
    else:
        assert a == b


def check(prepare, finish, items):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw_limit = Counter(items)
    key_limit = Counter(keys)
    calls = [0, 0]

    def first(item):
        assert raw_limit[item] > 0
        raw_limit[item] -= 1
        calls[0] += 1
        return prepare(item)

    def second(key):
        assert key_limit[key] > 0
        key_limit[key] -= 1
        calls[1] += 1
        return finish(key)

    exact(run(first, second, items), expected)
    return tuple(calls)


def identity(x):
    return x


def falsy(x):
    return (None, False, (), 0, "", b"", (False, None))[x % 7]


class Opaque:
    __slots__ = ()

    def forbidden(self, *args):
        raise AssertionError("Touched a final answer")

    __bool__ = __hash__ = __eq__ = __ne__ = forbidden


def main():
    assert check(identity, identity, ()) == (0, 0)
    assert check(identity, falsy, (2,)) == (1, 1)
    exact(run(abs, lambda x: x * 3, (-5, -1, 5)), (15, 3, 15))
    for size in (2, 31, 32, 33, 511, 512, 513, 1025):
        items = tuple(range(size))
        assert check(str, len, items) == (size, size)
        check(lambda i: i % 3, falsy, items)
        check(identity, falsy, (0,) + items[1:-1] + (0,))

    items = tuple(range(4096))
    assert check(lambda i: i % 7, falsy, items) == (4096, 7)
    assert check(lambda i: b"same", lambda _: False, items) == (4096, 1)
    assert check(identity, falsy, tuple(i % 9 for i in items)) == (9, 9)
    assert check(abs, falsy, (-1,) * 131072) == (1, 1)
    check(lambda i: (i % 5) - 2, falsy, items)
    check(lambda x: x[:2], bytes.upper, tuple(b"%04d" % i for i in items))
    check(lambda x: x.encode("ascii"), bytes.lower, tuple(str(i % 60) for i in items))
    check(lambda i: (i % 73) << 180, falsy, tuple(i % 577 for i in items))

    # A repeated raw prefix overstates reuse. A changing key stream can
    # also turn cold after sharing many values in the first block.
    check(str, len, (1,) * 40 + items)
    check(lambda i: i % 4 if i < 512 else i, falsy, items)
    check(lambda i: "a" if i < 300 else str(i % 11), str.upper, items)
    # Negative case. The prepared prefix is unique but its tail is uniform.
    assert check(lambda i: i if i < 256 else 0, falsy, items) == (4096, 4096)

    # Large immutable results, and values that reject comparisons or hashing.
    check(lambda i: i % 4, lambda k: bytes((65 + k,)) * 2048, items[:513])
    answers = run(lambda i: i % 3, lambda k: Opaque(), items)
    assert len(answers) == len(items) and all(type(x) is Opaque for x in answers)
    exact(run(lambda i: i % 3, identity, items), tuple(i % 3 for i in items))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for the checks")
    main()
