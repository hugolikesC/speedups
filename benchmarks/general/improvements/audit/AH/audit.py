"""Check full snapshots and measure booking repairs on a controlled history."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


def load(name, path):
    """Load only the two source files reviewed for this check."""
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def evaluate(kind, cells, row):
    if kind == "booking":
        left, right, group, length = row
        width = int(length)
        if width != length:
            return None
        for start in range(left, right - width + 1):
            if all(cells[i] >= group for i in range(start, start + width)):
                return start + width - length
        return None

    if kind == "caption":
        limit, words = row
        widths = [cells[i] for i in words]
        lines = []
        begin = used = 0
        while begin < len(words):
            if begin:
                lines.append(begin)
            end = begin + 1
            while end < len(words) and sum(widths[begin:end + 1]) + end - begin <= limit:
                end += 1
            used = sum(widths[begin:end]) + end - begin - 1
            begin = end
        return tuple(lines), used

    if kind == "parcel":
        leg, departure = row
        path = []
        while leg != -1:
            assert len(path) < len(cells)
            leg, opens, duration = cells[leg]
            path.append((opens, duration))
        # Each opening imposes a lower bound including the rest of the journey.
        costs = [duration for _, duration in path]
        candidates = [departure + sum(costs)]
        candidates.extend(opens + sum(costs[i:]) for i, (opens, _) in enumerate(path))
        return max(candidates)
    raise ValueError(kind)


def reference(payload):
    kind, initial, rows, edits = payload
    cells = list(initial)
    frames = [tuple(evaluate(kind, cells, row) for row in rows)]
    for index, replacement in edits:
        if cells[index] != replacement:
            cells[index] = replacement
        frames.append(tuple(evaluate(kind, cells, row) for row in rows))
    return tuple(frames), tuple(cells)


def equal(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def compare(method, payload, actual, expected):
    if not equal(actual, expected):
        raise AssertionError((method, payload, actual, expected))


class Reads(list):
    """Count indexed slot reads in a separate diagnostic pass."""
    reads = 0

    def __getitem__(self, i):
        self.reads += 1
        return super().__getitem__(i)


def guarded(payload, seek):
    """Reuse the reviewed search, remembering one known failed slot per row."""
    _, initial, rows, edits = payload
    cells = Reads(initial)
    watches = [set() for _ in cells]
    witness = [None] * len(rows)
    answers = [seek(cells, watches, j, *row) for j, row in enumerate(rows)]
    frames = [tuple(answers)]
    skips = 0
    for i, new in edits:
        old = cells[i]
        changed = False
        if old != new:
            cells[i] = new
            for j in watches[i]:
                start, stop, group, length = rows[j]
                winner = answers[j]
                if new < group <= old:
                    if winner is None or not winner <= i < winner + length:
                        continue
                    witness[j] = i
                    answers[j] = seek(cells, watches, j, i + 1, stop, group, length)
                    changed = True
                elif old < group <= new:
                    # Clear on every recovery, even if the present winner is earlier.
                    if witness[j] == i:
                        witness[j] = None
                    if winner is not None and winner <= i:
                        continue
                    width = int(length)
                    first = max(start, i - width + 1)
                    last = min(stop - width, i)
                    blocker = witness[j]
                    if blocker is not None and last <= blocker < first + width:
                        skips += 1
                        continue
                    found = seek(cells, watches, j, first, last + width, group, length)
                    if found is not None:
                        answers[j] = found
                        changed = True
        frames.append(tuple(answers) if changed else frames[-1])
    return (tuple(frames), tuple(cells)), cells.reads - len(edits), skips


def limits():
    for kind in ("booking", "parcel", "caption"):
        yield kind, (), (), ()
    yield "booking", (0,), ((0, 0, 1, 1), (0, 1, 1, 1), (0, 1, 1, 2)), (
        (0, 1), (0, 1), (0, 0), (0, 1))
    yield "caption", (2**57, 3), ((2, ()), (5, (0, 1, 0))), (
        (0, 1), (0, 2**55), (0, 2), (0, 1))
    yield "parcel", ((-1, 2**55, 2**56),), ((0, 1), (0, 7)), (
        (0, (-1, 0, 1)), (0, (-1, 0, 1)), (0, (-1, 2**55, 2**56)))


def numeric():
    # Binary fractions keep the small independent formulas exact.
    yield "caption", (2, 3), ((7, (0, 1, 0)), (4, (0, 1))), (
        (0, 2.0), (0, 2.5), (0, 1.75), (1, 3.25), (0, 2))
    yield "parcel", ((1, 0, 1), (-1, 2, 3)), ((0, 1), (1, 4)), (
        (1, (-1, 2, 3.0)), (1, (-1, 2.5, 3.75)), (0, (1, 1, 2)))
    yield "booking", (2, 2, 1), ((0, 3, 2, 2.0), (0, 3, 2, 1.5)), (
        (1, 1), (2, 2), (1, 2), (0, 1))


def bookings():
    n = 4
    rows = tuple((a, b, 1, length) for a in range(n + 1) for b in range(a, n + 1)
                 for length in range(1, b - a + 2))
    for initial in product((0, 1), repeat=n):
        for changes in product(range(n), repeat=3):
            state = list(initial)
            edits = []
            for i in changes:
                state[i] ^= 1
                edits.append((i, state[i]))
            yield "booking", initial, rows, tuple(edits)

    # One longer history creates stale memberships at several group sizes.
    requests = tuple((a, b, group, length) for a, b, _, length in rows for group in (1, 2))
    sequence = tuple((i, x) for state in product(range(3), repeat=n)
                     for i, x in enumerate(state))
    yield "booking", (0,) * n, requests, sequence
    # The blocker recovers while a new winner is earlier than that slot.
    yield "booking", (0, 1, 0, 1, 1), ((0, 5, 1, 2),), (
        (3, 0), (0, 1), (3, 1), (0, 0), (4, 0), (4, 1))


def captions():
    # Repeated words, new intermediate widths and revisited values after
    # discarding search points. Index 2 is invisible, index 1 can invalidate.
    edits = tuple((0, x) for x in (13, 6, 4, 10, 7, 2, 9, 11, 5, 7, 1))
    edits += ((2, 6), (0, 4), (1, 1), (0, 13), (0, 1), (0, 6), (1, 3), (0, 4))
    for words in product(range(2), repeat=4):
        for limit in range(1, 13):
            rows = ((limit, words), (limit + 1, words[::-1]))
            yield "caption", (1, 3, 2), rows, edits


def terminating(route):
    for first in range(len(route)):
        seen = set()
        at = first
        while at != -1:
            if at in seen:
                return False
            seen.add(at)
            at = route[at]
    return True


def parcels():
    for route in product(range(-1, 3), repeat=3):
        if not terminating(route):
            continue
        initial = tuple((nxt, 3, 2) for nxt in route)
        edits = []
        for i, nxt in product(range(3), range(-1, 3)):
            if nxt != route[i] and terminating(route[:i] + (nxt,) + route[i + 1:]):
                edits.append((i, (nxt, 3, 2)))
                if nxt != -1:
                    edits.extend(((nxt, (route[nxt], 18, 5)), (nxt, initial[nxt])))
                edits.append((i, initial[i]))
        for rows in (((0, 0),), ((0, 7), (0, 1), (1, 0), (2, 8))):
            yield "parcel", initial, rows, tuple(edits)
    # Switching between equivalent tails must still install the new links.
    yield ("parcel", ((1, 0, 1), (3, 5, 2), (3, 5, 2), (-1, 10, 2)),
           ((0, 0), (0, 50), (3, 4)),
           ((0, (2, 0, 1)), (1, (3, 1, 9)), (2, (3, 21, 3)), (0, (1, 0, 1))))


def stale(length, recover=False):
    groups = 8
    cells = (0,) * (2 * length) + (groups,) * length
    rows = tuple((0, len(cells), g, length) for g in range(1, groups + 1))
    edits = [(2 * length, 0)]
    for offset in range(length // 2, length):
        slot = 2 * length + offset
        edits.extend(((slot, 0), (slot, groups)))
    if recover:
        # The tail changes while blocked. The next successful search must
        # see all those changes after the remembered blocker recovers.
        edits.extend(((len(cells) - 1, 0), (2 * length, 4), (2 * length, groups),
                      (len(cells) - 1, groups), (2 * length, 0), (2 * length, groups)))
    return "booking", cells, rows, tuple(edits)


def main(trial_path, improved_path):
    trial = load("original", trial_path)
    target = load("candidate", improved_path)
    previous = []
    jobs = frames = 0
    for name, tests in (("limits", limits()), ("numeric", numeric()), ("booking", bookings()),
                        ("caption", captions()), ("parcel", parcels()),
                        ("recovery", (stale(16, True),)),
                        ("stale", (stale(n) for n in (8, 16, 32, 64)))):
        group_jobs = group_frames = 0
        for payload in tests:
            expected = reference(payload)
            results = [("direct", trial.direct(payload)), ("improved", target.improved(payload))]
            if payload[0] == "booking":
                extra, probes, skips = guarded(payload, target._seek)
                results.append(("guarded", extra))
            for method, result in results:
                compare(method, payload, result, expected)
            for method, prior, result, wanted in previous:
                compare(method + " retained", prior, result, wanted)
            previous = [(method, payload, result, expected) for method, result in results]
            if name == "stale":
                _, initial, rows, edits = payload
                measured = Reads(initial)
                compare("counted", payload, target._bookings(measured, rows, edits), expected)
                baseline = measured.reads - len(edits)
                length = len(initial) // 3
                base = len(rows) * (length + 2)
                waste = len(rows) * sum(d + 1 for d in range(length // 2, length))
                assert (baseline, probes, skips) == (base + waste, base, len(rows) * (length // 2))
                print("length", length, "submitted search reads", baseline,
                      "guarded search reads", probes, "skipped searches", skips)
            group_jobs += 1
            group_frames += len(expected[0])
        jobs += group_jobs
        frames += group_frames
        print(name, group_jobs, "jobs", group_frames, "frames")
    for method, prior, result, wanted in previous:
        compare(method + " retained", prior, result, wanted)
    print("PASS", jobs, "jobs", frames, "frames per main method")


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("Supply trial.py and improved.py in that order.")
    main(argv[1], argv[2])
