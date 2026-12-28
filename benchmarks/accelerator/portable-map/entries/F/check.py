"""Correctness checks for single-call reuse and the strict fallback."""

import candidate


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def value(x):
    if x == -1:
        return None
    if x == -2:
        return False
    return 3 * x


def check(items, function, expected=None):
    calls = []

    def traced(x):
        calls.append(x)
        return function(x)

    want = tuple(map(function, items))
    if expected is not None:
        require(want == expected, "hand calculation")
    got = candidate.run(traced, items)
    require(type(got) is tuple and len(got) == len(want), "output shape")
    require(all(type(a) is type(b) and a == b for a, b in zip(got, want)), "values")
    require(tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items)), "first visits")
    # Each call must correspond to a later real input position.
    position = 0
    for x in calls:
        position = items.index(x, position) + 1
    return len(calls)


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Trap(metaclass=Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Number(int, metaclass=Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Text(str):
    __eq__ = __ne__ = __hash__ = forbidden


class Raw(bytes):
    __eq__ = __ne__ = __hash__ = forbidden


def fallback(items):
    seen = []

    def observe(x):
        seen.append(x)
        return type(x) is int

    got = candidate.run(observe, items)
    require(type(got) is tuple and len(got) == len(items), "fallback shape")
    require(all(a is (type(x) is int) for a, x in zip(got, items)), "fallback values")
    require(len(seen) == len(items), "fallback call count")
    require(all(x is y for x, y in zip(seen, items)), "fallback order")


def failures(items, bad):
    for error in (StopIteration, KeyError, ValueError):
        seen = []

        def fail(x):
            seen.append(x)
            if x == bad:
                raise error("intentional")
            return x

        wanted = RuntimeError if error is StopIteration else error
        try:
            candidate.run(fail, items)
        except wanted:
            prefix = items[:items.index(bad) + 1]
            require(seen[-1] == bad and seen.count(bad) == 1, "failure boundary")
            require(tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(prefix)), "failure order")
        else:
            raise AssertionError("callback error was swallowed")


def main():
    check((), value, ())
    check((-2, -1, 0, 2, 2), value, (False, None, 0, 6, 6))
    for n in (1, 31, 32, 63, 64, 1023, 1024, 1025, 2047, 2048, 2049):
        check(tuple((x * 7) % 41 for x in range(n)), value)
    page = tuple(range(1024))
    require(check(page + page + page[:33], value) == len(page), "repeated block")
    repeated = (-1, -2, 0, 1, 1 << 202, -(1 << 202)) * 850
    scan = tuple(range(10000, 16000))
    for items in (scan + repeated, repeated + scan, scan + repeated + scan):
        require(check(items, value) < len(items), "repeated region")
    require(check(scan + (12,) * 35, value) < len(scan) + 35, "late repetition")
    check(("wide", "detail", "", "Wide") * 900, str.upper)
    check((b"x", b"", b"y", b"x") * 900, bytes.upper)
    check((11,) * 2049, value)

    # Refill after a hit prefix, then cross the retention limit several times.
    hot = (0, 1, 2, 3) * 256
    new = hot[:96] + (4, 5, 6, 7) * 232
    cold = hot[:96] + tuple(range(1000, 1928))
    check(hot + new + cold + new, value)
    churn = tuple(x for i in range(12)
                  for x in (tuple(range(900*i, 900*i + 900)) + (0,) * 124))
    check(churn, value)

    for x in (True, 1.0, Number(1), {}, [], Trap()):
        fallback((1,) * 3072 + (x,))
        fallback((x,) * 100)
    fallback((True, 1, 1.0, False, 0) * 64)
    fallback(("s",) * 512 + (Text("s"),))
    fallback((b"s",) * 512 + (Raw(b"s"),))
    fallback(("s", b"s") * 256)

    failures((7,), 7)
    failures(page, 987)
    failures((9,) * 100, 9)
    failures(hot + new, 5)
    failures(hot + cold, 1051)
    failures(scan + repeated, -2)

    seen = []

    def record(x):
        seen.append(x)
        return x

    for _ in range(2):
        seen.clear()
        require(candidate.run(record, hot) == hot and seen == [0, 1, 2, 3], "fresh call")
    print("ok")


if __name__ == "__main__":
    main()
