"""Exercise both stages and enforce per-argument call bounds."""

from collections import Counter

from candidate import run


def check(items, prepare, finish, once_raw=False, once_key=False):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw_calls, key_calls = Counter(), Counter()

    def first(item):
        raw_calls[item] += 1
        return prepare(item)

    def last(key):
        key_calls[key] += 1
        return finish(key)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    assert raw_calls <= Counter(items)
    assert key_calls <= Counter(keys)
    if once_raw:
        assert raw_calls == Counter(set(items))
    if once_key:
        assert key_calls == Counter(set(keys))


class Record(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("results must never be tested for truth")


def answer(key):
    return (None, False, 0, (), b"", "", (1, 2))[key % 7]


def main():
    assert run(abs, answer, ()) == ()
    assert run(abs, answer, (-3,)) == ((),)
    assert run(lambda n: n // 10, str, (25, 27, 4)) == ("2", "2", "0")
    for n in (0, 1, 15, 16, 17, 64, 4096):
        check(tuple(range(n)), str, str.encode, True, True)

    # Complete reuse, unseen interior keys, collisions and mixed frequencies.
    check((b"",) * 131072, len, answer, True, True)
    edges = (b"A", b"a", b"C") * 300
    check(edges + (b"x", b"X", b"c") * 13 + edges, bytes.lower, bytes.hex, True, True)
    check((-1, -2, -2, -1) * 100 + (1 << 160,), abs, answer, True, True)
    check(tuple(str(i % 51) for i in range(4096)), int, answer, True, True)

    # Distinct inputs. The second stage sees constant, clustered, scattered
    # and changing keys. Several answers are false but have different types.
    unique = tuple(range(4096))
    for prepare in (
        lambda i: 0,
        lambda i: (i // 32) % 7,
        lambda i: i // 256,
        lambda i: i % 7,
        lambda i: i % 50 if 200 <= i < 3900 else i % 7,
        lambda i: i % 20 if 200 <= i < 3900 else 0,
        lambda i: i % 96,
    ):
        check(unique, prepare, answer, True, True)
    check(unique, lambda i: 0 if 200 <= i < 3900 else i, answer)
    check(unique, lambda i: i % 7, lambda k: Record((k, str(k))), True, True)
    check(unique, lambda i: i // 64, lambda k: Record((k,)), True, True)


if __name__ == "__main__":
    main()
