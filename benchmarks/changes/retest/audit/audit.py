"""Extra contract checks for read-only functions over an edit journal.

Import audit(run). No benchmark implementations or application data are loaded.
"""
from random import Random


def _direct(q, read):
    return read(q)


def _nonempty():
    ids = list(map(str, range(24)))
    return {q: 0 for q in ids}, [
        ({}, ids),
        ({"0": 9}, list(map(str, range(25, 41)))),
        ({}, ["0"]),
        ({q: 42 for q in ids[3:]}, ids),
    ]


def _duplicates():
    ids = ["0"] * 4 + ["1"]
    return {"0": 0, "1": 1}, [
        ({}, ids), ({"0": 11}, ids), ({"0": 12}, ids),
        ({"0": 13}, []), ({}, ["0"]), ({"1": 14}, ids),
    ]


REGRESSIONS = {"nonempty": _nonempty, "duplicates": _duplicates}


def _route(q, read):
    if q == "!":
        return b""
    if q == "?":
        present = read("x") is not None
        return present if read("kind") is None else int(present)
    route = read("@" + q)
    key = route if type(route) is str else q
    read(key)
    v = read(key)
    if type(v) is str:
        return read(v)
    return read("*") if v is None else v


def _panels(seed):
    rng = Random(seed)
    ids = ["x", "", "?", "!", "Ω", "😀", "e\u0301", "é", "\0"]
    ids += [f"q{i}" for i in range(64)]
    keys = ids + ["@" + q for q in ids] + ["kind", "*"]
    values = [None, None, "", b"", 0, -1, "0", b"0", 2**61 - 1, 2**122 - 1, "Ω"]
    layout = ids[:32]
    yield {}, ["x"]
    for size in (9, 10, 15, 16, 17, 23, 24, 31, 32, 33, 64):
        layout = ids[:size]
        copies = layout[:-2] + ["x", "x"]
        yield {"x": 1, "Ω": 1}, layout
        yield {"@x": "Ω"}, layout  # Same answer, new route.
        yield {"Ω": 2}, layout
        yield {"x": None}, ["!"]
        yield {}, layout
        yield {"Ω": "x"}, copies
        yield {"x": b""}, copies
        yield {"x": 0, "kind": 1}, copies
        yield {"x": None, "kind": None}, []
        yield {"x": b"0"}, []
        yield {"x": 0}, ["?"]
        yield {}, copies
        yield {k: None for k in keys}, copies
        yield {}, layout
    for _ in range(192):
        if rng.randrange(3) == 0:
            layout = rng.choices(ids, k=rng.choice((0, 1, 5, 16, 24, 33, 64, 96)))
        count = rng.choice((0, 1, 1, 2, 8, 9, 16, 17, 90))
        delta = {k: rng.choice(values if not k.startswith("@") else ids + [None])
                 for k in rng.sample(keys, count)}
        yield delta, layout


def _window():
    # Accumulate over 16,384 distinct requests while most positions hit.
    # Then edit early IDs and revisit them across a cache-size boundary.
    yield {}, ["anchor"]
    for i in range(1030):
        yield {}, ["anchor"] * 80 + [str(16 * i + j) for j in range(16)]
    edits = {"0": 7, "17": None, "16383": b"", "16479": "late"}
    panel = list(edits) + ["1", "2", "anchor"]
    yield edits, []
    yield {"anchor": None}, panel
    yield {"0": 0, "17": 17}, panel
    yield {}, panel[::-1]


def _deep(q, read):
    if q != "sum":
        return read(q)
    result = 0
    for i in range(5003):
        key = str(i)
        read(key)
        value = read(key)
        if type(value) is int:
            result += value
    return result


def _long_trace():
    panel = ["sum", "5002", "sum", "0"]
    yield {}, panel
    yield {"5002": 1}, []
    yield {"1": 2, "0": -3}, panel
    yield {"5002": None, "0": 0}, panel
    yield {"1": None, "0": None}, panel
    yield {"0": 0, "5002": 3}, ["5002"]
    yield {"0": None}, panel


def _require(condition, label):
    if not condition:
        raise AssertionError(label)


