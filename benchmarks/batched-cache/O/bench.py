"""Memory costs of strict LRU and batch-local reuse on deterministic string IDs."""

from array import array
import csv
import gc
import sys
import tracemalloc

if __package__:
    from .candidate import builtin, ordered, run, _scratch
else:
    from candidate import builtin, ordered, run, _scratch


POLICIES = (("builtin", builtin), ("ordered", ordered), ("scratch", run))
LENGTH = 2048


def empty_value(key):
    return None


def render(key):
    """A fresh, fixed-size binary label on every call."""
    return key.encode("ascii").ljust(LENGTH, b".")


def inputs(limit, primed, n, distinct):
    """An optional disjoint prefix fills all slots before the measured batch."""
    pool = [f"bin-{i:04d}" for i in range(distinct)]
    batch = [pool[i % distinct] for i in range(n)]
    return [[f"old-{i:04d}" for i in range(limit)], batch] if primed else [batch]


def designs():
    for limit in (16, 64):
        # Vary length at fixed cardinality, then cardinality at fixed length.
        for n, d in ((0, 0), (64, 32), (512, 32), (2048, 32),
                     (2048, 8), (2048, 16), (2048, 17), (2048, 64),
                     (2048, 65), (2048, 2048)):
            yield limit, 0, n, d
        for d in (8, 65):
            yield limit, 1, 2048, d


def trace(policy, fn, batches, limit):
    """Return peak, live with output, live without output, and final bytes."""
    source = iter(batches)
    sizes = array("Q", [0]) * 4
    gc.collect()
    tracemalloc.start(1)
    try:
        stream = policy(fn, source, limit)
        if len(batches) == 2:
            next(stream)  # Discard the priming output while keeping its cache.
            gc.collect()
            tracemalloc.reset_peak()
        out = next(stream)
        sizes[0] = tracemalloc.get_traced_memory()[1]
        gc.collect()
        sizes[1] = tracemalloc.get_traced_memory()[0]
        del out
        gc.collect()
        sizes[2] = tracemalloc.get_traced_memory()[0]
        if next(stream, None) is not None:
            raise AssertionError("extra batch")
        del stream
        gc.collect()
        sizes[3] = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    return sizes


def inspect_batch(policy, batches, limit):
    """A separate untraced replay counts calls and the final scratch contents."""
    calls = 0
    scratch = (0, 0, 0)

    def counted(key):
        nonlocal calls
        calls += 1
        return render(key)

    def observe(memo, resident, out):
        nonlocal scratch
        live = set(map(id, resident.values())) | set(map(id, out))
        extra = sum(sys.getsizeof(x) for x in memo.values() if id(x) not in live)
        scratch = len(memo), sys.getsizeof(memo), extra

    if policy is run:
        stream = _scratch(counted, iter(batches), limit, observe)
    else:
        stream = policy(counted, iter(batches), limit)
    if len(batches) == 2:
        next(stream)
        calls = 0
    out = next(stream)
    if len(out) != len(batches[-1]) or next(stream, None) is not None:
        raise AssertionError("wrong batch shape")
    return calls, sys.getsizeof(out), *scratch


def rows():
    # Let decorators initialize function metadata outside the traces. Each
    # measured run still starts with a new wrapper and an empty cache.
    for _, policy in POLICIES:
        for fn in (empty_value, render):
            list(policy(fn, iter([[]]), 16))
    unit = sys.getsizeof(render("bin-0000"))
    for k, primed, n, d in designs():
        batches = inputs(k, primed, n, d)
        for name, policy in POLICIES:
            calls, out_size, slots, table, transient = inspect_batch(policy, batches, k)
            base = trace(policy, empty_value, batches, k)
            data = trace(policy, render, batches, k)
            cached = data[2] - base[2]
            output_only = data[1] - base[1] - cached
            yield (k, primed, n, d, name, calls, unit, out_size, slots, table, transient,
                   *base, *data, cached, output_only)


if __name__ == "__main__":
    if tracemalloc.is_tracing():
        raise RuntimeError("Start without an existing allocation trace")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["K", "primed", "N", "D", "policy", "calls", "answer_B",
                     "list_B", "scratch_ids", "scratch_dict_B", "scratch_only_answers_B",
                     "none_peak_B", "none_yield_B", "none_drop_B", "none_end_B",
                     "bytes_peak_B", "bytes_yield_B", "bytes_drop_B", "bytes_end_B",
                     "cached_answers_B", "output_only_answers_B"])
    writer.writerows(rows())
