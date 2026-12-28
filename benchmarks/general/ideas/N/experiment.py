"""Jump through exact integer pipelines. Run this file for differential counts."""

import sys
from dataclasses import dataclass
from functools import lru_cache
from itertools import repeat
from operator import itemgetter


@dataclass
class Work:
    sampled: int = 0       # source items in the optional admission test
    declined: bool = False
    reads: int = 0         # regular source reads
    links: int = 0         # dependency references counted for reclamation
    gathers: int = 0       # aligned parent spans
    dense: int = 0         # stage visits in the ordinary tick loop
    loads: int = 0         # parent values read in that loop
    frontier: int = 0      # integer cells streamed from earlier stages into that loop
    hits: int = 0          # successful transition lookups in memo mode
    keys: int = 0          # peak entries in the per-stage LRU tables
    scalar: int = 0        # ordinary rule calls
    probes: int = 0        # additional calls on affine arguments
    lines: int = 0         # affine objects including intermediate arithmetic
    guards: int = 0        # traced comparisons
    divisions: int = 0     # sign-crossing calculations
    short: int = 0         # probes certifying fewer than four ticks
    fixed: int = 0         # scalar calls avoided by a fixed point
    jumped: int = 0        # scalar calls avoided by a nonconstant certificate
    rebased: int = 0       # parent values advanced inside an aligned interval
    merged: int = 0        # output pieces joined to their predecessors
    spans: int = 0         # total stored spans after merging, including source
    peak: int = 0          # peak live column spans
    outputs: int = 0       # integer cells in the returned dense rows


def _parts(x):
    if type(x) is int:
        return x, 0
    return x.value, x.slope


