"""Share results of repeated single-input regions in a static pure dataflow graph."""

from collections import Counter, OrderedDict
from dataclasses import dataclass
from heapq import heappop, heappush
from operator import add


class Graph:
    """Source IDs precede derived values. Register each reusable operation once."""

    def __init__(self, sources):
        self.sources = sources
        self.ops = []
        self.steps = []
        self.outputs = ()

    def register(self, function):
        self.ops.append(function)
        return len(self.ops) - 1

    def node(self, op, *inputs):
        if not inputs:
            raise ValueError("supply constants as fixed sources")
        self.steps.append((op, inputs))
        return self.sources + len(self.steps) - 1


class Cache:
    """Charge key and result fields plus two recency links per retained record."""

    def __init__(self, budget, work):
        self.table = OrderedDict()
        self.budget = budget
        self.used = self.peak = 0
        self.work = work

    def get(self, key):
        self.work["probe"] += 1
        self.work["key"] += len(key)
        value = self.table.get(key)
        if value is not None:
            self.table.move_to_end(key)
            self.work["hit"] += 1
        return value

    def put(self, key, result):
        cost = 2 + len(key) + len(result)
        if cost > self.budget:
            return
        while self.used + cost > self.budget:
            k, v = self.table.popitem(last=False)
            self.used -= 2 + len(k) + len(v)
            self.work["evict"] += 1
        self.table[key] = result
        self.used += cost
        self.peak = max(self.peak, self.used)
        self.work["put"] += 1


@dataclass(slots=True)
class Shape:
    code: tuple
    exits: tuple
    users: tuple
    number: int
    misses: int = 0


@dataclass(slots=True)
class Region:
    nodes: list
    inputs: tuple = ()
    targets: tuple = ()
    shape: Shape | None = None
    shadow: list | None = None
    current: int | None = None


def partition(g, limit):
    """Discover single-entry regions and intern their bodies in local coordinates."""
    size = g.sources + len(g.steps)
    owner = [-1] * size
    slot = [0] * size
    watch = [[] for _ in range(size)]
    visible = set(g.outputs)
    regions = []
    for i, (_, args) in enumerate(g.steps, g.sources):
        r = owner[args[0]]
        if (r < 0 or len(regions[r].nodes) >= limit
                or any(owner[a] != r for a in args)):
            r = len(regions)
            regions.append(Region([]))
            for a in args:
                watch[a].append(r)
                visible.add(a)
        owner[i] = r
        slot[i] = len(regions[r].nodes)
        regions[r].nodes.append(i)

    # Only external wires need published storage. Internal values occupy
    # private snapshots, allocated lazily on the first materialization.
    addr = list(range(g.sources)) + [-1] * len(g.steps)
    wires = watch[:g.sources]
    for i in range(g.sources, size):
        if i in visible or len(regions[owner[i]].nodes) == 1:
            addr[i] = len(wires)
            wires.append(watch[i])
    pool = {}
    for group in regions:
        args = g.steps[group.nodes[0] - g.sources][1]
        group.inputs = tuple(addr[a] for a in args)
        group.targets = tuple(addr[i] for i in group.nodes if addr[i] >= 0)
        if len(group.nodes) == 1:
            continue
        code = []
        for i in group.nodes[1:]:
            op, deps = g.steps[i - g.sources]
            code.append((op, tuple(slot[a] for a in deps)))
        exits = tuple(slot[i] for i in group.nodes if i in visible)
        key = (tuple(code), exits)
        if key not in pool:
            masks = [0] * len(group.nodes)
            for j, (_, deps) in enumerate(code, 1):
                for d in deps:
                    masks[d] |= 1 << j
            pool[key] = Shape(key[0], exits, tuple(masks), len(pool))
        group.shape = pool[key]
    return regions, wires, tuple(addr[i] for i in g.outputs)


