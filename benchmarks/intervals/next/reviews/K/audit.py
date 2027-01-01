"""Ordered differential audit. Pass trusted interval.py and candidate.py paths."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("fields",)

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def reject(self, *args):
        raise AssertionError("unexpected operation on opaque object")

    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __ge__ = __le__ = reject
    __bool__ = __len__ = __iter__ = __setattr__ = __delattr__ = reject


class Job(Opaque):
    __slots__ = ()


class Report(Opaque):
    __slots__ = ()


def inventory(piece, offset, q):
    """A conveyor transfers stock at active bays. Higher bays are staging."""
    if type(piece) is not tuple or not piece or type(q) is not int:
        raise AssertionError("bad scan arguments")
    net = low = high = area = 0
    for i, item in enumerate(piece, offset):
        units, bays, label = item.fields
        event = (i, q, label)
        if i == offset:
            first = event
        if q >= bays:
            q -= 1
        else:
            net += units * (1 + (i + q) % 3)
            q = (q + (1 if i % 2 == 0 else -1)) % bays
        low, high = min(low, net), max(high, net)
        area += net
    return q, Report((len(piece), net, low, high, area, first, event))


def combine(left, right):
    if left is None or right is None:
        return right if left is None else left
    n, a, lo, hi, u, first, _ = left.fields
    m, b, x, y, v, _, last = right.fields
    return Report((n + m, a + b, min(lo, a + x), max(hi, a + y),
                   u + v + m * a, first, last))


def manifest(piece, offset, q):
    if type(piece) is not tuple or not piece or type(q) is not int:
        raise AssertionError("bad scan arguments")
    rows = tuple((i, job.fields[0], job.fields[2])
                 for i, job in enumerate(piece, offset) if job.fields[0])
    return q, Report(rows) if rows else None


def append(left, right):
    if left is None or right is None:
        return right if left is None else left
    return Report(left.fields + right.fields)


def literal(rows, indices, q, moving):
    """Walk indices literally. Neither oracle calls a scanner or join."""
    events, changes = [], []
    for i in indices:
        units, bays, label = rows[i]
        if not moving:
            if units != 0:
                events.append((i, units, label))
            continue
        events.append((i, q, label))
        if q > bays - 1:
            changes.append(0)
            q -= 1
        else:
            changes.append((units, units * 2, units * 3)[(q + i) % 3])
            if i & 1:
                q = q - 1 if q else bays - 1
            else:
                q = q + 1 if q + 1 < bays else 0
    if not events:
        return q, None
    if not moving:
        return q, tuple(events)
    path = list(accumulate(changes, initial=0))
    return q, (len(events), path[-1], min(path), max(path), sum(path),
               events[0], events[-1])


def rotor(row, i, count, q):
    """Sum one arithmetic progression per bay, even for 63-bit counts."""
    if count == 0:
        return q, None
    units, bays, label = row
    staged = min(count, max(0, q + 1 - bays))
    active, start = count - staged, q - staged
    net = area = 0
    if active:
        direction = -1 if i & 1 else 1
        for k in range(min(active, bays)):
            slot = (start + direction * k) % bays
            delta = units * (1 + (i + slot) % 3)
            hits = 1 + (active - k - 1) // bays
            net += delta * hits
            # Each transfer affects every prefix ending at or after it.
            area += delta * (hits * (active - k) - bays * hits * (hits - 1) // 2)
        end = (start + direction * active) % bays
        last = (end - direction) % bays
    else:
        end, last = start, start + 1
    # At a fixed position all transfers have the same sign.
    return end, (count, net, min(net, 0), max(net, 0), area,
                 (i, q, label), (i, last, label))


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def check(answer, expected, where):
    if expected is None:
        if answer is not None:
            raise AssertionError(f"{where} expected None from mutation")
        return
    if type(answer) is not tuple or len(answer) != 2 or type(answer[0]) is not int:
        raise AssertionError(f"{where} invalid reply or state type")
    value = answer[1]
    if ((value is None) != (expected[1] is None) or
            (value is not None and type(value) is not Report)):
        raise AssertionError(f"{where} invalid contribution type")
    got = answer[0], None if value is None else value.fields
    if not exact(got, expected):
        raise AssertionError(f"{where} expected {expected!r}, received {got!r}")


def sanity():
    # These controls exercise only the oracle and the reply checker.
    for i in (0, 1):
        for bays in (1, 5, 17):
            row = (3 - 6 * i, bays, True)
            for q in range(19):
                for count in (0, 1, 2, 18, 19, 67):
                    direct = literal((row, row), [i] * count, q, True)
                    if not exact(direct, rotor(row, i, count, q)):
                        raise AssertionError("rotor formula disagrees with literal walk")
    for bad, expected in (((True, None), (1, None)),
                          ((0, Report(((0, 7, 1),))), (0, ((0, 7, True),))),
                          ((0, Report(None)), (0, None)),
                          ((0, None), None)):
        try:
            check(bad, expected, "negative control")
        except AssertionError:
            continue
        raise AssertionError("reply checker accepted a malformed control")


class Stream:
    def __init__(self, modules, name, items, width, moving=False):
        base, target = modules
        scan, join, states = (inventory, combine, 19) if moving else (manifest, append, 1)
        self.views = (("reference", base(items, scan, join, None, width=width, states=states)),
                      ("candidate", target(base, items, scan, join, None, width=width, states=states)))
        self.name, self.moving = name, moving
        self.rows = [job.fields for job in items]
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, op, args, expected):
        self.counts[op] += 1
        index = sum(self.counts.values())
        for kind, view in self.views:
            where = f"{self.name} {kind} #{index} {op}"
            try:
                result = getattr(view, op)(*args)
            except Exception as exc:
                raise AssertionError(f"{where} unexpectedly raised {type(exc).__name__}") from exc
            check(result, expected, where)
            if expected is not None:
                self.saved.append((result, expected, where))

    def query(self, lo, hi, q=0):
        self.call("query", (lo, hi, q), literal(self.rows, range(lo, hi), q, self.moving))

    def repeat(self, i, count, q=0):
        if self.moving:
            expected = rotor(self.rows[i], i, count, q)
            if count <= 64 and not exact(expected, literal(self.rows, [i] * count, q, True)):
                raise AssertionError("inconsistent independent oracles")
        elif self.rows[i][0] == 0:
            expected = (q, None)
        else:
            if count > 64:
                raise AssertionError("nonempty manifest exceeds test bound")
            expected = literal(self.rows, [i] * count, q, False)
        self.call("repeat", (i, count, q), expected)

    def edit(self, *changes):
        for i, job in changes:
            self.rows[i] = job.fields
        self.call("replace", (changes,), None)

    def clear(self):
        self.call("clear", (), None)

    def finish(self):
        for result, expected, where in self.saved:
            check(result, expected, where + " retained")
        print(self.name, *(f"{op}={n}" for op, n in self.counts.items()),
              f"retained_pairs={len(self.saved)}")
        return sum(self.counts.values())


MAX_COUNT = (1 << 63) - 1


def conveyor(modules):
    n = 227
    items = tuple(Job((i % 9 - 4, 17, True if i % 3 else 1)) for i in range(n))
    s = Stream(modules, "conveyor", items, 12, True)
    s.query(0, n, 18)
    # A known rotation, then requests ending before and exactly at its anchor.
    for q, count in ((3, MAX_COUNT), (16, 2), (17, 2), (18, 3), (18, 6), (18, 0)):
        s.repeat(0, count, q)
    # One calibration pass per position covers more than 4,096 transitions.
    for i in range(n):
        s.repeat(i, 19, 18)
    s.repeat(0, MAX_COUNT, 3)
    for q in (0, 18, 3, 1, 18, 0):
        s.query(4, n - 3, q)
        s.query(0, n, q)
    for day in range(36):
        i = (day * 37) % (n - 1)
        q = (day * 7) % 19
        job = Job((day % 11 - 5, (1, 5, 13, 17)[day % 4], True if day & 1 else 1))
        s.edit((i, items[i]), (i + 1, job), (i, job))
        if day % 9 == 4:
            s.clear()
        s.query(0, n, q)
        s.query(max(0, i - 13), min(n, i + 23), 18 - q)
        count = (0, 1, 14, 37, MAX_COUNT, 2**42 + 33)[day % 6]
        s.repeat(i, count, q)
        s.repeat(i + 1, count, q)
    return s


def corrections(modules, n, width, points):
    items = tuple(Job((0 if i < width else i + 1, 1, True)) for i in range(n))
    s = Stream(modules, f"manifest-{n}", items, width)
    s.query(0, n)
    s.repeat(0, MAX_COUNT)
    # Adjacent positions straddle leaf depths. Keep all edits within a
    # stable set, then escape it before reading through the dirty leaves.
    s.edit(*((i, Job((-i - 1, 1, 1))) for i in points))
    s.query(0, n)
    for mask in range(1, 1 << len(points)):
        edits = [(i, Job((mask - i, 1, True if mask & 1 else 1)))
                 for j, i in enumerate(points) if mask >> j & 1]
        i, job = edits[-1]
        s.edit(*edits, (i, items[i]), (i, job))
        s.query(0, n)
        s.query(max(0, i - width + 1), min(n, i + width))
        s.repeat(i, mask % 5)
    if n == 83:
        # Force indexed access first in an untouched gap, then across
        # pending edits, then ask for the previous whole result again.
        s.query(11, 44)
        s.query(8, n)
        s.query(0, n)
        # Restore the tracked set before escaping it in the same block.
        s.edit(*((i, items[i]) for i in points))
        s.query(0, n)
        s.edit(*((i, Job((i + 2, 1, True))) for i in points))
        s.query(0, n)
    other = points[0] - 1 if points[0] else 1
    s.edit((other, Job((13, 1, 1))), (points[-1], items[points[-1]]))
    s.query(0, n)
    s.edit((other, Job((13, 1, True))))
    s.query(0, n)
    s.edit((other, Job((13, 1, 1))))
    s.query(0, n)
    s.query(1, n)
    s.edit((other, Job((13, 1, True))))
    s.query(0, n)
    s.edit((other, items[other]), (0, items[0]))
    s.clear()
    s.query(0, n)
    s.query(n, n)
    for i in range(1, min(n, 69)):
        s.query(i, n)
    # Change a silent leaf without changing its result. Then make it
    # visible, expand the tracked set and undo across two edit calls.
    s.edit()
    s.edit((0, items[0]), (0, Job((0, 1, 1))))
    s.query(0, n)
    s.repeat(0, MAX_COUNT)
    s.edit((0, Job((3, 1, True))))
    s.query(0, n)
    s.repeat(0, 2)
    s.edit((1, Job((4, 1, 1))))
    s.query(0, n)
    s.edit((0, Job((0, 1, True))))
    s.edit((1, items[1]))
    s.query(0, n)
    s.edit(*((i, Job((0, 1, 1))) for i in range(0, n, width)))
    s.query(1, n)
    s.query(0, n)
    return s


def main(modules):
    sanity()
    ordinary = conveyor(modules)
    large = corrections(modules, 83, 5, (0, 9, 10, 44, 82))
    small = corrections(modules, 14, 3, (5, 6, 13))
    ordinary.query(0, 227, 9)
    ordinary.repeat(0, MAX_COUNT, 18)
    count = sum(s.finish() for s in (ordinary, large, small))
    print(f"PASS {count} ordered operations per engine, bounded synthetic cases only")


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("usage: python3 -B audit.py interval.py candidate.py")
    main((load("reference", argv[1]).Interval, load("candidate", argv[2]).make))
