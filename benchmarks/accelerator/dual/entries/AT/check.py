"""Differential tests for ordered, two-stage mapping."""

import sys

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            same(x, y)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    same(candidate.run(prepare, finish, items), expected)


def manual():
    def row(seat):
        return seat // 8

    def sign(index):
        return f"Row {index + 1:02d}"

    same(candidate.run(row, sign, ()), ())
    same(candidate.run(row, sign, (16,)), ("Row 03",))
    same(candidate.run(row, sign, (0, 7, 8, 18, 8)),
         ("Row 01", "Row 01", "Row 02", "Row 03", "Row 02"))
    compare(row, sign, tuple(range(9001)))


def schedule():
    groups = tuple(candidate._groups(855))
    assert [x for a, _, b in groups for x in range(a, b)] == list(range(855))
    samples = [x for a, cut, _ in groups for x in range(a, cut)]
    assert {(b - a) % 855 for a in samples for b in samples} == set(range(855))
    for period in (37, 139, 257, 379, 855, 1349, 2041, 4096):
        calls = []

        def finish(x):
            calls.append(x)
            return x

        items = tuple(range(period + 855))
        result = candidate.run(lambda i: i % period, finish, items)
        same(result, tuple(i % period for i in items))
        assert len(calls) < len(items)

    # A full active cache can serve hits without admitting new keys.
    tables = {int: dict.fromkeys(range(4094), 1), str: {"a": 2}, bytes: {b"a": 3}}
    read = candidate._operation(tables, 1, True)
    assert read(tables[bytes], b"a", 4) == 3
    assert read(tables[int], -1, 4) == 4 and -1 not in tables[int]
    insert = candidate._operation(tables, 1, False)
    assert not any(tables.values())
    assert insert(tables[int], -1, 4) == 4 and tables[int][-1] == 4


def traffic():
    items = tuple(range(12000))
    compare(lambda x: x * 3, lambda v: (v, -v), items)
    answers = (None, False, 0, b"ink", "ink", True, -1)
    compare(lambda x: x % 7, answers.__getitem__, items)
    compare(lambda x: x % 7, lambda v: v + 10, items)
    compare(lambda x: x // 2, lambda v: -v, items)
    compare(lambda x: x + 1, str, tuple(x // 2 for x in items))

    visits = []

    def observed(x):
        visits.append(x)
        return x + 1

    labels = []

    def render(v):
        labels.append(v)
        return str(v)

    # Every source is distinct. An intermediate period starts late and ends.
    def prepare(x):
        visits.append(x)
        return -(x % 7) - 1 if 3300 <= x < 8000 else x

    reply = candidate.run(prepare, render, items)
    same(reply, tuple(str(-(i % 7) - 1 if 3300 <= i < 8000 else i) for i in items))
    assert visits == list(items)
    assert 0 < sum(v < 0 for v in labels) < 4700

    visits.clear()
    labels.clear()
    sources = (2, 1, 2, 3, 1) * 1800
    same(candidate.run(observed, render, sources), ("3", "2", "3", "4", "2") * 1800)
    assert visits == [2, 1, 3] and labels == [3, 2, 4]

    # No repeats in the first sample, then a period spanning many samples.
    labels.clear()
    same(candidate.run(lambda x: x % 71, render, items), tuple(str(i % 71) for i in items))
    assert len(labels) < len(items)

    modulus = sys.hash_info.modulus
    colliding = (-2, -1, 1, modulus + 1, (modulus << 180) + 1) * 173
    compare(lambda x: x * 5, lambda x: x - 1, colliding)
    compare(colliding.__getitem__, lambda x: x + 9, tuple(range(len(colliding))))

    # Force transitions through the table bound with three exact key types.
    mixed = tuple(x for i in range(2100)
                  for x in (i, str(i), str(i).encode("ascii")) for _ in range(2))
    compare(lambda x: x, lambda x: x, mixed)
    compare(mixed.__getitem__, lambda x: (x, False), tuple(range(len(mixed))))


def forbidden(*args):
    raise AssertionError("an opaque value was examined")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = forbidden
    __str__ = __repr__ = __bytes__ = __int__ = __iter__ = forbidden
    __getattribute__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = forbidden


class SpecialInt(int, metaclass=HostileMeta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class SpecialText(str):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class SpecialBytes(bytes):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


def mixed_and_opaque():
    opaque = (Opaque(), Unhashable(), SpecialInt(3), SpecialText("n"), SpecialBytes(b"n"),
              (Unhashable(),), None, False, True, 0.0, -0.0, 1.0)
    values = (0, 1, 3, "n", b"n", *opaque, b"n", "n", 0, 3) * 157
    unsupported = [x for x in values if type(x) is not int
                   and type(x) is not str and type(x) is not bytes]
    seen = []

    def forward(x):
        if type(x) is not int and type(x) is not str and type(x) is not bytes:
            seen.append(x)
        return x

    for prepare, raw, times in ((forward, values, 2),
                                (values.__getitem__, tuple(range(len(values))), 1)):
        seen.clear()
        reply = candidate.run(prepare, forward, raw)
        assert type(reply) is tuple and len(reply) == len(values)
        for x, y in zip(reply, values):
            assert type(x) is type(y)
            if type(x) is int or type(x) is str or type(x) is bytes:
                assert x == y
            else:
                assert x is y
        expected = [x for x in unsupported for _ in range(times)]
        assert len(seen) == len(expected)
        assert all(x is y for x, y in zip(seen, expected))

    # An eligible intermediate may have an entirely opaque result.
    keys = tuple(range(1900))
    reply = candidate.run(lambda x: x % len(opaque), opaque.__getitem__, keys)
    assert len(reply) == len(keys)
    assert all(x is opaque[i % len(opaque)] for i, x in enumerate(reply))


def errors():
    for size, target in ((6, 2), (80, 5), (80, 8), (80, 36), (600, 195), (600, 599)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration("end"), KeyError("missing"), ValueError("bad")):
                log = []

                def prepare(x):
                    log.append(("prepare", x))
                    if x == target and stage == "prepare":
                        raise error
                    return x + 10

                def finish(y):
                    x = y - 10
                    log.append(("finish", x))
                    if x == target and stage == "finish":
                        raise error
                    return y * 2

                try:
                    candidate.run(prepare, finish, tuple(range(size)))
                except Exception as exc:
                    if type(error) is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is error
                else:
                    raise AssertionError("missing exception")
                expected = [(part, x) for x in range(target)
                            for part in ("prepare", "finish")]
                expected.append(("prepare", target))
                if stage == "finish":
                    expected.append(("finish", target))
                assert log == expected

    # Once the middle stage is active, an unseen value can still fail.
    log = []
    failure = KeyError("new label")

    def bucket(i):
        log.append(("prepare", i))
        return 0 if i < 210 else 1

    def label(key):
        log.append(("finish", key))
        if key:
            raise failure
        return None

    try:
        candidate.run(bucket, label, tuple(range(400)))
    except KeyError as exc:
        assert exc is failure
    else:
        raise AssertionError("lost a callback KeyError on an active path")
    assert log == ([("prepare", 0), ("finish", 0)] +
                   [("prepare", i) for i in range(1, 211)] + [("finish", 1)])


if __name__ == "__main__":
    manual()
    schedule()
    traffic()
    mixed_and_opaque()
    errors()
