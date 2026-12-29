"""Deterministic correctness checks for the two-stage map."""

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for one, two in zip(actual, expected):
            same(one, two)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    same(candidate.run(prepare, finish, items), expected)


def cartons():
    def units(line):
        return int(line.partition("/")[2])

    def pack(count):
        return divmod(count, 12)

    rows = ("blue/26", "amber/5", "lime/26", "red/24")
    answers = ((2, 2), (0, 5), (2, 2), (2, 0))
    same(candidate.run(units, pack, ()), ())
    same(candidate.run(units, pack, rows[:1]), ((2, 2),))
    same(candidate.run(units, pack, rows), answers)
    distinct = tuple(str(i) + "-" + rows[i % 4] for i in range(2048))
    same(candidate.run(units, pack, distinct), answers * 512)
    compare(units, lambda count: count * 4, distinct)
    compare(units, pack, rows * 300)


def hostile(*args):
    raise AssertionError("unexpected operation on an opaque value")


class Meta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = hostile


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __str__ = __repr__ = __bool__ = hostile


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = hostile


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = hostile


class Binary(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = hostile


def mixed():
    unhashable = Opaque()
    values = (0, False, 1, True, 1.0, 0.0, -0.0, "A", b"A", None, unhashable,
              (unhashable,), Number(1), Text("A"), Binary(b"A"))
    pattern = (0, False, 1, True, "float", "float", "float", "A", b"A",
               None, "other", "other", "other", "other", "other")
    ineligible = []

    def echo(x):
        kind = type(x)
        if kind is int or kind is str or kind is bytes:
            return x
        ineligible.append(1)
        if kind is bool or kind is type(None):
            return x
        return "float" if kind is float else "other"

    same(candidate.run(lambda x: x, echo, values * 80), pattern * 80)
    assert len(ineligible) == (len(values) - 4) * 80
    opaque_answers = candidate.run(lambda x: x % 5, lambda x: Opaque(), tuple(range(512)))
    assert type(opaque_answers) is tuple and len(opaque_answers) == 512
    assert all(type(x) is Opaque for x in opaque_answers)


def streams():
    items = tuple(range(10000))
    compare(lambda i: i, lambda x: x * x - 7, items)
    compare(lambda i: i % 6, lambda x: (None, False, 0, 1, True, ())[x], items)
    compare(lambda i: i if i < 2600 else i % 3, str, items)
    compare(lambda i: i % 3 if i < 2600 else i, str, items)
    assert hash(-1) == hash(-2)
    compare(lambda i: (-1, -2, 10**100, -(10**100))[i % 4], abs, items)

    # Each distinct key occurs twice, including equal-looking text and
    # bytes. At capacity, revisit old keys, then admit keys beyond the limit.
    def key(i):
        value, kind = divmod(i // 2, 3)
        if kind == 0:
            return value
        text = str(value)
        return text if kind == 1 else text.encode("ascii")

    sequence = items[:8192] + items[:24] + items[8192:] + items[12:600]
    compare(key, lambda x: (x, False), sequence)


def encounter_order():
    # New keys must finish in place even after a long sequence of hits.
    events = []

    def prepare(i):
        events.append(("prepare", i))
        return i // 19

    def finish(key):
        events.append(("finish", key))
        if key == 4:
            raise KeyError("missing rule")
        return None

    try:
        candidate.run(prepare, finish, tuple(range(120)))
    except KeyError as error:
        assert error.args == ("missing rule",)
    else:
        raise AssertionError("lost an application KeyError")
    expected = []
    for i in range(77):
        expected.append(("prepare", i))
        if i % 19 == 0:
            expected.append(("finish", i // 19))
    assert events == expected


def errors():
    for n, bad in ((1, 0), (8, 5), (17, 3), (40, 18), (64, 32), (900, 899)):
        for fail_prepare in (False, True):
            for problem in (StopIteration, KeyError, ValueError):
                trace = []

                def prepare(x):
                    trace.append(("prepare", x))
                    if fail_prepare and x == bad:
                        raise problem(x)
                    return x

                def finish(x):
                    trace.append(("finish", x))
                    if not fail_prepare and x == bad:
                        raise problem(x)
                    return x

                try:
                    candidate.run(prepare, finish, tuple(range(n)))
                except Exception as exc:
                    if problem is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert type(exc) is problem and exc.args == (bad,)
                else:
                    raise AssertionError("lost callback error")
                expected = [(step, x) for x in range(bad + 1)
                            for step in ("prepare", "finish")]
                if fail_prepare:
                    expected.pop()
                assert trace == expected


if __name__ == "__main__":
    cartons()
    mixed()
    streams()
    encounter_order()
    errors()
