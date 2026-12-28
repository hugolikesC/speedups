"""Audit incremental panels and two possible bounds on unnecessary work."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rounded(n):
    whole, rem = divmod(n, 255)
    return whole + int(2 * rem > 255)


def evaluate(kind, table, job):
    if kind == "quote":
        if all(key in table for key, _ in job):
            return sum(table[key] * count for key, count in job)
        return None
    if kind == "trip":
        station, limit = job
        elapsed = 0
        for _ in range(limit):
            if station not in table:
                break
            station, time = table[station]
            elapsed += time
        return station, elapsed
    if kind != "pixel":
        raise ValueError(kind)
    coverage = energy = 0
    for key in job:
        gray, opacity = table.get(key, (0, 0))
        added = rounded((255 - coverage) * opacity)
        coverage += added
        energy += gray * added
    return rounded(energy), coverage


def snapshots(initial, edits):
    store = dict(initial)
    yield store
    for key, value in edits:
        if value is None:
            store.pop(key, None)
        else:
            store[key] = value
        yield store


def reference(payload):
    kind, initial, jobs, edits = payload
    return tuple(tuple(evaluate(kind, table, job) for job in jobs)
                 for table in snapshots(initial, edits))


def anchored_walk(table, job):
    """A separate cycle-skip test using a checkpoint at doubling intervals."""
    station, left = job
    anchor = station
    interval = 1
    elapsed = baseline = steps = reads = 0
    while left > 0:
        edge = table.get(station)
        reads += 1
        if edge is None:
            break
        station, duration = edge
        steps += 1
        elapsed += duration
        left -= 1
        if station == anchor:
            laps, left = divmod(left, steps)
            elapsed += laps * (elapsed - baseline)
        elif steps == interval:
            anchor, baseline = station, elapsed
            steps = 0
            interval *= 2
    return (station, elapsed), reads


def anchored_panels(payload):
    _, initial, jobs, edits = payload
    return tuple(tuple(anchored_walk(table, job)[0] for job in jobs)
                 for table in snapshots(initial, edits))


def trim(payload):
    """Drop only suffixes unreachable even at minimum layer opacities."""
    kind, initial, jobs, edits = payload
    minimum = {key: pair[1] for key, pair in initial}
    for key, pair in edits:
        minimum[key] = min(minimum.get(key, 0), 0 if pair is None else pair[1])
    reduced = []
    for row in jobs:
        left = 255
        for length, key in enumerate(row, 1):
            left = (left * (255 - minimum.get(key, 0)) + 127) // 255
            if not left:
                row = row[:length]
                break
        reduced.append(row)
    return kind, initial, tuple(reduced), edits


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def fails(fn, payload):
    expected = reference(payload)
    try:
        return not exact(fn(payload), expected)
    except Exception:
        return True


def shrink(fn, payload):
    """Greedily remove edits, rows and initial bindings on a discrepancy."""
    changed = True
    while changed:
        changed = False
        for field in (3, 2, 1):
            for idx in reversed(range(len(payload[field]))):
                part = payload[field]
                trial = list(payload)
                trial[field] = part[:idx] + part[idx + 1:]
                if fails(fn, tuple(trial)):
                    payload = tuple(trial)
                    changed = True
    return payload


class Audit:
    def __init__(self, original, new):
        self.new = new
        self.direct = original.direct
        self.saved = []
        self.cases = self.frames = self.routes = self.pixels = self.shorter = 0

    def check(self, payload):
        expected = reference(payload)
        methods = [("direct", self.direct), ("improved", self.new.improved)]
        if payload[0] == "trip":
            self.routes += 1
            methods.append(("anchored walks", anchored_panels))
        if payload[0] == "pixel":
            self.pixels += 1
            self.shorter += trim(payload)[2] != payload[2]
            methods.append(("trimmed", lambda p: self.new.improved(trim(p))))
        replies = {}
        for name, fn in methods:
            try:
                result = fn(payload)
                if not exact(result, expected):
                    raise AssertionError("reply value, shape or type differs")
            except Exception:
                print("MISMATCH", name, "original input", repr(payload))
                print("Reduced input", repr(shrink(fn, payload)))
                raise
            self.saved.append((name, payload, expected, result))
            replies[name] = result
        self.cases += 1
        self.frames += len(expected)
        return replies

    def recheck(self):
        for name, payload, expected, result in self.saved:
            if not exact(result, expected):
                raise AssertionError(("retained reply changed", name, payload))


def exhaustive(audit):
    # Each alphabet is the Cartesian product of two addresses and all listed states.
    carts = ((), ((0, 0), (0, 0)), ((1, 1), (0, 3), (1, 2)),
             ((0, 1), (1, 2), (42, 3)), ((1, 1), (0, 3), (1, 2)))
    trips = ((0, 0), (0, 1), (0, 8), (1, 7), (1, 2), (2, 5), (1, 7))
    shared = ((0,), (0, 1, 1), (0, 2, 1, 2), (0, 1, 1))
    general = ((), (0, 1, 0), (1, 0, 1), (2, 1, 0, 1))
    palette = ((0, (11, 128)), (1, (255, 255)), (2, (201, 2)))
    samples = (None, (0, 0), (1, 128), (254, 127), (255, 255))
    configs = (
        ("quote", ((0, 3),), carts, (None, 0, 3, 2**90 + 1)),
        ("trip", ((0, (1, 2)), (1, (0, 7))), trips,
         (None, (0, 0), (0, 7), (1, 2), (2, 1))),
        ("pixel", palette, shared, samples),
        ("pixel", palette, general, samples),
    )
    for kind, table, jobs, values in configs:
        for stream in product(product((0, 1), values), repeat=3):
            audit.check((kind, table, jobs, stream))


def limits(audit):
    for kind in ("quote", "trip", "pixel"):
        audit.check((kind, (), (), ()))
        audit.check((kind, (), (), ((1, None), (1, None))))
    audit.check(("quote", (), ((), ((1, 0),), ((1, 2), (2, 3))), ()))
    audit.check(("quote", ((4, 2**110),), (((4, 2**85),) * 9, ((4, 0), (7, 0))),
                 ((7, 0), (4, 0), (4, None), (7, None), (4, 2**110))))
    audit.check(("trip", ((0, (1, 4)), (1, (2, 5)), (2, (3, 9)), (3, (4, 1))),
                 ((0, 23), (1, 5), (2, 31), (4, 2), (7, 0)),
                 ((3, (4, 8)), (4, (2, 0)), (3, (5, 8)), (1, (2, 6)),
                  (1, (3, 9)), (5, (1, 2)), (2, (3, 6)), (0, None), (0, (1, 0)))))
    # Same arrival and cost, but the next edit must now wake a different route.
    audit.check(("trip", ((0, (1, 1)), (1, (9, 2)), (2, (9, 2))),
                 ((0, 2), (0, 3)), ((0, (2, 1)), (2, (9, 8)), (1, None), (9, (0, 3)))))
    audit.check(("pixel", ((1, (80, 128)), (2, (255, 255))),
                 ((1, 2, 1), (1, 3, 1), (1,)),
                 ((1, None), (2, None), (1, (0, 254)), (3, (255, 128)),
                  (1, (70, 255)), (1, (128, 0)))))
    # A single remaining coverage unit can survive at 127 and disappear at 128.
    audit.check(("pixel", ((0, (128, 254)), (1, (0, 128)), (2, (255, 255))),
                 ((0, 1, 2), (0, 2, 1)),
                 ((1, (0, 127)), (0, (120, 254)), (2, None), (1, None))))


class Counted(dict):
    """Separate read accounting on a local table without patching the submission."""
    gets = 0

    def get(self, key, default=None):
        self.gets += 1
        return super().get(key, default)


def route_case(hops, fresh):
    # Only the name of the last temporary binding differs between the twins.
    changes = [(0, (0, n + 2)) for n in range(hops)]
    for i in range(1, hops):
        key = 1 if i == hops - 1 and not fresh else i
        changes.extend(((key, (0, 3)), (key, None)))
    return "trip", ((0, (0, 1)),), ((0, hops),), tuple(changes)


def route_stress(audit, hops):
    answers = []
    for fresh in (False, True):
        payload = route_case(hops, fresh)
        _, initial, jobs, edits = payload
        answer = audit.check(payload)["improved"]
        answers.append(answer)
        setup = Counted(initial)
        audit.new._timeline(setup, edits)
        whole = Counted(initial)
        observed = audit.new._paths(whole, jobs, edits, True)
        if not exact(answer, observed):
            raise AssertionError("instrumented route reply differs")
        scans = whole.gets - setup.gets
        anchor_reads = sum(anchored_walk(table, jobs[0])[1]
                           for table in snapshots(initial, edits))
        print("route", hops, "tagged keys", len(setup), "setup reads", setup.gets,
              "walk reads", scans, "anchor reads rebuilding every frame", anchor_reads)
    if not exact(*answers):
        raise AssertionError("unreachable future bindings changed the route")


def overlay_case(rows, changes, final):
    front = (55, 128)
    initial = ((0, front), (rows + 1, (117, 248)), (-1, (0, 255)))
    initial += tuple((i, ((7 * i) % 256, 240)) for i in range(1, rows + 1))
    jobs = tuple((0, i, rows + 1, -1) for i in range(1, rows + 1))
    edits = tuple((-1, (gray, 255)) for gray in range(1, changes + 1))
    return "pixel", initial, jobs, edits + (final,)


def panels(answer):
    # All objects stay alive while identities are counted.
    return len({id(frame) for frame in answer})


def overlay_stress(audit):
    twins = []
    for label, last in (("irrelevant", (-2, None)), ("equal", (0, (55, 128))),
                        ("different", (0, (209, 128)))):
        payload = overlay_case(32, 64, last)
        replies = audit.check(payload)
        before = replies["improved"]
        if label != "different":
            twins.append(before)
        print("overlay", label, "frames", len(before), "distinct values", len(set(before)),
              "panel objects", panels(before), "after pruning", panels(replies["trimmed"]))
    if not exact(*twins):
        raise AssertionError("equivalent no-ops changed an overlay result")


def main(paths):
    if len(paths) != 2:
        raise SystemExit("Supply trial.py and improved.py as the two arguments")
    audit = Audit(load("original", paths[0]), load("proposed", paths[1]))
    exhaustive(audit)
    limits(audit)
    for hops in (16, 128):
        route_stress(audit, hops)
    overlay_stress(audit)
    audit.recheck()
    print("PASS", audit.cases, "payloads", audit.frames, "frames per method")
    print("Anchored route checks", audit.routes, "pixel pruning checks", audit.pixels,
          "with shortened rows", audit.shorter)


if __name__ == "__main__":
    main(sys.argv[1:])
