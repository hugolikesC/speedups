"""Check ordered results and actual callback counts on generated batches.

The observer records calls without changing their result. This suite checks
correctness only, and should never be used for timing.
"""

from fractions import Fraction
from itertools import chain

from candidate import run


class Collision:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value

    def __hash__(self):
        return -2

    def __eq__(self, other):
        return type(other) is Collision and self.value == other.value

    def __bool__(self):
        raise AssertionError("key values need not have a truth value")


class Twin:
    """All instances compare equal but an explicit projection separates them."""
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        return type(other) is Twin

    def __hash__(self):
        return 1


class FalseCallable:
    __hash__ = None

    def __init__(self, f):
        self.f = f

    def __bool__(self):
        return False

    def __call__(self, item):
        return self.f(item)


class CallbackError(BaseException):
    pass


def _require(condition, label, message):
    if not condition:
        raise AssertionError((label, message))


def _value(k):
    return (None, False, 0, b"", "", (), -1, (None,), ("hit", k))[k % 9]


def _check(run, totals, label, items, answer, key=None, *,
           fail=None, error=None, falsey=False, snapshot=None, rounds=1):
    """Allow every duplicate evaluation policy consistent with the contract."""
    originals = tuple(items)
    saved = snapshot(items) if snapshot else None
    keys = [key(x) if key is not None else x for x in originals]
    first = {}
    for i, k in enumerate(keys):
        first.setdefault(k, i)
    if fail is not None:
        eligible = {id(x) for x in originals[:fail + 1]}
        _require(first[keys[fail]] == fail, label, "invalid exception fixture")
    required = {i for i in first.values() if fail is None or i <= fail}
    expected = [answer(x) for x in originals] if fail is None else None
    positions = []
    violations = []
    raised = False

    def observed(x):
        nonlocal raised
        if raised:
            violations.append("fn called after exception")
        # Greedy alignment handles multiple occurrences of one object, even
        # when some of its occurrences legitimately skipped execution.
        i = positions[-1] + 1 if positions else 0
        while i < len(originals) and originals[i] is not x:
            i += 1
        if i == len(originals):
            violations.append("not an original item in increasing position order")
            raise AssertionError((label, violations[-1]))
        positions.append(i)
        if len(items) != len(originals) or items[i] is not x:
            violations.append("batch changed during callback")
        if i == fail:
            raised = True
            raise error
        return answer(x)

    def projected(x):
        if raised or (fail is not None and id(x) not in eligible):
            violations.append("projection beyond the failing position")
        return key(x)

    fn = FalseCallable(observed) if falsey else observed
    project = None if key is None else projected
    if falsey and project is not None:
        project = FalseCallable(project)
    previous = None
    for _ in range(rounds):
        positions.clear()
        violations.clear()
        raised = False
        try:
            result = run(fn, items, project)
        except BaseException as exc:
            if error is None:
                raise
            wrapped = isinstance(error, StopIteration) and isinstance(exc, RuntimeError)
            _require(raised and (exc is error or wrapped), label, "wrong exception")
            totals["exceptions"] += 1
        else:
            _require(error is None, label, "callback exception suppressed")
            answers, calls = result
            _require(type(answers) is list and type(calls) is int,
                     label, "result types")
            _require(calls == len(positions), label, "wrong call count")
            _require(answers == expected, label, "wrong result order or values")
            _require(all(type(a) is type(b) for a, b in zip(answers, expected)),
                     label, "confused equal results of different types")
            if previous is not None:
                _require(previous == expected, label, "previous result changed")
            previous = answers
        _require(not violations, label, violations)
        _require(required.issubset(positions), label, "missed first occurrence")
        _require(len(items) == len(originals) and
                 all(x is y for x, y in zip(items, originals)), label, "mutated batch")
        if snapshot:
            _require(snapshot(items) == saved, label, "mutated record")
        totals["batches"] += 1
        totals["calls"] += len(positions)


