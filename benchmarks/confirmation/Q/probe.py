"""Supplementary black-box diagnostics for run(fn, items, key=None)."""
from dataclasses import dataclass
from functools import cache
from itertools import chain
from sys import hash_info


def _trace(rows, groups, calls):
    """Return a violation, or None if some legal choice of positions exists."""
    first, by_id = {}, {}
    for i, x in enumerate(rows):
        first.setdefault(groups[i], i)
        by_id[id(x)] = groups[i]

    # The first call for each class has exactly one legal position.
    anchors = {}
    for j, x in enumerate(calls):
        if id(x) not in by_id:
            return "nonoriginal argument"
        g = by_id[id(x)]
        if g in first:
            i = anchors[j] = first.pop(g)
            if rows[i] is not x:
                return "wrong first representative"
    if first:
        return "missed first occurrence"

    # Fill optional positions from the right. Choosing a later valid slot
    # leaves at least as much room for every remaining call on its left.
    limit = len(rows)
    for j in reversed(range(len(calls))):
        if j in anchors:
            if anchors[j] >= limit:
                return "call order or multiplicity"
            limit = anchors[j]
        else:
            limit -= 1
            while limit >= 0 and rows[limit] is not calls[j]:
                limit -= 1
            if limit < 0:
                return "call order or multiplicity"
    return None


def _contents(obj):
    if type(obj) is dict:
        return tuple(chain.from_iterable(obj.items()))
    if type(obj) is list:
        return tuple(obj)
    return bytes(obj)


def _watch(items):
    """Hold each mutable fixture node once, preserving aliases and order."""
    nodes = {}
    pending = [items]
    while pending:
        obj = pending.pop()
        if type(obj) in (dict, list, bytearray, memoryview) and id(obj) not in nodes:
            children = _contents(obj)
            nodes[id(obj)] = obj, children
            if type(obj) in (list, dict):
                pending.extend(children)

    def changed():
        for obj, old in nodes.values():
            try:
                new = _contents(obj)
            except ValueError:  # A released memoryview is no longer usable.
                return True
            if type(obj) in (bytearray, memoryview):
                if new != old:
                    return True
            elif len(new) != len(old) or any(a is not b for a, b in zip(new, old)):
                return True
        return False

    return changed


@dataclass(frozen=True)
class _Token:
    index: int

    def __hash__(self):
        # CPython normalizes both to -2.
        return -1 if self.index % 2 else -2

    def __eq__(self, other):
        if not isinstance(other, _Token):
            return NotImplemented
        return (True,) if self.index == other.index else ()

    def __bool__(self):
        raise TypeError("a key need not have a truth value")


class _Callable:
    __slots__ = ("action",)
    __hash__ = None

    def __init__(self, action):
        self.action = action

    def __call__(self, item, /):
        return self.action(item)

    def __bool__(self):
        raise TypeError("a callable need not have a truth value")