def _compare(actual, expected, tag):
    _require(type(actual) is list and len(actual) == len(expected), tag + " wrong shape")
    for j, (x, y) in enumerate(zip(actual, expected)):
        if type(x) is not type(y) or x != y:
            raise AssertionError(f"{tag} slot {j}: got {x!r}, expected {y!r}")


def _drive(run, name, fn, initial, frames):
    # The producer refills its two buffers. The caller mutates some old
    # outputs and retains the rest. Initial stays stable throughout the run.
    original, state = initial.copy(), initial.copy()
    delta, requests = {}, []
    pending = False
    allowed = set()
    kept = []
    occupied = {id(requests)}
    calls = reads = size = 0
    tag = name

    def source():
        nonlocal pending, allowed
        for changes, ids in frames:
            _require(not pending, tag + " read ahead")
            delta.clear()
            delta.update(changes)
            requests[:] = ids
            allowed = set(ids)
            for key, value in changes.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            pending = True
            yield delta, requests
            _require(not pending, tag + " read ahead")
            _require(delta == changes and requests == ids, tag + " mutated a frame")

    def observe(q, read):
        nonlocal calls
        _require(pending and type(q) is str and q in allowed, tag + " unrequested evaluation")
        calls += 1

        def watched(k):
            nonlocal reads
            reads += 1
            x, y = read(k), state.get(k)
            _require(type(x) is type(y) and x == y, tag + " stale read of " + repr(k))
            return x

        return fn(q, watched)

    it = run(observe, initial, source())
    _require(iter(it) is it, name + " missing iterator")
    for i, (changes, ids) in enumerate(frames):
        tag = f"{name}[{i}]"
        out = next(it, None)
        _require(pending and id(out) not in occupied, tag + " missing or reused output")
        pending = False
        occupied.add(id(out))
        _require(delta == changes and requests == ids, tag + " changed inputs")
        expected = [fn(q, state.get) for q in ids]
        _compare(out, expected, tag)
        if i % 3 == 0:
            out[:] = [i]
            expected = [i]
        kept.append((out, expected, tag))
        size += len(ids)
    end = object()
    _require(next(it, end) is end, name + " produced extra outputs")
    _require(initial == original, name + " changed initial state")
    for out, expected, tag in kept:
        _compare(out, expected, tag)
    return dict(frames=len(kept), requests=size, evaluations=calls, reads=reads)


def regression(run, name):
    """Run either short stale-result witness in isolation."""
    initial, frames = REGRESSIONS[name]()
    return _drive(run, name, _direct, initial, frames)


def _interleave(run):
    # Same evaluator and initial mapping, distinct edits. Advance the newer
    # iterator first, then cross back and forth at every frame boundary.
    base = {"x": 0, "Ω": 0}
    left, right = [], []
    for i in range(24):
        panel = ["x", "?", "Ω", "x"] * 9 if i % 5 else []
        left.append(({"x": i, "kind": i}, panel))
        right.append(({"x": None if i % 2 else str(i), "Ω": -i}, panel))
    a, b = run(_route, base, iter(left)), run(_route, base, iter(right))
    seen = []
    states = [base.copy(), base.copy()]
    for i in range(len(left)):
        for side, it, data in ((1, b, right), (0, a, left)):
            changes, panel = data[i]
            states[side].update(changes)
            expected = [_route(q, states[side].get) for q in panel]
            result = next(it, None)
            tag = f"interleave[{side},{i}]"
            _compare(result, expected, tag)
            seen.append((result, expected, tag))
    end = object()
    _require(next(a, end) is end and next(b, end) is end, "interleave extra outputs")
    _require(len({id(x) for x, _, _ in seen}) == len(seen), "interleave recycled lists")
    for x, expected, tag in seen:
        _compare(x, expected, tag)
    return len(seen)


def audit(run):
    """Return per-check counts, raising AssertionError for incorrect behavior."""
    report = {name: regression(run, name) for name in REGRESSIONS}
    report["interleaved_frames"] = _interleave(run)
    report["panels"] = _drive(run, "panels", _route, {}, list(_panels(589037)))
    report["deep"] = _drive(run, "deep", _deep, {}, list(_long_trace()))
    initial = {str(i): i for i in range(16480)}
    report["window"] = _drive(run, "window", _direct, initial, list(_window()))
    report["ok"] = True
    return report