def audit(run):
    """Test a supplied run(fn, items, key=None), returning observer totals."""
    totals = dict(batches=0, calls=0, exceptions=0)

    def check(*args, **kwargs):
        _check(run, totals, *args, **kwargs)

    _require(run(lambda x: x, []) == ([], 0), "empty", "default projection")
    _require(run(lambda x: x, [b"a", b"b"]) == ([b"a", b"b"], 2),
             "nonempty", "default projection")
    check("empty", [], lambda x: x)
    check("empty projected", [], lambda x: x, lambda x: x, falsey=True)
    check("single", [None], lambda x: None, rounds=2)
    check("sentinels", [None, (), b"", "", -1, -2, 0] * 40, lambda x: x)
    mixed = [False, 0, 0.0, Fraction(0), True, 1, 1.0, 1 + 0j, Fraction(1), -1, -2]
    check("numeric aliases", mixed * 27, lambda x: _value(int(x.real)))
    check("same item", [Collision(1)] * 513, lambda x: None, rounds=2)
    check("unequal collisions", [Collision(i % 43) for i in range(513)],
          lambda x: _value(x.value), rounds=2)
    check("equal items, unequal projections", [Twin(i % 23) for i in range(513)],
          lambda x: (x.value,), lambda x: Collision(x.value), falsey=True)
    check("opaque projection", [[i] for i in range(257)],
          lambda x: _value(x[0] % 13), lambda x: Collision(x[0] % 13),
          falsey=True, snapshot=lambda rows: [tuple(r) for r in rows])
    check("all projected None", [[i] for i in range(257)],
          lambda x: None, lambda x: None, falsey=True)

    # Switch between scarce and frequent repeats. End with a duplicate in
    # one direction and a new key in the other.
    for n in (1, 2, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128,
              129, 255, 256, 257, 511, 512, 513, 1023, 1024, 1025, 1039, 1040,
              1041, 4097, 4111, 4112, 4113, 8209):
        cut = n // 2
        codes = list(chain(range(cut), (i % 7 for i in range(n - cut))))
        codes[-1] = cut - 1 if cut else 0
        rows = [{"k": k, "data": [i, k]} for i, k in enumerate(codes)]
        check(("unique to repeated", n), rows, lambda x: (x["k"],),
              lambda x: x["k"],
              snapshot=lambda xs: [(tuple(x), x["k"], tuple(x["data"])) for x in xs])
        values = [0] * cut + list(range(n - cut))
        values[-1] = n + 17
        words = [str(k).zfill(8).encode() for k in values]
        check(("repeated to unique", n), words, lambda x: (int(x),))

    for exc in (StopIteration, KeyError, TypeError, RuntimeError, StopAsyncIteration,
                CallbackError):
        for n, fail in ((1, 0), (17, 0), (33, 16), (513, 511), (1025, 1024)):
            for projected in (False, True):
                codes = [i % 5 if i < fail else i + 13 for i in range(n)]
                data = [[k, i] for i, k in enumerate(codes)] if projected else [
                    str(k).zfill(5).encode() for k in codes]
                key = (lambda r: r[0]) if projected else None
                check((exc.__name__, n, fail, projected), data, lambda x: None, key,
                      fail=fail, error=exc("marker"))

    # A direct suffix after a long run of misses must also propagate failure.
    for n in (257, 4097, 8193):
        for fail in (n // 2, n - 1):
            for projected in (False, True):
                codes = list(range(n))
                codes[-1] = fail
                data = [[k, i] for i, k in enumerate(codes)] if projected else [
                    str(k).zfill(5).encode() for k in codes]
                key = (lambda r: r[0]) if projected else None
                check(("sparse failure", n, fail, projected), data, lambda x: None, key,
                      fail=fail, error=StopIteration("marker"))
    return totals


def cheap_checks():
    """Use cheap callbacks without an observer, including errors in the tail."""
    for n in (0, 1, 6, 7, 8, 9, 31, 64, 256, 1024, 4113, 9001):
        rows = [i.to_bytes(4, "little") for i in range(n)]
        result = run(len, rows)
        _require(result == ([4] * n, n), ("unique", n), "cheap result or count")
        repeated = [[i % 7] for i in range(n)]
        answers, calls = run(lambda row: row[0], repeated, lambda row: row[0])
        _require(answers == [i % 7 for i in range(n)] and min(7, n) <= calls <= n,
                 ("repeats", n), "cheap projection")
    for fail in (0, 1, 2, 3, 15, 16, 63, 64, 1039, 1040, 4112, 8208):
        for project in (None, tuple):
            items = [(i,) for i in range(8210)]
            items[fail] = ()
            try:
                run(lambda x: next(iter(x)), items, project)
            except (StopIteration, RuntimeError):
                continue
            raise AssertionError(("silent truncation", fail))


def nested_check():
    """Each projected batch needs its own current item and answer table."""
    def nested(row):
        inner = [[row[0] + i % 3] for i in range(23)]
        values, _ = run(lambda x: x[0] ** 2, inner, lambda x: x[0])
        return tuple(values)

    rows = [[i % 11] for i in range(67)]
    expected = [tuple((i % 11 + j % 3) ** 2 for j in range(23)) for i in range(67)]
    values, calls = run(nested, rows, lambda x: x[0])
    _require(values == expected and 11 <= calls <= len(rows),
             "nested", "state leaked across calls")


if __name__ == "__main__":
    totals = audit(run)
    cheap_checks()
    nested_check()
    print(f"Passed {totals['batches']} observed batches including "
          f"{totals['exceptions']} exceptions, plus default, cheap and nested cases.")
