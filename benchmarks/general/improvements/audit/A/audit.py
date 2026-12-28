"""Independent ordered replay and a deferred-search demonstration."""

from heapq import heappop, heappush
from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain, product
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def solve(kind, config, rows):
    if kind == "profile":
        # A strict upper vertex is strictly above every spanning chord.
        return tuple((i, y) for i, y in enumerate(rows)
                     if all((y - rows[a]) * (b - a) > (rows[b] - rows[a]) * (i - a)
                            for a in range(i) for b in range(i+1, len(rows))))
    if kind == "schedule":
        # Propagate path lengths one edge per simultaneous relaxation.
        ready = [0] * config
        for _ in range(config):
            later = ready.copy()
            for dest, source, lag in rows:
                later[dest] = max(later[dest], ready[source] + lag)
            if later == ready:
                break
            ready = later
        return tuple(ready)
    term, k = config
    hits = []
    for i, line in enumerate(rows):
        if len(hits) == k:
            break
        if term in line:
            hits.append((i, len(line.partition(term)[0]) if term else 0))
    return tuple(hits)


def reference(payload):
    kind, config, initial, batches = payload
    rows = list(initial)
    answers = []
    for batch in chain(((),), batches):
        for i, replacement in batch:
            rows[i] = replacement
        answers.append(solve(kind, config, rows))
    return tuple(answers)


def ordered_search(payload):
    """Visit edited and cached rows together in final document order."""
    _, (term, limit), initial, batches = payload
    saved = {}
    queue = []
    high = -1
    calls = volume = 0
    answers = []
    for batch in chain(((),), batches):
        for i, line in batch:
            if i <= high and i not in saved:
                heappush(queue, i)
            saved[i] = line
        hits = []
        while len(hits) < limit:
            if queue:
                i = heappop(queue)
                entry = saved.pop(i)
            elif high + 1 < len(initial):
                high += 1
                i = high
                entry = saved.pop(i, initial[i])
            else:
                break
            if isinstance(entry, bytes):
                calls += 1
                volume += len(entry)
                offset = entry.find(term)
            else:
                offset = entry
            if offset >= 0:
                hits.append((i, offset))
        for i, offset in hits:
            heappush(queue, i)
            saved[i] = offset
        answers.append(tuple(hits))
    return tuple(answers), (calls, volume)


def exact(got, want):
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(exact(x, y) for x, y in zip(got, want))
    return got == want


def variants(kind, config, states):
    """Reverse distinct writes and add temporary values overwritten in-batch."""
    it = iter(states)
    initial = old = next(it)
    basic, noisy = [], []
    for tick, new in enumerate(it):
        edits = tuple((i, x) for i, x in enumerate(new) if x != old[i])
        basic.append(edits)
        pivot = tick % len(old)
        if kind == "schedule":
            temp = (old[pivot][0], 0, 1 << 100)
        elif kind == "profile":
            temp = -(1 << 120)
        else:
            temp = b"aba"
        noisy.append(((pivot, temp), (pivot, old[pivot])) + edits[::-1])
        old = new
    yield kind, config, initial, tuple(basic)
    yield kind, config, initial, tuple(noisy)


def small_jobs():
    yield from variants("profile", None, product((-2, 0, 2), repeat=5))
    choices = [tuple((v, u, lag) for u in range(v) for lag in (0, 2))
               for v in (1, 2, 2, 3, 3)]
    yield from variants("schedule", 4, product(*choices))
    for k in (0, 1, 2, 4, 9):
        rows = product((b"no", b"abaaba", b"\x00aba\xff"), repeat=4)
        yield from variants("search", (b"aba", k), rows)


def limits():
    for kind, config in (("profile", None), ("schedule", 0), ("search", (b"", 3))):
        yield kind, config, (), ((), ())
    big = 1 << 180
    yield "profile", None, (0,), (((0, big), (0, -big)), (), ((0, 0),))
    # Lower adjacent vertices, edit a cached gap, lose vertices and reopen.
    terrain = (0, 2, 1, 3, 90, -7, 5, 3, 88, 4, 2, 1, 0)
    yield "profile", None, terrain, (
        ((4, 80), (8, 78)), ((4, 76), (8, 75)), ((6, 40),),
        ((4, 1), (8, -3), (5, 10)), ((0, -big), (12, big)),
        ((0, big), (12, -big)), ((5, big), (6, big)), ())
    yield "schedule", 9, ((1, 0, 1), (3, 0, 1), (3, 1, 0), (7, 3, 3)), (
        ((2, (3, 0, big)), (1, (3, 1, big)), (0, (1, 0, big))),
        ((1, (3, 0, 0)), (0, (1, 0, 0)), (2, (3, 1, 1))),
        ((3, (7, 0, 0)), (3, (7, 3, 0))), ())
    yield "search", (b"", 5), (b"", b"x"), (((1, b""),), ())
    yield "search", (b"\0x", 2), (b"", b".", b"\0x", b"\0x", b"\0x"), (
        ((0, b"\0x"), (1, b".\0x")), ((2, b"abc\0x"), (3, b"")),
        ((0, b""), (1, b""), (4, b".\0x")), ((2, b""),), ())


def long_lines(rounds, width):
    # The long revision is hidden by the earlier hit and replaced before use.
    batches = []
    for i in range(rounds):
        hidden = bytes((65+i,)) * width
        batches.append(((1, hidden), (0, b"!")))
        batches.append(((1, b"!"), (0, b".")))
    yield "search", (b"!", 1), (b".", b"!"), tuple(batches)
    # The permanent miss must not be rescanned each time the window expands.
    flips = (((0, b"!"),), ((0, b"."),)) * rounds
    yield "search", (b"!", 1), (b".", b"x"*width, b"!"), flips


def main():
    _, original_path, proposed_path = argv
    direct = load("original", original_path).direct
    improved = load("proposed", proposed_path).improved
    retained = []
    counts = {}
    failures = []

    def check(payload):
        kind = payload[0]
        want = reference(payload)
        counts[kind] = counts.get(kind, 0) + len(want)
        methods = [("direct", direct), ("improved", improved)]
        work = None
        if kind == "search":
            demo, work = ordered_search(payload)
            if not exact(demo, want):
                failures.append(("ordered search", kind, counts[kind]))
        for name, fn in methods:
            try:
                got = fn(payload)
            except Exception as exc:
                failures.append((name, kind, counts[kind], repr(exc)))
                continue
            if not exact(got, want):
                failures.append((name, kind, counts[kind], "answer mismatch"))
            else:
                retained.append((name, got, want))
        return want, work

    jobs = iter(small_jobs())
    for plain in jobs:
        permuted = next(jobs)
        answer, _ = check(plain)
        changed, _ = check(permuted)
        assert exact(answer, changed)
    for job in limits():
        check(job)

    rounds, width = 12, 65536
    hidden, permanent = long_lines(rounds, width)
    for name, job, expected in (
            ("overwritten", hidden, (2+3*rounds, 2+3*rounds)),
            ("permanent", permanent, (3+2*rounds, width+2+2*rounds))):
        _, work = check(job)
        assert work == expected
        print(name, "ordered search calls and input bytes", work)
    for name, got, want in retained:
        if not exact(got, want):
            failures.append((name, "saved reply changed"))
    print("answers per implementation", counts, "retained result tuples", len(retained))
    if failures:
        raise AssertionError(failures)
    print("PASS")


if __name__ == "__main__":
    main()
