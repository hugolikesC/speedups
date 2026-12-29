"""Deterministic correctness and evaluation-order checks."""

from sys import hash_info

from candidate import run


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for value, wanted in zip(actual, expected):
        assert type(value) is type(wanted) and value == wanted


def identity(value):
    return value


def forbidden(*args):
    raise AssertionError("unexpected call or operation")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden
    __str__ = __repr__ = __bool__ = __int__ = __bytes__ = forbidden


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = forbidden


class Binary(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = forbidden


def examples():
    # Round preview widths to whole columns of 64 pixels.
    def columns(width):
        return (width + 63) // 64

    def label(count):
        return f"{count * 64}px"

    same(run(forbidden, forbidden, ()), ())
    same(run(columns, label, (129,)), ("192px",))
    widths = (63, 64, 65, 100, 192, 1)
    same(run(columns, label, widths * 64),
         ("64px", "64px", "128px", "128px", "192px", "64px") * 64)


def check_streams():
    unique = tuple(range(12013))
    same(run(identity, abs, unique), unique)
    same(run(bytes.lower, bytes.upper, (b"Ab", b"ab", b"X") * 5000),
         (b"AB", b"AB", b"X") * 5000)

    # Unique records with exactly four reusable values, including falsey results.
    answers = (None, False, 0, b"")
    calls = []

    def resolve(key):
        calls.append(key)
        return answers[key]

    for _ in range(2):
        calls.clear()
        same(run(lambda x: x % 4, resolve, unique), tuple(answers[x % 4] for x in unique))
        assert calls == [0, 1, 2, 3]

    cycle = ("blue", "green", "red") * 5000
    for stream in (unique + cycle, cycle + unique):
        seen = []

        def record(item):
            seen.append(item)
            return item

        same(run(identity, record, stream), stream)
        assert len(seen) < len(stream)

    # A header of unique keys can hide a repeated body in each group of records.
    def header_or_body(i):
        return i if i % 64 < 16 else -1

    body_calls = []

    def track_body(value):
        if value == -1:
            body_calls.append(value)
        return value

    grouped = tuple(map(header_or_body, unique))
    same(run(header_or_body, track_body, unique), grouped)
    assert len(body_calls) < grouped.count(-1)

    # Enough repeated pairs to exhaust the combined tables several times.
    population = tuple(v for i in range(4100) for v in (i, str(i), str(i).encode()))
    pairs = tuple(x for value in population for x in (value, value))
    same(run(identity, identity, pairs), pairs)
    p = hash_info.modulus
    collisions = (0, p, -p, 2 * p, -1, -2, 2**500 + 3) * 100
    same(run(identity, lambda x: x + 17, collisions), tuple(v + 17 for v in collisions))


def check_mixed():
    others = (True, False, 0.0, 1.0, None, Number(1), Text("a"), Binary(b"a"),
              Opaque(), Unhashable(), (Unhashable(),))
    inputs = ((0, 1, b"a", "a", 1, 0, "a", b"a") + others) * 200
    unsupported_calls = []

    def resolve(key):
        kind = type(key)
        if kind is not int and kind is not str and kind is not bytes:
            unsupported_calls.append(key)
        return key

    actual = run(identity, resolve, inputs)
    assert type(actual) is tuple and len(actual) == len(inputs)
    for got, wanted in zip(actual, inputs):
        assert type(got) is type(wanted)
        if type(wanted) is int or type(wanted) is str or type(wanted) is bytes:
            assert got == wanted
        else:
            assert got is wanted
    expected = others * 200
    assert len(unsupported_calls) == len(expected)
    assert all(x is y for x, y in zip(unsupported_calls, expected))

    # Ineligible raw inputs can still share a primitive intermediate.
    token = Unhashable()
    output = run(lambda x: "one", lambda key: token, others * 100)
    assert len(output) == len(others) * 100 and all(x is token for x in output)


def check_error(stage, problem, size, fail_at, repeated=False):
    trace = []
    error = problem("callback")

    def prepare(x):
        trace.append(("p", x))
        if x == fail_at and stage == "p":
            raise error
        return 0 if repeated and x < fail_at else x

    def finish(x):
        trace.append(("f", x))
        if x == fail_at and stage == "f":
            raise error
        return x

    try:
        run(prepare, finish, tuple(range(size)))
    except Exception as exc:
        if problem is StopIteration:
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("a callback exception was lost")
    expected = []
    for x in range(fail_at):
        expected.append(("p", x))
        if not repeated or x == 0:
            expected.append(("f", x))
    expected.append(("p", fail_at))
    if stage == "f":
        expected.append(("f", fail_at))
    assert trace == expected


def main():
    examples()
    check_streams()
    check_mixed()
    for stage in ("p", "f"):
        for problem in (StopIteration, KeyError, ValueError):
            for size, pos in ((1, 0), (5, 3), (64, 15), (128, 16),
                              (129, 62), (129, 63), (129, 64), (400, 399)):
                check_error(stage, problem, size, pos)
            check_error(stage, problem, 2000, 1033, repeated=True)
    print("Ordered map checks passed")


if __name__ == "__main__":
    main()
