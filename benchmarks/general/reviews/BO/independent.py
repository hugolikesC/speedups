"""Compare a full map, a tag-free row scan and exact bidirectional masks."""

from dataclasses import dataclass
from itertools import product
from typing import NamedTuple


B = 32


class Page(NamedTuple):
    rows: tuple
    stamp: object
    parent: object
    mask: int


def publish(rows, old, writes):
    """Standalone fixtures only. The cross-check uses the reviewed constructors."""
    if old is None:
        return tuple(Page(rows[i:i+B], object(), None, 0) for i in range(0, len(rows), B))
    pages = list(old)
    for p in {i // B for i, _ in writes}:
        data = rows[p*B:p*B+B]
        mask = sum(1 << j for j, x in enumerate(data) if x is not old[p].rows[j])
        if mask:
            pages[p] = Page(data, object(), old[p].stamp, mask)
    return tuple(pages) if any(x is not y for x, y in zip(pages, old)) else old


@dataclass
class Work:
    calls: int = 0
    samples: int = 0
    pages: int = 0
    links: int = 0
    probes: int = 0
    overlap: int = 0
    patches: int = 0
    copies: int = 0
    outer: int = 0


def delta(a, b, w):
    """Exact identity changes, even across undo and sibling branches."""
    w.links += 1
    if b.parent is a.stamp:
        return b.mask
    w.links += 1
    if a.parent is b.stamp:
        return a.mask
    w.links += 1
    if a.parent is not None:
        w.links += 1
        if a.parent is b.parent:
            diff = a.mask ^ b.mask
            both = a.mask & b.mask
            while both:
                bit = both & -both
                both ^= bit
                j = bit.bit_length() - 1
                w.overlap += 1
                w.probes += 1
                if a.rows[j] is not b.rows[j]:
                    diff |= bit
            return diff
    w.probes += len(b.rows)
    return sum(1 << j for j, x in enumerate(b.rows) if x is not a.rows[j])


class Mapper:
    def __init__(self, mode, work):
        self.mode, self.w = mode, work
        self.last = None

    def apply(self, plan, data):
        fn, scale = plan
        w = self.w
        warm = self.last is not None and self.last[0] is plan
        if warm:
            _, old, result = self.last
            if data is old:
                return result
            warm = len(old) == len(data) and (not data or len(old[-1].rows) == len(data[-1].rows))

        def page(p, b):
            start = p * B
            if warm:
                w.pages += 1
                a, prior = old[p], result[p]
                if a is b:
                    return prior
                if self.mode == 'scan':
                    # Only the rows and page identity are needed here.
                    w.probes += len(b.rows)
                    before = w.calls
                    out = tuple(prior[j] if x is a.rows[j] else fn(start+j, x, scale)
                                for j, x in enumerate(b.rows))
                    w.copies += len(out) - (w.calls - before)
                    return out
                mask = delta(a, b, w)
                if not mask:
                    return prior
                if mask != (1 << len(b.rows)) - 1:
                    out = list(prior)
                    w.copies += 2 * len(out)
                    while mask:
                        bit = mask & -mask
                        mask ^= bit
                        j = bit.bit_length() - 1
                        out[j] = fn(start+j, b.rows[j], scale)
                        w.patches += 1
                    return tuple(out)
            return tuple(fn(start+j, x, scale) for j, x in enumerate(b.rows))

        w.outer += len(data)
        reply = tuple(page(p, b) for p, b in enumerate(data))
        if self.mode != 'full':
            self.last = plan, data, reply
        return reply


def scenarios():
    # Events are (operation, argument). Branches always start from the last load.
    rows = tuple((i, i+1, i+2, i+3) for i in range(256))
    starts = range(0, 256, B)
    stripe = [('edit', [(i+t, (t, i, 8, 9)) for i in starts]) for t in range(16)]
    yield 'stripe', [('load', rows)] + stripe
    shared = (71, 72, 73, 74)
    branches = []
    for t in range(16):
        writes = []
        for i in starts:
            writes.extend(((i, shared), (i+1, (t, 0, i, 6)), (i+2+t%2, (2, t, i, 5))))
        branches.append(('branch', writes))
    yield 'siblings', [('load', rows)] + branches + [('undo', None)]
    heavy = tuple((i,) if i < 16 else tuple(range(256)) for i in range(31))
    yield 'cliff', [('load', heavy)] + [
        ('edit', [(i, (100*t+i,)) for i in range(16)]) for t in range(1, 17)]
    yield 'fresh', [('load', tuple((i,) for i in range(256))) for _ in range(17)]
    yield 'edges', [
        ('load', ()), ('undo', None), ('load', rows[:33]),
        ('edit', [(32, (8,)), (32, rows[32])]), ('edit', [(0, (8,))]),
        ('edit', [(1, (7,))]), ('branch', [(2, (6,))]), ('undo', None),
        ('plan', -3), ('load', rows[:63]), ('load', rows[:64]),
        ('load', rows[:65]), ('load', rows[:1]), ('load', ()),
    ]


def replay(events, mode, cj=None):
    w = Work()
    engine = cj.Reuse() if mode == 'reviewed' else Mapper(mode, w)
    build = cj.Build() if cj else None
    saved = []

    def total(i, row, scale):
        # Passive instrumentation. The result depends only on the arguments.
        visited.append(i)
        w.calls += 1
        w.samples += len(row)
        return i, sum(row) * scale

    plan = cj.Program(total, 2) if cj else (total, 2)
    previous = None
    repeats = 0
    for kind, arg in events:
        if kind == 'load':
            rows = arg
            source = cj.load(rows, build) if cj else publish(rows, None, ())
            root = rows, source
        elif kind == 'undo':
            rows, source = root
        elif kind == 'plan':
            plan = cj.Program(total, arg) if cj else (total, arg)
        else:
            if kind == 'branch':
                rows, source = root
            temp = list(rows)
            for i, row in arg:
                temp[i] = row
            rows = tuple(temp)
            source = cj.revise(source, arg, build) if cj else publish(rows, source, arg)
        changed = len(rows)
        if previous and previous[0] is plan and len(previous[1]) == len(rows):
            changed = sum(x is not y for x, y in zip(previous[1], rows))
        previous = plan, rows
        before = w.calls
        visited = []
        reply = engine.apply(plan, source)
        if any(x >= y for x, y in zip(visited, visited[1:])):
            raise AssertionError('callback order')
        calls = w.calls - before
        if mode == 'reviewed':
            if not (changed <= calls <= len(rows) and 16*calls <= 31*changed):
                raise AssertionError(('bound', changed, calls))
            if engine.cost.calls != w.calls:
                raise AssertionError('call counter')
            if engine.cost.repeats == repeats:
                w.outer += len(source)
            repeats = engine.cost.repeats
        elif calls != (len(rows) if mode == 'full' else changed):
            raise AssertionError(('exact count', mode, changed, calls))
        flat = tuple((i, plan[1] * sum(row)) for i, row in enumerate(rows))
        expected = tuple(flat[i:i+B] for i in range(0, len(flat), B))
        if (type(reply) is not tuple or any(type(p) is not tuple for p in reply)
                or reply != expected):
            raise AssertionError((kind, mode))
        saved.append((reply, expected))
    if mode == 'reviewed':
        c = engine.cost
        w.pages, w.links, w.probes = c.pages, c.parents, c.probes
        w.patches, w.copies = c.patched, c.copies
    del engine
    if any(a != b for a, b in saved):
        raise AssertionError('saved reply changed')
    return w, build


def siblings(cj=None):
    """Every combination of five identity relationships at five positions."""
    root = tuple((i,) for i in range(5))
    shared = tuple((i+10,) for i in range(5))
    other = tuple((i+20,) for i in range(5))
    checked = 0
    for pattern in product(range(5), repeat=5):
        # 0 untouched, 1 left only, 2 right only, 3 shared, 4 distinct.
        left = [(i, shared[i]) for i, k in enumerate(pattern) if k in (1, 3, 4)]
        right = [(i, other[i] if k == 4 else shared[i])
                 for i, k in enumerate(pattern) if k in (2, 3, 4)]
        events = [('load', root), ('branch', left), ('branch', right), ('undo', None)]
        for mode in (('scan', 'exact', 'reviewed') if cj else ('scan', 'exact')):
            replay(events, mode, cj)
        checked += 1
    return checked


def main(cj=None):
    for name, events in scenarios():
        print(name, len(events), 'jobs')
        modes = ('full', 'scan', 'exact', 'reviewed') if cj else ('full', 'scan', 'exact')
        for mode in modes:
            w, build = replay(events, mode, cj)
            print(mode, w)
        if cj:
            print('shared input construction per run', build)
    print('sibling patterns checked', siblings(cj))


if __name__ == '__main__':
    main()
