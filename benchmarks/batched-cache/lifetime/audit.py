"""Observe CPython reference lifetimes without inspecting implementation state."""
import gc
import sys
import sysconfig
from weakref import ref


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def _counts(bank, ids):
    # The same dictionary and temporary getrefcount argument at every sample.
    return tuple(sys.getrefcount(bank[q]) for q in ids)


def _check_row(row, ids, bank):
    _require(type(row) is list and len(row) == len(ids), "wrong shape")
    _require(all(type(x) is bytes and x == bank[q] for x, q in zip(row, ids)), "wrong value")
    return all(x is bank[q] for x, q in zip(row, ids))


def _probe(run, k, ids, payload_size, clear):
    # Distinct dynamically allocated exact bytes. The bank owns one reference
    # to each throughout. A bound dict lookup never returns a fresh copy.
    bank = {q: bytes([i + 1]) * payload_size for i, q in enumerate(ids)}
    baseline = _counts(bank, ids)
    boundary = set(ids[-k:])  # These two batches have distinct IDs.
    on_pull = []

    def sample():
        current = _counts(bank, ids)
        held = [q for i, q in enumerate(ids) if current[i] > baseline[i]]
        return {"distinct": len(held), "outside": len(set(held) - boundary)}

    def source():
        yield ids
        on_pull.append(sample())
        yield []

    it = iter(run(bank.__getitem__, source(), k))
    row = next(it)
    _require(not on_pull, "requested a future batch")
    same_objects = _check_row(row, ids, bank)
    _require(row is not ids, "output aliases input")
    control = []
    # Both lists have one local owner here. Extra references to the yielded
    # list itself distinguish a retained buffer from separate answer copies.
    extra_list_refs = sys.getrefcount(row) - sys.getrefcount(control)
    if clear:
        row.clear()
    del row
    dropped = sample()
    gc.collect()
    collected = sample()
    _require(next(it) == [] and len(on_pull) == 1, "missing empty batch")
    after_empty = sample()
    sentinel = object()
    _require(next(it, sentinel) is sentinel, "extra output")
    exhausted = sample()
    del it
    gc.collect()
    return dict(capacity=k, ids=len(ids), same_objects=same_objects,
                extra_list_refs=extra_list_refs, dropped=dropped, collected=collected,
                at_next_pull=on_pull[0], after_empty=after_empty, exhausted=exhausted,
                after_drop_iterator=sample())


class _Lookup:
    def __call__(self, q):
        return q.upper()


class _Source:
    def __init__(self):
        self.rows = iter([["a", "b"], ["b", "c"]])

    def __iter__(self):
        return self

    def __next__(self):
        return next(self.rows)


def _owners(run, action):
    fn, source = _Lookup(), _Source()
    fn_ref, src_ref = ref(fn), ref(source)
    it = iter(run(fn, source, 1))
    del fn, source
    kept = next(it)
    if action == "exhaust":
        _require(list(it) == [["B", "C"]], "incorrect remainder")
    elif action == "close":
        if not hasattr(it, "close"):
            return None
        it.close()

    def released():
        gc.collect()
        return {"evaluator": fn_ref() is None, "source": src_ref() is None}

    # Keep a caller-owned result alive even after disposal of the iterator.
    before = released()
    del it
    after = released()
    _require(kept == ["A", "B"], "earlier output changed")
    return dict(iterator_held=before, iterator_dropped=after)


def audit(run):
    """Return JSON-compatible observations for run(evaluate, batches, max_entries).

    Counts are diagnostic. In particular, an extra yielded-list reference is
    distinct from consulting a discarded answer on a later request.
    """
    if (sys.implementation.name != "cpython" or not hasattr(sys, "getrefcount") or
            sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("reference probe requires a conventional GIL-enabled CPython build")
    result = {}
    for mode, clear in (("drop", False), ("clear", True)):
        result["small_" + mode] = _probe(run, 1, ["old", "new"], 123457, clear)
        result["wide_" + mode] = _probe(run, 16, [str(i) for i in range(64)], 4097, clear)
    result["owners"] = {mode: _owners(run, mode) for mode in ("exhaust", "close", "abandon")}
    return result
