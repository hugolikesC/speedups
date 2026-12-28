"""Deterministic checks of grouped conversion, ordering and exceptions."""

import candidate


def same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for left, right in zip(got, expected):
        assert type(left) is type(right) and left == right


def compare(items, function):
    calls = []

    def recorded(item):
        calls.append(item)
        return function(item)

    same(candidate.run(recorded, items), tuple(map(function, items)))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # Each call consumes a different occurrence in input order.
    remaining = iter(items)
    for key in calls:
        assert key in remaining
    return calls


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Hostile(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class CustomInt(int):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class Result(int):
    pass


def require_direct(items):
    seen = []

    def record(x):
        seen.append(x)
        return 0 if type(x) is int else False

    expected = tuple(0 if type(x) is int else False for x in items)
    same(candidate.run(record, items), expected)
    assert len(seen) == len(items) and all(a is b for a, b in zip(seen, items))


def check_errors(items, stop, error):
    calls = []

    def fail(x):
        calls.append(x)
        if x == stop:
            raise error("interrupted")
        return x

    expected = RuntimeError if error is StopIteration else error
    try:
        candidate.run(fail, items)
    except expected as caught:
        assert type(caught) is expected and calls[-1] == stop
    else:
        raise AssertionError("accepted a partial result")


def main():
    same(candidate.run(lambda minutes: minutes // 3, (11, 11, 8, 21)), (3, 3, 2, 7))
    same(candidate.run(forbidden, ()), ())
    small = (0, 7, 255, 32, 0) * 80
    assert compare(small, lambda x: 255 - x) == [0, 7, 255, 32]
    compare(small, lambda x: x + 1)
    compare(small, lambda x: None if x == 7 else False)
    compare(small, Result)
    compare((12,) * 4096, lambda x: None)
    compare((-1, -2, 1 << 140, -(1 << 140)) * 100, lambda x: x - 3)
    compare(("west", "east", "west", "café") * 99, str.upper)
    compare((b"A", b"", b"C", b"A") * 48, lambda b: b + b"!")

    unique = tuple(range(9001))
    repeats = (1, 5, 2, 1) * 1152
    compare(unique + repeats, lambda x: x * 3)
    compare(repeats + unique, lambda x: x + 4)
    compare(tuple(range(2048)) * 5, lambda x: (x, x // 12))
    # Consecutive groups overlap at one key, including across a cache reset.
    overlap = tuple(g * 1023 + i % 1024 for g in range(6) for i in range(2048))
    assert compare(overlap, lambda x: -x) == list(dict.fromkeys(overlap))

    for item in (Hostile(), CustomInt(1), {}, 1.0, True):
        require_direct((item,) * 44)
        require_direct((1,) * 8300 + (item,))
    require_direct((True, 1, False, 0, 0.0) * 12)
    require_direct((b"Q", "Q") * 80)
    for error in (StopIteration, KeyError, ValueError):
        check_errors((1, 2, 3), 2, error)
        check_errors((0, 1) * 100, 0, error)
        check_errors((1,) * 8500 + (2, 3), 2, error)

    same(candidate.run(lambda x: x + 2, (4,) * 64), (6,) * 64)
    same(candidate.run(lambda x: x + 3, (4,) * 64), (7,) * 64)


if __name__ == "__main__":
    main()
