"""Independent value and callback-order checks for the two-stage map."""

from sys import hash_info

from candidate import run


def _check(prepare, finish, items):
    want = tuple(finish(prepare(x)) for x in items)
    got = run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(items)
    for actual, expected in zip(got, want):
        assert type(actual) is type(expected) and actual == expected


def _shelves():
    # Each entry requests space for a number of display cards, twelve per rail.
    def quantity(ticket):
        return int(ticket.split("/")[1])

    def rails(cards):
        return (cards + 11) // 12

    sample = ("A/13", "B/12", "C/13", "D/0")
    assert run(quantity, rails, ()) == ()
    assert run(quantity, rails, ("A/13",)) == (2,)
    assert run(quantity, rails, sample) == (2, 1, 2, 0)
    rows = tuple(f"rack{i}/{i % 3 + 11}" for i in range(1200))
    calls = []

    def observe(cards):
        calls.append(cards)
        return rails(cards)

    assert run(quantity, observe, rows) == (1, 1, 2) * 400
    assert 0 < len(calls) < len(rows)
    assert run(quantity, lambda count: -count, rows) == (-11, -12, -13) * 400


def _traffic():
    unique = tuple(range(15400))
    _check(lambda x: x + 2**139, lambda y: -y, unique)
    _check(lambda x: x // 3, lambda y: str(y), unique)
    _check(str, lambda s: s.encode("ascii"), tuple(x // 3 for x in unique))
    _check(lambda x: x % 5 if x < 3000 else x, lambda x: x + 11, unique)

    calls = []

    def observe(y):
        calls.append(y)
        return y * 7

    values = run(lambda x: x if x < 6000 else x % 3, observe, unique)
    assert values == tuple((x if x < 6000 else x % 3) * 7 for x in unique)
    assert len(calls) < len(unique)

    p = hash_info.modulus
    collisions = (-1, -2, p, 0, -p, 2 * p, 3 * p)
    _check(lambda x: x * p, lambda y: y // p, collisions * 100)
    _check(lambda x: collisions[x % 7], lambda y: str(y), tuple(range(1500)))
    mixed = (1, True, 1.0, "1", b"1", 0, False, None, (), "a", b"a") * 99
    _check(lambda x: x, lambda y: y, mixed)
    _check(lambda i: mixed[i], lambda y: y, tuple(range(len(mixed))))


def _partitions():
    # Multiple types grow together through the combined capacity of a stage.
    keys = tuple(key for i in range(1600) for key in (i, str(i), str(i).encode("ascii")))
    repeated = tuple(key for key in keys for _ in range(4))
    sources = []

    def record(x):
        sources.append(x)
        return x

    actual = run(record, lambda x: x, repeated)
    assert len(sources) < len(repeated) and len(actual) == len(repeated)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, repeated))
    _check(lambda i: repeated[i], lambda y: y, tuple(range(len(repeated))))
    values = (None, False, 0, b"", "")
    _check(lambda x: x % 5, lambda v: values[v], tuple(range(1200)))


def _forbidden(*args):
    raise AssertionError("access to unsupported key")


class _Meta(type):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Opaque(metaclass=_Meta):
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __bool__ = __str__ = _forbidden


class _Integer(int):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = _forbidden


class _Text(str):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = _forbidden


class _Bytes(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = _forbidden


def _opaque():
    opaque = _Opaque()
    items = (opaque, _Integer(8), _Text("8"), _Bytes(b"8"), (opaque,), True, 1.0) * 200
    trace = []

    def prepare(x):
        trace.append("prepare")
        return x

    def finish(y):
        trace.append("finish")
        return y

    output = run(prepare, finish, items)
    assert trace == ["prepare", "finish"] * len(items)
    assert type(output) is tuple and len(output) == len(items)
    assert all(type(x) is type(y) for x, y in zip(items, output))

    # A final answer itself can be unhashable and hostile to inspection.
    answers = run(lambda x: x % 2, lambda y: opaque, tuple(range(1000)))
    assert len(answers) == 1000 and all(type(a) is _Opaque for a in answers)


def _failure(n, where, second, error, repeated=False):
    trace = []

    def prepare(x):
        trace.append(("p", x))
        if x == where and not second:
            raise error("prepare")
        return -1 if repeated and x < where else x

    def finish(v):
        trace.append(("f", v))
        if v == where and second:
            raise error("finish")
        return None

    try:
        run(prepare, finish, tuple(range(n)))
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
    else:
        raise AssertionError("callback failure was lost")
    if not repeated:
        prior = [(op, i) for i in range(where) for op in ("p", "f")]
        assert trace == prior + [("p", where)] + ([("f", where)] if second else [])
    else:
        assert trace[-1] == ("f" if second else "p", where)
        assert [i for op, i in trace if op == "p"] == list(range(where + 1))


def main():
    _shelves()
    _traffic()
    _partitions()
    _opaque()
    for error in (KeyError, StopIteration, ValueError):
        for second in (False, True):
            for n, index in ((1, 0), (64, 15), (512, 90), (512, 511)):
                _failure(n, index, second, error)
            _failure(1024, 300, second, error, repeated=True)


if __name__ == "__main__":
    main()
