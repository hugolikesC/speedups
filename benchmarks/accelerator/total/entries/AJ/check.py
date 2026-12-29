"""Check output order, types and the callback budget for each argument."""

from collections import Counter
from sys import hash_info

from candidate import run


def verify(items, prepare, finish):
    keys = tuple(map(prepare, items))
    direct = tuple(map(finish, keys))
    raw_calls, key_calls = Counter(), Counter()

    def first(item):
        raw_calls[item] += 1
        return prepare(item)

    def second(key):
        key_calls[key] += 1
        return finish(key)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(direct)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, direct))
    assert raw_calls <= Counter(items) and key_calls <= Counter(keys)
    return raw_calls, key_calls


def check():
    assert run(str, len, ()) == ()
    assert run(str, len, (-10,)) == (3,)
    assert run(lambda x: x // 10, lambda k: "Bin %d" % k, (15, 18, 22, 15)) == (
        "Bin 1", "Bin 1", "Bin 2", "Bin 1")

    def stamp(value):
        return (False, 0, (), None, "", b"", (1, 2))[value % 7]

    for length in (0, 1, 15, 16, 63, 64, 65, 127, 128, 129, 4095, 4096, 4097, 4100):
        rows = tuple(range(length))
        verify(rows, str, lambda s: s + "!")
        verify(rows, lambda x: x % 17, stamp)
        verify(rows, lambda x: b"unit%d" % (x // 33), bytes.upper)

    rows = tuple(range(8192))
    raw, keys = verify(rows, lambda x: x // 128, lambda k: bytes([k]) * 512)
    assert len(raw) == len(rows) and keys == Counter(range(64))
    raw, keys = verify((b"oak",) * 5000, bytes.upper, lambda k: None)
    assert raw == {b"oak": 1} and keys == {b"OAK": 1}

    rows = tuple(str(i if i % 11 == 0 else i % 23) for i in range(5000))
    verify(rows[::-1], lambda x: int(x) % 13, stamp)
    verify(rows[1::2] + rows[::2], lambda x: int(x) % 13, lambda k: k * 2)
    m = hash_info.modulus
    verify((-1, -2, m, 0, 2 * m, -m) * 80, lambda x: x, stamp)

    window = tuple(range(4096))
    _, keys = verify(window, lambda x: x if x < 64 or x >= 4032 else -1, stamp)
    assert keys[-1] == 1
    # The samples can still miss repeated keys between distinct headers.
    _, keys = verify(window, lambda x: x if x % 1024 < 32 else -1, stamp)
    assert keys[-1] == 3968

    # A full-size gather must preserve the positions of both false values.
    rows = (b"left", b"right") * 65536
    assert run(bytes.upper, lambda b: None if b == b"LEFT" else False, rows) == (
        None, False) * 65536


if __name__ == "__main__":
    check()
    print("Two-stage batch checks passed.")
