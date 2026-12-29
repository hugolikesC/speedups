"""Exact results and per-argument callback bounds."""

from collections import Counter

from candidate import run


def verify(items, prepare, finish, expected=None):
    raw_calls = Counter()
    middle_calls = Counter()

    def first(key):
        raw_calls[key] += 1
        return prepare(key)

    def second(key):
        middle_calls[key] += 1
        return finish(key)

    result = run(first, second, items)
    middle = tuple(map(prepare, items))
    direct = tuple(map(finish, middle))
    if expected is not None:
        assert direct == expected
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, direct))
    for calls, values in ((raw_calls, items), (middle_calls, middle)):
        available = Counter(values)
        assert calls.keys() == available.keys() and calls <= available
    return raw_calls, middle_calls


def check():
    verify((), str, len, ())
    verify(("desk",), str.upper, lambda x: (x,), (("DESK",),))
    verify(("leaf",) * 5, len, int, (4,) * 5)
    verify((9, 1, 7, 4), lambda x: (x + 5) // 6, str, ("2", "1", "2", "1"))
    verify(tuple(range(1000)), str, str.upper)
    verify(tuple(range(97)) * 5, lambda x: x % 7, lambda x: (x, None))
    verify(tuple(range(300)) + (8, 9) * 450 + tuple(range(455)), str, len)

    empty = (None, False, (), 0, b"", "")
    raw, _ = verify(tuple(range(6)) * 200, int, empty.__getitem__)
    assert sum(raw.values()) == 6
    _, shared = verify(tuple(f"tray-{i}" for i in range(900)), len, str)
    assert sum(shared.values()) == 3
    verify((b"ink", b"paper", b"box") * 20, bytes.upper, len)
    verify((-1, -2, 2**130, -1) * 64, str, str.encode)

    # A late key missed by the sample, at each stage independently.
    rare = tuple(2 if i == 4087 else i % 2 for i in range(4096))
    first, _ = verify(rare, int, str)
    assert first == Counter({0: 1, 1: 1, 2: 1})
    _, second = verify(tuple(range(4096)), rare.__getitem__, str)
    assert second == first
    verify(tuple(b"tail" if i == 117 else bytes([i % 2]) for i in range(144)), len, str)
    verify(tuple(1 if i == 237 else 0 for i in range(300)), int, bool)

    for n in (7, 8, 32, 33, 255, 256, 257):
        verify(tuple(i % 2 for i in range(n)), int, str)
    verify((b"clip",) * 131072, len, lambda x: None)
    verify(("oak", "pine") * 65536, len, lambda x: (x, False))
    print("PASS exact answers, types, callback bounds, missed keys and size boundaries")


if __name__ == "__main__":
    check()
