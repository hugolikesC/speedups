"""Differential and failure-order checks for staged mapping."""

import candidate


def identity(x):
    return x


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for a, b in zip(actual, expected):
        assert type(a) is type(b)
        if a is not b:
            assert a == b


def hand():
    # A carton holds 12 programs. Different stands request equal quantities.
    rows = (b"A/17", b"B/12", b"C/17", b"D/0", b"E/25")

    def copies(row):
        return int(row.split(b"/")[1])

    def cartons(n):
        return (n + 11) // 12

    assert candidate.run(copies, cartons, rows) == (2, 1, 2, 0, 3)
    assert candidate.run(copies, cartons, ()) == ()
    assert candidate.run(copies, cartons, rows[:1]) == (2,)
    check(copies, cartons, rows * 233)


def traffic():
    rows = tuple(range(10007))
    check(lambda i: i - 5000, lambda n: n * n, rows)
    check(identity, lambda x: x + 3, (-1, -2) * 1025)
    check(identity, lambda x: x + 3, (4**200, 1, -4**200) * 800)
    check(str, str.upper, rows)
    check(lambda x: str(x % 53).encode("ascii"), bytes.lower, rows)

    # Exercise both tables across many groups with a mix of runs and new keys.
    changing = tuple(0 if i % 2 == 0 else i for i in rows)
    check(identity, lambda v: (v, v * 2), changing)
    check(changing.__getitem__, lambda v: v + 1, rows)

    # Reuse can start late even though every raw input is distinct.
    starts, ends = [], []

    def narrow(i):
        starts.append(i)
        return i if i < 1100 or i >= 7200 else i % 5 - 5

    def format_value(value):
        ends.append(value)
        return (None, False, 0, b"a", "a")[value % 5]

    result = candidate.run(narrow, format_value, rows)
    assert tuple(starts) == rows
    assert len(ends) < len(starts)
    wanted = (None, False, 0, b"a", "a")
    for i, value in enumerate(result):
        assert type(value) is type(wanted[i % 5]) and value == wanted[i % 5]
    starts.clear()
    ends.clear()
    assert candidate.run(narrow, format_value, rows) == result
    assert starts and ends


def forbidden(*args):
    raise AssertionError("the mapper touched an opaque object")


class Meta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Hostile(metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden
    __str__ = __bytes__ = __repr__ = __bool__ = forbidden


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class Blob(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


class OpaqueCallback:
    __getattribute__ = forbidden

    def __call__(self, x):
        return x


def mixed():
    odd = (Hostile(), Unhashable(), Number(1), Text("a"), Blob(b"a"),
           1, True, 1.0, False, 0, -0.0, "a", b"a", None, (Hostile(),))
    for prefix in ((1,), ("a",), (b"a",), (Hostile(),)):
        rows = prefix * 8 + odd * 62
        check(identity, identity, rows)
        check(rows.__getitem__, identity, tuple(range(len(rows))))
    markers = tuple(Hostile() for _ in range(3))
    check(lambda i: i % 3, markers.__getitem__, tuple(range(1210)))
    check(OpaqueCallback(), OpaqueCallback(), odd * 19)
    check(identity, float.hex, (0.0, -0.0) * 40)

    # Neither stage may reuse unsupported keys, even if the same object recurs.
    opaque = (Number(1), Text("a"), Blob(b"a"), True, 0.0, Unhashable()) * 64
    seen = []

    def before(x):
        seen.append(0)
        return x

    def after(x):
        seen.append(1)
        return x

    result = candidate.run(before, after, opaque)
    assert seen == [0, 1] * len(opaque)
    assert all(x is y for x, y in zip(opaque, result))


def failures():
    # All four routes fail on the first occurrence of a particular value.
    # No callback may start on its successor.
    for route in ("short", "probe", "direct", "source", "stage"):
        bad = 3 if route in ("short", "probe") else 19
        rows = tuple(range(6 if route == "short" else 75))
        if route == "source":
            rows = (0,) * 8 + rows[8:]
        for site in ("prepare", "finish"):
            for error in (KeyError("callback"), ValueError("callback"), StopIteration("stop")):
                log = []

                def prepare(x):
                    log.append(("prepare", x))
                    if x == bad and site == "prepare":
                        raise error
                    if x > bad:
                        raise AssertionError("premature prepare")
                    return 0 if route == "stage" and x < 8 else x

                def finish(y):
                    log.append(("finish", y))
                    if y == bad and site == "finish":
                        raise error
                    return y

                try:
                    candidate.run(prepare, finish, rows)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                else:
                    raise AssertionError("missing callback failure")
                assert log[-1] == (site, bad)
                if route in ("short", "probe", "direct"):
                    expected = [pair for x in range(bad)
                                for pair in (("prepare", x), ("finish", x))]
                    expected.append(("prepare", bad))
                    if site == "finish":
                        expected.append(("finish", bad))
                    assert log == expected


if __name__ == "__main__":
    hand()
    traffic()
    mixed()
    failures()
    print("All staged mapping checks passed.")
