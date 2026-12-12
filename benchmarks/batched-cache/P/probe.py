"""Black-box LRU boundary checks using cold replays and singleton probes."""
from typing import NamedTuple


_VALUES = (None, 0, b"", "", -1, 2**84, b"\x00\xff", "café")


def _value(key):
    # Many different IDs give equal answers. The callback log identifies the hits.
    return _VALUES[sum(map(ord, key)) % len(_VALUES)]


class _Step(NamedTuple):
    ids: tuple
    requested: frozenset
    missing: frozenset
    expected: tuple


def _step(ids, old=()):
    requested = frozenset(ids)
    return _Step(ids, requested, requested.difference(old), tuple(map(_value, ids)))


def _matches(row, values):
    return len(row) == len(values) and all(
        type(a) is type(b) and a == b for a, b in zip(row, values)
    )


def _drive(run, capacity, steps, label, reuse=False):
    """A new iterator, evaluation log, and list copies for every continuation."""
    position, active = 0, -1
    payload, calls, history, inputs = [], {}, [], {}
    invocations = 0

    def fail(why):
        raise AssertionError(f"K={capacity}, {label}, batch {position + 1}: {why}")

    def feed():
        nonlocal active, payload
        for i, step in enumerate(steps):
            if position != i:
                fail("consumed another batch before yielding")
            active = i
            # Equal multi-character IDs need not be identical string objects.
            copy = [("!" + q)[1:] for q in step.ids]
            if reuse:
                if i and payload != ["caller edit"]:
                    fail("changed a returned request list")
                payload[:] = copy
            else:
                payload = copy
            inputs[id(payload)] = payload, step.ids
            yield payload
        if position != len(steps):
            fail("looked past the final batch before yielding")
        active = -1

    def evaluate(key):
        nonlocal invocations
        if (active != position or type(key) is not str
                or key not in steps[active].requested):
            fail(f"unrequested evaluation of {key!r}")
        calls[key] = calls.get(key, 0) + 1
        invocations += 1
        return _value(key)

    answers = run(evaluate, feed(), capacity)
    if iter(answers) is not answers:
        fail("run must return an iterator")
    end = object()
    returned = set()
    for step in steps:
        row = next(answers, end)
        if active != position or row is end:
            fail("missing batch or result")
        if not _matches(payload, step.ids):
            fail("mutated a request list")
        if type(row) is not list or id(row) in inputs or id(row) in returned:
            fail("expected a fresh plain output list")
        returned.add(id(row))
        if not _matches(row, step.expected):
            fail(f"wrong output type, value, or order for {step.ids!r}")
        if len(step.ids) == 1:
            key = step.ids[0]
            expected_calls = int(key in step.missing)
            actual = calls.get(key, 0)
            if actual != expected_calls:
                fail(f"{key!r} expected {expected_calls} calls, observed {actual}")
        elif not step.missing.issubset(calls):
            fail(f"missing first evaluations for {step.missing.difference(calls)!r}")
        if reuse:
            payload[:] = ["caller edit"]
            inputs[id(payload)] = payload, tuple(payload)
            row[:] = [position, "output edited"]
        history.append((row, tuple(row) if reuse else step.expected))
        position += 1
        calls.clear()
    if next(answers, end) is not end:
        fail("unexpected extra output")
    if any(not _matches(batch, ids) for batch, ids in inputs.values()):
        fail("changed an earlier request list")
    if any(not _matches(row, expected) for row, expected in history):
        fail("changed an earlier output list")
    return invocations


def _streams(k):
    keys = ("", "\x00", "é", "e\u0301", "0", "None", "x/y", "x\ny") + tuple(
        f"slot/{i}" for i in range(2 * k + 4)
    )
    full, new = keys[:k], keys[k:2 * k + 2]
    recent = full[-1], full[0], full[-1]
    yield "panel", ((), full[:(k + 1) // 2], full, full[::-1], full[-1:],
                    recent * (k // 2 + 1), (full[0], new[0], full[0]), ())
    # The same flat sequence crosses the capacity and returns to earlier IDs.
    parts = (full, new[:-1], (), (full[0], new[0], full[0], new[-1], new[0]))
    yield "overflow", (sum(parts, ()),)
    yield "split", parts


def _continuations(k, order, seen):
    """Try immediate membership, then both sides of each eviction threshold."""
    pressure = tuple(f"fill/{i}" for i in range(k + 1))
    singles = tuple(_step((q,)) for q in pressure)
    for q in (*seen, pressure[-1]):
        yield "membership", repr(q), (_step((q,), order),)
    free = k - len(order)
    for rank, q in enumerate(order):
        for count in (free + rank, free + rank + 1):
            if not count:  # Already tested by the immediate probe.
                continue
            hit = count == free + rank
            last = _step((q,), (q,) if hit else ())
            detail = f"rank {rank}, {count} new IDs"
            yield "single", detail, singles[:count] + (last,)
            if count > 1:
                yield "grouped", detail, (_step(pressure[:count]), last)


def audit(run):
    """Check observable batch boundaries and return a JSON-friendly report.

    Singleton probes require zero evaluator calls on a hit and one on a miss.
    Multi-request service may use within-batch scratch or strict LRU.
    """
    sizes = (1, 2, 3, 5, 16, 64)
    counts = dict(boundaries=0, membership=0, edited=0, single=0, grouped=0, runs=0, calls=0)
    for k in sizes:
        def play(steps, name, reuse=False):
            counts["calls"] += _drive(run, k, steps, name, reuse)
            counts["runs"] += 1

        play((), "empty input")
        for name, stream in _streams(k):
            prefix, order, seen = (), [], {}
            for i, ids in enumerate(stream, 1):
                prefix += (_step(ids, order),)
                # The reference updates recency one occurrence at a time.
                for q in ids:
                    seen[q] = None
                    if q in order:
                        order.remove(q)
                    order.append(q)
                    if len(order) > k:
                        order.pop(0)
                counts["boundaries"] += 1
                for kind, detail, suffix in _continuations(k, order, seen):
                    label = f"{name} prefix {i}, {kind} {detail}"
                    play(prefix + suffix, label)
                    counts[kind] += 1
                    if kind == "membership":
                        play(prefix + suffix, label + " with caller edits", True)
                        counts["edited"] += 1
            play(prefix, name)
            play(prefix, name + " with caller edits", True)
    return dict(ok=True, capacities=list(sizes), **counts)
