"""Direct comparisons and error-order checks for a two-stage map."""

from candidate import run


def _identity(x):
    return x


def _compare(prepare, finish, items):
    want = tuple(finish(prepare(x)) for x in items)
    got = run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, want))


def _examples():
    def material(line):
        return line.partition(b",")[0]

    def heading(token):
        return token.decode("ascii").title() + " shelf"

    rows = (b"ink,I54", b"clay,C42", b"ink,I55")
    expected = ("Ink shelf", "Clay shelf", "Ink shelf")
    assert run(material, heading, ()) == ()
    assert run(material, heading, rows[:1]) == expected[:1]
    assert run(material, heading, rows) == expected

    # Distinct stock tags can have identical materials.
    stock = tuple((b"ink" if i % 3 != 1 else b"clay") + b",%d" % i for i in range(1500))
    finished = []

    def recorded(token):
        finished.append(token)
        return heading(token)

    assert run(material, recorded, stock) == expected * 500
    assert finished == [b"ink", b"clay"]
    assert run(material, bytes.upper, stock) == (b"INK", b"CLAY", b"INK") * 500


def _forbidden(*args):
    raise AssertionError("observed an opaque value")


class _Meta(type):
    __eq__ = __hash__ = _forbidden


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __lt__ = __bool__ = __repr__ = _forbidden


class _Number(int):
    __hash__ = __eq__ = __int__ = __index__ = __bool__ = _forbidden


class _Text(str):
    __hash__ = __eq__ = __len__ = __str__ = _forbidden


class _Data(bytes):
    __hash__ = __eq__ = __len__ = __bytes__ = _forbidden


def _mixed():
    values = (1, True, 1.0, b"tile", "tile", _Number(1), _Text("tile"),
              _Data(b"tile"), _Opaque(), None)
    kinds = tuple(type(x) for x in values)

    def tag(x):
        for i, cls in enumerate(kinds):
            if type(x) is cls:
                return i
        raise AssertionError("unknown test type")

    for start in (0, 3, 4, 8):
        mixed = (values[start:] + values[:start]) * 80
        _compare(_identity, tag, mixed)
        _compare(tag, lambda i: (i, str(i)), mixed)
    _compare(_identity, tag, (_Opaque(),) * 500)
    result = run(lambda i: i % len(values), values.__getitem__, tuple(range(500)))
    assert type(result) is tuple and len(result) == 500
    assert all(type(x) is kinds[i % len(kinds)] for i, x in enumerate(result))


def _streams():
    # The two negative integer keys collide in CPython.
    assert hash(-1) == hash(-2)
    answers = {-1: False, -2: 0, 1 << 185: None, 9: (), 0: b""}
    _compare(_identity, answers.__getitem__, tuple(answers) * 200)
    _compare(_identity, str.upper, ("ceramic",) * 8193)
    many = tuple(range(11000))
    _compare(lambda x: x * 5 + 1, lambda x: -x, many)
    _compare(lambda x: x if x % 97 else 1, lambda x: x // 3, many)
    _compare(lambda x: x // 2, lambda x: x + 4, many)
    _compare(lambda x: x if x < 5500 else x % 5, str, many)
    _compare(lambda x: x % 5 if x < 5500 else x, str, many)
    for n in (1, 2, 16, 31, 32, 33, 36, 63, 64, 127, 255, 256, 257, 511):
        _compare(lambda x: ("oak", "elm", "ash")[x % 3], str.upper, many[:n])


def _fault(n, position, in_prepare, error, warm):
    events = []

    def prepare(i):
        events.append(("p", i))
        if in_prepare and i == position:
            raise error("stage fault")
        return -1 if warm and i < position else i

    def finish(key):
        events.append(("f", key))
        if not in_prepare and key == position:
            raise error("stage fault")
        return key

    try:
        run(prepare, finish, tuple(range(n)))
    except Exception as raised:
        if error is StopIteration:
            assert type(raised) is RuntimeError
        else:
            assert type(raised) is error and raised.args == ("stage fault",)
    else:
        raise AssertionError("callback exception was lost")

    wanted = []
    for i in range(position):
        wanted.append(("p", i))
        if not warm or i == 0:
            wanted.append(("f", -1 if warm else i))
    wanted.append(("p", position))
    if not in_prepare:
        wanted.append(("f", position))
    assert events == wanted


def _errors():
    # Cover the initial checks, direct gaps, second window and direct tail.
    for error in (StopIteration, KeyError, ValueError):
        for first in (True, False):
            for n, position in ((1, 0), (32, 31), (33, 1), (80, 30), (400, 19),
                                (400, 20), (400, 199), (400, 200), (400, 202),
                                (400, 220), (400, 399)):
                _fault(n, position, first, error, False)
            _fault(400, 327, first, error, True)
    # A failing direct segment must never resume at the next boundary.
    _fault(10000, 4195, False, StopIteration, False)
    _fault(10000, 4196, True, StopIteration, False)
    _fault(10000, 4999, False, KeyError, False)

    def opaque_failure(value):
        if type(value) is _Opaque:
            raise StopIteration("opaque")
        return value

    try:
        run(_identity, opaque_failure, (1, _Opaque()) * 90)
    except RuntimeError:
        pass
    else:
        raise AssertionError("lost opaque callback failure")


if __name__ == "__main__":
    _examples()
    _mixed()
    _streams()
    _errors()
    print("PASS exact results, ordered errors, typed reuse and opaque values")
