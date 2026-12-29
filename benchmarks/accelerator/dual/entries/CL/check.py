"""Pure value checks and event traces for ordered two-stage evaluation."""

import candidate


def forbid(*args):
    raise AssertionError("unexpected operation on an opaque value")


class HostileMeta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbid


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __bool__ = __len__ = __iter__ = __hash__ = __getitem__ = forbid
    __lt__ = __eq__ = __ne__ = __repr__ = __str__ = forbid


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbid


class Count(int, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = forbid


class Code(str):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = forbid


class Tag(bytes):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = forbid


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for value, want in zip(actual, expected):
        assert type(value) is type(want)
        if type(want) is not Opaque and type(want) is not Unhashable:
            assert value == want


def reference(prepare, finish, items):
    return tuple(finish(prepare(x)) for x in items)


def orders():
    def quantity(record):
        return int(record.split()[1])

    def sheets(count):
        return (count + 11) // 12

    orders = (b"map 13", b"sign 13", b"map 13", b"insert 12", b"poster 25", b"card 0")
    want = (2, 2, 2, 1, 3, 0)
    same(candidate.run(forbid, forbid, ()), ())
    same(candidate.run(quantity, sheets, orders[:1]), (2,))
    same(candidate.run(quantity, sheets, orders), want)
    same(candidate.run(quantity, sheets, orders * 500), want * 500)


def traffic():
    # Trace the stages without changing their return values.
    def prepare(x):
        starts.append(x)
        return x % 7

    def finish(key):
        finishes.append(key)
        return (None, False, 0, True, 1, "blue", b"blue")[key]

    items = tuple(range(10000))
    expected = reference(lambda x: x % 7, finish_value, items)
    starts, finishes = [], []
    same(candidate.run(prepare, finish, items), expected)
    assert starts == list(items)
    assert finishes == list(range(7))
    starts.clear()
    finishes.clear()
    repeated = (1, 2, 8) * 2000
    same(candidate.run(prepare, finish, repeated), (False, 0, False) * 2000)
    assert starts == [1, 2, 8] and finishes == [1, 2]
    starts.clear()
    finishes.clear()
    pairs = tuple(x for x in range(2000) for _ in range(2))
    same(candidate.run(prepare, finish, pairs), tuple(finish_value(x % 7) for x in pairs))
    assert starts == list(range(2000)) and finishes == list(range(7))

    # Both dictionaries cross their capacity boundaries in separate jobs.
    twice = tuple(x for x in range(5000) for _ in range(2)) + (1, 2, 3, 1)
    for series, stage in ((twice, lambda x: x), (items, lambda x: x // 2),
                          (items, lambda x: x), ((-1, -2) * 5000, lambda x: x),
                          (items, lambda x: -1 - x % 2)):
        same(candidate.run(stage, str, series), reference(stage, str, series))

    # Reverse locality and exercise a cold interval between two useful probes.
    for stage in (lambda x: x if x < 3800 else x % 5,
                  lambda x: x % 5 if x < 3000 else x,
                  lambda x: x if 1000 < x < 6000 else x % 5):
        same(candidate.run(stage, str, items), reference(stage, str, items))
    same(candidate.run(abs, lambda x: x + 1, repeated), tuple(v + 1 for v in repeated))


def finish_value(k):
    return (None, False, 0, True, 1, "blue", b"blue")[k]


def mixed():
    others = (Opaque(), Unhashable(), Count(1), Code("a"), Tag(b"a"),
              False, True, 0.0, 1.0, 1j, None, (2, 3))
    seen_pre, seen_post = [], []

    def through(x):
        seen_pre.append(type(x))
        return x

    def classify(x):
        seen_post.append(type(x))
        return type(x) is bool

    series = others * 80
    same(candidate.run(through, classify, series), tuple(type(x) is bool for x in series))
    assert len(seen_pre) == len(seen_post) == len(series)
    for a, b, x in zip(seen_pre, seen_post, series):
        assert a is b is type(x)

    def stage(value):
        for code, kind in enumerate((int, bool, bytes, str, Opaque, Count, Code, Tag)):
            if type(value) is kind:
                return code
        return None

    # Both 'a' spellings can have equal hashes. Mixed equality is unsafe under -bb.
    for head in (("a", b"a", 0, 1), (b"a", "a", 1, 0), (0, 1, "a", b"a")):
        pattern = head * 10 + others
        series = pattern * 80
        expected = tuple(map(stage, series))
        same(candidate.run(lambda x: x, stage, series), expected)
        positions = tuple(range(len(series)))
        same(candidate.run(series.__getitem__, stage, positions), expected)

    # Results themselves must never be hashed, inspected or truth-tested.
    for result in (Opaque(), Unhashable()):
        same(candidate.run(abs, lambda x: result, (-1, 1) * 500), (result,) * 1000)


def error_case(items, target, repeat_middle, step, error):
    events = []

    def prepare(x):
        events.append(("prepare", x))
        if x == target and step == "prepare":
            raise error
        return x % 3 if repeat_middle and x != target else x

    def finish(x):
        events.append(("finish", x))
        if x == target and step == "finish":
            raise error
        return None

    try:
        candidate.run(prepare, finish, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("lost callback exception")
    assert events[-1] == (step, target)
    if not repeat_middle and len(set(items)) == len(items):
        expected = []
        for x in items:
            expected.append(("prepare", x))
            if x == target and step == "prepare":
                break
            expected.append(("finish", x))
            if x == target:
                break
        assert events == expected
    else:
        assert all(x <= target for _, x in events)


def errors():
    sequence = tuple(range(512))
    for step in ("prepare", "finish"):
        for failure in (KeyError, ValueError, RuntimeError, StopIteration):
            # Small direct call, first probe, direct gap, retry and direct tail.
            for pos in (0, 31, 32, 143, 287, 288, 319, 320, 511):
                error_case(sequence, pos, False, step, failure("failed"))
            error_case((5,), 5, False, step, failure("failed"))
            # The prepared-only loop uses map for the first stage.
            error_case(sequence, 77, True, step, failure("failed"))
            error_case((1, 2) * 80 + (9, 10, 11), 9, False, step, failure("failed"))


if __name__ == "__main__":
    orders()
    traffic()
    mixed()
    errors()
