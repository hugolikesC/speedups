"""Additional black-box checks for ordered mapping across changes of policy."""

from fractions import Fraction


class _Token:
    """Different original objects can denote the same key. All hashes collide."""

    __slots__ = ("label",)

    def __init__(self, label):
        self.label = label

    def __hash__(self):
        return 7

    def __eq__(self, other):
        return isinstance(other, _Token) and self.label == other.label


def _check(run, labels, project, failure=None):
    # The two NaNs never compare equal. A repeated reference to the same
    # NaN still addresses the same dictionary entry.
    keys = (
        (0, False, -0.0, 0j, Fraction(0)),
        (1, True, 1.0, 1 + 0j, Fraction(1)),
        (float("nan"),), (float("nan"),), (-1,), (-2,), (None,), (b"",),
        (float("nan"),),
    )
    answers = (None, False, b"a", b"b", (), b"", "none", 42, "new")
    if project:
        items = [[keys[k][i % len(keys[k])], i] for i, k in enumerate(labels)]
    else:
        items = [_Token(k) for k in labels]
    original = tuple(items)
    positions = {id(row): i for i, row in enumerate(original)}
    events = []
    failed = False
    late = False
    stop = len(labels) if failure is None else labels.index(8) + 1
    where = (len(items), project, stop, type(failure).__name__)

    def key(row):
        nonlocal late
        if failed and positions[id(row)] >= stop:
            late = True
        return row[0]

    def callback(row):
        nonlocal failed
        i = positions[id(row)]
        events.append(i)
        if failure is not None and labels[i] == 8:
            failed = True
            raise failure
        return answers[labels[i]]

    try:
        result = run(callback, items, key if project else None)
    except Exception as exc:
        converted = isinstance(failure, StopIteration) and isinstance(exc, RuntimeError)
        if failure is None or not (exc is failure or converted):
            raise AssertionError(("unexpected exception", where)) from exc
        if not failed or events[-1] != stop - 1 or late:
            raise AssertionError(("failure boundary", where))
    else:
        if failure is not None:
            raise AssertionError(("swallowed exception", where))
        values, count = result
        if type(values) is not list or values != [answers[k] for k in labels]:
            raise AssertionError(("ordered values", where))
        if type(count) is not int or count != len(events):
            raise AssertionError(("call count", where))

    if len(items) != len(original) or any(x is not y for x, y in zip(items, original)):
        raise AssertionError(("items changed", where))
    first = {}
    for i, row in enumerate(original[:stop]):
        first.setdefault(row[0] if project else row, i)
    if events != sorted(set(events)) or not set(first.values()).issubset(events):
        raise AssertionError(("call order or first occurrence", where))


def audit(run):
    """Allow direct, memoized and mixed strategies, including eager projection."""
    batches = exceptions = 0
    cycle = [0, 1, 4, 5] * 1026
    for project in (False, True):
        for n in (19, 20, 21, 95, 96, 97, 127, 128, 129, 593):
            _check(run, cycle[:n - 1] + [8], project)
            batches += 1
        for labels in (
            [0] * 16 + [1] * 13 + [2] * 13 + [3] * 4 + [7] + [3] * 8 + cycle[:93],
            [0, 1, 2, 2, 3, 3, 4, 5, 6, 7, 1] * 49,
            cycle[:4096] + [8, 0, 8, 1],
        ):
            _check(run, labels, project)
            batches += 1
        for i in (15, 16, 17, 80, 81, 95, 96, 319, 512, 527, 592, 593, 4096):
            exc = KeyError(i) if i in (17, 81, 96, 593) else StopIteration(("stop", i))
            suffix = [] if i in (80, 527, 4096) else [8, 0, 7, 2]
            _check(run, cycle[:i] + [8] + suffix, project, exc)
            batches += 1
            exceptions += 1
    return {"batches": batches, "exception_batches": exceptions}


def schedules(candidate):
    """Deterministic clock for control-flow tests only. Never used in benchmarks."""
    previous = candidate.clock
    ticks = 0

    def now():
        return ticks

    def evaluate(x):
        nonlocal ticks
        ticks += 25
        return x

    candidate.clock = now
    try:
        run = candidate.run
        assert run(evaluate, []) == ([], 0)
        for lag in (1, 5, 17, 64):
            cycle = [object() for _ in range(lag)]
            items = (cycle * (4096 // lag + 1))[:4093]
            values, calls = run(evaluate, items)
            assert len(values) == len(items)
            assert all(x is y for x, y in zip(values, items))
            assert calls < len(items)
            items[-71] = object()
            assert run(evaluate, items)[0] == items

        # Expensive recurring rows arrive after an initially sparse window.
        rows = [[i if i < 300 else 300 + i % 13, i] for i in range(4096)]
        visited = []

        def record(row):
            nonlocal ticks
            visited.append(row[1])
            ticks += 220 if row[0] < 300 else 3000
            return row[0]

        out, count = run(record, rows, key=lambda row: row[0])
        assert out == [row[0] for row in rows]
        assert count == len(visited) and visited == sorted(set(visited))
        assert 313 < count < len(rows)
        assert all(i in visited for i in range(313))

        # Force both a map sample and a map tail, checking failures in each.
        for stop in (150, 9000, None):
            calls = []

            def cheap(x):
                nonlocal ticks
                calls.append(x)
                ticks += 40 if x < 140 else 10
                if x == stop:
                    raise StopIteration("end")
                return x

            items = list(range(17000))
            try:
                result = run(cheap, items)
            except (StopIteration, RuntimeError):
                assert stop is not None and calls == items[:stop + 1]
            else:
                assert stop is None and result == (items, len(items)) and calls == items
    finally:
        candidate.clock = previous


if __name__ == "__main__":
    import runpy
    import sys
    import candidate

    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    print("Local audit", audit(candidate.run))
    schedules(candidate)
    print("Schedule checks passed")
    if len(sys.argv) > 1:
        print("Public audit", runpy.run_path(sys.argv[1])["audit"](candidate.run))
