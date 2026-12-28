"""Deterministic tests of ordered evaluation, reuse and error handling."""

import candidate


def forbidden(*args):
    raise AssertionError("lookup or comparison of an unsupported value")


class StrictType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Strict(metaclass=StrictType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SubInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SubBytes(bytes):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SubText(str):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def exact(got, wanted):
    assert type(got) is tuple and len(got) == len(wanted)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, wanted))


def no_lookup(items):
    visits = []

    def visit(x):
        visits.append(x)
        return False if type(x) is bool else None

    expected = tuple(False if type(x) is bool else None for x in items)
    exact(candidate.run(visit, items), expected)
    assert len(visits) == len(items)
    assert all(a is b for a, b in zip(visits, items))


def project(x):
    if x == 0:
        return None
    if x == 1:
        return False
    if x == 2:
        return 0
    return x * 7 - 3


def shared(items):
    visits = []

    def record(x):
        visits.append(x)
        return project(x)

    exact(candidate.run(record, items), tuple(map(project, items)))
    assert len(visits) <= len(items)
    assert tuple(dict.fromkeys(visits)) == tuple(dict.fromkeys(items))
    return visits


def check_failure(items, bad, exception):
    visits = []

    def fail(x):
        visits.append(x)
        if x == bad:
            raise exception("deliberate failure")
        return x

    expected = RuntimeError if exception is StopIteration else exception
    try:
        candidate.run(fail, items)
    except expected:
        assert visits[-1] == bad and visits.count(bad) == 1
    else:
        raise AssertionError("callback failure was lost")


def main():
    exact(candidate.run(project, ()), ())
    exact(candidate.run(project, (0,)), (None,))
    exact(candidate.run(project, (2, 1)), (0, False))
    exact(candidate.run(project, (1, 0, -1, 2)), (False, None, -10, 0))

    for x in (True, 1.0, {}, [], Strict(), SubInt(0), SubText("x"), SubBytes(b"x")):
        no_lookup((x,) * 48)
    no_lookup((1, True, 1.0, "1", b"1", {}, Strict()) * 41)
    no_lookup((1,) * 8192 + (True,))
    no_lookup((b"p" * 1024,) * 2049 + (SubBytes(b"p" * 1024),))
    no_lookup(("s" * 4096,) * 800 + (Strict(),))
    no_lookup((Strict(), Strict()))

    for items in ((b"a", b"b", b"a") * 1024, ("ring", "arc", "ring") * 31):
        exact(candidate.run(len, items), tuple(map(len, items)))
        exact(candidate.run(lambda x: x + x, items), tuple(x + x for x in items))

    # The negative integers -1 and -2 collide under Python integer hashing.
    repeated = (0, 1, 2, -1, -2, 1 << 201, 0, -2) * 256
    assert shared(repeated) == [0, 1, 2, -1, -2, 1 << 201]
    assert shared(repeated) == [0, 1, 2, -1, -2, 1 << 201]
    assert shared((5,) * 9000) == [5]
    different = tuple(range(5000, 11000))
    shared(different + repeated + repeated[::-1] + (0,))
    shared(repeated + repeated[::-1] + different)
    shared(repeated + (0, 6, 1, 7) * 512 + (1, 7, 0, 6) * 512)
    shared((17,) + tuple(range(40)) + (17,))
    shared((18,) + (19, 20) * 500 + (21,))
    shared(tuple(range(2048)) + (-2,) * 2048 + tuple(range(2049)))

    for error in (StopIteration, KeyError, ValueError):
        check_failure((5,), 5, error)
        check_failure((0, 5), 5, error)
        check_failure((4, 5, 6, 7), 5, error)
        check_failure((5,) * 256, 5, error)
        check_failure(tuple(range(5000)), 2047, error)
        check_failure((2, 5, 3) * 80, 5, error)
        check_failure(repeated + (0, 5, 2, 3) * 512, 5, error)


if __name__ == "__main__":
    main()
