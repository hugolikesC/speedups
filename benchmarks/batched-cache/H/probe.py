"""Black-box checks for bounded batch reuse. Import audit and pass it run."""
from itertools import product


_VALUES = {
    "": None, "missing": None, "zero": 0, "one": 1, "nothing": "",
    "empty bytes": b"", "negative": -1, "large": 2**96 + 1, "blob": b"\x00\xff",
}


def _answer(key):
    return _VALUES.get(key, "value/" + key)


def _other(key):
    return ("different/" + key).encode()


def _lru(order, batch, capacity):
    """Plain list model, oldest first. Return the ordinary ordered miss trace."""
    misses = []
    for key in batch:
        if key in order:
            order.remove(key)
        else:
            misses.append(key)
            if len(order) == capacity:
                order.pop(0)
        order.append(key)
    return misses


def _cases():
    # Each row is a recipe. The iterator builds plain lists just in time.
    yield "no input", 1, (), "fresh"
    yield "empty", 1, ((), (), ()), "reuse"
    special = tuple(_VALUES) + ("A", "a", "a\0b", "é", "e\u0301", "  ", "水")
    rows = (special * 2, (), special[::-1], special[1:] + special[:1], ("zero",))
    for mode in ("fresh", "reuse", "returned"):
        yield "typed " + mode, 16, rows, mode
    yield "cold alternate", 16, rows, "alternate"
    yield "cold return", 16, rows, "reuse"

    # Opposite sides of a capacity-one eviction, both within and across batches.
    yield "one slot", 1, (("left", "right", "left"), ("left",), (), ("right",),
                          ("right", "right", "left"), ("left", "left")), "returned"
    yield "idle", 1, (("anchor",),) + ((),) * 513 + (("anchor",),), "reuse"
    yield "long hit", 3, (("anchor", "b", "c"), ("b", "c") * 2048, ("anchor",)), "reuse"
    gap = tuple((f"stream/{i}",) for i in range(257))
    yield "long eviction", 64, (("anchor",),) + gap + (("anchor",),), "fresh"
    scan = tuple(f"row/{i}" for i in range(1025))
    yield "long batch", 16, (
        ("zero", "anchor"), ("anchor",) + scan + ("zero", "anchor"),
        scan[-14:] + ("zero", "anchor"), scan[:1],
    ), "returned"
    yield "spare slots", 97, (scan[:83], scan[82::-1], scan[:83]), "fresh"

    # Every four-request word and split covers ties, promotions and empty edges.
    for k in (1, 2):
        for word in product(("aa", "bb", "cc"), repeat=4):
            for cut in range(5):
                yield f"split {word!r} at {cut}", k, (word[:cut], word[cut:], word), "reuse"

    # Rebuild a prefix for each suffix. No query used to inspect one boundary
    # can accidentally repair the order before a different suffix tests it.
    for k in (1, 2, 3, 5, 16, 64):
        ids = tuple(f"entry/{i}" for i in range(k))
        prefix = (("old",) + ids[::2] + ids[1::2], (), ids[::3][::-1] + ids[:1])
        order = []
        for row in prefix:
            _lru(order, row, k)
        for depth in range(k + 1):
            pressure = tuple((f"new/{i}",) for i in range(depth))
            survivors = tuple(order[depth:]) + tuple(row[0] for row in pressure)
            victims = tuple((x,) for x in order[:depth])
            yield f"pressure {depth}", k, prefix + pressure + (survivors,) + victims, "reuse"


class _Iterable:
    """Expose a one-pass iterable that itself has no next method."""

    def __init__(self, source):
        self.source = source

    def __iter__(self):
        return self.source


def _unchanged(saved):
    buf, snapshot, where = saved
    if len(buf) != len(snapshot) or any(x is not y for x, y in zip(buf, snapshot)):
        raise AssertionError(f"{where} caller buffer changed")


