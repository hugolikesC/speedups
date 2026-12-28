"""Exact replies, call order, unsafe keys and exceptions for the batch map."""

import candidate


def _compare(function, items):
    expected = tuple(map(function, items))
    result = candidate.run(function, items)
    assert type(result) is tuple and len(result) == len(expected)
    for got, wanted in zip(result, expected):
        assert type(got) is type(wanted) and got == wanted


def _forbidden(*args):
    raise AssertionError("unexpected comparison, hash or truth test")


class _Meta(type):
    __eq__ = __hash__ = _forbidden


class _Object(metaclass=_Meta):
    __lt__ = __eq__ = __hash__ = __bool__ = _forbidden


class _Number(int):
    __lt__ = __eq__ = __hash__ = _forbidden


class _Code(bytes):
    __lt__ = __eq__ = __hash__ = _forbidden


def _fallback(items):
    seen = []

    def record(value):
        seen.append(value)
        return type(value) is int

    result = candidate.run(record, items)
    assert type(result) is tuple and len(result) == len(items)
    assert len(seen) == len(items)
    assert all(a is b for a, b in zip(seen, items))
    assert all(flag is (type(x) is int) for flag, x in zip(result, items))


def _order():
    seen = []

    def classify(tag):
        seen.append(tag)
        return (False, None, 0, b"")[tag[0]]

    items = tuple(bytes((i, 255)) for i in (3, 0, 0, 2, 1, 3) * 100)
    expected = (b"", False, False, 0, None, b"") * 100
    for _ in range(2):
        seen.clear()
        result = candidate.run(classify, items)
        assert seen == [bytes((i, 255)) for i in (3, 0, 2, 1)]
        assert type(result) is tuple and len(result) == len(expected)
        assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    assert candidate.run(len, items) == (2,) * len(items)


def _errors():
    for items, bad in (
        ((42,), 42),
        (tuple(range(200)), 199),
        ((7,) * 120, 7),
        ((2, 3, 4) * 100, 3),
        ((0, 1) * 1024 + (1, 2) * 1024 + (0,), 2),
        ((0, 1) * 2048 + (2,), 2),
        ((0, 1) * 100 + (True, 2), 2),
    ):
        for error in (StopIteration, KeyError, ValueError):
            def fail(x):
                if x == bad:
                    raise error("requested failure")
                return False

            try:
                candidate.run(fail, items)
            except Exception as raised:
                expected = RuntimeError if error is StopIteration else error
                assert type(raised) is expected
            else:
                raise AssertionError("lost exception")


def main():
    assert candidate.run(str.upper, ()) == ()
    assert candidate.run(bytes.upper, (b"ink", b"pen", b"ink")) == (b"INK", b"PEN", b"INK")
    _order()
    _compare(lambda n: n + 1, (-1, -2, 1 << 200, -(1 << 170)) * 100)
    _compare(lambda x: None, ("plain",) * 310)
    _compare(str.casefold, ("Cobalt", "OCRE", "Café", "Cobalt") * 1000)
    _compare(lambda x: x * 2, tuple(range(9000)))
    _compare(bytes.hex, tuple(bytes((i % 251,)) for i in range(9216)))
    _compare(lambda x: (None, False, 0, ("row",))[x],
             (0, 1) * 1024 + (1, 2) * 1024 + (0, 2, 3))
    _compare(str.upper, ("panel", "edge") * 4096 + ("panel",))
    _compare(str.upper, ("panel", "edge") * 4096 + ("title",))
    cold = tuple(b"row-%d" % i for i in range(4608))
    hot = tuple(b"tile-%d" % (i % 9) for i in range(6010))
    for traffic in (cold + hot, hot + cold, cold + hot + cold[::-1]):
        _compare(bytes.upper, traffic)
    for items in (
        (True, False) * 200, (1, True, 1.0) * 100, (0.0, -0.0) * 200,
        ("A", b"A") * 100, ({"shape": "box"},) * 128, (_Object(),) * 128,
        (_Number(2),) * 128, (b"A",) * 400 + (_Code(b"A"),),
        (3,) * 8200 + (_Object(),), (1,) * 200 + (True,),
    ):
        _fallback(items)
    _errors()
    print("PASS exact replies, changing traffic, fallback order and exceptions")


if __name__ == "__main__":
    main()
