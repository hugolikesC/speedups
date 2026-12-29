"""Check exact reuse, direct evaluation and exceptional exits."""

from candidate import run


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            exact(left, right)
    elif type(actual) is int or type(actual) is str or type(actual) is bytes:
        assert actual == expected
    elif type(actual) is bool:
        assert actual is expected
    # Opaque results have no observable content beyond their exact type.


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(run(prepare, finish, items), expected)


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected operation")


class Strict(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=Strict):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = forbidden
    __getattribute__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


class Integer(int):
    __hash__ = __eq__ = __ne__ = __int__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = __str__ = forbidden


class Blob(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = forbidden


class Identity:
    __getattribute__ = forbidden

    def __call__(self, value):
        return value


def types_and_collisions():
    unknown = (Opaque(), Unhashable(), (Unhashable(),), Integer(1), Text("a"),
               Blob(b"a"), 1.0, True, False, None)
    visits = []

    def seen(value):
        visits.append(type(value))
        return value

    items = unknown * 90
    exact(run(seen, seen, items), items)
    assert len(visits) == 2 * len(items)
    for i, item in enumerate(items):
        assert visits[2 * i] is type(item) and visits[2 * i + 1] is type(item)

    # The first prefix contains just one type. Other types arrive after reuse starts.
    keys = (-1, -2, 1, 0, "a", b"a", "", b"", 2**300, -(2**350)) + unknown
    mixed = (1,) * 60 + keys * 150
    compare(Identity(), Identity(), mixed)
    compare(lambda i: mixed[i], Identity(), tuple(range(len(mixed))))
    compare(Identity(), lambda i: (False, None, Opaque(), Unhashable())[i % 4],
            (0, 1, 2, 3) * 300)
    compare(lambda i: (b"a", "a", -1, -2)[i % 4], Identity(), tuple(range(1024)))
    # A shared capacity bound across all three types, with equal ASCII spellings.
    pairs = tuple(x for i in range(1700) for x in (i, str(i), str(i).encode("ascii"))
                  for _ in range(2))
    compare(Identity(), Identity(), pairs)
    compare(lambda i: pairs[i], Identity(), tuple(range(len(pairs))))


def traffic():
    cold = tuple(range(9300))
    hot = tuple(range(9300, 13400))

    def intermediate(item):
        return item if item < 9300 else -1 - item % 3

    stages = []

    def prepare(item):
        stages.append((0, item))
        return intermediate(item)

    def finish(value):
        stages.append((1, value))
        return value * 2

    exact(run(prepare, finish, cold), tuple(x * 2 for x in cold))
    assert stages == [pair for item in cold for pair in ((0, item), (1, item))]
    stages.clear()
    exact(run(prepare, finish, cold + hot),
          tuple(intermediate(i) * 2 for i in cold + hot))
    assert [v for stage, v in stages if stage == 0] == list(cold + hot)
    assert 0 < stages.count((1, -1)) < len(hot) // 3
    compare(intermediate, abs, hot + cold)

    # A new class appears only at the very end of a long distinct stream.
    stages.clear()
    late = tuple(range(10000))
    exact(run(lambda x: x if x < 9983 else -1, finish, late),
          tuple(range(0, 2 * 9983, 2)) + (-2,) * 17)
    assert stages.count((1, -1)) == 1

    # Force both indexes past capacity, independently and in the same stream.
    many = tuple(range(22000))
    compare(lambda i: i // 2, lambda x: x * x, many)
    compare(lambda i: i // 2, str, tuple(i // 2 for i in many))
    for n in (1, 30, 31, 32, 33, 63, 64, 127, 128, 129, 1023, 1024, 1025):
        compare(lambda i: i % 5, lambda v: (v, v - 2), tuple(range(n)))

    # The same callables must run again in a new job.
    for _ in range(2):
        stages.clear()
        exact(run(prepare, finish, (42,) * 1400), (84,) * 1400)
        assert stages == [(0, 42), (1, 42)]


def fail_at(items, key, which, error):
    trace = []

    def prepare(x):
        trace.append((0, x))
        if x == key and which == 0:
            raise error
        return x

    def finish(x):
        trace.append((1, x))
        if x == key and which == 1:
            raise error
        return x

    try:
        run(prepare, finish, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("callback error did not propagate")
    assert trace[-1] == (which, key)
    assert trace.count((0, key)) == 1
    assert trace.count((1, key)) == which
    if len(set(items)) == len(items):
        expected = [event for x in items[:items.index(key)] for event in ((0, x), (1, x))]
        assert trace == expected + [(stage, key) for stage in range(which + 1)]


def main():
    exact(run(forbidden, forbidden, ()), ())
    # Number of cartons of twelve needed for each order.
    orders = ("rack-A 24", "rack-B 25", "rack-C 0", "rack-D 25")
    exact(run(lambda s: int(s.split()[1]), lambda n: (n + 11) // 12, orders),
          (2, 3, 0, 3))
    exact(run(int, str, ("09",)), ("9",))
    types_and_collisions()
    traffic()
    for stage in (0, 1):
        for error in (KeyError, StopIteration, ValueError):
            fail_at((4,), 4, stage, error("singleton"))
            for key in (0, 21, 40, 512, 1023):
                fail_at(tuple(range(1024)), key, stage, error("ordered"))
            fail_at((1,) * 100 + (2, 3), 2, stage, error("active"))

    # A new intermediate can fail in an otherwise repetitive region.
    observed = []

    def group(i):
        observed.append(i)
        return i % 3 if i < 333 else -1

    try:
        run(group, {0: "a", 1: "b", 2: "c"}.__getitem__, tuple(range(1200)))
    except KeyError as error:
        assert error.args == (-1,) and observed == list(range(334))
    else:
        raise AssertionError("lost a finish error on a cache miss")


if __name__ == "__main__":
    main()
