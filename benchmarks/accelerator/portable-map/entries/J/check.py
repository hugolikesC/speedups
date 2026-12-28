"""Deterministic checks for ordered mapping, safe reuse and errors."""

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check_map(function, items):
    same(candidate.run(function, items), tuple(map(function, items)))


def paint(x):
    if x == 0:
        return None
    if x == 1:
        return False
    if x == 2:
        return 0
    return ("shade", x * 3)


def forbidden(*args):
    raise AssertionError("unexpected input operation")


class StrictType(type):
    __eq__ = __hash__ = forbidden


class Token(metaclass=StrictType):
    __hash__ = __eq__ = __lt__ = __bool__ = forbidden


class Code(int, metaclass=StrictType):
    __hash__ = __eq__ = __lt__ = forbidden


def require_direct(items):
    # Observe call order without comparing, hashing or sorting the keys.
    calls = []

    def visit(value):
        calls.append(value)
        return False

    same(candidate.run(visit, items), (False,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def check_errors():
    for items in ((1, 7, 2), (1, 7, 2) * 192, (7,) * 800,
                  tuple(range(100, 612)) + (100, 101, 7) * 60):
        for error in (StopIteration(), KeyError(7), ValueError(7)):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 7:
                    raise error
                return x

            try:
                candidate.run(fail, items)
            except Exception as exc:
                if type(error) is StopIteration:
                    assert type(exc) is RuntimeError
                else:
                    assert exc is error
                assert calls[-1] == 7
            else:
                raise AssertionError("callback error was lost")


def check():
    same(candidate.run(paint, ()), ())
    same(candidate.run(paint, (2, 0, 1, -2)), (0, None, False, ("shade", -6)))
    palette = (0, 1, 2, -1, -2, 1 << 201, 17) * 900
    fresh = tuple(range(5000))
    check_map(paint, fresh + palette)
    check_map(paint, palette + fresh + palette[::-1])
    check_map(str.upper, ("paper", "mauve", "café", "lime") * 800)
    check_map(bytes.lower, (b"BOX", b"Ink", b"", b"fold") * 160)
    check_map(paint, (7,) * 800 + (8,) + (7,) * 600)

    # More than 4096 distinct keys in blocks with two continuing colors.
    crowded = tuple(x for i in range(15)
                    for x in tuple(range(2 + i * 384, 386 + i * 384)) + (0, 1) * 64)
    check_map(paint, crowded + crowded[:512])

    calls = []

    def observe(x):
        calls.append(x)
        return paint(x)

    block = tuple(range(512))
    job = block * 2 + block[::-1] * 2
    for _ in range(2):
        same(candidate.run(observe, job), tuple(map(paint, job)))
        assert calls == list(block)
        calls.clear()
    same(candidate.run(observe, palette), tuple(map(paint, palette)))
    assert calls == [0, 1, 2, -1, -2, 1 << 201, 17]

    for other in ((True, False) * 40, (1.0, -0.0) * 32, (0, True, 1) * 80,
                  ({"tray": 2},) * 80, (Token(),) * 64, (Code(1),) * 80,
                  (1,) * 9000 + (Code(1),), (b"tab",) * 810 + ("tab",),
                  ("a", "b") * 300 + (Token(),)):
        require_direct(other)
    check_errors()


if __name__ == "__main__":
    check()
