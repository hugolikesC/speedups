"""Order, exact type, reuse, error and fallback checks."""

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            same(got, want)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    direct = tuple(finish(prepare(x)) for x in items)
    same(candidate.run(prepare, finish, items), direct)


def reject(*args):
    raise AssertionError("unexpected operation")


def example():
    # Number of six-piece trays needed for each packing slip.
    slips = ("A/9", "B/3", "C/9", "A/9", "C/9", "D/0")
    events = []

    def read(slip):
        events.append(("read", slip))
        return int(slip.partition("/")[2])

    def trays(count):
        events.append(("trays", count))
        return (count + 5) // 6

    same(candidate.run(reject, reject, ()), ())
    same(candidate.run(read, trays, ("S/6",)), (1,))
    for _ in range(2):
        events.clear()
        same(candidate.run(read, trays, slips), (2, 1, 2, 2, 2, 0))
        assert events == [
            ("read", "A/9"), ("trays", 9), ("read", "B/3"), ("trays", 3),
            ("read", "C/9"), ("read", "D/0"), ("trays", 0),
        ]


def identity(value):
    return value


def streams():
    distinct = tuple(range(9500))
    repeats = (8, 3, 4, 1, 7) * 2000
    for data in (distinct, repeats, distinct + repeats, repeats + distinct):
        compare(lambda x: 3 * x + 1, lambda y: (y, y % 7), data)

    # The raw index can go cold without disabling intermediate reuse.
    replies = (None, False, 0, True, 1, "", b"", (0, False))
    prepared, finished = [], []

    def front(i):
        prepared.append(i)
        return i % len(replies)

    def back(k):
        finished.append(k)
        return replies[k]

    same(candidate.run(front, back, distinct),
         tuple(replies[i % len(replies)] for i in distinct))
    assert tuple(prepared) == distinct
    assert finished == list(range(len(replies)))
    prepared.clear()
    finished.clear()
    same(candidate.run(front, back, repeats),
         tuple(replies[i % len(replies)] for i in repeats))
    assert prepared == [8, 3, 4, 1, 7]
    assert finished == [0, 3, 4, 1, 7]


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = reject


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = __getattribute__ = reject


class Number(int, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __int__ = __index__ = __bool__ = reject


class Text(str, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = reject


class Blob(bytes, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = reject


def mixed():
    unsupported = (True, 1.0, Number(1), Text("1"), Blob(b"1"), Opaque(), (Opaque(),))
    visits = []

    def touch(x):
        visits.append(type(x))
        return x

    # No indexing at either stage, even for repeated equal-looking values.
    data = unsupported * 50
    result = candidate.run(touch, touch, data)
    assert type(result) is tuple and len(result) == len(data)
    assert len(visits) == 2 * len(data)
    for i, x in enumerate(data):
        assert visits[2 * i] is visits[2 * i + 1] is type(result[i]) is type(x)

    # Opaque inputs may still prepare to a common plain key.
    read, completed = [], []

    def group(x):
        read.append(type(x))
        return 0

    def finalize(key):
        completed.append(key)
        return None

    same(candidate.run(group, finalize, data), (None,) * len(data))
    assert len(read) == len(data) and completed == [0]

    def tag(x):
        t = type(x)
        if t is int or t is str or t is bytes or t is bool or t is float:
            return x
        if t is Number:
            return "number subclass"
        if t is Text:
            return "text subclass"
        if t is Blob:
            return "bytes subclass"
        return None

    # Equal hashes must never force a text/bytes comparison, even under -bb.
    assert hash(-1) == hash(-2)
    kinds = (1, "1", b"1", -1, -2, 0, False, None) + unsupported
    compare(identity, tag, kinds * 250)
    compare(lambda i: kinds[i % len(kinds)], tag, tuple(range(4200)))
    # Fill all three typed indexes and cross their reset boundaries.
    values = tuple(x for n in range(1500) for x in (n, str(n), str(n).encode("ascii")))
    compare(identity, tag, values + values[::-1] + values[:300])
    # A completed opaque answer can be reused without observing its contents.
    answers = candidate.run(lambda i: i % 3, lambda k: Opaque(), tuple(range(600)))
    assert type(answers) is tuple and len(answers) == 600
    assert all(type(answer) is Opaque for answer in answers)


def errors():
    for inputs, prefix in (
        ((8,), []),
        ((2, 3, 2, 8, 12), [("p", 2), ("f", 1), ("p", 3)]),
    ):
        for stage in ("p", "f"):
            for error_type in (KeyError, ValueError, StopIteration):
                fault = error_type("invalid record")
                trace = []

                def prepare(x):
                    trace.append(("p", x))
                    if stage == "p" and x == 8:
                        raise fault
                    return x // 2

                def finish(y):
                    trace.append(("f", y))
                    if stage == "f" and y == 4:
                        raise fault
                    return y

                try:
                    candidate.run(prepare, finish, inputs)
                except Exception as caught:
                    if error_type is StopIteration:
                        assert type(caught) is RuntimeError and caught.__cause__ is fault
                    else:
                        assert caught is fault
                else:
                    raise AssertionError("callback failure lost")
                expected = prefix + [("p", 8)]
                if stage == "f":
                    expected.append(("f", 4))
                assert trace == expected


if __name__ == "__main__":
    example()
    streams()
    mixed()
    errors()
    print("Checks passed.")
