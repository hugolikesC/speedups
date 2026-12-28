"""Compare fixed-size revision caches on batched telemetry requests."""

from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys


@dataclass(eq=False, frozen=True, slots=True)
class Revision:
    data: object


def payload(op):
    """Use the complete immutable input itself as the one-entry identity key."""
    previous, value = object(), None

    def run(batch):
        nonlocal previous, value
        out = []
        for job in batch:
            data = job.data
            if data is not previous:
                value = op(data)
                previous = data
            out.append(value)
        return tuple(out)

    return run


def local(op):
    """Independent comparator. Discard the identity dictionary after each batch."""
    missing = object()

    def run(batch):
        memo = {}
        out = []
        for job in batch:
            value = memo.get(job, missing)
            if value is missing:
                value = memo[job] = op(job.data)
            out.append(value)
        return tuple(out)

    return run


def carry(op, two=True):
    """Broadcast homogeneous batches. Keep a small cache across all dispatches."""
    head = second = value = spare = None

    def lookup(job):
        nonlocal head, second, value, spare
        if job is not head:
            result = spare if two and job is second else op(job.data)
            if two:
                second, spare = head, value
            head, value = job, result
        return value

    def run(batch):
        n = len(batch)
        if not n:
            return ()
        first = batch[0]
        if n > 1 and (batch[-1] is not first or
                      (n > 2 and batch.count(first) != n)):
            return tuple(map(lookup, batch))
        return (lookup(first),) * n

    return run


def envelope(samples):
    """Min/max ranges for a whole number of eight-sample intervals."""
    pairs = []
    for j, sample in enumerate(samples):
        if j % 8 == 0:
            low = high = sample
        elif sample < low:
            low = sample
        elif sample > high:
            high = sample
        if j % 8 == 7:
            pairs.append((low, high))
    return tuple(pairs)


def reference(samples):
    groups = (samples[i:i + 8] for i in range(0, len(samples), 8))
    return tuple((min(g), max(g)) for g in groups)


def split(stream, shift):
    cuts = [0] + [24 * i + shift for i in range(1, 24)] + [len(stream)]
    return tuple(stream[i:j] for i, j in zip(cuts, cuts[1:]))


def methods(target):
    if target is not None:
        yield "direct", target.direct
        yield "scalar", target.scalar
        yield "batch", target.broadcast
    yield "payload", payload
    yield "local", local
    yield "one", lambda op: carry(op, False)
    yield "two", carry


def validate(batches, target, label=None):
    """Check full immutable replies and derive dispatch counts from job identity."""
    plan = tuple(v for batch in batches for v in batch)
    n = len(plan)
    expected = tuple(tuple(reference(r.data) for r in b) for b in batches)
    edges = scans = accepted = mixed = fallback = 0
    unique = runs = lru_misses = peak = 0
    recent = []
    for batch in batches:
        if not batch:
            continue
        edges += min(2, len(batch))
        if len(batch) > 2 and batch[-1] is batch[0]:
            scans += len(batch)
        size = len(set(batch))
        unique += size
        peak = max(peak, size)
        if size == 1:
            accepted += 1
        else:
            mixed += 1
            fallback += len(batch)
        for job in batch:
            if not recent or recent[0] is not job:
                runs += 1
            if job not in recent:
                lru_misses += 1
            recent = [job] + [r for r in recent if r is not job][:1]

    counts = {}
    for name, factory in methods(target):
        calls = 0

        def counted(data):
            nonlocal calls
            calls += 1
            return envelope(data)

        run = factory(counted)
        saved = tuple(run(batch) for batch in batches)
        del run
        assert saved == expected and all(type(reply) is tuple for reply in saved)
        counts[name] = calls

    assert counts["local"] == unique
    assert counts["payload"] == sum(i == 0 or job.data is not plan[i-1].data
                                    for i, job in enumerate(plan))
    assert counts["one"] == runs and counts["two"] == lru_misses
    if target is not None:
        assert counts["direct"] == n and counts["scalar"] == runs <= counts["batch"]
    if label:
        print(label, n, len(set(plan)), edges, scans, accepted, mixed, fallback,
              peak, *counts.values())
    return counts


def examples(target):
    rev = target.Revision if target else Revision
    pool = tuple(rev(tuple(i * 100 + (x * 37 + i) % 97 for x in range(96)))
                 for i in range(576))
    stream = tuple(v for v in pool[:24] for _ in range(24))
    print("case N revisions endpoints scan uniform mixed mixed_jobs peak_local",
          *(name for name, _ in methods(target)))
    for d in range(24):
        blocks = split(stream, d)
        assert tuple(job for batch in blocks for job in batch) == stream
        row = validate(blocks, target, f"shift{d}" if d in (0, 1, 23) else None)
        assert row["one"] == row["two"] == 24
        if target:
            assert row["batch"] == (553 + d if d else 24)
    for size in (2, 3):
        cycle = pool[:size] * (576 // size)
        validate(split(cycle, 0), target, f"cycle{size}")
    a, b = pool[:2]
    validate(((a,) * 11 + (b,) + (a,) * 12,) * 24, target, "override")
    validate(split(pool, 0), target, "fresh")
    validate(split(tuple(rev(a.data) for _ in range(576)), 0), target, "reboxed")
    validate(split(tuple(rev(tuple(list(a.data))) for _ in range(576)), 0),
             target, "copied")

    # Different revisions can carry equal inputs. Retain replies across eviction.
    twin = rev(a.data)
    for seed in (1, 2):
        pick = Random(seed).random
        source = (a, b, twin, pool[2])
        trace = tuple(tuple(source[int(pick() * 4)] for _ in range(int(pick() * 16)))
                      for _ in range(64))
        validate(trace, target)
    for name, factory in methods(target):
        first = factory(lambda x: None if x is a.data else x[0])
        other = factory(lambda x: x[-1])
        held = []
        for n in range(5):
            for batch in product((a, b, twin, pool[2]), repeat=n):
                held.append((first(batch), tuple(None if v.data is a.data
                                                  else v.data[0] for v in batch)))
                held.append((other(batch), tuple(v.data[-1] for v in batch)))
        del first, other
        assert all(reply == answer for reply, answer in held), name


if __name__ == "__main__":
    target = None
    if len(sys.argv) == 2:
        spec = spec_from_file_location("subject", sys.argv[1])
        target = module_from_spec(spec)
        spec.loader.exec_module(target)
    examples(target)
    print("All ordered reply and call-count checks passed.")
