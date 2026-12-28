"""Independent checks for callback order, type safety and bounded-block paths."""

from collections import Counter

from candidate import run


def answer(item):
    value = int(item)
    if value % 5 == 0:
        return None
    if value % 5 == 1:
        return False
    if value % 5 == 2:
        return 0
    return (value, -value)


def compare(items):
    visited = []

    def record(item):
        visited.append(item)
        return answer(item)

    expected = tuple(answer(x) for x in items)
    result = run(record, items)
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted
    assert Counter(visited) <= Counter(items)
    assert tuple(dict.fromkeys(visited)) == tuple(dict.fromkeys(items))
    stream = iter(items)
    assert all(key in stream for key in visited)
    return visited


def forbidden(*args):
    raise AssertionError("unexpected comparison, hash or attribute access")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden
    __getattribute__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __hash__ = forbidden


def check_fallback(items):
    visits = []

    def visit(item):
        visits.append(item)
        return type(item) is int

    result = run(visit, items)
    assert type(result) is tuple and len(result) == len(items) == len(visits)
    assert all(a is b for a, b in zip(items, visits))
    assert all(v is (type(x) is int) for x, v in zip(items, result))


def check_failure(items, bad, error):
    visits = []

    def visit(item):
        visits.append(item)
        if item == bad:
            raise error
        return item

    try:
        run(visit, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
        assert visits[-1] == bad and visits.count(bad) == 1
    else:
        raise AssertionError("missing callback error")


def check():
    assert run(abs, ()) == ()
    assert run(abs, (-3, 0, 6, -3)) == (3, 0, 6, 3)
    assert run(answer, (0, 1, 2, 3)) == (None, False, 0, (3, -3))

    for n in (0, 1, 2, 31, 32, 33, 127, 128, 129, 2047, 2048, 2049, 4097):
        compare(tuple(i % 13 for i in range(n)))
        compare(tuple(range(n)))
    assert compare((7,) * 13000) == [7]
    assert compare((7,) * 4096 + (8,) * 4096 + (7,) * 17) == [7, 8, 7]
    compare((-1, -2, 2**400, -2**400, 0, 1, 2) * 700)
    compare(tuple(str(i % 19) for i in range(4209)))
    compare(tuple(str(i % 7).encode("ascii") for i in range(9001)))

    block = tuple(i % 16 for i in range(2048))
    rotated = block[1:] + block[:1]
    assert compare(block + rotated * 4) == list(range(16))
    distinct = tuple(range(100, 10000))
    assert len(compare(distinct + block * 4)) < len(distinct) + len(block) * 2
    assert len(compare(block * 4 + distinct)) < len(distinct) + len(block) * 2
    compare(distinct + block + distinct[::-1] + rotated)
    # A stride sample can miss repeats or hide a mostly distinct block.
    compare(tuple(i if i % 8 == 0 else -1 for i in range(2048)))
    compare(tuple(-1 if i % 8 == 0 else i for i in range(2048)))

    for x in (True, 1.0, {}, SpecialInt(1), Hostile()):
        check_fallback((x,) * 64)
        check_fallback((1,) * 9000 + (x,))
    check_fallback((1, True, 1.0, "1", b"1", {}, Hostile()) * 80)
    check_fallback(("book",) * 256 + (b"book",))
    check_fallback((b"book",) * 256 + ("book",))

    for items in ((1, -9, 2), (-9,) * 64, (-9,) * 9000, (1, -9, 2, 1) * 64,
                  tuple(range(300)) + (-9,), (True, -9, 3) * 32,
                  block + rotated[:-1] + (-9,)):
        for error in (StopIteration("stop"), KeyError("key"), ValueError("value")):
            check_failure(items, -9, error)

    assert run(lambda x: None, block) == (None,) * len(block)
    assert all(x is False for x in run(lambda x: False, block))


if __name__ == "__main__":
    check()
    print("OK - ordered results, type gate, traffic changes and callback errors")
