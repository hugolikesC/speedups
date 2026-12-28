"""Broadcast one pure result per verified batch of immutable revisions."""

from dataclasses import dataclass
from operator import attrgetter


@dataclass(eq=False, frozen=True, slots=True)
class Revision:
    """Publish once on change. The payload must itself be immutable."""
    data: object


def direct(op):
    data = attrgetter("data")

    def run(batch):
        return tuple(map(op, map(data, batch)))

    return run


def scalar(op):
    """One-entry reuse, checking every job from Python."""
    last = value = None

    def run(batch):
        nonlocal last, value
        out = []
        for job in batch:
            if job is not last:
                value = op(job.data)
                last = job
            out.append(value)
        return tuple(out)

    return run


def broadcast(op):
    """One-entry reuse with a native uniformity scan and tuple repetition."""
    fallback = direct(op)
    last = value = None

    def run(batch):
        nonlocal last, value
        n = len(batch)
        if not n:
            return ()
        first = batch[0]
        if ((n > 1 and batch[-1] is not first)
                or (n > 2 and batch.count(first) != n)):
            last = value = None
            return fallback(batch)
        if first is not last:
            value = op(first.data)
            last = first
        return (value,) * n

    return run


def make(op):
    """Skip speculation entirely for the constant-time length control."""
    return direct(op) if op is len else broadcast(op)


# Evidence harness. The methods above have no instrumentation.
def measure(factory, op, batches):
    calls = []

    def counted(data):
        calls.append(data)
        return op(data)

    run = factory(counted)
    replies = tuple(run(batch) for batch in batches)
    return replies, calls


def audit(batches, op):
    """Predict the call sequence independently, then check it and all outputs."""
    jobs = [v for batch in batches for v in batch]
    scalar_calls, block_calls = [], []
    endpoints = scans = accepted = rejected = plain = 0
    prev = saved = None
    for batch in batches:
        if not batch:
            continue
        for v in batch:
            if v is not prev:
                scalar_calls.append(v)
            prev = v
        n = len(batch)
        endpoints += min(n, 2)
        if n > 2 and batch[0] is batch[-1]:
            scans += n
        if all(v is batch[0] for v in batch):
            accepted += 1
            if batch[0] is not saved:
                saved = batch[0]
                block_calls.append(saved)
        else:
            saved = None
            rejected += 1
            plain += n
            block_calls.extend(batch)

    # Also compare with a direct map on raw data, free of version selection.
    raw = tuple(tuple(v.data for v in batch) for batch in batches)
    expected = tuple(tuple(map(op, batch)) for batch in raw)
    for method, plan in ((direct, jobs), (scalar, scalar_calls),
                         (broadcast, block_calls)):
        replies, actual = measure(method, op, batches)
        assert replies == expected and len(actual) == len(plan)
        assert all(x is v.data for x, v in zip(actual, plan))
    run = make(op)
    assert tuple(run(batch) for batch in batches) == expected

    n = len(jobs)
    calls = len(block_calls)
    fields = (n, len(set(jobs)), endpoints, scans, accepted, rejected, plain,
              len(scalar_calls), calls, calls - plain)
    if op is sum:
        reads = (n + sum(len(v.data) for v in jobs),
                 endpoints + scans + plain + sum(len(v.data) for v in block_calls))
        return fields, reads
    return fields, None


def scenario(pattern, data):
    """Sixteen already-batched groups of 32 requests."""
    revisions = {}

    def at(i):
        if i not in revisions:
            revisions[i] = Revision(data(i))
        return revisions[i]

    batches = []
    for b in range(16):
        if pattern == "stable":
            ids = (b // 4,) * 32
        elif pattern == "split":
            ids = (0,) * 16 + (1,) * 16
        elif pattern == "late" or (pattern == "sparse" and b):
            ids = (0,) * 30 + (1, 0)
        elif pattern == "sparse":
            ids = (0,) * 32
        elif pattern == "churn":
            ids = range(32 * b, 32 * b + 32)
        else:
            raise ValueError(pattern)
        batches.append(tuple(at(i) for i in ids))
    return tuple(batches)


def main():
    print("case N revisions endpoints count_slots accepted rejected fallback"
          " scalar_calls broadcast_calls fills [direct_slots broadcast_slots]")

    def show(label, pattern, op, source):
        fields, reads = audit(scenario(pattern, source), op)
        print(label, *fields, *(reads or ()))
        return reads

    show("ledger", "stable", sum, lambda i: tuple(range(i, i + 128)))
    show("palette", "stable", bytes.hex, lambda i: bytes([i]) * 256)
    show("catalog", "stable", frozenset, lambda i: tuple(range(i, i + 64)))
    show("len-forced", "stable", len, lambda i: tuple(range(i, i + 128)))
    for pattern in ("split", "late", "churn"):
        show(pattern, pattern, sum, lambda i: tuple(range(i, i + 128)))
    for width in (0, 1, 16, 17):
        before, after = show("sparse-" + str(width), "sparse", sum,
                             lambda i: tuple(range(i, i + width)))
        assert (after < before) == (width >= 17)


if __name__ == "__main__":
    main()
