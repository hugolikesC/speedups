"""Check ordered evaluation, cache boundaries and exact value handling."""

from candidate import run


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for result, reference in zip(actual, expected):
        assert type(result) is type(reference)
        assert result == reference


def label_sheet():
    # Each job is a distinct print run with a label width in millimetres.
    items = ("A/38", "B/65", "C/23", "D/38", "E/48", "F/23", "G/65", "H/38")

    def width(tag):
        return int(tag.partition("/")[2])

    def across(size):
        return (200 + 2) // (size + 2)

    same(run(width, across, ()), ())
    same(run(width, across, items[:1]), (5,))
    same(run(width, across, items), (5, 3, 8, 5, 4, 8, 3, 5))
    same(run(width, str, items), ("38", "65", "23", "38", "48", "23", "65", "38"))


def exercise(keys, convert):
    # The input indices are distinct even where their intermediate values agree.
    positions = tuple(range(len(keys)))
    prepared = []
    finished = []

    def prepare(i):
        assert i == len(prepared)
        prepared.append(i)
        return keys[i]

    def finish(key):
        finished.append((prepared[-1], key))
        return convert(key)

    expected = tuple(map(convert, keys))
    same(run(prepare, finish, positions), expected)
    assert len(prepared) == len(keys)
    previous = -1
    for i, key in finished:
        assert i > previous and key is keys[i]
        previous = i
    return [i for i, _ in finished]


def traffic():
    unique = tuple(range(9011))
    repeated = tuple(20000 + i % 7 for i in range(4097))

    def project(key):
        return 3 * key - 1

    assert exercise(unique, project) == list(unique)
    assert len(exercise(repeated, project)) < len(repeated)
    late = exercise(unique + repeated, project)
    assert late[:len(unique)] == list(unique)
    assert len(late) < len(unique) + len(repeated)
    exercise(repeated + unique + repeated, project)
    tail = unique + repeated[:123]
    assert len(exercise(tail, project)) < len(tail)
    # Adjacent pairs keep indexing active across more than one full table.
    exercise(tuple(i // 2 for i in range(20000)), project)
    exercise(tuple(str(i % 71) for i in range(3101)), str.upper)
    exercise((b"", b"hay", b"stack", b"hay") * 400, bytes.upper)
    assert hash(-1) == hash(-2)
    exercise((-1, -2, -(1 << 300), 1 << 300) * 800, project)
    outputs = (None, False, 0, b"", "", ())
    exercise(tuple(range(6)) * 150, outputs.__getitem__)
    same(run(abs, project, (-3, 3, -3, 3) * 8), (8,) * 32)


def forbidden(*args):
    raise AssertionError("unexpected user object operation")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Number(int, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __str__ = __repr__ = forbidden


class Octets(bytes, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __bytes__ = forbidden


class Token(metaclass=HostileType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __str__ = __repr__ = __getattribute__ = forbidden


def mixed():
    values = (b"a", "a", 1, True, False, 0, 1.0, -0.0, None, b"a", "a", 1)
    calls = exercise(values * 100, lambda x: x)
    visited = set(calls)
    for i, value in enumerate(values * 100):
        if type(value) is bool or type(value) is float or value is None:
            assert i in visited

    opaque = (Number(1), Text("a"), Octets(b"a"), Token()) * 60
    prepared, finished = [], []

    def first(x):
        prepared.append(x)
        return x

    def last(x):
        finished.append(x)
        return x

    result = run(first, last, opaque)
    assert type(result) is tuple
    for sequence in (prepared, finished, result):
        assert len(sequence) == len(opaque)
        assert all(a is b for a, b in zip(sequence, opaque))
    interleaved = (1, Number(1), "a", Text("a"), b"a", Octets(b"a"), Token()) * 90
    result = run(first, last, interleaved)
    assert len(result) == len(interleaved)
    assert all(type(a) is type(b) for a, b in zip(result, interleaved))
    token = Token()
    result = run(lambda _: "shared", lambda _: token, opaque)
    assert len(result) == len(opaque) and all(x is token for x in result)


def failure(n, index, stage, error):
    events = []

    def prepare(i):
        events.append(("p", i))
        if i == index and stage == "p":
            raise error
        if i > index:
            raise AssertionError("advanced beyond failure")
        return i

    def finish(i):
        events.append(("f", i))
        if i == index:
            raise error
        return None

    try:
        run(prepare, finish, tuple(range(n)))
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("a callback error was lost")
    expected = [(op, i) for i in range(index) for op in ("p", "f")]
    expected.append(("p", index))
    if stage == "f":
        expected.append(("f", index))
    assert events == expected


def errors():
    for kind in (StopIteration, KeyError, ValueError):
        for stage in ("p", "f"):
            for n, index in ((1, 0), (7, 6), (40, 3), (400, 21), (400, 399)):
                failure(n, index, stage, kind("application failure"))


if __name__ == "__main__":
    label_sheet()
    traffic()
    mixed()
    errors()
