"""Adversarial cases and comparisons with per-position evaluation."""

import candidate


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b)
        assert a == b


def simple():
    # Parcel codes share a collection bay in the hundreds digits.
    codes = (407, 409, 201, 410, 207, 101)
    events = []

    def bay(x):
        events.append(("bay", x))
        return x // 100

    def lane(x):
        events.append(("lane", x))
        return x * 10

    exact(candidate.run(bay, lane, codes), (40, 40, 20, 40, 20, 10))
    assert events == [("bay", 407), ("lane", 4), ("bay", 409), ("bay", 201),
                      ("lane", 2), ("bay", 410), ("bay", 207), ("bay", 101),
                      ("lane", 1)]
    exact(candidate.run(abs, str, ()), ())
    exact(candidate.run(abs, str, (-9,)), ("9",))
    keys = (0, -1, -2, (1 << 61) - 1, -((1 << 61) - 1), 1 << 141) * 80
    exact(candidate.run(int, lambda x: x + 1, keys), tuple(x + 1 for x in keys))
    exact(candidate.run(int, lambda x: -x, keys), tuple(-x for x in keys))


def traffic():
    rows = tuple(range(10003))
    palette = (None, False, 0, True, 1, "ok", b"ok")

    def changing(x):
        return x % 7 if 2000 <= x < 8000 else x

    def mixed(x):
        if x % 8 == 0:
            return "anchor"
        if x % 3 == 0:
            return x
        return str(x) if x % 3 == 1 else str(x).encode("ascii")

    def decorate(x):
        return palette[x % 7] if type(x) is int else x

    for transform in (int, lambda x: x % 7, changing, mixed):
        prepared, finished = [], []

        def prepare(x):
            prepared.append(x)
            return transform(x)

        def finish(x):
            finished.append(x)
            return decorate(x)

        answer = candidate.run(prepare, finish, rows)
        exact(answer, tuple(decorate(transform(x)) for x in rows))
        assert tuple(prepared) == rows
        if transform is int:
            assert tuple(finished) == rows
        else:
            assert len(finished) < len(rows)


def forbidden(*args):
    raise AssertionError("operation on an ineligible object")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=HostileType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = __repr__ = __getattribute__ = forbidden


class Number(int, metaclass=HostileType):
    __eq__ = __hash__ = __bool__ = __int__ = __repr__ = forbidden


class Text(str, metaclass=HostileType):
    __eq__ = __hash__ = __bool__ = __str__ = __repr__ = forbidden


class Binary(bytes, metaclass=HostileType):
    __eq__ = __hash__ = __bool__ = __bytes__ = __repr__ = forbidden


def hostile():
    values = (1, True, 1.0, Number(1), "same", b"same", Text("same"),
              Binary(b"same"), Opaque(), None, (Opaque(),), 0, False)
    calls = []

    def finish(x):
        kind = type(x)
        if kind is int or kind is str or kind is bytes:
            return x
        calls.append(1)
        return Opaque()

    got = candidate.run(lambda x: x, finish, values * 100)
    assert type(got) is tuple and len(got) == 1300
    assert len(calls) == 900
    for i, result in enumerate(got):
        original = values[i % len(values)]
        if i % len(values) in (0, 4, 5, 11):
            assert type(result) is type(original) and result == original
        else:
            assert type(result) is Opaque
    # Successful hits must not hash, convert or compare the cached answer.
    outputs = candidate.run(lambda x: 7, lambda x: Opaque(), (Opaque(),) * 80)
    assert all(type(value) is Opaque for value in outputs)
    # No eligible values, including throughout a direct span.
    calls.clear()
    outputs = candidate.run(lambda x: x, finish, (Opaque(), Number(0)) * 320)
    assert len(calls) == 640 and len(outputs) == 640
    assert all(type(value) is Opaque for value in outputs)


def errors():
    for n, bad in ((1, 0), (10, 3), (150, 64), (150, 91), (150, 132)):
        for stage in ("prepare", "finish"):
            for failure in (KeyError("missing"), ValueError("bad"), StopIteration()):
                trace = []

                def step(name, x):
                    trace.append((name, x))
                    if name == stage and x == bad:
                        raise failure
                    return x

                try:
                    candidate.run(lambda x: step("prepare", x),
                                  lambda x: step("finish", x), tuple(range(n)))
                except Exception as error:
                    if type(failure) is StopIteration:
                        assert type(error) is RuntimeError
                    else:
                        assert error is failure
                else:
                    raise AssertionError("callback error was lost")
                expected = [(s, x) for x in range(bad) for s in ("prepare", "finish")]
                expected.append(("prepare", bad))
                if stage == "finish":
                    expected.append(("finish", bad))
                assert trace == expected


if __name__ == "__main__":
    simple()
    traffic()
    hostile()
    errors()
    print("PASS")
