"""Functional checks for the two-stage mapper, including callback order."""

import candidate


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y)
        assert x == y


def identity(x):
    return x


def forbidden(*args):
    raise AssertionError("unapproved operation on an opaque value")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Number(int, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden
    __str__ = __repr__ = __lt__ = forbidden


class Text(str, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = forbidden


class Data(bytes, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = __repr__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __str__ = __repr__ = __lt__ = forbidden


class Callable:
    __getattribute__ = __hash__ = __eq__ = forbidden

    def __call__(self, x):
        return x % 3


def examples():
    def sheets(labels):
        return (labels + 7) // 8

    def tag(count):
        return b"S%02d" % count

    exact(candidate.run(sheets, tag, (1, 8, 17, 9, 8, 0)),
          (b"S01", b"S01", b"S03", b"S02", b"S01", b"S00"))
    exact(candidate.run(forbidden, forbidden, ()), ())
    exact(candidate.run(identity, identity, (False,)), (False,))
    for n in (1, 23, 24, 31, 32, 65, 4095, 4096, 4097, 9127):
        items = tuple(range(n))
        exact(candidate.run(str, int, items), items)
        exact(candidate.run(Callable(), Callable(), items), tuple(i % 3 for i in items))
        for cycle in ((-1, -2, 1 << 240), ("z", "a"), (b"a", b"z", b"")):
            repeating = tuple(cycle[i % len(cycle)] for i in items)
            exact(candidate.run(identity, identity, repeating), repeating)
    assert hash(-1) == hash(-2)
    distinct = tuple(range(3011))
    exact(candidate.run(lambda i: -1 - i % 2, abs, distinct),
          tuple(1 + i % 2 for i in distinct))


def both_stages():
    # The same five tray numbers can arise from distinct or repeated requests.
    for items, first in ((tuple(range(1300)), tuple(range(1300))),
                         (tuple(range(40)) * 60, tuple(range(40)))):
        events = []

        def prepare(x):
            events.append(("prepare", x))
            return x % 5

        def finish(x):
            events.append(("finish", x))
            return (None, False, 0, b"", "")[x]

        expected = tuple((None, False, 0, b"", "")[x % 5] for x in items)
        ordered = []
        for i in first:
            ordered.append(("prepare", i))
            if i < 5:
                ordered.append(("finish", i))
        for _ in range(2):
            events.clear()
            exact(candidate.run(prepare, finish, items), expected)
            assert events == ordered


def transitions():
    exact(candidate.run(identity, identity, (b"fixed",) * 5000), (b"fixed",) * 5000)
    items = tuple(range(1200))
    exact(candidate.run(lambda x: 0, lambda x: None, items), (None,) * len(items))
    events = []

    def choose(x):
        return -1 if x < 600 or x % 2 else -2

    def finish(x):
        events.append(x)
        return False if x == -1 else 0

    actual = candidate.run(choose, finish, items)
    exact(actual, (False,) * 600 + (0, False) * 300)
    assert events == [-1, -2]


def mixed():
    group = (1, True, 1.0, "p", b"p", Number(1), Text("p"), Data(b"p"), Opaque())
    classes = (int, bool, float, str, bytes, Number, Text, Data, Opaque)

    def describe(x):
        for index, cls in enumerate(classes):
            if type(x) is cls:
                return index
        raise AssertionError("unexpected class")

    for j in range(len(group)):
        cycle = group[j:] + group[:j]
        expected = tuple(range(j, len(group))) + tuple(range(j))
        exact(candidate.run(identity, describe, cycle * 80), expected * 80)
    for start, answer in ((1, 0), ("p", 3), (b"p", 4)):
        # Late exceptions to apparent homogeneity, including text versus bytes.
        rows = (start,) * 2048 + group
        exact(candidate.run(identity, describe, rows),
              (answer,) * 2048 + tuple(range(len(group))))

    for odd in group[5:]:
        calls = []

        def prepare(x):
            calls.append("p")
            return x

        def finish(x):
            calls.append("f")
            return x

        output = candidate.run(prepare, finish, (odd,) * 257)
        assert type(output) is tuple and len(output) == 257
        assert all(type(x) is type(odd) for x in output)
        assert calls == ["p", "f"] * 257
    for inputs in (tuple(range(800)), tuple(range(64)) * 40):
        output = candidate.run(lambda v: v % 5, lambda v: Opaque(), inputs)
        assert len(output) == len(inputs) and all(type(v) is Opaque for v in output)


def errors():
    # Short path, sampled prefix, direct suffix, hot suffix, grouped keys, next block.
    cases = (((0,), 0, 0), ((0, 1, 2), 1, 0), (tuple(range(90)), 2, 0),
             (tuple(range(300)), 280, 0), (tuple(range(300)), 280, 1),
             (tuple(range(300)), 280, 3), (tuple(range(6)) * 100, 4, 0),
             (tuple(range(40)) * 60, 39, 3), (tuple(range(4200)), 4096, 0),
             (tuple(range(4200)), 4150, 0))
    for items, target, period in cases:
        for stage in ("p", "f"):
            for error in (KeyError("callback"), ValueError("callback"), StopIteration()):
                events = []

                def prepare(x):
                    events.append(("p", x))
                    assert x <= target
                    if x == target and stage == "p":
                        raise error
                    return x % period if period and x < target else x

                def finish(x):
                    events.append(("f", x))
                    if x == target and stage == "f":
                        raise error
                    return x

                try:
                    candidate.run(prepare, finish, items)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                else:
                    raise AssertionError("callback error was lost")
                assert events[-1] == (stage, target)
                if stage == "f":
                    assert events[-2] == ("p", target)


if __name__ == "__main__":
    examples()
    both_stages()
    transitions()
    mixed()
    errors()
    print("Passed value, type, ordering, collision, isolation and error checks.")
