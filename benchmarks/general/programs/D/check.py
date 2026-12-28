"""Independent revision-by-revision oracle and source coverage tests."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from pathlib import Path
from random import Random


def valid(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(valid(x, depth + 1) for x in value)
    if type(value) is int:
        return value.bit_length() <= 256
    if type(value) is str:
        return value.isascii()
    return value is None or type(value) in (bytes, bool)


def windows(data, jobs):
    for frame in jobs:
        if len(frame) == 5:
            a, b, patch, lo, hi = frame
            edits = ((a, b, patch),)
        else:
            edits, lo, hi = frame
        for a, b, patch in edits:
            assert 0 <= a <= b <= len(data)
            data = data[:a] + patch + data[b:]
        assert 0 <= lo <= hi <= len(data)
        yield data[lo:hi]


def reference(tag, section):
    if tag == "flow":
        level = high = 0
        for delta in section:
            level += delta
            high = max(high, level)
        return level, high
    if tag == "lines":
        count = head = width = widest = 0
        for b in section:
            if b == 10:
                count += 1
                width = 0
            else:
                if count == 0:
                    head += 1
                width += 1
                widest = max(widest, width)
        return count, head, width, widest
    if tag == "rejects":
        return sum(b != 0 for b in section)
    assert tag == "peak"
    return max(max(section, default=0), -min(section, default=0))


def verify(t, payload, report=False):
    tag, data, jobs = payload
    expected = tuple(reference(tag, s) for s in windows(data, jobs))
    raw, queue, (scan, join, empty) = t._unpack(payload)
    accepted = t._worth_partitioning(queue)
    for method in (t.optimized, t.direct, t.strong):
        answer = method(payload)
        assert valid(answer) and answer == expected and type(answer) is tuple
    if not report:
        # Force both partitions even on tiny inputs where the public gate declines.
        assert t._batch(raw, queue, scan, join, empty) == expected
        assert t._paged(raw, queue, scan, join, empty) == expected
        return

    counts = ["reuse" if accepted else "fallback"]
    for which in ("direct", "strong", "optimized"):
        units = calls = joins = 0

        def read(items):
            nonlocal units, calls
            units += len(items)
            calls += 1
            return scan(items)

        def merge(x, y):
            nonlocal joins
            joins += 1
            return join(x, y)

        if which == "direct" or not accepted:
            result = t._plain(raw, queue, read)
        else:
            path = t._paged if which == "strong" else t._batch
            result = path(raw, queue, read, merge, empty)
        assert result == expected
        counts.append(f"{which}={units}/{calls}/{joins}")
    print(" ".join(counts))


def provenance(t, data, jobs):
    # Unique item tags distinguish equal-valued data from the same occurrence.
    truth = tuple(windows(data, jobs))
    consumed = []

    def read(seq):
        consumed.extend(seq)
        return seq

    assert t._batch(data, jobs, read, add, ()) == truth
    assert t._paged(data, jobs, tuple, add, ()) == truth
    union = set(x for window in truth for x in window)
    assert len(consumed) == len(union) and set(consumed) == union
    volume = sum(map(len, truth))
    edits = sum(len(frame[0]) for frame in jobs)
    if (2 <= len(jobs) <= 16 and edits <= 128 and
            volume - len(union) >= max(64 * (len(jobs) + edits), volume // 8)):
        assert t._worth_partitioning(jobs)


def varied(t, seed):
    rng = Random(seed)
    for turn in range(80):
        n = fresh = rng.choice((0, 1, 8, 19, 127, 129, 503, 2048))
        initial = tuple(range(n))
        jobs = []
        for _ in range(rng.choice((0, 1, 2, 3, 6, 9, 16, 17))):
            edits = []
            for _ in range(rng.randrange(4)):
                start = rng.randrange(n + 1)
                stop = min(n, start + rng.choice((0, 1, 2, 37, n)))
                width = rng.choice((0, 1, 3, 65, 140))
                edits.append((start, stop, tuple(range(fresh, fresh + width))))
                fresh += width
                n += width + start - stop
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            if turn % 3 == 0:
                lo, hi = 0, n
            jobs.append((tuple(edits), lo, hi))
        jobs = tuple(jobs)
        provenance(t, initial, jobs)
        tag = ("flow", "lines", "peak", "rejects")[turn % 4]

        def convert(seq):
            if tag in ("lines", "rejects"):
                return bytes((0, 10, 65, 10, 255, 66, 67)[x % 7] for x in seq)
            return tuple((31 * x) % 13 - 7 for x in seq)

        converted = tuple((tuple((a, b, convert(p)) for a, b, p in changes), lo, hi)
                          for changes, lo, hi in jobs)
        verify(t, (tag, convert(initial), converted))


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks.")
    spec = spec_from_file_location("queued_trial", Path(__file__).resolve().with_name("trial.py"))
    t = module_from_spec(spec)
    spec.loader.exec_module(t)
    labels = t.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    print("Counts are scan input units / calls / ordered joins")
    samples = []
    for seed in (1, 2):
        cases = t.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert len(repr(cases)) < 1 << 20
        for name, payload in cases.items():
            assert valid(payload) and len(repr(payload)) < 1 << 20
            print(seed, name, end=" ")
            verify(t, payload, True)
        assert cases == t.cases(seed)
        samples.append(cases)
        varied(t, seed)
    for key in samples[0]:
        assert samples[0][key] != samples[1][key]
        assert t.optimized(samples[0][key]) != t.optimized(samples[1][key])

    verify(t, ("lines", b"A\nB", ((1, 2, b"", 0, 2), (1, 1, b"\n\n", 0, 4),
                                  (0, 4, b"", 0, 0), (0, 0, b"\n", 1, 1))))
    verify(t, ("flow", (1, 2, -1, -3), ((0, 0, (), 0, 4), (1, 3, (4,), 0, 3))))
    verify(t, ("peak", (-2**220, 1), ((0, 1, (), 0, 1), (0, 1, (2**221,), 0, 1))))
    provenance(t, (0, 1, 2, 3, 4),
               (((), 1, 4), (((1, 4, (5, 6)), (1, 1, (7,)), (2, 4, (8,))), 0, 4)))
    provenance(t, (0, 1, 2),
               (((), 0, 3), (((0, 3, ()),), 0, 0),
                (((0, 0, (3, 4)), (0, 0, (5,))), 0, 3)))
    # No overlap, but the envelope of the first two reads covers the later ones.
    order = (0, 3, 1, 2)
    separate = tuple(((), 512 * k, 512 * (k + 1)) for k in order)
    verify(t, ("rejects", bytes(range(256)) * 8, separate))
    verify(t, ("rejects", bytes(range(256)) * 8, (((), 0, 1800), ((), 60, 2048))))
    churn = tuple((0, 1, (j,)) for j in range(129))
    verify(t, ("flow", (1,), ((churn, 0, 1), ((), 0, 1))))
    print("Passed both seeds, 160 generated queues, order, coverage and boundary checks")


if __name__ == "__main__":
    main()
