"""Check results, call order, type isolation and failure propagation."""

from candidate import run


def identity(x):
    return x


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(run(prepare, finish, items), expected)


def examples():
    def pages(lines):
        return (lines + 39) // 40

    def caption(n):
        return "1 page" if n == 1 else f"{n} pages"

    exact(run(pages, caption, ()), ())
    exact(run(pages, caption, (41,)), ("2 pages",))
    exact(run(pages, caption, (1, 40, 41, 80, 81)),
          ("1 page", "1 page", "2 pages", "2 pages", "3 pages"))
    for n in (2, 31, 32, 33, 71, 256, 4095, 16384):
        compare(pages, caption, tuple(range(1, n + 1)))
    for inputs in (("a", "b", "aa") * 401, (b"a", b"b", b"aa") * 401):
        compare(len, caption, inputs)


def traces():
    items = tuple(range(10001))
    events = []

    def first(x):
        events.append(("prepare", x))
        return -x

    def second(x):
        events.append(("finish", x))
        return str(x)

    exact(run(first, second, items), tuple(str(-x) for x in items))
    assert events == [event for x in items
                      for event in (("prepare", x), ("finish", -x))]

    choices = (None, False, 0, b"0", "0", 1.25, (2,))

    def classify(x):
        events.append(("prepare", x))
        return x % 7

    def choose(key):
        events.append(("finish", key))
        return choices[key]

    for _ in range(2):
        events.clear()
        exact(run(classify, choose, items), tuple(choices[x % 7] for x in items))
        expected = []
        for x in items:
            expected.append(("prepare", x))
            if x < 7:
                expected.append(("finish", x))
        assert events == expected

    events.clear()
    repeated = tuple(range(14)) * 700
    exact(run(classify, choose, repeated), choices * 1400)
    assert [x for name, x in events if name == "prepare"] == list(range(14))
    assert [x for name, x in events if name == "finish"] == list(range(7))

    # Exercise both dictionary limits and changes of traffic in both directions.
    keys = tuple((i // 2) % 5000 for i in range(24000))
    compare(identity, str, keys)
    compare(keys.__getitem__, str, tuple(range(len(keys))))
    compare(lambda i: i % 4 if i < 200 else i, str, items)
    compare(lambda i: i if i < 200 else i % 4, str, items)
    compare(identity, str, (-1, -2) * 200 + items)
    compare(identity, str, items + (-1, -2) * 200)
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, 0, 2 ** 220, -(2 ** 220)) * 500
    compare(identity, str, collisions)
    compare(collisions.__getitem__, str, tuple(range(len(collisions))))


def forbidden(*args, **kwargs):
    raise AssertionError("inspected an opaque value")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


class Number(int, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = forbidden


class Binary(bytes, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = forbidden


class Describe:
    __getattribute__ = forbidden

    def __call__(self, x):
        for i, kind in enumerate((int, str, bytes, bool, float, Opaque,
                                  Unhashable, Number, Text, Binary)):
            if type(x) is kind:
                return i
        raise AssertionError("unexpected type")


def boundaries():
    tag = Describe()
    tricky = (1, "x", b"x", True, 1.0, Opaque(), Unhashable(),
              Number(1), Text("x"), Binary(b"x"))
    for seq in (tricky * 40, (1,) * 200 + (True,) + tricky,
                ("x",) * 200 + (b"x",) + tricky,
                (b"x",) * 200 + ("x",) + tricky, (Opaque(),) * 200 + tricky):
        compare(identity, tag, seq)
        compare(seq.__getitem__, tag, tuple(range(len(seq))))
    # Several raw keys share a prepared value. Equal-looking typed keys must
    # remain distinct in the second lookup even under strict bytes warnings.
    compare(tricky.__getitem__, tag, tuple(range(len(tricky))) * 300)

    for obj in tricky[3:] + (False, None):
        calls = []

        def traced(x):
            calls.append(1)
            return "received"

        exact(run(identity, traced, (obj,) * 90), ("received",) * 90)
        assert len(calls) == 90
    opaque_results = run(lambda x: x % 3, lambda x: Opaque(), tuple(range(500)))
    assert len(opaque_results) == 500 and all(type(x) is Opaque for x in opaque_results)


def fail(items, project, target, stage, error):
    events = []

    def prepare(x):
        events.append(("prepare", x))
        if stage == "prepare" and x == target:
            raise error
        return project(x)

    def finish(key):
        events.append(("finish", key))
        if stage == "finish" and key == target:
            raise error
        return key + 1

    try:
        run(prepare, finish, items)
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("an exception was lost")
    assert events[-1] == (stage, target)
    assert events.count(("prepare", target)) == 1
    assert events.count(("finish", target)) == (stage == "finish")


def errors():
    for stage in ("prepare", "finish"):
        for cls in (StopIteration, KeyError, ValueError):
            for seq, project, target in (
                    ((1,), identity, 1),
                    (tuple(range(200)), identity, 0),
                    (tuple(range(200)), identity, 9),
                    (tuple(range(200)), identity, 199),
                    (tuple(range(200)), lambda x: x % 3 if x < 150 else x, 150),
                    ((0, 1, 2) * 200 + (30, 31), identity, 30),
                    ((0, 1, 2) * 100 + tuple(range(3, 500)), identity, 430)):
                fail(seq, project, target, stage, cls("callback"))


if __name__ == "__main__":
    examples()
    traces()
    boundaries()
    errors()
    print("All two-stage checks passed")
