"""Independent assertions for ordered two-stage evaluation."""

from sys import hash_info

import candidate


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def direct(prepare, finish, items):
    return tuple(finish(prepare(item)) for item in items)


def hand():
    def sheets(labels):
        return (labels + 7) // 8

    def caption(count):
        return "1 sheet" if count == 1 else f"{count} sheets"

    items = (0, 1, 8, 9, 12, 16, 17, 23, 24, 25)
    expected = ("0 sheets", "1 sheet", "1 sheet", "2 sheets", "2 sheets",
                "2 sheets", "3 sheets", "3 sheets", "3 sheets", "4 sheets")
    exact(candidate.run(sheets, caption, items), expected)
    exact(candidate.run(sheets, caption, (15,)), ("2 sheets",))
    exact(candidate.run(forbidden, forbidden, ()), ())


def traffic():
    values = (None, False, 0, "", b"", (), (3, False))
    events = []

    def prepare(x):
        events.append(("prepare", x))
        return x % 7

    def finish(y):
        events.append(("finish", y))
        return values[y]

    unique = tuple(range(5000))
    expected = tuple(values[i % 7] for i in unique)
    exact(candidate.run(prepare, finish, unique), expected)
    trace = []
    for i in unique:
        trace.append(("prepare", i))
        if i < 7:
            trace.append(("finish", i))
    assert events == trace

    repeated = (2, 1, 2, 5) * 1300
    for _ in range(2):
        events.clear()
        exact(candidate.run(prepare, finish, repeated), tuple(values[i] for i in repeated))
        assert events == [(action, x) for x in (2, 1, 5) for action in ("prepare", "finish")]

    events.clear()

    def distinguish(x):
        events.append(("prepare", x))
        return x

    def encode(x):
        events.append(("finish", x))
        return x + 1

    exact(candidate.run(distinguish, encode, unique), tuple(range(1, 5001)))
    assert events == [(action, x) for x in unique for action in ("prepare", "finish")]

    # Distinct integers with identical hashes must keep distinct answers.
    m = hash_info.modulus
    assert hash(0) == hash(m) and hash(-1) == hash(-2)
    colliding = (0, m, 2 * m, 0, -m, -1, -2, 1 << 190)
    for items in (colliding * 31, unique):
        exact(candidate.run(lambda x: x, lambda x: x * 3, items),
              tuple(x * 3 for x in items))
    exact(candidate.run(lambda i: colliding[i % 8], lambda x: x + 1, unique),
          tuple(colliding[i % 8] + 1 for i in unique))


def forbidden(*args):
    raise AssertionError("unexpected object operation")


class Guard(type):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __len__ = __str__ = forbidden


class Octets(bytes, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __bytes__ = __len__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden
    __iter__ = __len__ = __getattribute__ = forbidden


class Echo:
    __getattribute__ = __hash__ = __eq__ = forbidden

    def __call__(self, value):
        return value


def hostile():
    opaque = Opaque()
    batch = ("A", b"A", 1, True, 1.0, Number(1), Text("A"), Octets(b"A"), opaque, None)
    kinds = (str, bytes, int, bool, float, Number, Text, Octets, Opaque, type(None))

    def tag(x):
        return next(i for i, t in enumerate(kinds) if type(x) is t)

    for prefix in (("A", b"A", "A"), (opaque,), (Number(1),), (), (1, True, 1)):
        items = prefix + batch * 10
        calls = []

        def classify(x):
            calls.append(tag(x))
            return tag(x)

        expected = tuple(tag(x) for x in items)
        exact(candidate.run(Echo(), classify, items), expected)
        for index in range(3, len(kinds)):
            assert calls.count(index) == expected.count(index)

    # Untrusted values can also arrive only after preparing distinct integers.
    inputs = tuple(range(300))

    def pick(i):
        return batch[i % len(batch)]

    exact(candidate.run(pick, tag, inputs), direct(pick, tag, inputs))
    result = candidate.run(lambda i: i % 2, lambda _: opaque, inputs)
    assert type(result) is tuple and len(result) == len(inputs)
    assert all(x is opaque for x in result)
    # No eligible key at either stage, including the switch to direct mapping.
    only_opaque = (opaque,) * 100
    exact(candidate.run(Echo(), tag, only_opaque), (8,) * len(only_opaque))

    # Cross the shared storage bound with all three primitive types.
    many = tuple(value for i in range(1600) for value in (i, str(i), str(i).encode()))
    items = (0, 0) + many + many[::-1]
    exact(candidate.run(Echo(), Echo(), items), items)


def failures():
    # Include the direct path, misses at either stage after a hit, and the
    # direct tail after distinct intermediate values. Mark calls saved by hits.
    cases = (
        ((), {}), ((4,), {}), ((0, 1, 0), {}), ((0, 1, 2, 3), {}),
        ((0, 1, 0, 2, 3), {2: ("prepare", "finish")}),
        ((0, 1, 2, 2, 3), {3: ("finish",)}),
        (tuple(range(8)), {}), (tuple(range(80)), {}),
    )
    for prefix, skipped in cases:
        suffix = () if not prefix else (90,) * len(prefix)
        items = prefix + (-1,) + suffix
        for at in ("prepare", "finish"):
            for problem in (KeyError(-1), StopIteration("end"), ValueError("bad record")):
                trace = []

                def prepare(x):
                    trace.append(("prepare", x))
                    if at == "prepare" and x == -1:
                        raise problem
                    return x

                def finish(x):
                    trace.append(("finish", x))
                    if at == "finish" and x == -1:
                        raise problem
                    return x

                try:
                    candidate.run(prepare, finish, items)
                except (KeyError, RuntimeError, ValueError) as caught:
                    if type(problem) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is problem
                else:
                    raise AssertionError("callback error lost")
                expected = [(kind, x) for i, x in enumerate(prefix)
                            for kind in ("prepare", "finish")
                            if kind not in skipped.get(i, ())]
                expected.append(("prepare", -1))
                if at == "finish":
                    expected.append(("finish", -1))
                assert trace == expected


if __name__ == "__main__":
    hand()
    traffic()
    hostile()
    failures()
    print("Hand answers, ordered reuse, collisions, hostile types and errors passed")
