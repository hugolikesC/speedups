"""Result, callback ordering, admission and exception checks."""

from sys import hash_info

import candidate


def _same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for actual, wanted in zip(got, expected):
        assert type(actual) is type(wanted)
        assert actual == wanted


def _examples():
    def units(record):
        return int(record.partition("/")[2])

    def cartons(count):
        return (count + 3) // 4

    rows = ("A/7", "B/1", "C/7", "A/7", "D/9")
    _same(candidate.run(units, cartons, rows), (2, 1, 2, 2, 3))
    _same(candidate.run(units, cartons, ()), ())
    _same(candidate.run(units, cartons, ("Q/0",)), (0,))
    _same(candidate.run(units, cartons, rows * 700), (2, 1, 2, 2, 3) * 700)


def _routes():
    items = tuple(range(10037))
    trace = []

    def prepare(x):
        trace.append(("p", x))
        return x + 1

    def finish(x):
        trace.append(("f", x))
        return -x

    _same(candidate.run(prepare, finish, items), tuple(-x - 1 for x in items))
    assert trace == [event for x in items for event in (("p", x), ("f", x + 1))]

    calls = []
    labels = (False, 0, None, -9, b"part", "part", True, 1)

    def group(x):
        calls.append(("p", x))
        return x % len(labels)

    def name(x):
        calls.append(("f", x))
        return labels[x]

    # A second run starts with no result from the preceding one.
    repeated = tuple(i % 19 for i in items)
    for batch, distinct in ((items, True), (repeated, False), (items, True)):
        calls.clear()
        _same(candidate.run(group, name, batch),
              tuple(labels[x % len(labels)] for x in batch))
        sources = [v for op, v in calls if op == "p"]
        middles = [v for op, v in calls if op == "f"]
        assert tuple(dict.fromkeys(sources)) == tuple(dict.fromkeys(batch))
        assert tuple(dict.fromkeys(middles)) == tuple(range(8))
        assert len(middles) < len(sources)
        if distinct:
            assert tuple(sources) == batch
        else:
            assert len(sources) < len(batch)

    collisions = tuple(i * hash_info.modulus for i in range(-7, 8)) + (-2, -1)
    _same(candidate.run(int, str, collisions * 190), tuple(map(str, collisions)) * 190)
    keys = lambda i: collisions[i % len(collisions)]
    _same(candidate.run(keys, str, items), tuple(str(keys(i)) for i in items))
    changing = items[:3300] + (5, 6, 7) * 700 + items + (1, 2, 3) * 1600
    _same(candidate.run(group, name, changing), tuple(labels[x % 8] for x in changing))


def _forbid(*args):
    raise AssertionError("unexpected operation on a guarded value")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = _forbid


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __getattribute__ = __repr__ = __eq__ = __hash__ = __bool__ = _forbid


class _Unhashable(metaclass=_Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = _forbid


class _Integer(int, metaclass=_Meta):
    __hash__ = __eq__ = __int__ = __bool__ = _forbid


class _Text(str, metaclass=_Meta):
    __hash__ = __eq__ = __str__ = __bool__ = _forbid


class _Bytes(bytes, metaclass=_Meta):
    __hash__ = __eq__ = __bytes__ = __bool__ = _forbid


class _Callable:
    __getattribute__ = __hash__ = __bool__ = _forbid

    def __call__(self, value):
        return value


def _mixed():
    guarded = (_Integer(1), _Text("A"), _Bytes(b"A"), _Opaque(), _Unhashable(),
               (1, _Unhashable()), None, False, True, 1.0, -0.0)
    calls = []

    def forward(v):
        calls.append(0)
        return v

    def report(v):
        calls.append(1)
        return type(v)

    # Only check type identity. Even equality of the metaclasses can raise.
    rows = guarded * 140
    outcome = candidate.run(forward, report, rows)
    assert calls == [0, 1] * len(rows)
    assert len(outcome) == len(rows)
    assert all(kind is type(v) for kind, v in zip(outcome, rows))

    for first in (b"A", "A", 1):
        group = (first,) * 12 + guarded + (b"A", "A", 1)
        sequence = group * 200
        for prepare, items in ((forward, sequence),
                               (lambda i: group[i % len(group)], tuple(range(len(sequence))))):
            result = candidate.run(prepare, report, items)
            assert type(result) is tuple and len(result) == len(sequence)
            assert all(kind is type(v) for kind, v in zip(result, sequence))
    # Arbitrary final values must stay opaque on cache hits too.
    results = candidate.run(int, lambda x: _Opaque(), (1, 2, 1) * 500)
    assert len(results) == 1500 and all(type(v) is _Opaque for v in results)

    identity = _Callable()
    for n in (63, 64, 65, 1023, 1024, 1025, 4095, 4096, 4097):
        originals = tuple(range(n))
        _same(candidate.run(identity, identity, originals), originals)
        repeats = tuple((None, b"X", "X", False, 0, 1.0)[i % 6] for i in originals)
        _same(candidate.run(identity, identity, repeats), repeats)


def _errors():
    target = -400
    # Short direct, prefix, cold tail, hot tail and intermediate-only reuse.
    for prefix in ((0,), (0, 1, 2), tuple(range(250)), (0, 1, 0) * 100,
                   tuple(range(900))):
        suffix = (10000,) if len(prefix) == 1 else tuple(range(10000, 11500))
        rows = prefix + (target,) + suffix
        for stage in ("p", "f"):
            for exception in (StopIteration, KeyError, ValueError):
                problem = exception("callback failure")
                trace = []

                def prepare(x):
                    assert x < 10000
                    trace.append(("p", x))
                    if x == target and stage == "p":
                        raise problem
                    return x % 3 if len(prefix) == 900 and x >= 0 else x

                def finish(v):
                    trace.append(("f", v))
                    if v == target:
                        raise problem
                    return None

                try:
                    candidate.run(prepare, finish, rows)
                except Exception as caught:
                    if exception is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is problem
                else:
                    raise AssertionError("callback failure was lost")
                assert trace[-1] == (stage, target)
                assert trace.count(("p", target)) == 1
                if stage == "f":
                    assert trace[-2] == ("p", target)


if __name__ == "__main__":
    _examples()
    _routes()
    _mixed()
    _errors()
    print("Pipeline results, cache eligibility, ordering and errors passed.")
