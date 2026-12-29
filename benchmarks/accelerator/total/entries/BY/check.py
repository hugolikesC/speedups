"""Small value, position and callback-budget checks."""

from collections import Counter
from sys import hash_info

from candidate import run


def verify(items, prepare, finish):
    values = tuple(map(prepare, items))
    expected = tuple(map(finish, values))
    raw, mid = Counter(items), Counter(values)

    def first(x):
        assert raw[x] > 0
        raw[x] -= 1
        return prepare(x)

    def last(y):
        assert mid[y] > 0
        mid[y] -= 1
        return finish(y)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for result, wanted in zip(actual, expected):
        assert type(result) is type(wanted) and result == wanted
    return len(items) - sum(raw.values()), len(items) - sum(mid.values())


def main():
    choices = (None, False, 0, (), '', b'', frozenset())
    assert run(len, bool, ('', 'abc', 'b')) == (False, True, True)
    assert verify((), int, bool) == (0, 0)
    assert verify((b'42',), int, lambda n: choices[n % 7]) == (1, 1)
    assert verify(tuple(range(4097)), str, int) == (4097, 4097)
    assert verify(tuple(range(4096)), lambda i: b'one', len) == (4096, 1)
    for size in (2, 7, 8, 127, 128, 129, 2047, 2048, 2049, 4097):
        verify(tuple(str(i % 29) for i in range(size)), int, lambda i: choices[i % 7])
        verify(tuple(range(size)), lambda x: str(x % 5), lambda s: (s, len(s)))
        verify(tuple(bytes((i % 5,)) for i in range(size)), bytes.hex, str.upper)

    # A rare key outside the regular samples must survive a failed bulk lookup.
    rare = (1,) * 2047 + (11,) + (1,) * 2049
    assert verify(rare, str, int) == (2, 2)
    assert verify(tuple(range(len(rare))), rare.__getitem__, str) == (len(rare), 2)
    changing = (0,) * 2048 + tuple(range(4096)) + (1, 3, 7, 11) * 512 + (4,)
    verify(changing, str, lambda x: choices[int(x) % 7])
    verify(tuple(range(len(changing))), changing.__getitem__, str)
    verify(changing[::-1], lambda x: x % 19, lambda y: (y, -y))
    p = hash_info.modulus
    verify((0, p, 2 * p, -1, -2, -(1 << 200)) * 97, int, str)
    # A concentrated repeat can trigger a large table for very little reuse.
    sparse = (0,) * 16 + tuple(range(1, 2033))
    assert verify(sparse, abs, int) == (2033, 2033)
    assert run(bytes.hex, len, (b'ab',) * 131072) == (4,) * 131072
    assert run(int, bool, ('0', '2') * 65536) == (False, True) * 65536
    print('Batch result and callback bounds passed.')


if __name__ == '__main__':
    main()
