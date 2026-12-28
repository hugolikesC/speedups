"""Snapshot updates under edits. Run with Python 3.10+, no dependencies."""

from dataclasses import dataclass, fields
from itertools import product
from random import Random


@dataclass
class Counts:
    initial: int = 0       # references copied into the mutable state
    outputs: int = 0       # references in returned tuples
    stages: int = 0        # forward snapshot commits
    calls: int = 0
    reads: int = 0         # argument slots gathered for calls
    writes: int = 0        # staged forward stores, including cached constants
    compare: int = 0       # prefix identity checks
    scans: int = 0         # backward stages
    tests: int = 0         # destination tests
    links: int = 0         # backward source visits
    groups: int = 0        # temporary plan rows
    selected: int = 0      # references in those rows
    rows_in: int = 0       # persistent stage rows allocated
    rows_out: int = 0      # persistent stage rows discarded
    probes: int = 0        # dictionary lookups
    hits: int = 0          # cached forward stores
    adds: int = 0          # persistent values stored
    drops: int = 0         # persistent values discarded
    undo: int = 0          # rollback stores
    peak: int = 0          # maximum persistent value entries


def common(old, new, w):
    for i in range(min(len(old), len(new))):
        w.compare += 1
        if old[i] is not new[i]:
            return i
    return min(len(old), len(new))


def commit(state, i, stage, w, save=None):
    pending = []
    for dst, src, fn in stage:
        if src is None:  # internal cached assignment
            value = fn
        else:
            value = fn(i, tuple(state[j] for j in src))
            w.calls += 1
            w.reads += len(src)
            if save is not None:
                save[dst] = (dst, None, value)
                w.adds += 1
        pending.append((dst, value))
    for dst, value in pending:
        state[dst] = value
    w.stages += 1
    w.writes += len(stage)


def plan(program, width, w, guard, cache=None, boundary=0):
    live = (1 << width) - 1
    end = len(program)
    stalled = 0
    groups = []
    while live and end:
        end -= 1
        w.scans += 1
        stage = program[end]
        pending, inputs = live, 0
        row = []
        for item in reversed(stage):
            dst, sources, _ = item
            w.tests += 1
            bit = 1 << dst
            if not (pending & bit):
                continue
            pending ^= bit
            hit = None
            if end < boundary:
                w.probes += 1
                hit = cache[end].get(dst)
            if hit is None:
                for j in sources:
                    inputs |= 1 << j
                w.links += len(sources)
                row.append(item)
            else:
                row.append(hit)
                w.hits += 1
            if not pending:
                break
        if row:
            row.reverse()
            groups.append((end, row))
            w.selected += len(row)
        before = pending | inputs
        stalled = stalled + 1 if before == live and len(row) == len(stage) else 0
        live = before
        if guard and stalled == 8:
            break
    w.groups += len(groups)
    return end if live else 0, groups


class Evaluator:
    """Fixed immutable initial state. Each call supplies an immutable new program."""

    def __init__(self, initial, mode):
        assert mode in ("direct", "undo", "guard", "slice", "memo")
        self.mode = mode
        self.initial = initial
        self.old = ()
        self.rows = []
        self.work = Counts()
        if mode == "undo":
            self.state = list(initial)
            self.work.initial = len(initial)

    def apply(self, program):
        w, mode, rows = self.work, self.mode, self.rows
        boundary = 0
        if mode in ("undo", "memo"):
            boundary = common(self.old, program, w)
            while len(rows) > boundary:
                removed = rows.pop()
                w.rows_out += 1
                w.drops += len(removed)
                if mode == "undo":
                    for d, value in removed:
                        self.state[d] = value
                    w.undo += len(removed)
            self.old = program

        if mode == "undo":
            state = self.state
            for i in range(boundary, len(program)):
                stage = program[i]
                # Save pre-stage values before every write, even duplicate ones.
                rows.append([(d, state[d]) for d, _, _ in stage])
                w.rows_in += 1
                w.adds += len(stage)
                commit(state, i, stage, w)
        else:
            state = list(self.initial)
            w.initial += len(state)
            cache = None
            if mode == "memo":
                cache = rows
                for _ in range(boundary, len(program)):
                    rows.append({})
                    w.rows_in += 1
            if mode == "direct":
                prefix, groups = len(program), ()
            else:
                prefix, groups = plan(program, len(state), w, mode == "guard", cache, boundary)
            for i in range(prefix):
                commit(state, i, program[i], w)
            for i, stage in reversed(groups):
                commit(state, i, stage, w, None if cache is None else cache[i])
        w.peak = max(w.peak, w.adds - w.drops)
        w.outputs += len(state)
        return tuple(state)


