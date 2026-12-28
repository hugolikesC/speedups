"""Differential checks for value reuse and the strict mixed-input path."""

import sys

import candidate


def _same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for a, b in zip(got, expected):
        assert type(a) is type(b) and a == b


def _convert(item):
    if type(item) is int:
        return (False, None, 0, "ok", b"")[item % 5]
    return item[::-1]


def _eligible(items):
    calls = []

    def record(value):
        calls.append(value)
        return _convert(value)

    result = candidate.run(record, items)
    _same(result, tuple(map(_convert, items)))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # Every invocation can be assigned to a later, distinct input position.
    positions = iter(items)
    for key in calls:
        assert key in positions


def _fail(*args):
    raise AssertionError("unexpected input comparison, hash or truth test")


class DifficultType(type):
    __eq__ = __ne__ = __lt__ = __hash__ = _fail


class Difficult(metaclass=DifficultType):
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = _fail


class Number(int):
    __eq__ = __ne__ = __lt__ = __hash__ = _fail


class Word(str):
    __eq__ = __ne__ = __lt__ = __hash__ = _fail


class Data(bytes):
    __eq__ = __ne__ = __lt__ = __hash__ = _fail


def _strict(items):
    seen = []

    def record(item):
        seen.append(item)
        return type(item) is int

    result = candidate.run(record, items)
    assert len(seen) == len(items)
    assert all(a is b for a, b in zip(seen, items))
    _same(result, tuple(type(x) is int for x in items))


def _errors(items, target, error):
    calls = []

    def record(item):
        calls.append(item)
        if type(item) is int and item == target:
            raise error
        return None

    try:
        candidate.run(record, items)
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("lost callback exception")
    assert calls[-1] == target and calls.count(target) == 1


def main():
    _same(candidate.run(str.upper, ()), ())
    _same(candidate.run(str.upper, ("pier", "park", "pier")), ("PIER", "PARK", "PIER"))
    for n in (0, 1, 2, 31, 32, 255, 256, 2047, 2048, 2049, 4097):
        _eligible(tuple(i % 13 - 5 for i in range(n)))
    distinct = tuple(range(5000, 11144))
    signs = tuple(i % 17 for i in range(2048))
    mixed_part = tuple(i % 23 for i in range(2048))
    for stream in (distinct + signs * 2 + mixed_part + signs,
                   signs + signs[::-1] + mixed_part + distinct + signs,
                   signs * 3 + (1,) * 2048 + (20,),
                   tuple(range(113)) * 3, (-19,) * 75):
        _eligible(stream)

    modulus = sys.hash_info.modulus
    _eligible((-1, -2, 0, modulus, -modulus, 2 * modulus, 2 ** 230) * 640)
    _eligible(tuple("route-" + str(i % 21) for i in range(9230)))
    _eligible(tuple(bytes((i % 11, 32)) for i in range(8193)))
    _eligible((b"", b"open", b"closed") * 120)
    _same(candidate.run(lambda x: None, signs), (None,) * len(signs))
    _same(candidate.run(lambda x: False, signs), (False,) * len(signs))

    for item in (False, 1.0, {}, [], Difficult(), Number(3), Word("bay"), Data(b"bay")):
        _strict((item,) * 65)
        _strict((1,) * 8500 + (item,) + (1,) * 7)
    _strict(("east",) * 100 + (b"east",) + ("east",) * 100)
    _strict((b"side",) * 300 + (Data(b"side"),))
    _strict(("west",) * 300 + (Word("west"), "west"))
    _strict((0, False, -0.0, 0.0, 0.5, 1, True) * 20)

    for exc in (StopIteration, ValueError, KeyError):
        _errors((4, 5, 6), 5, exc())
        _errors((2,) * 80, 2, exc())
        _errors(signs + mixed_part, 20, exc())
        _errors(distinct, 7555, exc())
        _errors((1,) * 100 + (2, Difficult()), 2, exc())
    print("PASS")


if __name__ == "__main__":
    main()
