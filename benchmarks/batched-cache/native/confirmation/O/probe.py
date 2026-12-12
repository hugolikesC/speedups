"""Independent synthetic memory probe. Pass the already loaded chain.run."""

from array import array
from functools import lru_cache
import gc
import sys
import tracemalloc


CASES = ("hot", "turnover", "wide-repeat", "wide-unique")
CHECKPOINTS = (11, 12, 24)
LABEL_SIZE = 1024


def _batches(name):
    rows = []
    for i in range(25):
        if i == 12 and name.startswith("wide-"):
            distinct = 32 if name == "wide-repeat" else 1024
            keys = [f"part-{1000 + j % distinct:04d}" for j in range(1024)]
        else:
            period = {"hot": 8, "turnover": 400}.get(name, 64)
            keys = [f"part-{(16 * i + j) % period:04d}" for j in range(16)]
        rows.append(keys)
    return rows


def _label(key):
    return key.encode("ascii").ljust(LABEL_SIZE, b".")


def _none(key):
    return None


def _lru(evaluate, batches, max_entries):
    cached = lru_cache(maxsize=max_entries)(evaluate)
    yield from map(lambda row: list(map(cached, row)), batches)


def _model(rows, limit, scratch):
    """Independent recency, expected call sequence and largest union."""
    resident, calls, counts = {}, [], []
    peak = 0
    for i, row in enumerate(rows):
        available = set(resident)
        for key in row:
            if key not in (available if scratch else resident):
                calls.append(key)
            available.add(key)
            resident.pop(key, None)
            resident[key] = None
            if limit is not None and len(resident) > limit:
                del resident[next(iter(resident))]
        peak = max(peak, len(available))
        if i in CHECKPOINTS:
            counts.append(len(resident))
    return peak, calls, counts


def _check(row, expected):
    if type(row) is not list or row != expected:
        raise AssertionError("incorrect answer list")
    if not expected:
        return
    kind = type(expected[0])
    for item in row:
        if type(item) is not kind:
            raise AssertionError("incorrect answer type")


def _check_all(actual, expected):
    if len(actual) != len(expected) or len({id(row) for row in actual}) != len(actual):
        raise AssertionError("wrong number of fresh lists")
    for row, want in zip(actual, expected):
        _check(row, want)


def _audit(method, rows, limit, expected, calls):
    observed = []

    def counted(key):
        observed.append(key)
        return _label(key)

    _check_all(list(method(counted, iter(rows), limit)), expected)
    if observed != calls:
        raise AssertionError("wrong evaluator call order or count")


def _collect(method, fn, limit, rows, expected):
    """Retain the ordered output through exhaustion, then verify off trace."""
    source = iter(rows)
    sizes = array("Q", [0, 0])
    gc.collect()
    tracemalloc.start(1)
    try:
        out = list(method(fn, source, limit))
        sizes[0] = tracemalloc.get_traced_memory()[1]
        gc.collect()
        sizes[1] = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    _check_all(out, expected)
    return {"collect_peak_B": sizes[0], "outputs_live_B": sizes[1]}


def _drop(method, fn, limit, rows, expected):
    """Sample delivery peaks before checking and drop each result promptly."""
    source = iter(rows)
    steps = iter(list(enumerate(expected)))
    peaks = array("Q", [0]) * (len(rows) + 1)
    held = array("Q", [0]) * len(CHECKPOINTS)
    end = object()
    gc.collect()
    tracemalloc.start(1)
    try:
        stream = method(fn, source, limit)
        for i, want in steps:
            out = next(stream)
            peaks[i] = tracemalloc.get_traced_memory()[1]
            _check(out, want)
            del out
            if i in CHECKPOINTS:
                gc.collect()
                held[CHECKPOINTS.index(i)] = tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
        if next(stream, end) is not end:
            raise AssertionError("extra output list")
        del stream
        peaks[-1] = tracemalloc.get_traced_memory()[1]
        gc.collect()
        released = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    return {"drop_peak_B": max(peaks), "suspended_B": list(held), "released_B": released}


def _case(run, name, k):
    rows = _batches(name)
    original = [row.copy() for row in rows]
    p, calls, counts = _model(rows, k, True)
    expected = [[_label(key) for key in row] for row in rows]
    blank = [[None] * len(row) for row in rows]
    methods = {}
    for tag, method, limit in (("lru_k", _lru, k), ("lru_p", _lru, p),
                               ("unlimited", _lru, None), ("chain", run, k)):
        if tag != "chain":
            _, planned, entries = _model(rows, limit, False)
        else:
            planned, entries = calls, counts
        _audit(method, rows, limit, expected, planned)
        record = {"limit": limit, "calls": len(planned), "modeled_entries": entries}
        for mode, fn, truth in (("none", _none, blank), ("bytes", _label, expected)):
            stats = _collect(method, fn, limit, rows, truth)
            stats.update(_drop(method, fn, limit, rows, truth))
            record[mode] = stats
        if rows != original:
            raise AssertionError("mutated input")
        methods[tag] = record
    return {"name": name, "K": k, "P": p, "requests": sum(map(len, rows)),
            "unique": len({key for row in rows for key in row}), "methods": methods}


def measure(run):
    """Return a JSON-ready report. Use a quiet interpreter without a live trace."""
    if tracemalloc.is_tracing():
        raise RuntimeError("an allocation trace is already active")
    # Initialize decorator metadata without evaluating or retaining any answers.
    for fn in (_none, _label):
        list(_lru(fn, iter([[]]), 16))
    return {"ok": True, "python": list(sys.version_info[:3]), "label_size_B": LABEL_SIZE,
            "checkpoints_zero_based": list(CHECKPOINTS),
            "cases": [_case(run, name, k) for k in (16, 64) for name in CASES]}
