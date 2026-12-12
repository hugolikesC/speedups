"""Black-box contract checks for run(fn, items, key=None). Python 3.10+."""
import json
from itertools import product


def _require(ok, case, rule):
    if not ok:
        raise AssertionError(f"{case} — {rule}")


class _Collision:
    __slots__ = ("number",)

    def __init__(self, number):
        self.number = number

    def __eq__(self, other):
        return isinstance(other, _Collision) and self.number == other.number

    def __hash__(self):
        return 7


class _Callable:
    """A callable can itself be falsey and unhashable."""
    __slots__ = ("fn",)
    __hash__ = None

    def __init__(self, fn):
        self.fn = fn

    def __bool__(self):
        return False

    def __call__(self, x):
        return self.fn(x)


class _End(StopIteration):
    pass


class _Quiet(Exception):
    def __bool__(self):
        return False


def _stamp(x):
    """Retain originals so even an equal replacement has a different identity."""
    if type(x) is list:
        state = tuple(map(_stamp, x))
    elif type(x) is dict:
        state = tuple((_stamp(k), _stamp(v)) for k, v in x.items())
    elif type(x) is bytearray:
        state = bytes(x)
    elif type(x) is _Collision:
        state = _stamp(x.number)
    else:
        state = None  # Other generated items have only immutable contents.
    return id(x), state, x


def _trace(case, rows, required, calls):
    """Find an increasing identity embedding that covers every first key."""
    j = 0
    for i, item in enumerate(rows):
        if j < len(calls) and calls[j] is item:
            # A later occurrence of this very object cannot be mandatory.
            j += 1
        elif i in required:
            raise AssertionError(f"{case} — missed first occurrence at position {i} or reordered calls")
    _require(j == len(calls), case, "extra, reordered or synthesized callback argument")


def _batch(run, report, history, case, items, answer, key=None, *,
           fault=None, repeat=1, omit=False, keyword=False, objects=False):
    original = tuple(items)
    before = _stamp(items)
    rows_by_id = {entry[0]: entry for entry in before[1]}
    stop = len(items) if fault is None else fault[0] + 1
    prefix = original[:stop]
    if fault is None:
        expected = [answer(x) for x in original]
    else:
        victim, error = prefix[-1], fault[1]
        fault_key = victim if key is None else key(victim)
        args = error.args
        stop_value = error.value if isinstance(error, StopIteration) else None

    events, outputs = [], []
    projections = 0
    edited = False
    failed = late_projection = False
    watch = len(original) <= 16

    def guard(x, full):
        nonlocal edited
        if watch or full:
            if _stamp(items) != before:
                edited = True
        elif len(items) != len(original) or (
                id(x) in rows_by_id and _stamp(x) != rows_by_id[id(x)]):
            edited = True

    def observed(x):
        nonlocal failed
        events.append(x)
        guard(x, len(events) == start + 1 or (fault is not None and x is victim))
        if fault is not None and (x if key is None else key(x)) == fault_key:
            failed = True
            raise error
        return answer(x)

    # Eager projection is legal. Once fn fails, later rows must be ignored.
    def project(x):
        nonlocal projections, late_projection
        if failed and any(x is row for row in original[stop:]):
            late_projection = True
        guard(x, projections == first_projection)
        projections += 1
        return key(x)

    projection = project if key is not None else None
    if objects:
        observed = _Callable(observed)
        if projection is not None:
            projection = _Callable(projection)

    for _ in range(repeat):
        start = len(events)
        first_projection = projections
        failed = False
        try:
            if omit:
                result = run(observed, items)
            elif keyword:
                result = run(observed, items, key=projection)
            else:
                result = run(observed, items, projection)
        except Exception as caught:
            if fault is None:
                raise AssertionError(f"{case} — unexpected {type(caught).__name__}") from caught
            converted = isinstance(error, StopIteration) and isinstance(caught, RuntimeError)
            _require(caught is error or converted, case, "callback exception changed")
            _require(error.args == args, case, "callback exception payload changed")
            if caught is error and isinstance(error, StopIteration):
                _require(caught.value == stop_value, case, "StopIteration value changed")
            _require(len(events) > start and events[-1] is victim, case,
                     "missing fault or calls after the failure")
            _require(not late_projection, case, "projected a later item after callback failure")
        else:
            _require(fault is None, case, "swallowed a callback exception")
            _require(isinstance(result, tuple) and len(result) == 2, case, "expected a result pair")
            values, count = result
            _require(type(values) is list, case, "answers must be an exact list")
            _require(type(count) is int and count == len(events) - start, case, "incorrect call count")
            _require(values == expected, case, "wrong answers, order or length")
            outputs.append((values, expected))

        _require(not edited and _stamp(items) == before, case, "input changed")
        # Use actual dictionary semantics without prehashing fresh keys for run.
        seen = {}
        for i, item in enumerate(prefix):
            k = item if key is None else key(item)
            seen.setdefault(k, i)
        first = set(seen.values())
        if fault is not None:
            _require(stop - 1 in first, case, "invalid exception fixture")
        _trace(case, prefix, first, events[start:])
        report["batches"] += 1
        report["projected_batches"] += key is not None
        report["exception_batches"] += fault is not None
        report["empty_batches"] += not items
        report["positions"] += len(items)
        report["calls"] += len(events) - start

    n_calls, n_keys = len(events), projections

    def recheck():
        _require(len(events) == n_calls, case, "callback outside its batch")
        _require(projections == n_keys, case, "projection outside its batch")
        _require(_stamp(items) == before, case, "earlier input changed during a later run")
        for result, expected in outputs:
            _require(result == expected, case, "earlier answers changed during a later run")

    history.append(recheck)


