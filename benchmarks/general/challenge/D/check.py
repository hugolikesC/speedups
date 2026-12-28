"""Run python3 -B check.py /path/to/trial.py against the range reduction trial."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

import competitor as candidate


SCANS = {"flow": candidate._flow, "lines": candidate._text,
         "peak": candidate._peak, "rejects": candidate._rejects}


def exact(actual, expected):
    assert type(actual) is type(expected), (type(actual), type(expected))
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def oracle(tag, initial, jobs):
    data = list(initial)
    out = []
    for edits, lo, hi in jobs:
        for start, stop, patch in edits:
            assert 0 <= start <= stop <= len(data)
            data[start:stop] = patch
        assert 0 <= lo <= hi <= len(data)
        chosen = data[lo:hi]
        if tag == "flow":
            level = highest = 0
            for change in chosen:
                level += change
                highest = max(level, highest)
            value = level, highest
        elif tag == "peak":
            value = max((abs(x) for x in chosen), default=0)
        elif tag == "lines":
            widths = [0]
            for x in chosen:
                if x == 10:
                    widths.append(0)
                else:
                    widths[-1] += 1
            value = len(widths) - 1, widths[0], widths[-1], max(widths)
        else:
            value = sum(x != 0 for x in chosen)
        out.append(value)
    return tuple(out)


def verify(subject, payload):
    tag, data, jobs = payload
    normal = jobs
    if jobs and len(jobs[0]) == 5:
        normal = tuple(((item[:3],), *item[3:]) for item in jobs)
    expected = oracle(tag, data, normal)
    saved = []
    for method in (subject.direct, subject.strong, subject.optimized, candidate.competitor):
        result = method(payload)
        exact(result, expected)
        saved.append(result)
    # Exercise the pieces even on examples that admission would decline.
    exact(candidate._shared(data, normal, SCANS[tag]), expected)
    exact(candidate._plain(data, normal, SCANS[tag]), expected)
    if all(b - a == len(x) for edits, _, _ in normal for a, b, x in edits):
        exact(candidate._fixed(data, normal, SCANS[tag]), expected)
    for result in saved:
        exact(result, expected)


def check_occurrences(size, jobs):
    """Name every insertion separately. Check all view spellings and leaf coverage."""
    initial = tuple(range(size))
    live = list(initial)
    wanted, tagged = [], []
    for edits, lo, hi in jobs:
        group = []
        for a, b, patch in edits:
            new = tuple(range(size, size + len(patch)))
            size += len(patch)
            live[a:b] = new
            group.append((a, b, new))
        tagged.append((tuple(group), lo, hi))
        wanted.append(tuple(live[lo:hi]))
    leaves, used, views = candidate._plan(initial, tagged)
    cells = [src[a:b] if keep else () for (src, a, b), keep in zip(leaves, used)]
    expected = {token for row in wanted for token in row}
    seen = [token for row in cells for token in row]
    assert set(seen) == expected and len(expected) == len(seen)
    assert len(views) == len(wanted)
    for (ids, undo), row in zip(reversed(views), reversed(wanted)):
        assert tuple(x for i in ids for x in cells[i]) == row
        for left, right in reversed(undo):
            cells[left] += cells[right]


def generated(seed):
    rng = Random(seed)
    for tag in SCANS:
        def values(n):
            if tag in ("lines", "rejects"):
                return bytes(rng.choice((0, 10, 10, 13, 32, 255)) for _ in range(n))
            return tuple(rng.randint(-300, 300) for _ in range(n))

        for width in (0, 1, 2, 5, 17, 90):
            initial = values(width)
            for turns in (0, 1, 3, 8, 17):
                jobs = []
                n = width
                for t in range(turns):
                    edits = []
                    for _ in range(rng.randrange(5)):
                        a = rng.randrange(n + 1)
                        b = rng.randrange(a, n + 1)
                        patch = values(rng.randrange(10))
                        edits.append((a, b, patch))
                        n += len(patch) + a - b
                    lo = rng.randrange(n + 1) if t % 3 else 0
                    hi = rng.randrange(lo, n + 1) if t % 3 else n
                    jobs.append((tuple(edits), lo, hi))
                check_occurrences(width, jobs)
                yield tag, initial, tuple(jobs)
        # Repeatedly split an already read fragment. Include a transient patch
        # erased within a group, empty states and a disjoint old version.
        data, patch = values(16), values(8)
        edits = (((), 0, 16), ((), 1, 15), ((), 4, 12),
                 (((7, 8, patch), (7, 15, data[7:8])), 2, 14),
                 (((0, 16, data[:0]),), 0, 0), (((0, 0, patch),), 4, 8))
        check_occurrences(len(data), edits)
        yield tag, data, edits
        yield tag, data, ((0, 1, patch, 0, 23), (0, 23, data[:0], 0, 0),
                          (0, 0, data, 2, 16), (16, 16, patch, 0, 24))
        # Equal-width patches can cover one or both sides of the read span.
        yield tag, data, (((), 0, 0), (((0, 16, values(16)),), 5, 10),
                          (((1, 8, values(7)), (9, 12, values(3))), 6, 9),
                          (((1, 3, values(2)), (10, 15, values(5))), 16, 16))
        # Long views force real admission. Several edits retire and reinsert
        # slices at the same position before an observer can see them.
        width = 16384 if tag in ("lines", "rejects") else 2048
        source = values(width)
        jobs = [((), 0, width)]
        n = width
        for _ in range(6):
            x = n // 2 + rng.randrange(-5, 6)
            patch = values(rng.randrange(1, 12))
            edits = ((x, x + 6, values(0)), (x, x, patch), (x, x + 1, values(2)))
            n += len(patch) - 5
            jobs.append((edits, rng.randrange(30), n - rng.randrange(30)))
        assert candidate._strategy(source, jobs) == "undo"
        yield tag, source, tuple(jobs)


def transfers(seed):
    rng = Random(seed)
    base = tuple(rng.randrange(-6, 7) for _ in range(2048))
    # One full report per hour. Correct a missed or extra reading along the way.
    day = [((), 0, len(base))]
    n = len(base)
    for hour in range(1, 24):
        pos = rng.randrange(n)
        size = 2 if hour % 5 == 0 else int(hour % 7 != 0)
        patch = tuple(rng.randrange(-6, 7) for _ in range(size))
        n += size - 1
        day.append((((pos, pos + 1, patch),), 0, n))
    yield "day", ("flow", base, tuple(day))
    # Nearby windows on each of two distant tracks leave a wide untouched gap.
    tracks = base * 8
    starts = ((i % 2) * 14_000 + i * 9 for i in range(8))
    reads = tuple(((), a, a + 1024) for a in starts)
    yield "tracks", ("peak", tracks, reads)
    # Tight windows deliberately test the minimum volume rule.
    tiny = tuple(((), 3 * i, 3 * i + 96) for i in range(8))
    yield "tiny", ("peak", base, tiny)


def report(tag, data, jobs):
    volume = sum(b - a for _, a, b in jobs)
    if tag == "rejects" and not any(edits for edits, _, _ in jobs):
        return volume, volume, len(jobs), 0, 0
    mode = candidate._strategy(data, jobs)
    if mode == "plain":
        return volume, volume, len(jobs), 0, 0
    if mode == "fixed":
        start = min(lo for _, lo, hi in jobs if lo < hi)
        stop = max(hi for _, lo, hi in jobs if lo < hi)
        cuts = {x for edits, lo, hi in jobs for x in (lo, hi)}
        patches = [(a, b) for edits, _, _ in jobs for a, b, _ in edits]
        for a, b in patches:
            cuts.update((a, b))
        rank = {x: i for i, x in enumerate(sorted(cuts)) if start <= x <= stop}
        calls = len(rank) - 1
        total = stop - start
        for a, b in patches:
            a, b = max(a, start), min(b, stop)
            if a < b:
                calls += rank[b] - rank[a]
                total += b - a
        slots = sum(rank[hi] - rank[lo] for _, lo, hi in jobs if lo < hi)
        return volume, total, calls, slots, 0
    leaves, used, views = candidate._plan(data, jobs)
    sizes = [b - a for (_, a, b), keep in zip(leaves, used) if keep]
    return volume, sum(sizes), len(sizes), sum(len(v) for v, _ in views), sum(len(u) for _, u in views)


def submitted(subject, tag, data, jobs):
    """Wrap the trial's pure reducers for a separate check of its scanner bill."""
    scan, join, empty = subject._operations(tag)
    volume = joins = 0

    def reduce(items):
        nonlocal volume
        volume += len(items)
        return scan(items)

    def merge(a, b):
        nonlocal joins
        joins += 1
        return join(a, b)

    if subject._worth_partitioning(jobs):
        out = subject._batch(data, jobs, reduce, merge, empty)
    else:
        out = subject._plain(data, jobs, reduce)
    exact(out, candidate.competitor((tag, data, jobs)))
    return volume, joins


def main():
    if not __debug__:
        raise RuntimeError("Use assertions for these checks")
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py /path/to/trial.py")
    spec = spec_from_file_location("range_trial", sys.argv[1])
    subject = module_from_spec(spec)
    spec.loader.exec_module(subject)
    print("seed tag selected competitor_scanned scans view_slots restored_splits trial_scanned trial_joins")
    additional = 0
    for seed in (1, 2):
        for job in subject.cases(seed).values():
            verify(subject, job)
            print(seed, job[0], *report(*job), *submitted(subject, *job))
        for name, job in transfers(seed):
            verify(subject, job)
            print(seed, name, *report(*job), *submitted(subject, *job))
        for job in generated(seed):
            verify(subject, job)
            additional += 1
    print("All replies and types passed, including", additional, "additional queues.")


if __name__ == "__main__":
    main()
