"""Compare full answers to an independent oracle. Pass the reviewed trial.py path."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import isqrt
from random import Random
from sys import argv

from competitor import competitor


def answer(kind, rows, target):
    if kind == "wrap":
        display = 0
        for i, line in enumerate(rows):
            text = bytearray()
            for code in line:
                if code == 9:
                    text.extend(b" " * (4 - len(text) % 4))
                else:
                    text.append(code)
            for j, start in enumerate(range(0, max(len(text), 1), 64)):
                display += 1
                if display == target:
                    return i, j, bytes(text[start:start+64])
    elif kind == "stock":
        balance = 0
        for i, (stamp, gained, lost) in enumerate(rows):
            balance = balance + gained - lost
            if balance >= target:
                return i, stamp, balance
    else:
        assert kind == "host"
        for i, (name, capacity, booked) in enumerate(rows):
            if booked + target <= capacity:
                return i, name, capacity - (booked + target)
    return None


def reference(job):
    kind, initial, events = job
    rows = list(initial)
    result = []
    for event in events:
        if type(event) is int:
            result.append(answer(kind, rows, event))
        else:
            i, row = event
            rows[i] = row
    return tuple(result)


def exact(actual, expected):
    assert type(actual) is type(expected), (type(actual), type(expected))
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def verify(subject, job, prefixes=False):
    expected = reference(job)
    for fn in (subject.direct, subject.strong, subject.optimized, competitor):
        saved = fn(job)
        exact(saved, expected)
        if prefixes:
            for k in (0, 1, len(job[2]) // 2, len(job[2]) - 1):
                partial = job[:2] + (job[2][:k],)
                count = sum(type(e) is int for e in partial[2])
                exact(fn(partial), expected[:count])
            exact(saved, expected)
    return len(expected)


def text_counts(job):
    # An upper bound on record-frontier scans treats every visited edit as
    # a height change. Positive heights make every row a strict record.
    _, lines, events = job
    replies = iter(reference(job))
    seen = edits = changed_seen = valid = scans = direct = hits = retired = 0
    for event in events:
        if type(event) is tuple:
            i, _ = event
            edits += 1
            changed_seen += i < seen
            valid = min(i, valid)
            retired += max(0, seen - i)
        else:
            reply = next(replies)
            hits += reply is not None
            needed = len(lines) if reply is None else reply[0] + 1
            direct += needed
            scans += max(0, needed - valid)
            valid = max(valid, needed)
            seen = max(seen, needed)
    # These upper bounds exclude either method switching to its fallback.
    assert scans <= len(lines) and retired <= len(lines)
    expanded = seen + changed_seen
    return direct, len(lines) + edits + hits, expanded + hits, expanded


def stock_counts(job):
    """Count row versions read and page rebuilds from the oracle's hit indices."""
    _, initial, events = job
    rows = list(initial)
    span = isqrt(len(rows)) or 1
    replies = iter(reference(job))
    loaded, valid = set(), set()
    measured = scores = probes = edits = 0
    for event in events:
        if type(event) is tuple:
            edits += 1
            i, row = event
            b = i // span
            if b in loaded:
                measured += 1
                if rows[i][1] - rows[i][2] != row[1] - row[2]:
                    valid.discard(b)
            rows[i] = row
        else:
            reply = next(replies)
            last = len(rows) - 1 if reply is None else reply[0]
            for b in range(last // span + 1):
                probes += 1
                size = min(span, len(rows) - b * span)
                if b not in loaded:
                    loaded.add(b)
                    measured += size
                if b not in valid:
                    valid.add(b)
                    scores += size
    return len(rows) + edits, measured, scores, probes


def corners():
    for kind in ("host", "stock", "wrap"):
        yield kind, (), (1, 9, 2)
    # Same heights and weights with visible changes of content or metadata.
    yield "wrap", (b"", b"x" * 63 + b"\tab", b"\t" * 16, b"z" * 129), (
        2, 3, 7, 8, (1, b"\t" * 19), 3, (0, b"y" * 65), (1, b""), 2, 3, 4, 7, 9)
    # Force the height tree with unvisited edited lines and equal-height changes.
    yield "wrap", (b"a",) * 17, (
        10, (16, b"end" * 50), (0, b"x" * 129), 12, (0, b"y"), 17, 18, 19, 20,
        (4, b""), 5, (4, b"b" * 80), 5, 6, (16, b"new" * 50), 20)
    big = 1 << 190
    yield "stock", ((4, 1, 7), (5, big, 3), (6, 0, big)), (
        -6, -7, 0, (1, (99, big + 1, 4)), big - 9, (0, (3, 4, 0)), big, big + 2)
    yield "host", (("a", 20, 3), ("b", 6, 1), ("c", 11, 1)), (
        18, (0, ("new", 19, 2)), 17, (0, ("d", 3, 3)), 9,
        (1, ("e", 11, 1)), 10, (1, ("f", 2, 8)), 0, -7)
    # The amended prefix can supply a false positive but must never hide a hit.
    hosts = tuple((str(i), 512, 512 - i) for i in range(128))
    edits = [999]
    for j in range(63):
        edits.extend(((j, ("lead", 512, j)), 480, (j, ("low", 512, 512)), j + 1, 511))
    yield "host", hosts, tuple(edits)
    # Exact structural comparisons used in the review.
    yield "wrap", (b"a\tb",) * 128, (1,) * 32 + ((0, b"c\td"),) + (1,) * 32
    stream = [65]
    for j in range(1, 33):
        stream.extend(((0, ("lead", 64, 64 - j)), 65))
    yield "host", (("idle", 64, 64),) * 128, tuple(stream)
    # Exhaust repair allowances both on a query and on a range increase.
    low, high = ("low", 1, 5), ("high", 9, 1)
    yield "host", (low,) * 5, (
        100, (0, high), 6, (0, low), 0, (0, high), 5, (0, low), 0,
        -4, -3, (4, high), 8, (4, ("renamed", 10, 2)), 6)
    yield "host", (low,) * 5 + (high,), (
        20, (0, ("rise", 1, 0)), (0, ("higher", 2, 0)), 2, 3, 9,
        (5, low), (0, low), 0, -4)
    stream = []
    for _ in range(16):
        stream.extend(((0, ("lead", 64, 0)), 64, (0, ("lead", 64, 64)), 64))
    yield "host", (("idle", 64, 64),) * 128, tuple(stream)


def exhaustive():
    for kind in ("host", "stock"):
        def row(i, value):
            if kind == "host":
                return str(i), 2, 2 - value
            return i, value, 1
        for old in product(range(3), repeat=4):
            start = tuple(row(i, v) for i, v in enumerate(old))
            for i, v in product(range(4), range(3)):
                yield kind, start, (9, (i, row(i + 20, v)), -2, -1, 0, 1, 2, 3, 4)
    # Check two replacements before a query, including repeated positions,
    # new champions in the implicit tail and stale bounds in the prefix.
    for old in product(range(3), repeat=3):
        start = tuple((str(i), 2, 2-v) for i, v in enumerate(old))
        for i, x, j, y in product(range(3), repeat=4):
            yield "host", start, (3, (i, ("x", 2, 2-x)), (j, ("y", 2, 2-y)), 1, 2, 3, 0)


def varied(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind in ("wrap", "host", "stock"):
        def row():
            if kind == "wrap":
                k = (0, 1, 63, 64, 65, 127, 128, 129)[pick(8)]
                return b"x" * k + b"\t" * pick(4)
            if kind == "host":
                return "h" + str(pick(10)), pick(50), pick(20)
            return pick(2000), pick(33), pick(32)

        for n in (1, 2, 5, 15, 31, 32, 33, 63, 64, 65, 127, 258):
            initial = tuple(row() for _ in range(n))
            events = []
            for j in range(50):
                for _ in range(pick(4)):
                    events.append((pick(n), row()))
                if kind == "wrap":
                    events.append(1 + pick(3 * n))
                else:
                    events.append(pick(100) - 20)
            yield kind, initial, tuple(events)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    subject = module_from_spec(spec)
    spec.loader.exec_module(subject)
    checks = queries = 0
    for seed in (1, 2):
        fixtures = subject.cases(seed)
        assert tuple(fixtures) == ("first", "second", "third", "adverse")
        for key, job in fixtures.items():
            n = verify(subject, job, True)
            print(seed, key, n, "replies")
            checks += 1
            queries += n
        print("Derived text expansions, direct / strong / optimized / competitor",
              text_counts(fixtures["first"]))
        for key in ("second", "adverse"):
            print(key, "derived differences strong / competitor, local scores, page probes",
                  stock_counts(fixtures[key]))
        for job in varied(seed):
            queries += verify(subject, job)
            checks += 1
    for job in corners():
        queries += verify(subject, job, True)
        if job[0] == "wrap" and len(job[1]) == 128:
            assert text_counts(job) == (64, 193, 66, 2)
        checks += 1
    for job in exhaustive():
        queries += verify(subject, job)
        checks += 1
    print(checks, "jobs and", queries, "replies per implementation, excluding prefix checks")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit("Run python3 -B check.py PATH_TO_TRIAL_PY with assertions")
    main(argv[1])