def _mixed(x):
    return (None, b"", (), 0, "zero", False, (x, x + 1))[x % 7]


def audit(run):
    """Raise AssertionError on a violation and return JSON-compatible counts."""
    report = dict(batches=0, projected_batches=0, exception_batches=0,
                  empty_batches=0, positions=0, calls=0)
    history = []

    def check(*args, **kwargs):
        _batch(run, report, history, *args, **kwargs)

    check("omitted key, empty", [], _mixed, omit=True)
    check("projected empty", [], _mixed, lambda x: x, keyword=True)
    for n in range(5):
        for pattern in product(range(3), repeat=n):
            check(f"small {pattern}", [(x,) for x in pattern], lambda row: _mixed(row[0]))
    for n in (1, 2, 3):
        check(f"small projected {n}", [[x % 2, x] for x in range(n)],
              lambda row: (row[0], None), lambda row: row[0])
    check("unhashable items", [[2], [1], [2], [0]], lambda row: row[0] * 3,
          lambda row: row[0], keyword=True)
    check("projected None", [[None, 5], [8, 2], [None, 6], [9, 0], [8, 3]],
          lambda row: "absent" if row[0] is None else None, lambda row: row[0])
    check("same result across keys", [8, 3, 8, 6, 2, 6], lambda _: None)
    check("callable object", [3, 1, 1, 2, 5], _mixed, objects=True)
    check("all None", [None, None, None], lambda _: None, omit=True)
    check("falsey keys", [None, 0, "", b"", (), False, None, -1, -2, 1, True, 1.0],
          lambda x: {None: None, 0: "no", "": b"", b"": (), (): 5, -1: 6, -2: 7, 1: "yes"}[x])
    check("projected types", [True, 1, 1.0, False, 0, 0.0, True, 1.0],
          lambda x: (type(x).__name__, x), lambda x: (type(x), x))
    a, b = float("nan"), float("nan")
    check("identity keys", [a, b, a, b], lambda x: "a" if x is a else "b")
    check("collisions", [_Collision(i) for i in (3, 0, 1, 3, 1, 2, 0, 6, 4)],
          lambda x: (x.number, _mixed(x.number)), repeat=2)

    words = ("North", "north", "É", "E\u0301", "", "pine", "North", "pine", "ß", "ss")
    raw = [w.encode("utf-8") for w in words]
    check("text", [b.decode("utf-8") for b in raw], lambda s: (s, len(s)), omit=True)
    check("folded text", list(words), lambda s: s.casefold().encode(), str.casefold)
    shipments = [f"bay-{i if (i // 512) % 2 else i % 7}" for i in range(4097)]
    check("text phases", shipments, lambda s: (len(s), s.encode()), omit=True)
    check("binary", raw + [b"\x00", b"\xff", b"\x00"], lambda b: b[::-1], repeat=2)
    check("large integers", [0, 1, -1, -2, 2**140, -2**140, 1, 2**140],
          lambda n: n * 37 + 9, omit=True)
    common = bytearray(b"tag")
    rows = [{"data": [i, common, True], "revision": j} for j, i in enumerate((4, 0, 2, 0, 4, 1))]
    rows.extend((rows[0], rows[2], rows[1]))

    def field(row):
        return _Collision(row["data"][0])

    check("aliases", rows, lambda row: _mixed(row["data"][0]), field, repeat=2, objects=True)
    check("new operation", rows, lambda row: ("new", row["data"][0]), field)
    check("new projection", rows, lambda row: row["revision"] + 4, lambda row: row["revision"])

    for width in (8, 16, 32, 64, 128, 256):
        for n in (width - 1, width, width + 1):
            data = [i % 5 for i in range(n - 1)] + [-n]
            check(f"integer tail {n}", data, lambda x: x * x + x, omit=True)

    phases = {
        "distinct": range(513),
        "one run": [0] * 259,
        "unique then hot": list(range(128)) + [7, 4, 7, 2] * 96,
        "hot then unique": [7] * 128 + list(range(384)),
        "repeated phases": (list(range(81)) + [0, 4, 6] * 57) * 5,
    }
    for name, numbers in phases.items():
        check(name, [(i,) for i in numbers], lambda t: (t[0], _mixed(t[0])), omit=True)
        check(name + " projected", [[i, j] for j, i in enumerate(numbers)],
              lambda row: _mixed(row[0]), lambda row: row[0])

    for problem in (ValueError, KeyError, TypeError, IndexError,
                    RuntimeError, StopAsyncIteration, StopIteration):
        for at, n in ((0, 1), (0, 7), (4, 9), (8, 9), (129, 260)):
            keys = [i % 3 for i in range(n)]
            keys[at] = -91
            if at + 1 < n:
                keys[-1] = -91  # The same failing key may occur again later.
            name = f"{problem.__name__} at {at}/{n}"
            check(name, [(i,) for i in keys], lambda t: t[0] + 3,
                  fault=(at, problem("halt")), omit=True)
            check(name + " projected", [[i, j] for j, i in enumerate(keys)],
                  lambda t: t[0] + 3, lambda t: t[0], fault=(at, problem("halt")))

    for error in (StopIteration(), _End(), _Quiet()):
        check(type(error).__name__ + " without payload", [[4], [4], [1], [3]],
              lambda t: t[0], lambda t: t[0], fault=(2, error))

    for recheck in history:
        recheck()
    history.clear()
    return report


