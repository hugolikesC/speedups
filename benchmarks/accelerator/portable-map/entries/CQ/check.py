"""Deterministic checks for the portable batch mapper."""

import candidate


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y


def verify(items, convert):
    visits = []

    def record(item):
        visits.append(item)
        return convert(item)

    same(candidate.run(record, items), tuple(map(convert, items)))
    # Visits must form a subsequence, including the first occurrence of
    # every distinct key in order. Eviction can allow a later visit.
    positions = iter(items)
    assert all(item in positions for item in visits)
    assert tuple(dict.fromkeys(visits)) == tuple(dict.fromkeys(items))
    return visits


def forbidden(*args):
    raise AssertionError("unexpected comparison or hashing")


class StrictType(type):
    __eq__ = __hash__ = forbidden


class Token(metaclass=StrictType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Quantity(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def direct_only(items):
    calls = []

    def classify(item):
        calls.append(item)
        if type(item) is int:
            return 0
        if type(item) is bool:
            return False
        return None

    result = candidate.run(classify, items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))
    same(result, tuple(map(classify, items)))


def errors():
    blank = (0,) * 2048
    sequence = tuple(range(2048))
    for items in ((-5,), (0, -5), (-5,) * 7, (0, -5, 1), (0, 0, -5, 2),
                  (0, True, -5), sequence + (-5,) + sequence,
                  blank + blank[:-1] + (-5,) + blank):
        for fault in (StopIteration, KeyError, ValueError):
            calls = []

            def fail(x):
                calls.append(x)
                if x == -5:
                    raise fault("conversion failed")
                return None

            try:
                candidate.run(fail, items)
            except Exception as exc:
                assert type(exc) is (RuntimeError if fault is StopIteration else fault)
                assert calls[-1] == -5 and calls.count(-5) == 1
            else:
                raise AssertionError("callback error disappeared")


def check():
    # Tray counts for a print room using trays of six display cards.
    same(candidate.run(lambda x: (x + 5) // 6, (7, 1, 7)), (2, 1, 2))
    same(candidate.run(lambda x: x + 1, (7, 1, 7)), (8, 2, 8))
    assert verify((), str) == []
    assert verify((9,), str) == [9]
    assert verify((4, 4), str) == [4]
    assert verify((1, 2), str) == [1, 2]
    assert verify(("red",) * 10240, str.upper) == ["red"]
    verify(("south", "west", "south", "east"), str.upper)
    verify((b"tab", b"slot", b"tab") * 3400, bytes.upper)
    verify((-1, -2, -1, -2, 0, 2**257, -(2**257)) * 10, lambda x: x + 4)

    sequence = tuple(range(2048))
    repeated = (0, 1, 2, 3) * 512
    mostly = repeated[:-1] + (7777,)
    pattern = sequence + sequence[::-1] + repeated + mostly + repeated

    def convert(x):
        return (None, False, 0, -1)[x % 4]

    assert verify(pattern, convert) == list(sequence) + [7777]
    verify(pattern[::-1], convert)
    verify(tuple(range(5000)) + (6,) * 5000, convert)
    verify((6,) * 5000 + tuple(range(5000)), convert)
    verify(tuple(range(10000)), convert)
    verify(tuple(range(4096)), convert)
    verify(tuple(range(4097)), convert)

    token = Token()
    qty = Quantity(5)
    for values in ((True, False, True), (1, True), (1.0, 1.0), ({}, {}, {}),
                   ("A", b"A", "A"), (token, token), (qty, qty, qty),
                   (5, qty), (5,) * 9500 + (token,), (0, 1, 1.0, True, 0)):
        direct_only(values)
    errors()
    print("PASS tiny, long, changing, mixed, collisions, callback order and exceptions")


if __name__ == "__main__":
    check()
