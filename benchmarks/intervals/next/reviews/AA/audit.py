"""Differential audit for valid interval operations on a synthetic print queue."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


class _Box(tuple):
    __slots__ = ()
    __hash__ = None

    def _opaque(self, *args):
        raise AssertionError("evaluator inspected a private value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _opaque
    __len__ = __iter__ = __getitem__ = __bool__ = _opaque


def _read(box):
    return tuple.__getitem__(box, 0)


def _scan(piece, offset, mode):
    assert type(piece) is tuple and piece
    elapsed = completion = 0
    for slot, job in enumerate(piece, offset):
        mode, work = _read(job)[mode]
        elapsed += slot + 1 + work
        completion += elapsed
    return mode, _Box(((len(piece), elapsed, completion),))


def _join(left, right):
    if left is None:
        return right
    if right is None:
        return left
    n, a, x = _read(left)
    m, b, y = _read(right)
    return _Box(((n + m, a + b, x + y + m * a),))


def _decode(result):
    if result is None:
        return None
    assert type(result) is tuple and len(result) == 2
    state, value = result
    assert type(state) is int
    if value is None:
        return state, None
    assert type(value) is _Box
    fields = _read(value)
    assert type(fields) is tuple and len(fields) == 3
    assert all(type(x) is int for x in fields)
    return state, fields


def _huge(row, slot, count):
    # Fixed test fixture from mode 16. The three approach jobs are followed
    # by complete rotations and a possible partial rotation starting at 13.
    cycle = (13, 14, 15, 11, 12)
    lead = [row[s][1] + slot + 1 for s in (16, 17, 18)]
    ring = [row[s][1] + slot + 1 for s in cycle]
    turns, extra = divmod(count - 3, 5)
    elapsed = sum(lead)
    total = sum(sum(lead[:i]) for i in (1, 2, 3))
    total += turns * sum(sum(ring[:i]) for i in range(1, 6))
    total += 5 * (turns * elapsed + sum(ring) * turns * (turns-1) // 2)
    elapsed += turns * sum(ring)
    for cost in ring[:extra]:
        elapsed += cost
        total += elapsed
    return cycle[extra], (count, elapsed, total)


def _expected(data, op, args):
    if op == "clear":
        return None
    if op == "replace":
        for pos, row in args[0]:
            data[pos] = row
        return None
    i, bound, mode = args
    if op == "repeat" and bound > 512:
        assert mode == 16 and i == 7
        return _huge(data[i], i, bound)
    slots = range(i, bound) if op == "query" else (i,) * bound
    durations = []
    for pos in slots:
        mode, cost = data[pos][mode]
        durations.append(cost + pos + 1)
    if not durations:
        return mode, None
    # Each job contributes to its own finish and every subsequent finish.
    n = len(durations)
    return mode, (n, sum(durations), sum((n-j)*t for j, t in enumerate(durations)))


def _job(number, states=1):
    return tuple(((s + number) % states, 1 + (number * 7 + s * 3) % 29)
                 for s in range(states))


def _route(extra):
    destinations = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
                    13, 14, 15, 11, 17, 18, 13, 20, 2, 22, 21, 23)
    return tuple((end, s + 1 + extra) for s, end in enumerate(destinations))


def _ordinary(n):
    # Extend, then overlap both ends to populate a clipped final block.
    for lo, hi in ((7, 39), (2, 45), (0, n), (0, n-1), (1, n), (n, n)):
        yield "query", lo, hi, 0
    for k, slot in enumerate((12, 13, 12, 11, 52, 51, 50, 0, 4, 1, 31, 32, 33)):
        yield "repeat", slot, 17, 0
        yield "replace", ((slot, _job(101)), (slot, _job(k+70)))
        yield "query", 0, n, 0
        yield "repeat", slot, 17, 0
        yield "query", 9, 40, 0
        yield "query", 1, n, 0
    yield "replace", ()
    yield "replace", tuple((i, _job(2*i)) for i in range(0, n, 5))
    yield "query", 0, n, 0
    yield "clear",
    yield "query", 0, n, 0


def _adverse(n):
    for count in (0, 1, 8, 9, 10, 15, 16, 35):
        yield "repeat", 7, count, 0
    # Join both a known transient and a non-origin point in a known cycle.
    for start in (16, 19, 20, 18, 13, 14, 15, 21, 23, 0):
        for count in (37, 2, 8, 9, 11, 127):
            yield "repeat", 7, count, start
    for count in (2**62, 2**63 - 1):
        yield "repeat", 7, count, 16
    for k in range(30):
        yield "query", k % 4, n - k % 7, k % 24
        yield "query", 3, n, (k * 5) % 24
        if k % 5 == 0:
            yield "replace", ((7, _route(90)), (7, _route(k + 1)))
            yield "repeat", 7, 2**63 - 1, 16
        yield "query", 0, n, k % 24
    # Cross the per-run answer limit, the position limit and the range limit.
    for count in range(2, 134):
        yield "repeat", 7, count, 13
    for i in range(n):
        yield "repeat", i, 2, 0
    for i in range(260):
        yield "query", i % n, i % n + 1, i // n
    yield "replace", ((7, _route(3)), (n-1, _job(96, 24)))
    yield "repeat", 7, 2**63 - 1, 16
    yield "clear",
    yield "query", 0, n, 21
    yield "repeat", 7, 2**63 - 1, 16


def _run(name, base, factory, data, width, states, operations):
    items = tuple(_Box((row,)) for row in data)
    config = dict(width=width, states=states)
    control = base(items, _scan, _join, None, **config)
    subject = factory(base, items, _scan, _join, None, **config)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, (op, *args) in enumerate(operations, 1):
        counts[op] += 1
        expected = _expected(data, op, args)
        if op == "replace":
            args = (tuple((p, _Box((row,))) for p, row in args[0]),)
        for which, engine in (("base", control), ("candidate", subject)):
            reply = getattr(engine, op)(*args)
            actual = _decode(reply)
            assert actual == expected, (name, number, which, op, expected, actual)
            if expected is not None:
                saved.append((number, which, reply, expected))
    del control, subject, engine
    for number, which, reply, expected in saved:
        assert _decode(reply) == expected, (name, number, which, "changed saved reply")
    print(name, sum(counts.values()), counts, "saved replies checked", len(saved))


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = _load("interval_control", original).Interval
    factory = _load("tested_evaluator", candidate).make
    data = [_job(i) for i in range(53)]
    _run("ordinary", base, factory, data, 5, 1, _ordinary(len(data)))
    data = [_job(i, 24) for i in range(133)]
    data[7] = _route(0)
    _run("adverse", base, factory, data, 3, 24, _adverse(len(data)))


if __name__ == "__main__":
    main(*argv[1:])