def _selfcheck():
    def direct(fn, items, key=None):
        return [fn(x) for x in items], len(items)

    def memo(fn, items, key=None):
        cache, out = {}, []
        for x in items:
            k = x if key is None else key(x)
            if k not in cache:
                cache[k] = fn(x)
            out.append(cache[k])
        return out, len(cache)

    def partial(fn, items, key=None):
        left, i = direct(fn, items[:3], key)
        right, j = memo(fn, items[3:], key)
        return left + right, i + j

    def truncates(fn, items, key=None):
        values = list(map(fn, items))
        return values, len(values)

    def reverses(fn, items, key=None):
        return [fn(x) for x in reversed(items)][::-1], len(items)

    def miscounts(fn, items, key=None):
        return [fn(x) for x in items], bool(items)

    def last_representative(fn, items, key=None):
        keys = items if key is None else list(map(key, items))
        last = dict(zip(keys, items))
        answers = {k: fn(x) for k, x in last.items()}
        return [answers[k] for k in keys], len(last)

    counts = {"direct": audit(direct), "memo": audit(memo), "partial": audit(partial)}
    for broken in (truncates, reverses, miscounts, last_representative):
        try:
            audit(broken)
        except AssertionError:
            continue
        raise AssertionError(f"undetected faulty example {broken.__name__}")
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    _selfcheck()
