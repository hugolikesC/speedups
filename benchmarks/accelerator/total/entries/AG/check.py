"""Compare full answers and bound both callbacks by their logical inputs."""

from collections import Counter

from candidate import run


def _check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    available = Counter(items)
    prepared = Counter(middle)
    first, second = Counter(), {}

    def p(key):
        first[key] += 1
        assert first[key] <= available[key]
        return prepare(key)

    def f(key):
        second[key] = second.get(key, 0) + 1
        assert second[key] <= prepared[key]
        return finish(key)

    actual = run(p, f, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(y) is type(x) and y == x for x, y in zip(expected, actual))
    return first, second


def _identity(value):
    return value


def _answer(index):
    return (None, False, (), 0, "blue", b"gold")[index % 6]


def main():
    _check((), _identity, _answer)
    _check((9,), _identity, _answer)
    assert run(lambda n: (n + 3) // 4, lambda boxes: 4 * boxes, (1, 4, 5)) == (4, 4, 8)

    for n in (2, 15, 16, 17, 4095, 4096, 4097, 9013):
        _check(tuple(range(n)), lambda x: x - 5, _answer)
        _check(tuple(str(i % 7) for i in range(n)), int, _answer)
        _check(tuple(range(n)), lambda i: bytes((i % 6,)), lambda key: _answer(key[0]))

    # Both directions of change and a late plateau with an earlier equal key.
    fresh = tuple(range(3000))
    burst = (7,) * 1800
    _check(fresh + burst, _identity, _answer)
    _check(burst + fresh, _identity, _answer)
    _check((8,) * 80 + (7, 3) + (8,) * 50, _identity, _answer)
    _check((0, -1, -2, 1 << 500, -(1 << 500)) * 930, _identity, _answer)

    # The first-stage keys are unique. The second-stage tail shares one result.
    records = tuple(b"%05d" % i for i in range(4096))
    _, second = _check(records, lambda x: min(1000, int(x)), _answer)
    assert second[1000] == 1
    _check(records[::-1], lambda x: str(int(x) % 19), lambda x: (x, x.upper()))
    _check(tuple(range(8192)), lambda x: x + 1, lambda x: None)

    # Change the keys at a block boundary, then bring a previous block back.
    traffic = tuple(i % 13 for i in range(4096))
    _check(traffic + tuple(x + 4 for x in traffic) + traffic, lambda x: x // 2, _answer)
    # A locally unique block can still overlap a previous table almost entirely.
    warm = (0,) + tuple(range(4095)) + tuple(range(1, 4097))
    calls, _ = _check(warm, _identity, _answer)
    assert calls[1] == 1
    full = ("repeat",) * 131072
    first, second = _check(full, str.encode, lambda _: ())
    assert first["repeat"] == second[b"repeat"] == 1
    assert all(x is False for x in run(str.encode, lambda _: False, full[:40]))
    print("PASS exact answers, callback bounds, changing reuse and maximum length")


if __name__ == "__main__":
    main()