class Pipeline:
    """Start with all sources, then supply batches of unique (source, value) edits."""

    def __init__(self, graph, mode="regions", budget=192, limit=64, audit=False):
        assert mode in ("direct", "dirty", "stages", "regions", "open")
        assert budget >= 0 and 1 <= limit <= 64
        self.g, self.mode = graph, mode
        self.work = Counter()
        self.cache = Cache(budget, self.work)
        self.trace = [] if audit else None
        if mode == "direct":
            self.values = [None] * (graph.sources + len(graph.steps))
            self.outputs = graph.outputs
        else:
            width = limit if mode in ("regions", "open") else 1
            self.regions, self.watch, self.outputs = partition(graph, width)
            self.values = [None] * len(self.watch)
            self.waiting = [False] * len(self.regions)
            self.queue = []

    def _call(self, node, op, args):
        self.work["call"] += 1
        if self.trace is not None:
            self.trace.append((node, args))
        return self.g.ops[op](*args)

    def _publish(self, node, value):
        self.work["compare"] += 1
        if self.values[node] == value:
            return
        self.values[node] = value
        for r in self.watch[node]:
            self.work["edge"] += 1
            if not self.waiting[r]:
                heappush(self.queue, r)
                self.waiting[r] = True
                self.work["queue"] += 1

    def _materialize(self, group, seed):
        # A hit never updates this private snapshot. A miss patches it from
        # its own last fully evaluated input, even after intervening hits.
        s, last = group.shape, group.shadow
        if last is None:
            last = group.shadow = [None] * len(group.nodes)
        self.work["compare"] += 1
        if last[0] != seed:
            last[0] = seed
            pending = s.users[0]
            self.work["mask"] += 1
            while pending:
                bit = pending & -pending
                pending ^= bit
                j = bit.bit_length() - 1
                op, deps = s.code[j - 1]
                self.work["args"] += len(deps)
                value = self._call(group.nodes[j], op, tuple(last[d] for d in deps))
                self.work["compare"] += 1
                if last[j] != value:
                    last[j] = value
                    pending |= s.users[j]
                    self.work["mask"] += 1
        self.work["pack"] += len(s.exits)
        return tuple(last[j] for j in s.exits)

    def _body(self, group, seed):
        s, cache = group.shape, self.cache
        charge = 4 + len(s.exits)
        # Abandon a shape after a long cold streak. No future inputs inspected.
        if (len(s.code) < 3 or charge > cache.budget or
                (self.mode == "regions" and
                 s.misses >= max(8, 2 * (cache.budget // charge)))):
            self.work["pass"] += 1
            return self._materialize(group, seed)
        key = (s.number, seed)
        result = cache.get(key)
        if result is None:
            if self.mode == "regions":
                s.misses += 1
            result = self._materialize(group, seed)
            cache.put(key, result)
        elif self.mode == "regions":
            s.misses = 0
        return result

    def _visit(self, group):
        root = group.nodes[0]
        op = self.g.steps[root - self.g.sources][0]
        args = tuple(self.values[i] for i in group.inputs)
        self.work["args"] += len(args)
        if self.mode == "stages" and len(args) + 4 <= self.cache.budget:
            key = (op,) + args
            result = self.cache.get(key)
            if result is None:
                result = (self._call(root, op, args),)
                self.cache.put(key, result)
            seed = result[0]
        else:
            seed = self._call(root, op, args)
        if group.shape is None:
            self._publish(group.targets[0], seed)
            return
        self.work["compare"] += 1
        if group.current != seed:
            group.current = seed
            result = self._body(group, seed)
            for wire, value in zip(group.targets, result):
                self._publish(wire, value)

    def update(self, changes):
        """All changes take effect together. Return every output in declared order."""
        self.work.clear()
        if self.trace is not None:
            self.trace.clear()
        self.work["input"] += len(changes)
        if self.mode == "direct":
            for node, value in changes:
                self.values[node] = value
            for node, (op, deps) in enumerate(self.g.steps, self.g.sources):
                self.work["args"] += len(deps)
                args = tuple(self.values[a] for a in deps)
                self.values[node] = self._call(node, op, args)
        else:
            for node, value in changes:
                self._publish(node, value)
            while self.queue:
                r = heappop(self.queue)
                self.waiting[r] = False
                self._visit(self.regions[r])
        self.work["output"] += len(self.outputs)
        return tuple(self.values[i] for i in self.outputs)


def stock():
    """Reserve complete cartons against eight weekly requirements."""
    g = Graph(1)
    plus = g.register(add)
    left = g.node(g.register(lambda qty: qty // 12), 0)
    penalty = None
    for week, demand in enumerate((2, 3, 2, 4, 3, 1, 2, 3)):
        short = g.node(g.register(lambda x, d=demand: max(0, d - x)), left)
        fee = g.node(g.register(lambda x, w=week: x * (11 - w)), short)
        penalty = fee if penalty is None else g.node(plus, penalty, fee)
        left = g.node(g.register(lambda x, d=demand: max(0, x - d)), left)
    g.outputs = (left, penalty)
    return g


def palette():
    """Map eight-bit samples to 64 false colors and integer luma."""
    g = Graph(1)
    level = g.node(g.register(lambda x: x >> 2), 0)
    place = g.node(g.register(lambda x: (x * 510 + 31) // 63), level)
    clip = g.register(lambda x: max(0, 255 - x))
    curve = g.register(lambda x: (x * x + 127) // 255)
    rgb = []
    for center in (510, 255, 0):
        distance = g.node(g.register(lambda x, c=center: abs(x - c)), place)
        rgb.append(g.node(curve, g.node(clip, distance)))
    pack = g.register(lambda r, g, b: (r << 16) | (g << 8) | b)
    luma = g.register(lambda r, g, b: (77 * r + 150 * g + 29 * b) >> 8)
    g.outputs = (g.node(pack, *rgb), g.node(luma, *rgb))
    return g


def layout():
    """Lay out fixed-width text blocks and report overflow on a 500px card."""
    g = Graph(2)
    plus = g.register(add)
    columns = g.node(g.register(lambda px, cap: max(1, (min(px, cap) - 24) // 8)), 0, 1)
    height = None
    for chars, line_px in ((37, 26), (83, 16), (117, 16), (49, 20),
                           (209, 16), (71, 16), (29, 18), (34, 20)):
        lines = g.node(g.register(lambda w, c=chars: (c + w - 1) // w), columns)
        block = g.node(g.register(lambda n, h=line_px: 8 + n * h), lines)
        height = block if height is None else g.node(plus, height, block)
    g.outputs = (height, g.node(g.register(lambda h: int(h > 500)), height))
    return g


def panel(row, count, image_width=0):
    """Interleave independent computations, then add cross-row dependencies."""
    g = Graph(count + row.sources - 1)
    g.ops = row.ops.copy()
    shared = list(range(count, g.sources))
    rows = [[i] + shared for i in range(count)]
    for op, deps in row.steps:
        for ids in rows:
            ids.append(g.node(op, *(ids[i] for i in deps)))
    outputs = [tuple(ids[i] for i in row.outputs) for ids in rows]
    plus = g.register(add)
    layer = [out[-1] for out in outputs]
    if image_width:
        contrast = g.register(lambda x, y: abs(x - y))
        pairs = [(i - 1, i) for i in range(count) if i % image_width]
        pairs += [(i - image_width, i) for i in range(image_width, count)]
        layer = [g.node(contrast, layer[a], layer[b]) for a, b in pairs]
        outputs = [(rgb,) for rgb, _ in outputs]
    while len(layer) > 1:
        layer = [g.node(plus, a, b) for a, b in zip(layer[::2], layer[1::2])] + (
            [layer[-1]] if len(layer) % 2 else [])
    g.outputs = (layer[0],) + tuple(x for out in outputs for x in out)
    return g


def stream(count, base, unit, levels, viewport=None):
    """Small source edits, occasionally in adjacent batches or within a level."""
    values = [base + (5 * i % levels) * unit + i // levels for i in range(count)]
    yield tuple(enumerate(values)) + (((count, viewport[0]),) if viewport else ())
    for t in range(1, 97):
        edits = []
        if t % 12:
            for j in range(3 if t % 3 == 0 else 1):
                i = (13 * t + j) % count
                level, noise = divmod(values[i] - base, unit)
                if (t + j) % 4:
                    level = (level + 1 + (7 * t + j) % (levels - 1)) % levels
                values[i] = base + level * unit + (noise + 1) % unit
                edits.append((i, values[i]))
        if viewport and t in viewport:
            edits.append((count, viewport[t]))
        yield tuple(edits)


def cycle(fold=False):
    """Cheap unique transitions cycle through one more key than fits."""
    g = Graph(1)
    v = g.node(g.register(lambda x: x), 0)
    if fold:
        v = g.node(g.register(lambda x: x % 2), v)
    shift = g.register(lambda x: x + 1)
    for _ in range(12):
        v = g.node(shift, v)
    g.outputs = (v,)
    return g


def scenarios():
    yield "stock", panel(stock(), 48), list(stream(48, 0, 12, 24)), 192
    yield "palette", panel(palette(), 48, 8), list(stream(48, 0, 4, 64)), 192
    caps = {0: 330, 20: 260, 43: 228, 60: 212, 80: 324}
    yield "layout", panel(layout(), 48), list(stream(48, 200, 8, 16, caps)), 192
    yield "thrash", cycle(), [((0, i % 5),) for i in range(41)], 20
    keys = [i % 5 for i in range(15)] + [i % 2 for i in range(26)]
    yield "late-reuse", cycle(), [((0, k),) for k in keys], 20
    yield "late-fold", cycle(True), [((0, i),) for i in range(41)], 96


def evaluate(g, frames, mode, budget):
    engine = Pipeline(g, mode, budget)
    results = []
    later = Counter()
    for i, changes in enumerate(frames):
        results.append(engine.update(changes))
        if not i:
            cold = engine.work.copy()
        else:
            later.update(engine.work)
    slots = len(engine.values)
    if mode == "direct":
        setup = (0, 0, 0, slots, slots)
    else:
        multi = [r for r in engine.regions if r.shape]
        shapes = {r.shape.number for r in multi}
        # One current seed per nonsingleton, plus a snapshot on demand.
        active = slots + len(multi) + sum(len(r.shadow) for r in multi if r.shadow)
        limit = slots + len(multi) + sum(len(r.nodes) for r in multi)
        setup = (len(engine.regions), sum(map(len, engine.watch)), len(shapes),
                 active, limit)
    return results, setup, cold, later, engine.cache.peak


def main():
    fields = "call args compare edge queue mask pack probe key hit put evict pass".split()
    for name, g, frames, budget in scenarios():
        edges = sum(len(deps) for _, deps in g.steps)
        print(f"\n{name}   {len(g.steps)} steps, {edges} incoming slots,"
              f" {len(frames)} frames, {sum(map(len, frames))} input pairs,"
              f" {len(g.outputs)*len(frames)} output fields")
        print("mode budget regions watches shapes active bound cache_peak phase", *fields)
        for mode, cap in (("direct", 0), ("dirty", 0), ("stages", budget),
                          ("regions", 0), ("open", budget), ("regions", budget),
                          ("stages", None), ("stages", 16384)):
            if cap is None:
                # Match the total value-slot bound, independent of cache hits.
                cap = budget + extra
            out, setup, cold, later, peak = evaluate(g, frames, mode, cap)
            if mode == "direct":
                expected = out
            if mode == "regions":
                extra = setup[-1] - g.sources - len(g.steps)
            assert expected == out
            for phase, work in (("cold", cold), ("edits", later)):
                print(mode, cap, *setup, peak, phase, *(work[k] for k in fields))
    print("\nAll ordered output sequences agree.")


if __name__ == "__main__":
    main()
