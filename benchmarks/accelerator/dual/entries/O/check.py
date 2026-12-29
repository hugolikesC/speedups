"""Check exact types, ordered evaluation, exceptional exits and reuse."""

from sys import hash_info

from candidate import run


def identity(x):
    return x


def compare(prepare, finish, items):
    wanted = tuple(finish(prepare(x)) for x in items)
    got = run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(wanted)
    for result, expected in zip(got, wanted):
        assert type(result) is type(expected) and result == expected


def examples():
    # Unique dispatch slips can have the same display name.
    slips = ("01/red_tile", "02/oak_box", "03/red_tile", "04/red_tile",
             "05/oak_box", "06/blue_mat", "07/red_tile", "08/blue_mat")
    wanted = ("Red Tile", "Oak Box", "Red Tile", "Red Tile",
              "Oak Box", "Blue Mat", "Red Tile", "Blue Mat")
    finished = []

    def name(code):
        finished.append(code)
        return code.replace("_", " ").title()

    assert run(lambda slip: slip.split("/")[1], name, slips) == wanted
    assert finished == ["red_tile", "oak_box", "blue_mat"]
    compare(identity, identity, ())
    compare(identity, abs, (-85,))

    numbers = tuple(range(12289))
    compare(lambda x: x * 7, lambda x: x - 4, numbers)
    calls = []

    def render(code):
        calls.append(code)
        return (None, False, 0, b"", "", (code,))[code % 6]

    compare(lambda i: i % 11, render, numbers)
    # The independent calculation above accounts for the first calls.
    assert calls[len(numbers):] == list(range(11))
    repeated = (8, 1, 8, -2, 7) * 1200
    compare(identity, abs, repeated + numbers)
    compare(identity, abs, numbers + repeated)
    assert run(identity, lambda x: 1, repeated) == (1,) * len(repeated)
    assert run(identity, lambda x: 2, repeated) == (2,) * len(repeated)


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = __repr__ = __getattribute__ = forbidden

    def __call__(self, x):
        return x


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = forbidden


class Text(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = forbidden


class Binary(bytes, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = forbidden


def mixed_checks():
    primitive = (1, True, 1.0, 1j, "x", b"x", 0, False, "", b"", None)
    compare(identity, identity, primitive * 45)
    hostile = (Opaque(), Number(1), Text("x"), Binary(b"x"))
    keys = (1, "x", b"x") + hostile + (True, 1.0, None)
    items = keys * 40
    prepared, finished = [], []

    def prepare(x):
        prepared.append(x)
        return x

    def finish(x):
        if type(x) is not int and type(x) is not str and type(x) is not bytes:
            finished.append(x)
        return x

    result = run(prepare, finish, items)
    assert type(result) is tuple and len(result) == len(items) == len(prepared)
    assert all(x is y for x, y in zip(items, prepared))
    expected_direct = keys[3:] * 40
    assert len(finished) == len(expected_direct)
    assert all(x is y for x, y in zip(expected_direct, finished))
    for x, y in zip(items, result):
        assert type(y) is type(x)
        if type(x) is int or type(x) is str or type(x) is bytes:
            assert x == y
        else:
            assert x is y
    token = Opaque()
    assert all(x is token for x in run(token, lambda _: token, (5,) * 90))
    assert all(x is y for x, y in zip(hostile, run(token, token, hostile)))
    unsupported = hostile * 80
    direct = run(token, token, unsupported)
    assert len(direct) == len(unsupported)
    assert all(x is y for x, y in zip(direct, unsupported))

    modulus = hash_info.modulus
    collision = tuple((i - 7) * modulus for i in range(15))
    assert len(set(map(hash, collision))) == 1
    compare(identity, lambda x: -(x // modulus), collision * 40)
    # Pairs keep the lookup active through more than one table lifetime.
    varied = tuple((i, str(i), str(i).encode("ascii"))[i % 3] for i in range(8400))
    pairs = tuple(x for value in varied for x in (value, value))
    compare(identity, identity, pairs + pairs[:100])


def error_order(size, bad, stage, failure):
    events = []

    def prepare(x):
        events.append(("prepare", x))
        if x == bad and stage == "prepare":
            raise failure
        return x

    def finish(x):
        events.append(("finish", x))
        if x == bad and stage == "finish":
            raise failure
        return x + 1

    try:
        run(prepare, finish, tuple(range(size)))
    except Exception as caught:
        if type(failure) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is failure
    else:
        raise AssertionError("lost callback failure")

    expected = [(name, x) for x in range(bad) for name in ("prepare", "finish")]
    expected.append(("prepare", bad))
    if stage == "finish":
        expected.append(("finish", bad))
    assert events == expected


if __name__ == "__main__":
    examples()
    mixed_checks()
    for size, bad in ((1, 0), (7, 6), (22, 4), (70, 16), (70, 47), (70, 48), (300, 299)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration("early"), KeyError("computed"), ValueError("bad")):
                error_order(size, bad, stage, error)
    print("Ordered calls, typed reuse, mixed inputs and exceptions passed.")