class _Line:
    """Exact value + slope * t with a shared exclusive end for this path."""
    __slots__ = ("value", "slope", "path")

    def __init__(self, value, slope, path):
        self.value, self.slope, self.path = value, slope, path
        path[1].lines += 1

    def __add__(self, other):
        v, d = _parts(other)
        return _Line(self.value + v, self.slope + d, self.path)

    __radd__ = __add__

    def __sub__(self, other):
        v, d = _parts(other)
        return _Line(self.value - v, self.slope - d, self.path)

    def __rsub__(self, other):
        return _Line(other - self.value, -self.slope, self.path)

    def __neg__(self):
        return _Line(-self.value, -self.slope, self.path)

    def __mul__(self, k):
        if type(k) is not int:
            raise TypeError("Only integer constant factors are supported")
        return _Line(k * self.value, k * self.slope, self.path)

    __rmul__ = __mul__

    def _compare(self, other):
        v, d = _parts(other)
        a, b = self.value - v, self.slope - d
        path, work = self.path, self.path[1]
        work.guards += 1
        if a == 0 and b:
            path[0] = 1
        elif b and (a < 0) != (b < 0):
            # Stay strictly on this side of zero, even for non-strict guards.
            work.divisions += 1
            path[0] = min(path[0], 1 + (abs(a) - 1) // abs(b))
        return a

    def __lt__(self, x): return self._compare(x) < 0
    def __le__(self, x): return self._compare(x) <= 0
    def __gt__(self, x): return self._compare(x) > 0
    def __ge__(self, x): return self._compare(x) >= 0
    def __eq__(self, x): return self._compare(x) == 0
    def __bool__(self): return self._compare(0) != 0


def _prove(fn, state, xs, slopes, first, length, w):
    # Try the unique affine state trajectory consistent with the first tick.
    delta = first[0] - state
    path = [length, w]
    w.probes += 1
    args = [_Line(x, d, path) for x, d in zip(xs, slopes)]
    result = fn(_Line(state, delta, path), *args)
    bases, rates = zip(*map(_parts, result))
    if bases != first:
        raise ValueError("The rule is inconsistent on affine arguments")
    if rates[0] != delta:
        return 1, 0, 0
    return path[0], rates[1], rates[2]


def _push(column, n, y, dy, w):
    # A singleton can take the slope of a subsequent continuation.
    if column:
        length, start, slope = column[-1]
        if length == 1:
            slope = y - start
        if start + length * slope == y and (n == 1 or slope == dy):
            column[-1] = (length + n, start, slope)
            w.merged += 1
            return
    column.append((n, y, dy if n > 1 else 0))


def _aligned(columns, w):
    """Intersect parent intervals in order, without expanding any column."""
    pointers = list(map(iter, columns))
    active = list(map(next, pointers))
    while True:
        n = min(span[0] for span in active)
        w.gathers += len(active)
        yield n, tuple(p[1] for p in active), tuple(p[2] for p in active)
        for i, (m, v, d) in enumerate(active):
            if m == n:
                active[i] = next(pointers[i], None)
                if active[i] is None:
                    return
            else:
                active[i] = (m - n, v + n*d, d)
                w.rebased += 1


def _stage(fn, state, parents, ticks, certify, w):
    column = []
    cost = cooldown = misses = 0
    aligned = _aligned(parents, w) if parents else ((ticks, (), ()),)
    for left, xs, slopes in aligned:
        stable = not any(slopes)
        while left:
            first = fn(state, *xs)
            w.scalar += 1
            nxt, y, charge = first
            n, dy, dc = 1, 0, 0
            if stable and nxt == state:
                n = left
                w.fixed += n - 1
            elif certify and not cooldown and left >= 8:
                n, dy, dc = _prove(fn, state, xs, slopes, first, left, w)
                w.jumped += n - 1
                if n < 4:
                    w.short += 1
                    misses += 1
                    if misses >= 3:
                        cooldown = 16 + n
                else:
                    misses = 0
            _push(column, n, y, dy, w)
            if n == 1:
                state = nxt
                cost += charge
            else:
                state += n * (nxt - state)
                cost += n * charge + dc * (n * (n - 1) // 2)
            cooldown = max(0, cooldown - n)
            left -= n
            if left and not stable:
                xs = tuple(x + n*d for x, d in zip(xs, slopes))
                w.rebased += len(xs)
    return state, cost, column


def _direct(source, nodes, sinks, w, columns=(), done=(), paid=()):
    # A dense intermediate can send the remaining stages back to the tick loop.
    # Read already completed columns in order, without repeating their actions.
    start = len(done)
    tasks = nodes[start:]
    states = list(done) + [s for _, s, _ in tasks]
    costs = list(paid) + [0] * len(tasks)
    frontier = [(i, _expand(col)) for i, col in enumerate(columns) if col is not None]
    w.frontier = len(source) * len(frontier)
    row = [0] * (len(nodes) + 1)
    output = []
    select = itemgetter(*sinks) if len(sinks) > 1 else None
    for item in (range(len(source)) if columns else source):
        if columns:
            for index, stream in frontier:
                row[index] = next(stream)
        else:
            row[0] = item
        for j, (fn, _, parents) in enumerate(tasks, start):
            if len(parents) == 1:
                nxt, y, charge = fn(states[j], row[parents[0]])
            elif len(parents) == 2:
                nxt, y, charge = fn(states[j], row[parents[0]], row[parents[1]])
            else:
                nxt, y, charge = fn(states[j], *(row[p] for p in parents))
            states[j] = nxt
            costs[j] += charge
            row[j + 1] = y
        output.append(select(row) if select else ((row[sinks[0]],) if sinks else ()))
    w.dense = len(tasks) * len(source)
    w.scalar += w.dense
    w.loads = len(source) * sum(len(p) for _, _, p in tasks)
    return tuple(states), tuple(costs), tuple(output)


def _decline(source, w):
    if len(source) < 48:
        return True
    noisy = 0
    for pos in (0, (len(source) - 16) // 2, len(source) - 16):
        a, prev = source[pos], source[pos + 1]
        step, bends = prev - a, 0
        for i in range(pos + 2, pos + 16):
            value = source[i]
            bends += value - prev != step
            prev, step = value, value - prev
        w.sampled += 16
        noisy += bends >= 4
    return noisy >= 2


def _expand(column):
    for n, first, slope in column:
        if slope:
            yield from range(first, first + n*slope, slope)
        else:
            yield from repeat(first, n)


def run(source, nodes, sinks, method="jump"):
    """Return ((states, charges, ordered rows), work). Source has column ID 0.

    Each node is (pure_rule, initial_integer, tuple_of_parent_ids).
    Rule(state, *inputs) returns (next_state, value, charge). See idea.md
    for the arithmetic contract on rules in jump and force modes.
    """
    if method not in ("direct", "memo", "fixed", "jump", "force"):
        raise ValueError(method)
    w = Work(reads=len(source), outputs=len(source) * len(sinks))
    if method == "memo":
        wrapped = [(lru_cache(maxsize=256)(fn), s, p) for fn, s, p in nodes]
        result = _direct(source, wrapped, sinks, w)
        for fn, _, _ in wrapped:
            info = fn.cache_info()
            w.hits += info.hits
            w.keys += info.currsize
            fn.cache_clear()
        w.scalar -= w.hits
        return result, w
    w.declined = method == "jump" and _decline(source, w)
    if method == "direct" or w.declined or not source:
        return _direct(source, nodes, sinks, w), w

    uses = [0] * (len(nodes) + 1)
    for _, _, parents in nodes:
        for p in parents:
            uses[p] += 1
    for p in sinks:
        uses[p] += 1
    w.links = sum(uses)
    columns = [None]
    if uses[0]:
        columns[0] = []
        for item in source:
            _push(columns[0], 1, item, 0, w)
        w.spans = len(columns[0])
    else:
        w.reads = 0
    live = w.peak = w.spans
    states, costs = [], []
    for fn, state, parents in nodes:
        state, cost, column = _stage(fn, state, [columns[p] for p in parents], len(source),
                                     method != "fixed", w)
        states.append(state)
        costs.append(cost)
        w.spans += len(column)
        live += len(column)
        w.peak = max(w.peak, live)
        columns.append(column)
        for p in parents:
            uses[p] -= 1
            if not uses[p]:
                live -= len(columns[p])
                columns[p] = None
        k = len(states)
        if not uses[k]:
            live -= len(column)
            columns[-1] = None
        elif (method == "jump" and 2*k <= len(nodes) and uses[k] >= 2
              and 4*len(column) > len(source)):
            return _direct(source, nodes, sinks, w, columns, states, costs), w
        del column
    rows = tuple(zip(*(_expand(columns[p]) for p in sinks))) if sinks else ((),) * len(source)
    return (tuple(states), tuple(costs), rows), w


def _queue(rate):
    def serve(backlog, arrivals):
        ready = backlog + arrivals
        sent = min(rate, ready)
        return ready - sent, sent, ready - sent
    return serve


def _ramp(speed):
    def move(position, target):
        if position < target:
            y = min(position + speed, target)
        else:
            y = max(position - speed, target)
        return y, y, 0
    return move


def _scale(gain):
    return lambda s, x: (s, gain*x, 0)


def _clip(s, x):
    y = min(x, 16383)
    return s, y, y


def _layout(height):
    def place(used, line):
        if used + line > height:
            return line, 1, height - used
        return used + line, 0, 0
    return place


def _total(s, x):
    return s + x, s + x, x


def _sum(s, x, y):
    return s, x + y, 0


def _max(s, x, y):
    return s, max(x, y), 0


def example(name):
    """Eight branches, downstream joins and multiple output shapes."""
    nodes = []

    def add(fn, *parents, initial=0):
        nodes.append((fn, initial, parents))
        return len(nodes)

    def combine(fn, ids):
        while len(ids) > 1:
            ids = [add(fn, a, b) for a, b in zip(ids[::2], ids[1::2])]
        return ids[0]

    def phases(levels):
        return tuple(x for x, n in zip(levels, (320, 400, 560, 256, 512))
                     for _ in range(n))

    if name in ("dispatch", "shuffled", "noisy-head", "noisy-ends"):
        src = phases((18, 6, 13, 0, 8))
        if name == "shuffled":
            src = tuple(src[(521*i + 13) % len(src)] for i in range(len(src)))
        if name in ("noisy-head", "noisy-ends"):
            src = (18, 6) * 16 + src[32:]
        if name == "noisy-ends":
            src = src[:-32] + (0, 8) * 16
        lines = []
        for i in range(8):
            p = 0
            for j in range(4):
                p = add(_queue(10 + i - 2*j), p)
            lines.append(p)
        sinks = (combine(_sum, lines),)
    elif name in ("lighting", "sweep", "oscillation"):
        src = phases((3200, 900, 2800, 100, 4600))
        control = 0
        if name == "sweep":
            src = tuple(range(len(src)))
        if name == "oscillation":
            src = (1,) * len(src)
            control = add(lambda s, x: (x - s, x - s, x - s), 0)
        channels = []
        for i in range(8):
            p = add(_ramp(2 + i), control)
            p = add(_scale(3 + i), p)
            channels.append(add(_clip, p))
        sinks = (*channels, combine(_sum, channels))
    elif name == "pagination":
        src = phases((1, 2, 1, 3, 1))
        pages = [add(_total, add(_layout(94 + 9*i), 0), initial=1) for i in range(8)]
        sinks = (*pages, combine(_max, pages))
    else:
        raise ValueError(name)
    return src, tuple(nodes), sinks


def main(details=False):
    if not details:
        print("case          method     scalar    probes     calls  dense_visits    spans  peak_spans    keys   cells")
    for name in ("dispatch", "lighting", "pagination", "sweep", "shuffled",
                 "oscillation", "noisy-head", "noisy-ends"):
        source, nodes, sinks = example(name)
        for method in ("direct", "memo", "fixed", "jump", "force"):
            result, w = run(source, nodes, sinks, method)
            if method == "direct":
                reference = result
            if result != reference or w.scalar + w.fixed + w.jumped + w.hits != len(source)*len(nodes):
                raise AssertionError((name, method))
            if w.spans and w.reads + w.scalar - w.dense != w.spans + w.merged:
                raise AssertionError("piece accounting")
            if details:
                print(name, method, w)
            elif method != "force" or name in ("shuffled", "oscillation", "noisy-ends"):
                print(f"{name:13} {method:8} {w.scalar:8} {w.probes:9} {w.scalar+w.probes:9}"
                      f" {w.dense:13} {w.spans:8} {w.peak:11} {w.keys:7} {w.outputs:7}")
    print("\nAll final states, charges and ordered output rows match.")


if __name__ == "__main__":
    main("--details" in sys.argv)
