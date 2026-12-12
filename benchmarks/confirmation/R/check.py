"""Exercise the fixed controls on synthetic keys, projections and exceptions."""
if __package__:
    from .controls import bulk, compact, tight
else:
    from controls import bulk, compact, tight


class Token:
    """Distinct objects can compare equal. Unequal tokens collide too."""

    def __init__(self, n):
        self.n = n

    def __hash__(self):
        return 1

    def __eq__(self, other):
        return type(other) is Token and self.n == other.n


class Callable:
    __hash__ = None

    def __init__(self, fn):
        self.fn = fn

    def __bool__(self):
        return False

    def __call__(self, item):
        return self.fn(item)


def identical(actual, expected):
    return len(actual) == len(expected) and all(a is b for a, b in zip(actual, expected))


def example(run, keys, projected):
    rows = [[k, i] for i, k in enumerate(keys)] if projected else list(keys)
    project = Callable(lambda row: row[0]) if projected else None
    if projected and len(rows) > 10:
        rows[9] = rows[0]  # Two actual positions share an unhashable object.
        keys = [row[0] for row in rows]
    original = rows[:]
    values, seen, first = (None, False, 0, (), b"", (3, 4), object()), {}, []
    for row, k in zip(rows, keys):
        if k not in seen:
            first.append(row)
            seen[k] = values[len(first) % len(values)]
    expected = [seen[k] for k in keys]
    calls = []

    def fn(row):
        calls.append(row)
        return seen[row[0] if projected else row]

    out, n = run(Callable(fn), rows, key=project)
    assert type(out) is list and identical(out, expected)
    assert type(n) is int and n == len(calls)
    assert identical(calls, rows if run is tight else first)
    assert identical(rows, original)
    if projected:
        assert all(row[0] is k and row[1] == (0 if i == 9 and len(rows) > 10 else i)
                   for i, (row, k) in enumerate(zip(rows, keys)))
    again, count = run(lambda x: "fresh", rows, project)
    assert again == ["fresh"] * len(rows) and count == n
    assert identical(out, expected)


def fault(run, at, projected, error):
    keys = [i % 5 for i in range(at)] + [-1, 7, -1]
    rows = [[k, i] for i, k in enumerate(keys)] if projected else [(k,) for k in keys]
    calls = []
    failed = False

    def fn(row):
        nonlocal failed
        assert not failed
        calls.append(row)
        if row[0] == -1:
            failed = True
            raise error
        return row[0]

    def project(row):
        assert not failed
        return row[0]

    try:
        run(fn, rows, project if projected else None)
    except Exception as caught:
        assert caught is error
    else:
        raise AssertionError("callback failure was swallowed")
    prefix = rows[:at + 1] if run is tight else rows[:min(at, 5)] + [rows[at]]
    assert identical(calls, prefix)


def nested(run):
    def key(row):
        assert run(lambda v: v + 1, [3])[0] == [4]
        return row[0]

    def fn(row):
        return run(lambda x: x[0] * 2, [row], key)[0][0]

    assert run(fn, [[4], [7], [4]], key)[0] == [8, 14, 8]


def main():
    if not __debug__:
        raise RuntimeError("Run the checks without -O")
    a, b = float("nan"), float("nan")
    mixed = [a, a, b, True, 1, 1.0, False, 0.0, b"", None, (), -2, -1, 2**130]
    for run in (tight, bulk, compact):
        nested(run)
        for projected in (False, True):
            example(run, mixed, projected)
            example(run, [None, 1, None], projected)
            for n in (0, 1, 2, 511, 512, 513, 1023, 1024, 1025):
                example(run, [Token(i % 17) for i in range(n)], projected)
            for at in (0, 1, 510, 511, 512, 513, 1023, 1024):
                for exc in (ValueError, KeyError, StopIteration, RuntimeError):
                    fault(run, at, projected, exc("test"))
        print(run.__name__, "passed identity, counts, nesting and exception checks")


if __name__ == "__main__":
    main()
