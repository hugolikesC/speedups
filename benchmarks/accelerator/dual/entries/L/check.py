"""Direct comparisons and hostile-value checks for ordered composition."""

import candidate


def _check(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y


def _identity(x):
    return x


def _forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class _Meta(type):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Number(int, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = __repr__ = _forbidden


class _Word(str, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __len__ = __repr__ = _forbidden


class _Blob(bytes, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __len__ = __repr__ = _forbidden


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __repr__ = __bool__ = __str__ = _forbidden


class _Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = _forbidden


def _mixed():
    values = (0, False, 0.0, "x", b"x", _Number(0), _Word("x"),
              _Blob(b"x"), None, _Opaque(), _Unhashable())
    tags = (0, False, 0.0, "x", b"x", 5, 6, 7, None, 9, 10)

    def classify(value):
        for i, known in enumerate(values):
            if type(value) is type(known):
                return tags[i]
        raise AssertionError("unknown type")

    # Both indexes must respect late changes of type and may not cache
    # unsupported values, even when they compare equal to ordinary integers.
    for prefix in ((0,) * 8, ("x", b"x", 0, "x", b"x", 0, 0, 0), (_Opaque(),) * 8):
        stream = prefix + values * 45
        calls = []

        def finish(value):
            kind = type(value)
            if kind is not int and kind is not str and kind is not bytes:
                calls.append(kind)
            return classify(value)

        expected = [type(x) for x in stream
                    if type(x) is not int and type(x) is not str and type(x) is not bytes]
        result = candidate.run(_identity, finish, stream)
        assert len(calls) == len(expected) and all(a is b for a, b in zip(calls, expected))
        reference = tuple(map(classify, stream))
        assert type(result) is tuple and len(result) == len(reference)
        assert all(type(a) is type(b) and a == b for a, b in zip(result, reference))
        _check(stream.__getitem__, classify, tuple(range(len(stream))))

    token = _Opaque()
    reply = candidate.run(lambda x: x % 2, lambda x: token, tuple(range(1024)))
    assert len(reply) == 1024 and all(type(x) is _Opaque for x in reply)


def _failure(error_type, at_finish, items, bad):
    events = []
    error = error_type("conversion failed")

    def prepare(x):
        events.append(("prepare", x))
        if not at_finish and x == bad:
            raise error
        return x

    def finish(x):
        events.append(("finish", x))
        if at_finish and x == bad:
            raise error
        return x

    try:
        candidate.run(prepare, finish, items)
    except Exception as exc:
        if error_type is StopIteration:
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("callback failure was swallowed")
    expected = []
    for x in dict.fromkeys(items):
        expected.append(("prepare", x))
        if not at_finish and x == bad:
            break
        expected.append(("finish", x))
        if x == bad:
            break
    assert events == expected


def _errors():
    for error in (KeyError, ValueError, StopIteration):
        for final in (True, False):
            _failure(error, final, (1, 2, 3), 2)
            _failure(error, final, (1,) * 16 + tuple(range(2, 50)), 2)
            for bad in (0, 7, 8, 103, 104, 150, 399):
                _failure(error, final, tuple(range(400)), bad)


def main():
    def aisle(ticket):
        return ticket.split("/", 1)[0].strip().lower()

    def sign(name):
        return "Collect at " + name.title()

    orders = (" RED /4", "blue/6", "Red/8")
    assert candidate.run(aisle, sign, orders) == (
        "Collect at Red", "Collect at Blue", "Collect at Red")
    _check(aisle, sign, ())
    _check(aisle, sign, orders[:1])
    _check(aisle, sign, orders * 600)
    tickets = tuple(("red" if i % 2 else "blue") + "/" + str(i) for i in range(9000))
    finished = []

    def observed(name):
        finished.append(name)
        return sign(name)

    result = candidate.run(aisle, observed, tickets)
    assert result == ("Collect at Blue", "Collect at Red") * 4500
    assert finished == ["blue", "red"]
    _check(aisle, str.upper, tickets)

    assert hash(-1) == hash(-2)
    _check(_identity, lambda x: x * 17, (-1, -2) * 1024)
    _check(lambda i: -1 - i % 2, _identity, tuple(range(200)))
    distinct = tuple(range(12000))
    _check(lambda i: i * 5, lambda x: x - 11, distinct)
    _check(lambda i: i // 2, lambda x: str(x), distinct)
    _check(_identity, lambda x: x + 1, tuple(i // 2 for i in distinct))
    _check(lambda x: None if x % 2 else False, _identity, distinct[:180])
    _check(lambda x: x if x < 2500 else x % 4, str, distinct)
    # The prepared key 1 has a different meaning from the former raw key 1.
    switched = (1,) * 8 + tuple(range(2, 900))
    _check(lambda x: -1 if x == 1 else 1, lambda x: 10 * x, switched)
    _check(lambda x: x + 3, _identity, switched)
    _mixed()
    _errors()
    print("Passed ordered composition, type isolation and exception checks.")


if __name__ == "__main__":
    main()