def _exercise(run, scenario, evaluate, answer, events, buffers, report):
    name, k, rows, mode = scenario
    delivered = issued = 0
    current = previous = None
    shared = []
    violations = []
    label = f"{name} K={k}"

    def fail(message):
        detail = f"{label} batch {delivered} {message}"
        violations.append(detail)
        raise AssertionError(detail)

    def remember(buf):
        buffers[id(buf)] = buf, tuple(buf), f"{label} batch {delivered}"

    def source():
        nonlocal issued, current
        for index, row in enumerate(rows):
            if index != delivered:
                fail("read future input before yielding")
            if events:
                fail("evaluated outside the active batch")
            if mode == "returned" and previous is not None:
                current = previous
            elif mode == "reuse":
                current = shared
            else:
                current = []
            if id(current) in buffers:
                _unchanged(buffers[id(current)])
            current[:] = [x.encode().decode() for x in row]
            remember(current)
            issued += 1
            yield current
        if delivered != len(rows):
            fail("read end of input before yielding")

    feed = source()
    iterator = run(evaluate, _Iterable(feed) if mode == "reuse" else feed, k)
    if iter(iterator) is not iterator:
        fail("did not return a one-pass iterator")
    report["primed_runs"] += int(issued != 0)
    order = []
    for row in rows:
        try:
            out = next(iterator)
        except StopIteration:
            fail("missing output batch")
        if violations:
            raise AssertionError(violations[0])
        if issued != delivered + 1:
            fail("yielded without the corresponding input")
        _unchanged(buffers[id(current)])
        if previous is not None:
            _unchanged(buffers[id(previous)])
        if type(out) is not list or len(out) != len(row):
            fail("wrong list type or length")
        if id(out) in buffers:
            fail("output aliases a caller buffer")
        for index, (key, value) in enumerate(zip(row, out)):
            wanted = answer(key)
            if type(value) is not type(wanted) or value != wanted:
                fail(f"wrong result or type at position {index} for {key!r}")

        requested = set(row)
        required = requested.difference(order)
        baseline = _lru(order, row, k)
        if any(fn is not answer or type(q) is not str or q not in requested for fn, q in events):
            fail("wrong evaluator or unrequested ID")
        calls = [q for _, q in events]
        missing = required.difference(calls)
        if missing:
            fail(f"skipped an ID absent at the LRU boundary, {min(missing)!r}")
        if len(calls) > len(baseline):
            fail(f"{len(calls)} evaluations exceed LRU's {len(baseline)}")
        report["matches_lru_trace"] &= calls == baseline
        report["min_calls"] += len(required)
        report["lru_calls"] += len(baseline)
        report["calls"] += len(calls)
        report["requests"] += len(row)
        report["batches"] += 1
        events.clear()

        if mode != "fresh":
            current[:] = ["edited/input"]
            out[:] = ["edited/output"] * (delivered % 3)
            remember(current)
        remember(out)
        previous = out
        delivered += 1

    for _ in range(2):
        try:
            next(iterator)
        except StopIteration:
            continue
        fail("extra output batch")
    if violations:
        raise AssertionError(violations[0])
    if events:
        fail("evaluated after the last output")
    report["runs"] += 1


def audit(run):
    """Check the batch-boundary track. Return a JSON-friendly report or raise."""
    events = []
    buffers = {}
    report = dict(track="batch", runs=0, batches=0, requests=0, calls=0,
                  min_calls=0, lru_calls=0, matches_lru_trace=True, primed_runs=0)

    def observe(answer):
        def evaluate(q):
            events.append((answer, q))
            return answer(q)
        return evaluate

    regular, alternate = observe(_answer), observe(_other)
    for scenario in _cases():
        callback, answer = (alternate, _other) if scenario[3] == "alternate" else (regular, _answer)
        _exercise(run, scenario, callback, answer, events, buffers, report)
    for saved in buffers.values():
        _unchanged(saved)
    return dict(ok=True, **report)
