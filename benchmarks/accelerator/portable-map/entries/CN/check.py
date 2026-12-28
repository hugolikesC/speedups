"""Deterministic checks for ordered reconstruction and direct fallback."""

import candidate


def forbidden(*args):
    raise AssertionError("key operation on a direct input")


class HostileType(type):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for a, b in zip(got, expected):
        assert type(a) is type(b) and a == b


def check(function, items):
    expected = tuple(function(x) for x in items)
    exact(candidate.run(function, items), expected)


def check_direct(items):
    calls = []

    def record(x):
        calls.append(x)
        return False

    exact(candidate.run(record, items), (False,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def check_order():
    first = tuple(range(2048))
    rows = first + first[::-1] + first + (3, 3000, 3, 4) * 512 + (3,)
    calls = []

    def record(x):
        calls.append(x)
        return (None, False, 0, "shelf")[x % 4]

    expected = tuple((None, False, 0, "shelf")[x % 4] for x in rows)
    for _ in range(2):
        calls.clear()
        exact(candidate.run(record, rows), expected)
        assert calls == list(first) + [3000]


def check_errors():
    for rows in ((2, 3, 4), (3,) * 20, (2, 3, 2, 4) * 20, tuple(range(48)),
                 (2,) * 2048 + (2, 3, 4, 2) * 1024):
        for error in (StopIteration, ValueError, KeyError):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 3:
                    raise error("bad item")
                return None

            try:
                candidate.run(fail, rows)
            except Exception as exc:
                assert type(exc) is (RuntimeError if error is StopIteration else error)
                assert calls[-1] == 3 and calls.count(3) == 1
            else:
                raise AssertionError("callback exception was swallowed")


def main():
    exact(candidate.run(lambda n: n // 12, (24, 7, 36, 24)), (2, 0, 3, 2))
    check(abs, ())
    check(abs, (-10,))
    check(abs, (-8,) * 9000)
    check(abs, tuple(range(4096)))
    check(abs, tuple(range(4097)))
    check(abs, ((1 << 217), -1, -2, -(1 << 300), 0) * 600)
    check(str.upper, ("sage", "ink", "sage", "clay") * 2531)
    check(bytes.upper, (b"fold", b"stack", b"", b"fold") * 2400)
    changing = tuple(range(5130)) + (6, 2, 9, 0) * 1510
    check(lambda x: x // 12, changing)
    check(lambda x: x // 12, changing[::-1])
    check_order()

    for items in ((True, False) * 24, (1.0, -0.0, 2.25) * 8,
                  (Hostile(),) * 40, (SpecialInt(9),) * 18,
                  ({"a": 5}, {}, []) * 7, (1, 1.0, True, "1", b"1") * 12):
        check_direct(items)
    for tail in (True, 1.0, "1", b"1", {}, Hostile(), SpecialInt(1)):
        check_direct((1,) * 8200 + (tail,))
    check_direct((b"a",) * 33 + ("a",))
    check_errors()
    print("PASS ordered map, block transitions, exact types, hostile inputs and errors")


if __name__ == "__main__":
    main()
