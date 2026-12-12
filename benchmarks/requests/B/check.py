"""Differential checks for nested conditional queries."""

from itertools import product
from random import Random


class _Queries:
    __hash__ = None

    def __call__(self, q, read, ask):
        if q < 2:
            return read(q + 1)
        if q == 2:
            return ask(1 if read(0) else 0)
        if q == 3:
            return read(3)
        if q == 4:
            return ask(3) if ask(2) is None else ask(2)
        if q == 5:
            return read(4)
        if q == 6:
            return ask(4) if ask(5) else read(5)
        if q == 7:
            return ask(3) if type(ask(2)) is bytes else ask(6)
        if q == 8:
            return f"{ask(6)!r}/{ask(4)!r}/{ask(6)!r}/{read(6)!r}/{read(6)!r}"
        return b"constant"


def _same(actual, expected):
    return (type(actual) is tuple and len(actual) == len(expected)
            and all(type(x) is type(y) and x == y for x, y in zip(actual, expected)))


def verify(make):
    """Return the number of frames checked by independent recursive evaluation."""
    compute = _Queries()
    edits = {}
    saved = []

    def stream(initial, count=10):
        engine = make(initial, count, compute)
        state = list(initial)

        def ask(q):
            return compute(q, state.__getitem__, ask)

        def frame(changes, requests):
            for i, value in changes.items():
                state[i] = value
            expected = tuple(ask(q) for q in requests)
            edits.clear()
            edits.update(changes)
            actual = engine.apply(edits, requests)
            if not _same(actual, expected):
                raise AssertionError(f"incorrect result at frame {len(saved) + 1}")
            if (not _same(tuple(edits), tuple(changes))
                    or not _same(tuple(edits.values()), tuple(changes.values()))):
                raise AssertionError("modified caller edits")
            saved.append((actual, expected))
            edits.clear()

        return frame

    stream((), 0)({}, ())
    chain = make((), 24, lambda q, read, ask: ask(q - 1) if q else None)
    if not _same(chain.apply({}, (23, 0, 23)), (None, None, None)):
        raise AssertionError("empty input with a constant question")
    a = stream((0, 7, 7, -3, 1, 7, "A", None))
    b = stream((1, None, b"x", "", 0, b"other", "B", 0))
    a({}, ())
    b({2: b"B", 4: 1}, (8, 7, 6, 2, 8))

    # Query 2 switches children while both return 7. Only the newly selected
    # child changes later, and the first demand comes through a grandparent.
    a({}, (8, 8))
    a({0: 1}, ())
    a({7: 1}, (9,))
    a({}, (8,))
    a({2: b"moved"}, (8, 6, 2))
    b({2: "B"}, ())

    # Query 6 switches from a nested question to an equal direct input.
    a({4: 0, 5: b"moved"}, (6,))
    a({5: "moved"}, ())
    a({}, (6, 6, 8))
    b({}, (2, 6, 7, 8, 2))

    # Several edits accumulate before the fallback branch is demanded.
    a({2: None, 3: b"temporary"}, ())
    a({3: "", 0: 0}, ())
    a({1: None, 4: 1}, ())
    a({3: b""}, (9, 9))
    a({}, (8, 4, 6, 2, 3, 8))
    a({1: 0, 6: 0}, (8, 4))
    a({1: ""}, (2,))
    a({1: 0}, (8, 2))
    for value in (b"", "", 0, None, 10**18, -10**18, 7, 7):
        a({1: value}, ())
        a({}, (7, 8, 0, 2, 4, 6, 8))
    b({0: 0, 3: None, 5: 0}, (8, 7, 4, 6, 9, 2))
    b({}, ())

    # A separately requested child can have a newer stamp than its parent,
    # even if no edits arrive with the parent's next request.
    c = stream((0, 1, 1, -1, 1, 0, "", 0))
    c({}, (6,))
    c({1: 2}, (0,))
    c({7: 1}, (9,))
    c({}, (6, 6))
    c({0: 1, 2: 2}, (2,))
    c({}, (6,))
    c({2: 3}, (6,))
    if any(not _same(actual, expected) for actual, expected in saved):
        raise AssertionError("a later frame changed an earlier answer")
    return len(saved) + 1


def _switch(make):
    # Exhaust all triples of binary states and vary which partial results
    # are requested in the middle. The selector is itself a question.
    def query(q, read, ask):
        return read(q) if q < 3 else ask(ask(2))

    states = tuple(product((0, 1), repeat=3))
    frames = 0
    for a, b, c in product(states, repeat=3):
        for middle in ((), (2,), (0, 1), (3, 3)):
            engine = make(a, 4, query)
            for data, requests in ((a, (3,)), (b, middle), (c, (3, 2, 3))):
                expected = tuple(data[data[2]] if q == 3 else data[q]
                                 for q in requests)
                if not _same(engine.apply(dict(enumerate(data)), requests), expected):
                    raise AssertionError("wrong result after switch")
                frames += 1
    return frames


def _code(x):
    if type(x) is int:
        return x
    if x is None:
        return 0
    return 2 * len(x) + (1 if type(x) is bytes else 2)


def _stress(make):
    # Twenty-four layers. Different inputs can fall in the same mask bucket.
    # Test changes separated by many requests and by many empty frames.
    width = 9
    size = 2057
    count = 24 * width
    choices = (None, b"", "", 0, 1, -7, b"xy", "xy", 10**18, -10**18, "\ud800")

    def query(q, read, ask):
        if q < width:
            return read(q)
        first = ask(q - width)
        base = (q // width - 1) * width
        other = ask(base + (q + _code(first)) % width)
        if other is None:
            return ask(q - width)
        if _code(other) % 3:
            return read((q * 103 + _code(first)) % size)
        return other

    rng = Random(90210)
    data = [rng.choice(choices) for _ in range(size)]
    engine = make(tuple(data), count, query)
    memo = {}

    def fresh(q):
        if q not in memo:
            memo[q] = query(q, data.__getitem__, fresh)
        return memo[q]

    for t in range(310):
        edits = {rng.randrange(size): rng.choice(choices) for _ in range(t % 13)}
        edits[t % 9 + 1024 * ((t // 9) % 3)] = rng.choice(choices)
        if t % 31 == 0:
            requests = tuple(reversed(range(count)))
        elif t % 17 < 4:
            requests = ()
        else:
            requests = (count - 1, rng.randrange(count),
                        count - 1, rng.randrange(count))
        for i, x in edits.items():
            data[i] = x
        memo.clear()
        expected = tuple(fresh(q) for q in requests)
        if not _same(engine.apply(edits, requests), expected):
            raise AssertionError(f"wrong layered result at frame {t}")
    return 310


def _stale(make):
    # At any instant just one even question can ask its predecessor. Over
    # time, obsolete traces can form a long chain that must never be followed.
    def query(q, read, ask):
        if q % 2:
            return read(0)
        if q and ask(q - 1) == q:
            return ask(q - 2)
        return 0

    top = 2600
    engine = make((0,), top + 1, query)
    for q in range(top, 0, -2):
        if not _same(engine.apply({0: q}, (q,)), (0,)):
            raise AssertionError("wrong guarded answer")
    if not _same(engine.apply({0: 0}, (top, top - 1)), (0, 0)):
        raise AssertionError("stale branch")
    return top // 2 + 1


def exercise(make):
    return verify(make) + _switch(make) + _stress(make) + _stale(make)


if __name__ == "__main__":
    from candidate import make

    print("OK.", exercise(make), "frames matched independent answers.")
