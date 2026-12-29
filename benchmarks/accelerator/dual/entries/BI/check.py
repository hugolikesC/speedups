"""Functional checks for an ordered two-stage map."""

import candidate


def same(x):
    return x


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def simple():
    # Each row of a cabinet holds four drawers, starting with drawer zero.
    def row(drawer):
        return drawer // 4

    def name(number):
        return "Row " + str(number + 1)

    assert candidate.run(row, name, ()) == ()
    assert candidate.run(row, name, (8,)) == ("Row 3",)
    assert candidate.run(row, name, (8, 10, 8, 3, 6)) == (
        "Row 3", "Row 3", "Row 3", "Row 1", "Row 2")
    for n in (2, 8, 9, 32, 33, 4095, 4096, 4097, 9650):
        items = tuple(range(n))
        compare(same, name, items)
        compare(row, name, items)
        compare(row, name, tuple(i % 13 for i in items))
        compare(same, same, tuple(str(i % 9) for i in items))
        compare(int, name, tuple(str(i % 7).encode("ascii") for i in items))

    collisions = (-1, -2, 2**300, -(2**300))
    assert hash(-1) == hash(-2)
    compare(same, lambda x: x + 1, collisions * 500)
    compare(lambda x: collisions[x % 4], str, tuple(range(600)))


def order():
    events = []

    def prepare(i):
        events.append(("prepare", i))
        return bytes((i % 3,))

    def finish(b):
        events.append(("finish", b))
        return (None, False, 0)[b[0]]

    items = tuple(range(256))
    result = candidate.run(prepare, finish, items)
    expected = []
    for i in items:
        expected.append(("prepare", i))
        if i < 3:
            expected.append(("finish", bytes((i,))))
    assert events == expected
    assert all(type(x) is type((None, False, 0)[i % 3]) for i, x in enumerate(result))
    kept = result
    events.clear()
    assert candidate.run(prepare, finish, items[:6] * 30) == (None, False, 0) * 60
    assert events == expected[:9]
    assert candidate.run(prepare, len, items) == (1,) * len(items)
    assert kept == tuple((None, False, 0)[i % 3] for i in items)


def forbidden(*args):
    raise AssertionError("a custom object was inspected")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=HostileType):
    __getattribute__ = __hash__ = __eq__ = __ne__ = forbidden
    __bool__ = __str__ = __repr__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Blob(bytes):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Number(int):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Unhashable(tuple):
    __hash__ = None
    __eq__ = __ne__ = forbidden


def mixed():
    pool = ("x", b"x", 1, True, 1.0, Opaque(), Text("x"), Blob(b"x"),
            Number(1), Unhashable((1,)), None, 0, False, -1, -2)

    def tag(x):
        for index, exemplar in enumerate(pool):
            if type(x) is type(exemplar):
                return index

    for shift in range(len(pool)):
        group = pool[shift:] + pool[:shift]
        compare(same, tag, group[:6])
        compare(same, tag, group * 50)
        compare(lambda x: group[x % len(group)], tag, tuple(range(900)))

    # Equal-looking text and bytes must never meet in a key comparison.
    compare(same, tag, ("x", b"x") * 5000)
    compare(lambda x: ("x", b"x")[x & 1], tag, tuple(range(5000)))
    for value in (Opaque(), Number(0), Blob(b"x"), Text("hi"), Unhashable(()), True, 3.0):
        calls = []

        def visit(x):
            calls.append(1)
            return x

        result = candidate.run(visit, visit, (value,) * 400)
        assert len(calls) == 800
        assert all(type(x) is type(value) for x in result)

    answers = candidate.run(same, lambda x: Opaque(), (3, 4, 3) * 200)
    assert len(answers) == 600 and all(type(x) is Opaque for x in answers)


def failure(items, target, stage, cls, grouped=False):
    events = []
    error = cls("test failure")

    def prepare(x):
        events.append(("prepare", x))
        if stage == "prepare" and x == target:
            raise error
        return x % 3 if grouped and x != target else x

    def finish(x):
        events.append(("finish", x))
        if stage == "finish" and x == target:
            raise error
        return x

    try:
        candidate.run(prepare, finish, items)
    except Exception as caught:
        if cls is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("callback error lost")
    assert events[-1] == (stage, target)
    assert events.count((stage, target)) == 1
    if items[0] == 0:
        want = []
        for i in range(target):
            want.append(("prepare", i))
            if not grouped or i < 3:
                want.append(("finish", i))
        want.append(("prepare", target))
        if stage == "finish":
            want.append(("finish", target))
        assert events == want


def main():
    simple()
    order()
    mixed()
    for cls in (KeyError, ValueError, StopIteration):
        for stage in ("prepare", "finish"):
            for n, target in ((1, 0), (5, 3), (64, 20), (90, 70), (4100, 4097)):
                failure(tuple(range(n)), target, stage, cls)
            failure((1, 2) * 28 + (3, 4, 5), 3, stage, cls)
            failure(tuple(range(120)), 99, stage, cls, grouped=True)
            failure(tuple(range(1, 7)) * 15 + (8, 9), 8, stage, cls, grouped=True)
    print("Two-stage checks passed.")


if __name__ == "__main__":
    main()
