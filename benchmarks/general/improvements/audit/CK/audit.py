"""Independent existential-query checks and a coverage specialization."""

from fractions import Fraction
import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def feasible(durations, row):
    # A finish equals the largest of the uninterrupted duration sum and
    # all release times advanced by their respective suffix durations.
    for end, (_, _, deadline) in enumerate(row, 1):
        elapsed = 0
        for job, release, _ in reversed(row[:end]):
            elapsed += durations[job]
            if release + elapsed > deadline:
                return False
        if elapsed > deadline:
            return False
    return True


def covers(points, ring):
    crossings = 0
    for i, j in zip(ring, ring[1:] + ring[:1]):
        x, y = points[i]
        u, v = points[j]
        if (y > 0) != (v > 0):
            t = Fraction(-y, v - y)
            crossings += x + (u - x) * t > 0
    return crossings % 2 == 1


def reference(payload):
    kind, initial, rows, edits = payload
    cells = list(initial)
    answers = []
    for key, value in edits:
        cells[key] = value
        if kind == "coverage":
            answer = any(covers(cells, row) for row in rows)
        elif kind == "schedule":
            answer = any(feasible(cells, row) for row in rows)
        else:
            table = [cells[i:i+16] for i in range(0, len(cells), 16)]
            accepted = []
            for row in rows:
                state = 0
                for c in row:
                    state = table[state][c]
                accepted.append(state % 2 == 1)
            answer = any(accepted)
        answers.append(answer)
    return tuple(answers)


def folded(payload):
    """Factor out fixed edges and merge rings with equal remaining tests."""
    _, initial, rings, edits = payload
    points = list(initial)
    mutable = {i for i, _ in edits}
    calls = 0

    def cross(a, b):
        nonlocal calls
        calls += 1
        x, y = points[a]
        u, v = points[b]
        if y > v:
            x, y, u, v = u, v, x, y
        return y <= 0 < v and x * v > y * u

    signatures = set()
    for ring in rings:
        fixed = False
        varying = set()
        a = ring[-1]
        for b in ring:
            if a != b:
                if a in mutable or b in mutable:
                    edge = (a, b) if a < b else (b, a)
                    if edge in varying:
                        varying.remove(edge)
                    else:
                        varying.add(edge)
                else:
                    fixed ^= cross(a, b)
            a = b
        signatures.add((fixed, frozenset(varying)))

    subscribers = {}
    parity = []
    for i, (fixed, edges) in enumerate(signatures):
        parity.append(fixed)
        for edge in edges:
            subscribers.setdefault(edge, []).append(i)

    adjacency = {}
    previous = {}
    for edge, readers in subscribers.items():
        a, b = edge
        adjacency.setdefault(a, []).append(edge)
        adjacency.setdefault(b, []).append(edge)
        previous[edge] = cross(a, b)
        if previous[edge]:
            for index in readers:
                parity[index] ^= True

    setup = calls
    active = sum(parity)
    answers = []
    changes = 0
    for key, value in edits:
        if points[key] != value:
            points[key] = value
            for edge in adjacency.get(key, ()):
                new = cross(*edge)
                if previous[edge] != new:
                    previous[edge] = new
                    for index in subscribers[edge]:
                        parity[index] ^= True
                        active += 1 if parity[index] else -1
                        changes += 1
        answers.append(active > 0)
    return tuple(answers), (len(signatures), len(previous), setup, calls - setup, changes)


def diamonds(count, alternating):
    # Every ring has its own fixed east vertex. Two edges move together.
    points = ((-1, 0), (2, 2), (2, -2)) + tuple((i + 3, 0) for i in range(count))
    rings = tuple((0, 1, i + 3, 2) for i in range(count))
    other = 1 if alternating else -2
    edits = ((0, (other, 0)), (0, (-1, 0))) * 32
    return "coverage", points, rings, edits


def geometry():
    grid = tuple(product((-1, 0, 1), repeat=2))
    for triangle in product(grid, repeat=3):
        edits = tuple((i, point) for i, point in enumerate(triangle))
        moves = tuple((i, (-x, -y)) for i, (x, y) in enumerate(triangle))
        yield "triangle", ("coverage", triangle, ((0, 1, 2),), edits + moves + edits)

    points = ((1, 0), (3, 4), (3, -4), (10, 0))
    ring = (0, 1, 3, 2)
    edits = tuple((0, (x, y)) for x, y in grid) + ((1, (0, 0)), (2, (0, 0)))
    for rows in ((), ((0,),), ((0, 1),), (ring * 2,), (ring, ring[::-1]),
                 ((0, 0, 1, 3, 1, 3, 2, 0),), (ring,) * 129):
        yield "multiplicity", ("coverage", points, rows, edits)

    # Determinants of -1, 0 and +1 among products beyond exact float range.
    m = 1 << 60
    points = ((-m, -m + 1), (m + 1, m), (m, -m))
    edits = ((1, (m + 1, m)), (1, (m, m - 1)), (1, (m - 1, m - 2)),
             (2, (-m, -m)), (0, (0, 0)))
    yield "cancellation", ("coverage", points, ((0, 1, 2),), edits)
    yield "no-edits", ("coverage", points, ((0, 1, 2),), ())

    # Independent moving corners produce distinct dynamic edge sets.
    points = ((-1, 0), (2, 2), (2, -2), (3, 0), (4, 0))
    edits = ((3, (0, 0)), (4, (-1, 1)), (0, (1, 0)), (2, (-2, -2)),
             (4, (4, 0)), (3, (3, 0)), (0, (-1, 0)))
    rows = ((0, 1, 3, 2), (1, 0, 2, 4), (3, 4, 1, 2))
    for n in (3, 128, 129):
        yield "interactions", ("coverage", points, (rows * 43)[:n], edits)


