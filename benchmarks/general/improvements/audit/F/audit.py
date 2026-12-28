"""Check first crossings against fresh snapshots and coalesced replacement streams."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, product
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def fragments(line):
    # Tab stops apply to the complete line before splitting it for display.
    chunks = line.split(b"\t")
    text = bytearray(chunks[0])
    for chunk in chunks[1:]:
        text.extend(b" " * (4 - len(text) % 4))
        text.extend(chunk)
    return [bytes(text[j:j+64]) for j in range(0, len(text) or 1, 64)]


def snapshot(payload):
    kind, initial, events = payload
    rows = list(initial)
    answers = []
    for event in events:
        if type(event) is tuple:
            i, rows_new = event
            rows[i] = rows_new
            continue
        if kind == "wrap":
            view = [(i, j, part) for i, line in enumerate(rows)
                    for j, part in enumerate(fragments(line))]
            answers.append(view[event-1] if event <= len(view) else None)
            continue
        values = [a - b for _, a, b in rows]
        scores = list(accumulate(values)) if kind == "stock" else values
        hits = [value >= event for value in scores]
        if True in hits:
            i = hits.index(True)
            amount = scores[i] if kind == "stock" else scores[i] - event
            answers.append((i, rows[i][0], amount))
        else:
            answers.append(None)
    return tuple(answers)


def last_writes(events):
    """Flush the last replacement for each position immediately before a query."""
    pending = {}
    for event in events:
        if type(event) is tuple:
            i, row = event
            pending[i] = row
        else:
            yield from pending.items()
            pending.clear()
            yield event
    # No future observation of the final batch.


def coalesce(payload):
    kind, initial, events = payload
    return kind, initial, tuple(last_writes(events))


def row(kind, i, amount, version=0):
    if kind == "stock":
        return (i * 1000 + version, max(0, amount), max(0, -amount))
    if kind == "host":
        return (f"h{i}-{version}", amount + 3, 3)
    return bytes((65 + version % 26,)) * (64 * (amount - 1) + 1)


def histories():
    huge = 1 << 513
    for kind in ("stock", "host", "wrap"):
        yield kind, (), ()
        yield kind, (), (1, huge)
        yield kind, (row(kind, 0, 1),), ((0, row(kind, 0, 2)),)
    # Partial prefix, mixed shifts, a hidden old maximum, then extension.
    yield "stock", ((0, 8, 0), (10, 0, 6), (20, 5, 0), (30, 4, 0)), (
        8, (2, (21, 6, 1)), 9, (1, (11, 0, 3)), 9, 10,
        (1, (12, 0, 7)), 8, 9, (0, (1, 8, 1)), (3, (31, 12, 1)), 8, 16, 17)
    yield "stock", ((0, 0, huge), (10, huge, 1), (20, 1, 0)), (
        -huge, -1, 0, 1, (0, (1, huge, 0)), huge, 2*huge, 2*huge+1)
    yield "host", (("a", huge, 1), ("b", huge, 0)), (
        huge, (0, ("c", huge, 0)), huge, (0, ("d", huge+1, 1)), huge, huge+1)
    # A stale exception bound, followed by an earlier decrease and a tie.
    hosts = tuple(row("host", i, v) for i, v in enumerate((1, 1, 3, 2, 5, 1)))
    yield "host", hosts, (6, (1, ("x", 4, 2)), (3, ("y", 6, 1)), 4,
                          (1, ("u", 6, 1)), (0, ("v", 1, 1)), 5, 4, 0, 6)

    # Force a repair or a rewind twice and cross the fallback boundary.
    # Vary tree depth, partial last levels, ties and visible row changes.
    for n in (3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33):
        for kind in ("stock", "host", "wrap"):
            miss = n + 1
            initial = tuple(row(kind, i, 1) for i in range(n))
            events = [miss]
            for j in range(4):
                for i in (0, n-1):
                    events.extend(((i, row(kind, i, 3, 1)), (i, row(kind, i, 1, j+2))))
                events.extend((2 if kind == "host" else n-1, miss))
            for j, i in enumerate((0, n-1, n//2, 1, n//2, 0)):
                v = (3, 4, 1, 2, 3, 1)[j]
                if kind == "stock" and j in (1, 3):
                    v = -v
                events.extend(((i, row(kind, i, v, j+7)), 1, 2, 3, n, n+1, n+6))
            yield kind, initial, tuple(events)

    lines = (b"", b"\t"*16, b"\t"*17, b"a"*63+b"\t", b"x"*64+b"\t",
             b"b"*62+b"\t\t", b"\t"+b"!"*124, b" "*129)
    for a, b, c in product(lines, repeat=3):
        yield "wrap", (a, b, c), (1, 4, 10, (2, b), (0, c), 1, 2, 3, 4, 5, 6,
                                    (0, a), (1, c), 1, 3, 4, 6, 8, 10)

    for kind, values, queries in (
        ("stock", (-2, 0, 2), tuple(range(-7, 8))),
        ("host", (0, 1, 3), tuple(range(5))),
    ):
        for start in product(values, repeat=3):
            initial = tuple(row(kind, i, v) for i, v in enumerate(start))
            for i, j, x, y in product(range(3), range(3), values, values):
                events = (queries[-1], (i, row(kind, i, x, 1)), (j, row(kind, j, y, 2)))
                yield kind, initial, events + queries


def revisions():
    # Each burst finishes with the original increments and new timestamps.
    n = 256
    events = [n+1]
    for burst in range(19):
        for i in (0, n-1):
            for j in range(16):
                version = 32*burst + 2*j + 1
                events.extend(((i, row("stock", i, 2, version)),
                               (i, row("stock", i, 1, version+1))))
        events.extend((n-1, n+1, 1, n))
    return "stock", tuple(row("stock", i, 1) for i in range(n)), tuple(events)


def redraws():
    # Only the final short versions can be seen by display requests.
    events = [17]
    for burst in range(8):
        for i in (0, 15):
            for j in range(16):
                number = 32*burst + 16*(i == 15) + j
                line = b"\t"*1024 + f"{number:04d}".encode("ascii")
                events.append((i, line))
            events.append((i, f"{burst}-{i}".encode("ascii")))
        events.extend((15, 17, 1, 16))
    return "wrap", (b"",)*16, tuple(events)


def failure(method, payload):
    expected = snapshot(payload)
    actual = method(payload)
    if exact(actual, expected):
        return None
    return expected, actual


def mismatch(label, method, payload):
    # Bound the reduction effort. Deleting whole events preserves validity.
    kind, initial, events = payload
    for i in range(min(128, len(events))-1, -1, -1):
        trial = events[:i] + events[i+1:]
        if failure(method, (kind, initial, trial)) is not None:
            events = trial
    reduced = kind, initial, events
    raise AssertionError((label, reduced, failure(method, reduced)))


def main(original, candidate):
    direct = load("original", original).direct
    improved = load("candidate", candidate).improved
    methods = (("direct", direct), ("improved", improved),
               ("coalesced snapshot", lambda p: snapshot(coalesce(p))),
               ("coalesced improved", lambda p: improved(coalesce(p))))
    counts = {kind: [0, 0] for kind in ("stock", "host", "wrap")}
    held = []

    def check(payload, keep):
        expected = snapshot(payload)
        for label, method in methods:
            answer = method(payload)
            if not exact(answer, expected):
                mismatch(label, method, payload)
            if keep:
                held.append((label, answer, expected))
        counts[payload[0]][0] += 1
        counts[payload[0]][1] += len(expected)

    for payload in (revisions(), redraws()):
        check(payload, True)
        before, after = (sum(type(e) is tuple for e in p[2])
                         for p in (payload, coalesce(payload)))
        print(payload[0], "burst replacements", before, "coalesced", after)
    for number, payload in enumerate(histories()):
        check(payload, number < 64 or number % 100 == 0)
    for label, answer, expected in held:
        if not exact(answer, expected):
            raise AssertionError((label, "retained reply changed", expected, answer))
    for kind, (cases, queries) in counts.items():
        print(kind, cases, "histories", queries, "queries per method")
    print(len(held), "saved reply tuples rechecked. All ordered replies and types agree.")


if __name__ == "__main__":
    main(*argv[1:])