class _Reply(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise TypeError("a result need not have a truth value")


class _Cancelled(BaseException):
    pass


def _matches(actual, expected):
    # Each class has one result type. For example False and 0 serialize
    # differently even though Python considers them equal.
    try:
        return (len(actual) == len(expected) and
                all(type(x) is type(y) and (x is y or x == y)
                    for x, y in zip(actual, expected)))
    except (Exception, _Cancelled):
        return False


def _batch(run, report, history, name, items, key=None, *, mode="", fault=None):
    rows = tuple(items)
    changed = _watch(items)
    classes = {}
    groups = [classes.setdefault(x if key is None else key(x), len(classes)) for x in rows]
    palette = (None, Ellipsis, NotImplemented, b"", frozenset(), False)
    values = [palette[g] if g < len(palette) else _Reply(("ok", g)) for g in range(len(classes))]
    stop, error = len(rows), None
    if fault is not None:
        pos, error = fault
        stop = pos + 1
        if groups.index(groups[pos]) != pos:
            raise AssertionError("fault must be on a first occurrence")
        payload = error.args
        value = error.value if isinstance(error, StopIteration) else None
        suffix_only = set(map(id, rows[stop:])) - set(map(id, rows[:stop]))

    calls = []
    projections = 0
    failed = late = edited = False

    def observe(x):
        nonlocal failed, edited
        calls.append(x)
        if len(rows) <= 20 or len(calls) == 1:
            edited |= changed()
        # The answer depends only on the key. An equal copy yields the
        # same answer but still fails the independent identity check.
        g = classes.get(x if key is None else key(x))
        if error is not None and g == groups[stop - 1]:
            failed = True
            raise error
        return g

    def project(x):
        nonlocal projections, late, edited
        projections += 1
        if len(rows) <= 20:
            edited |= changed()
        if failed and id(x) in suffix_only:
            late = True
        return key(x)

    def fn(x):
        g = observe(x)
        return None if g is None else values[g]

    projection = None if key is None else project
    expected = [values[g] for g in groups]
    if mode == "opaque":
        fn = _Callable(fn)
        if key is not None:
            projection = _Callable(project)
    elif mode in ("counter", "unit"):
        def fn(x):
            observe(x)
            return x + 1

        expected = [x + 1 for x in rows]
        if mode == "counter":
            # The callback exposes statistics for an unrelated cache.
            fn.cache_info = cache(abs).cache_info
    elif mode == "record":
        @dataclass(frozen=True, slots=True)
        class Record:
            cache_info: int

            def __post_init__(self):
                observe(self.cache_info)

        fn = Record
        expected = [Record(x) for x in rows]
        calls.clear()  # Reference construction is outside the observed run.
    elif mode == "nested":
        # Count each level separately. Only the inner answers affect fn.
        def fn(x):
            observe(x)
            label = f"inner {report['inner_batches'] + 1}"
            return _batch(run, report, history, label, [x, 0, x, 3, 0], mode="unit")

        expected = [(x + 1, 1, x + 1, 4, 1) for x in rows]

    if mode == "unit":
        report["inner_batches"] += 1
    else:
        report["batches"] += 1
        report["positions"] += len(rows)
        report["projected"] += key is not None
        report["expected_errors"] += error is not None
    caught = None
    try:
        result = run(fn, items, key=projection)
    except (Exception, _Cancelled) as exc:
        caught = exc
    count = len(calls)
    report["inner_calls" if mode == "unit" else "calls"] += count
    report["projections"] += projections

    def issue(rule, **detail):
        report["failures"].append(dict(case=name, rule=rule, observed=count, **detail))

    if edited or changed():
        return issue("input mutation")
    if failed and (not calls or calls[-1] is not rows[stop - 1]):
        return issue("continued after callback failure")
    if late:
        return issue("late projection of suffix")
    if caught is not None and (error is None or not failed):
        return issue("unexpected exception", exception=type(caught).__name__)
    violation = _trace(rows[:stop], groups[:stop], calls)
    if violation:
        return issue(violation)
    if error is not None:
        if caught is None:
            return issue("suppressed callback failure")
        converted = isinstance(error, StopIteration) and isinstance(caught, RuntimeError)
        altered = isinstance(error, StopIteration) and error.value != value
        if (caught is not error and not converted) or error.args != payload or altered:
            return issue("changed callback failure", exception=type(caught).__name__)
    else:
        if not isinstance(result, tuple) or len(result) != 2 or type(result[0]) is not list:
            return issue("result shape")
        answers, declared = result
        if type(declared) is not int or declared != count:
            return issue("call count", reported=declared if type(declared) is int else None)
        if not _matches(answers, expected):
            return issue("answers")

    before = projections

    def revisit():
        if len(calls) != count or projections != before:
            issue("invocation outside batch")
        elif changed():
            issue("earlier input mutation")
        elif error is None and not _matches(answers, expected):
            issue("earlier output mutation")

    history.append(revisit)
    if mode == "unit":
        return tuple(answers)


def audit(run):
    """Return a JSON-friendly diagnostic report. Each batch lists at most one finding."""
    report = dict(batches=0, positions=0, projected=0, expected_errors=0, calls=0,
                  projections=0, inner_batches=0, inner_calls=0, failures=[])
    history = []

    def check(*args, **kwargs):
        _batch(run, report, history, *args, **kwargs)

    # These records can compare equal even when their projected keys differ.
    typed = [[True], [1], [1.0], [True], [1], [None]]
    check("typed originals", [typed[i] for i in (0, 1, 0, 3, 2, 1, 5, 4, 2, 0)],
          lambda x: (type(x[0]), x[0]), mode="opaque")
    check("empty projection", [], lambda x: None, mode="opaque")
    check("all absent", [bytearray([i]) for i in range(79)], lambda x: None)
    shared = bytearray(b"data")
    logs = [{"tag": tag, "body": [shared]} for tag in ("A", "B", "a", "b", "B")]
    check("shared buffers", [logs[i] for i in (0, 1, 2, 0, 4, 3, 1, 2)],
          lambda x: x["tag"].casefold())
    # Comparing the two cyclic records directly can recurse. Their keys
    # are ordinary stable integers and require no such comparison.
    left, right = [4], [4]
    left.append(left)
    right.append(right)
    third = [6, left]
    check("cyclic originals", [left, right, third, left, third, right] * 29, lambda x: x[0])
    check("colliding tokens", [_Token((i * 7) % 17) for i in range(193)], mode="opaque")
    check("projected collisions", [[i % 31, i] for i in range(387)],
          lambda x: _Token(x[0]), mode="opaque")
    check("numeric aliases", [0, False, -0.0, 0j, 1.0, True, 1, 1 + 0j, -1, -2,
                              hash_info.modulus, -hash_info.modulus] * 13)
    check("buffer aliases", [b"ab", memoryview(b"ab"), b"", memoryview(b""), None] * 41)
    a, b = float("nan"), float("nan")
    check("identity in tuples", [(x,) for x in (a, b, a, a, b) * 37])
    check("recursive mapping", [7, 3, 7, 0, 2, 0, 3] * 5, mode="nested")
    for mode in ("counter", "record"):
        check("callback " + mode, [3], mode=mode)
        check("projected " + mode, [3, 3], lambda x: x, mode=mode)

    # First occurrence is determined by dictionary identity or equality.
    # The failing original also appears later, so cleanup may reproject it.
    for projected in (False, True):
        for pos, kind in ((0, _Cancelled), (17, KeyError), (68, StopIteration),
                          (133, StopAsyncIteration), (515, OverflowError)):
            nan = float("nan")
            data = [i % 7 for i in range(pos)] + [nan, 20, nan, 21]
            if projected:
                data = [[x] for x in data]
                data[pos + 2] = data[pos]
            key = (lambda x: x[0]) if projected else None
            label = ("projected " if projected else "plain ") + kind.__name__
            check(label, data, key, fault=(pos, kind(("batch", pos))))
    for revisit in history:
        revisit()
    report["ok"] = not report["failures"]
    return report
