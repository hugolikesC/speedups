"""Differential checks for ordered reuse and the exact-type boundary."""

import candidate


def shade(x):
    if x < 0:
        return None
    if not x:
        return False
    return x - 1


def compare(function, items):
    expected = tuple(map(function, items))
    calls = []

    def record(x):
        calls.append(x)
        return function(x)

    actual = candidate.run(record, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    # These checks apply only to homogeneous ordinary keys.
    remaining = iter(items)
    for called in calls:
        assert any(x == called for x in remaining)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return actual


def forbidden(*args):
    raise AssertionError("unexpected operation on a key or its type")


class Guard(type):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Opaque(metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = forbidden


class Label(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def require_direct(items):
    calls = []

    def record(value):
        calls.append(value)
        return False

    answer = candidate.run(record, items)
    assert type(answer) is tuple and len(answer) == len(items)
    assert all(v is False for v in answer)
    assert len(calls) == len(items)
    assert all(received is sent for received, sent in zip(calls, items))


def errors(items):
    for problem in (StopIteration(), KeyError("unknown"), ValueError("bad value")):
        calls = []

        def reject(x):
            calls.append(x)
            if x == -7:
                raise problem
            return x

        try:
            candidate.run(reject, items)
        except Exception as error:
            if isinstance(problem, StopIteration):
                assert type(error) is RuntimeError
            else:
                assert error is problem
            assert calls[-1] == -7 and calls.count(-7) == 1
        else:
            raise AssertionError("an error was lost")


def main():
    assert compare(shade, ()) == ()
    assert compare(shade, (3, -1, 0, 1, 3)) == (2, None, False, 0, 2)
    compare(shade, (-1, -2, 0, 1, 1 << 270, -(1 << 270)) * 90)
    compare(shade, tuple(range(9000)))
    compare(shade, (0,) * 4097)
    sparse = tuple(range(4096))
    dense = (-2, -1, 0, 1) * 1024
    compare(shade, sparse + dense + dense[::-1] + sparse + dense[:311])
    compare(shade, dense + dense[:-1] + (17,) + sparse)
    compare(shade, dense + dense[:256] + (4, 9) * 1920 + (23,) * 4096)
    compare(shade, (1,) * 4096 + (7,) * 4096 + dense)
    compare(shade, sparse[:-1] + (0,))

    words = ("tile", "line", "café", "", "".join(("ti", "le"))) * 110
    saved = compare(str.upper, words)
    compare(str.lower, words)
    assert saved == tuple(map(str.upper, words))
    compare(bytes.upper, (b"ink", b"", b"\xff", b"INK") * 2100)

    for x in (True, 0.5, {}, [], Opaque(), Label("tile")):
        require_direct((x,) * 99)
        require_direct((1,) * 8200 + (x,))
    require_direct(("tile",) * 4100 + (b"tile",))
    require_direct((0, False, 0.0, -0.0) * 30)
    require_direct((b"a",) * 80 + (Opaque(), b"a"))

    errors((0, -7, 1))
    errors((0, 1) * 64 + (-7, True))
    errors(sparse + (-7,))
    errors((1, 2) * 80 + (-7,))
    errors(dense + dense[:-1] + (-7,))
    errors(sparse[:10] + (-7,) + sparse[11:] + dense)


if __name__ == "__main__":
    main()