def machines():
    keys = (0, 16, 1, 17, 15, 31)
    changes = [(0, 0)]
    for i in range(1, 64):
        bit = (i & -i).bit_length() - 1
        state = i ^ (i >> 1)
        changes.append((keys[bit], (state >> bit) & 1))
    for size in range(4):
        for word in product((0, 1, 15), repeat=size):
            yield "binary", ("automaton", (0,) * 32, (bytes(word),), tuple(changes))
    rows = (bytes((0, 1, 15)), bytes((15, 1, 0)))
    yield "below-table", ("automaton", (0,) * 32, rows, tuple(changes[:-1]))
    yield "no-words", ("automaton", (0,) * 32, (), tuple(changes))

    edits = tuple(((0, 1), (17, 2), (34, 1), (0, 2), (33, 0), (0, 0),
                   (34, 0), (17, 0), (47, 1)) * 20)
    for n in (2, 128, 129):
        words = ((bytes((0, 1, 2)), bytes((0, 1)), b"") * 43)[:n]
        yield "redirect", ("automaton", (0,) * 48, words, edits)
    yield "sparse-table", ("automaton", (0,) * 160, (b"\0",), edits)
    yield "no-edits", ("automaton", (0,) * 32, rows, ())


def schedules():
    jobs = tuple(product((0, 1), (0, 2), (1, 3)))
    edits = ((0, 0), (1, 0), (0, 3), (0, 3), (1, 2), (0, 1), (1, 1),
             (1, 0), (0, 4), (1, 3), (0, 0), (1, 0))
    for a, b in product(jobs, repeat=2):
        rows = ((a, b, a), (b, a))
        yield "release", ("schedule", (2, 1), rows, edits)
    rows = (((0, 0, 1), (1, 2, 3)), ((1, 0, 1), (0, 0, 2), (1, 0, 3)))
    for n in (128, 129):
        yield "width", ("schedule", (2, 1), (rows * 65)[:n], edits * 3)
    yield "no-plans", ("schedule", (2, 1), (), edits)
    yield "empty-plan", ("schedule", (2, 1), ((),) + rows, edits)
    yield "no-edits", ("schedule", (2, 1), rows, ())


def exact(answer, wanted):
    return (type(answer) is tuple and len(answer) == len(wanted)
            and all(type(v) is bool and v is w for v, w in zip(answer, wanted)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected original and revised Python source arguments")
    direct = load("original", sys.argv[1]).direct
    improved = load("revised", sys.argv[2]).improved
    counts = {}
    saved = []

    def check(label, payload):
        kind = payload[0]
        expected = reference(payload)
        answers = [("direct", direct(payload)), ("improved", improved(payload))]
        stats = None
        if kind == "coverage":
            answer, stats = folded(payload)
            answers.append(("folded", answer))
        for method, actual in answers:
            if not exact(actual, expected):
                raise AssertionError((method, label, payload, expected, actual))
            saved.append((label, method, actual, expected))
        jobs, replies = counts.get(kind, (0, 0))
        counts[kind] = (jobs + 1, replies + len(expected))
        return stats

    for family in (geometry, machines, schedules):
        for label, payload in family():
            check(label, payload)

    # Identical moving edges do not suffice for merging. A detour on the
    # opposite side of the origin reverses the fixed crossing parity.
    points = ((-1, 0), (2, 2), (2, -2), (3, 0), (-3, 0))
    rings = ((0, 1, 3, 2), (0, 1, 4, 2))
    edits = ((0, (1, 0)), (0, (-1, 0)), (0, (0, 0)), (0, (0, 0)))
    stats = check("opposite", ("coverage", points, rings, edits))
    assert stats[:2] == (2, 2) and saved[-1][-1] == (True,) * 4

    for n in (128, 129):
        for alternating in (False, True):
            payload = diamonds(n, alternating)
            stats = check("diamonds", payload)
            assert stats == (1, 2, 2*n + 2, 128, 64 if alternating else 0)
            wanted = (False, True) * 32 if alternating else (True,) * 64
            assert saved[-1][-1] == wanted
            print("diamonds", n, "alternating", alternating,
                  "groups,edges,initial_calls,update_calls,toggles", stats)

    for label, method, answer, expected in saved:
        if not exact(answer, expected):
            raise AssertionError(("retained", label, method, answer, expected))
    print("jobs and replies per reference stream family", counts)
    print("full comparisons and retained rechecks", len(saved))
    print("PASS")


if __name__ == "__main__":
    main()
