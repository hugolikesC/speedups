"""Check both callback budgets as well as every returned value."""

from collections import Counter

from candidate import run


class Row(tuple):
    __hash__ = None

    def __bool__(self):
        raise AssertionError('a result is not a cache flag')


def verify(items, prepare, finish):
    inputs = Counter(items)
    prepared = tuple(map(prepare, items))
    keys = Counter(prepared)
    expected = tuple(map(finish, prepared))
    snapshot = tuple(list(items))

    def first(item):
        inputs[item] -= 1
        assert inputs[item] >= 0
        return prepare(item)

    def second(value):
        keys[value] -= 1
        assert keys[value] >= 0
        return finish(value)

    actual = run(first, second, items)
    assert items == snapshot
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted
    return len(items) - sum(inputs.values()), len(items) - sum(keys.values())


def main():
    assert run(abs, str, ()) == ()
    assert run(abs, str, (-23,)) == ('23',)
    assert run(abs, str, (-4, 6, 4)) == ('4', '6', '4')
    verify((), int, bytes)
    for n in (1, 2, 7, 8, 9, 127, 4097):
        verify(tuple(range(n)), str, len)

    false_values = (None, False, 0, (), b'', '', Row(()))
    data = tuple(range(1024))
    assert verify(data, lambda x: x % 7, false_values.__getitem__) == (1024, 7)
    assert verify((b'blue',) * 128, bytes.upper, len) == (1, 1)

    # Both the source and intermediate can use dense positions.
    rows = tuple(str(i % 19) for i in range(400))
    assert verify(rows, lambda s: int(s) % 3, str) == (19, 3)
    verify(rows[::-1], lambda s: int(s) % 3, lambda v: Row((v, 'panel')))
    assert verify(tuple(range(18000)), lambda n: n % 257, str) == (18000, 257)
    verify((-1, -2, 10**50, -10**50) * 80, abs, str)

    # A new raw key in the middle and a new intermediate at the very end.
    tickets = (b'left', b'right') * 100 + (b'centre',) + (b'right',) * 100
    assert verify(tickets, bytes.upper, len) == (3, 3)
    def late(x):
        return b'last' if x == 1023 else b'standard'

    assert verify(data, late, lambda word: word * 128) == (1024, 2)

    # Shifts in either direction can make the early sample misleading.
    verify(data, lambda i: i if i < 200 else 0, str)
    verify(data, lambda i: i if i >= 200 else 0, str)
    edges = (0,) * 128 + tuple(range(1, 3900)) + (0,) * 128
    assert verify(edges, abs, str) == (3900, 3900)
    verify((b'a', b'b') * 65536, bytes.upper, lambda x: x == b'B')
    print('All ordering, callback budget and exact type checks passed.')


if __name__ == '__main__':
    main()