def reference(initial, program):
    state = initial
    for i, stage in enumerate(program):
        after = list(state)
        for dst, sources, fn in stage:
            after[dst] = fn(i, tuple(map(state.__getitem__, sources)))
        state = tuple(after)
    return state


# Synthetic assembly fixture layouts. A pose is (cos, sin, x, y).
def mounting(turn, dx, dy):
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]

    def pose(i, sources):
        x = dx + i  # the mounting station is numbered by current position
        if not sources:
            return c, s, x, dy
        a, b, px, py = sources[0]
        return a*c - b*s, b*c + a*s, px + a*x - b*dy, py + b*x + a*dy

    return pose


def assembly(seed):
    rng = Random(seed)

    def pick(n):
        return int(n * rng.random())

    def mount():
        return mounting(pick(4), pick(21) - 10, pick(21) - 10)

    def stage():
        # Advance a carrier. Re-mount three attachments, occasionally twice
        # in one snapshot, using old poses or a fresh absolute reference.
        group = [(0, (0,), mount())]
        for _ in range(3):
            d = 1 + pick(8)
            sources = ((), (0,), (0,), (d,), (1 + pick(8),))[pick(5)]
            group.append((d, sources, mount()))
        return tuple(group)

    initial = ((1, 0, 0, 0),) * 9
    program = [stage() for _ in range(72)]
    versions = [tuple(program)]
    for k in range(12):
        i = (len(program) - 2 - pick(5), pick(len(program) - 1), pick(4))[k % 3]
        if k % 4 == 0:
            program.insert(i, program[i])
        elif k % 4 == 1:
            program[i], program[i + 1] = program[i + 1], program[i]
        elif k % 4 == 2:
            del program[i]
        else:
            program[i] = stage()
        versions.append(tuple(program))
    return initial, versions


def chains(kind):
    # Late edits either expose a previously dead dependency or keep both live.
    initial = ((1, 0, 2, 1), (0, 1, -3, 4))
    rotate, slide = mounting(1, 2, 1), mounting(0, 3, -2)
    stage = ((0, (0,), rotate), (1, (1,), slide))
    base = (stage,) * 64
    versions = []
    for k in range(12):
        a = k % 2
        b = a if kind == "expose" else 1 - a
        change = ((0, (a,), rotate), (1, (b,), slide))
        versions.append((change,) + base if kind == "front" else base + (change,))
    return initial, versions


def verify(initial, versions):
    expected = [reference(initial, p) for p in versions]
    totals = {}
    for mode in ("direct", "undo", "guard", "slice", "memo"):
        e = Evaluator(initial, mode)
        replies = [e.apply(p) for p in versions]
        w = totals[mode] = e.work
        assert w.adds - w.drops == sum(map(len, e.rows))
        assert w.calls + w.hits == w.writes
        del e
        assert replies == expected, mode
    return totals


def edge_checks():
    inc = ((0, (0,), lambda i, a: a[0] + 1),)
    stamp = ((0, (), lambda i, a: i + 2),)
    double = ((0, (0,), lambda i, a: 2 * a[0]),)
    p = (stamp, inc, double, inc)
    versions = [p, (stamp,) + p, p[:2] + (inc, double), (), p, p]
    assert [reference((0,), v) for v in versions] == [(7,), (9,), (8,), (0,), (7,), (7,)]
    verify((0,), versions)
    def old(i, a):
        return a[0]

    shadow = ((0, (1,), old), (1, (0,), old), (0, (0,), double[0][2]))
    combine = ((1, (0, 1, 0), lambda i, a: a[0] * a[2] - a[1] + i),)
    assert reference((3, 7), (shadow, combine)) == (6, 34)
    verify((3, 7), [(shadow,), (shadow, combine), (shadow, shadow), (shadow,), ()])
    verify((), [(), ((),), ()])

    # Revisit A after B. B may invalidate all of A or expose an uncached slot.
    choices = (stamp, inc, double, shadow, combine)
    words = [p for n in range(3) for p in product(choices, repeat=n)]
    for a, b in product(words, repeat=2):
        verify((3, 7), (a, b, a))
    print(len(words)**2, "A-B-A checks passed")


def main():
    edge_checks()
    print("mode", *(f.name for f in fields(Counts)))
    for name, case in (("layout-41", assembly(41)), ("layout-73", assembly(73)),
                       ("expose", chains("expose")), ("late", chains("late")),
                       ("front", chains("front"))):
        initial, versions = case
        print(name, len(versions), "versions")
        for mode, w in verify(initial, versions).items():
            print(mode, *vars(w).values())


if __name__ == "__main__":
    main()
