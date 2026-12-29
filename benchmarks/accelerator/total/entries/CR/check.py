"""Compare full answers and debit each callback against its direct budget."""

from collections import Counter

from candidate import run


def identity(value):
    return value


def check(items, prepare, finish):
    direct_keys = tuple(map(prepare, items))
    expected = tuple(map(finish, direct_keys))
    raw = Counter(items)
    prepared = Counter(direct_keys)

    def first(item):
        assert raw[item] > 0
        raw[item] -= 1
        return prepare(item)

    def second(key):
        assert prepared[key] > 0
        prepared[key] -= 1
        return finish(key)

    result = run(first, second, items)
    assert type(result) is tuple and result == expected
    assert all(type(a) is type(b) for a, b in zip(result, expected))
    return len(items) - sum(raw.values()), len(items) - sum(prepared.values())


def verify():
    assert check((), identity, identity) == (0, 0)
    assert check((17,), str, lambda key: False) == (1, 1)
    labels = (b'01:blue', b'02:lime', b'03:blue', b'01:blue')

    def ink(record):
        return record.partition(b':')[2].decode('ascii')

    assert run(ink, str.title, labels) == ('Blue', 'Lime', 'Blue', 'Blue')
    assert check(labels, ink, str.title) == (3, 2)

    class Token:
        __slots__ = ()
        __hash__ = None

        def __bool__(self):
            raise AssertionError("answers should never be truth-tested")

    token = Token()
    assert check(labels, ink, lambda name: token) == (3, 2)
    answers = (None, False, (), 0, b'', '', frozenset())
    for n in (2, 3, 16, 47, 48, 49, 50, 63, 64, 65, 129, 1001):
        check(tuple(str((i * 13) % 23) for i in range(n)), int,
              lambda x: answers[x % len(answers)])
        check(tuple(range(n)), lambda x: bytes([x % 11]), bytes.hex)
    check((-1, -2, 1 << 150, -1, -2) * 75, identity, str)

    unique = tuple(range(4096))
    assert check(unique, str, len) == (4096, 4096)
    hot = (3000, 3001, 3002, 3003) * 512
    for stream in (unique[:2048] + hot, hot + unique[:2048]):
        assert check(stream, identity, str) == (2052, 2052)

    def coarsen(x):
        return x if x < 2048 else 3000 + x % 4

    assert check(unique, coarsen, str) == (4096, 2052)
    assert check(unique[::-1], coarsen, str) == (4096, 2052)
    # Equal endpoints are insufficient evidence for a repeating sequence.
    base = tuple(range(127))
    check(base + base[:81] + (-1,) + base[82:], str, str.upper)
    check((1, 2) * 37 + tuple(range(900, 991)) + (4, 3, 5) * 49, str, len)
    assert check((b'box',) * 131072, bytes.decode, lambda text: ()) == (1, 1)

    # A fixed stride of 19 would miss the repeated body of each late packet.
    late = tuple(i if i % 19 in (0, 1, 17, 18) else -1 for i in range(950, 1900))
    packets = tuple(range(950)) + late
    assert len(set(packets)) == 1151
    assert check(packets, identity, abs) == (1151, 1151)

    # Two isolated duplicate pairs fool both samples but do not justify replay.
    rare = tuple(i - 1 if i in (1, 1025) else i for i in range(2048))
    assert len(set(rare)) == 2046
    assert check(rare, identity, abs) == (2048, 2048)


if __name__ == '__main__':
    verify()
    print('All value, type and callback budget checks passed.')
