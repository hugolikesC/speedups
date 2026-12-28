"""Shared jumps for a fixed finite control graph. Run this file for the comparisons."""

from dataclasses import dataclass
from itertools import repeat


@dataclass
class Work:
    rows: int = 0             # step calls to build a table
    labels: int = 0           # logical bytes in the edge labels
    visits: int = 0           # graph passes after decoding
    rings: int = 0
    ring_bytes: int = 0       # logical bytes in packed cycle tapes
    gates: int = 0            # cold admission checks
    steps: int = 0            # iterations of the linear loop
    jumps: int = 0            # indexed requests
    searches: int = 0         # jumps ending strictly inside a tail
    comparisons: int = 0      # preorder comparisons in those searches
    links: int = 0            # nonempty tail emissions followed
    parts: int = 0            # nonempty pieces submitted for output
    grows: int = 0            # cached repeat-block builds, including replacements
    live: int = 0             # current extra repeat-block bytes
    repeated: int = 0         # bytes produced by repetition
    joined: int = 0           # bytes submitted to a final join
    output: int = 0           # logical bytes delivered


def _finish(parts, work):
    work.parts += len(parts)
    if len(parts) == 1 and type(parts[0]) is bytes:
        data = parts[0]
    else:
        data = b"".join(parts)
        work.joined += len(data)
    work.output += len(data)
    return data


def direct(step, start, length, total, work):
    """Evaluate each action. step may also be a predecoded table lookup."""
    parts = []
    state = start
    for _ in range(length):
        state, delta, label = step(state)
        total += delta
        if label:
            parts.append(label)
    work.steps += length
    return state, total, _finish(parts, work)


def _decode(size, step, work):
    edges = [step(i) for i in range(size)]
    work.rows += size
    work.labels += sum(len(label) for _, _, label in edges)
    return edges


class _Ring:
    def __init__(self, v, degree, edges, entry, work):
        self.nodes = []
        self.sums = [0]
        self.offsets = [0]
        chunks = []
        while degree[v]:
            degree[v] = 0
            entry[v] = self, len(self.nodes)
            self.nodes.append(v)
            v, amount, label = edges[v]
            self.sums.append(self.sums[-1] + amount)
            self.offsets.append(self.offsets[-1] + len(label))
            chunks.append(label)
            work.visits += 1
        self.tape = b"".join(chunks)
        self.block = self.tape
        self.copies = 1
        work.rings += 1
        work.ring_bytes += len(self.tape)

    def whole(self, turns, parts, work, budget):
        if budget == 0:
            parts.append(self.tape * turns)
            if turns > 1:
                work.repeated += len(parts[-1])
            return
        # One immutable block per cycle. Smaller requests can take a view.
        cap = max(1, budget // len(self.tape))
        if self.copies < min(turns, cap):
            if self.copies > 1:
                work.live -= len(self.block)
            self.copies = min(cap, max(turns, 2 * self.copies))
            self.block = self.tape * self.copies
            work.grows += 1
            work.repeated += len(self.block)
            work.live += len(self.block)
        blocks, rest = divmod(turns, self.copies)
        parts.extend(repeat(self.block, blocks))
        if rest:
            parts.append(memoryview(self.block)[:rest * len(self.tape)])

    def read(self, i, length, parts, work, budget):
        turns, j = divmod(i + length, len(self.nodes))
        gain = turns * self.sums[-1] + self.sums[j] - self.sums[i]
        tape = self.tape
        if tape:
            left, right = self.offsets[i], self.offsets[j]
            if turns == 0:
                if left < right:
                    parts.append(memoryview(tape)[left:right])
            else:
                if left:
                    if left < len(tape):
                        parts.append(memoryview(tape)[left:])
                    turns -= 1
                if turns:
                    self.whole(turns, parts, work, budget)
                if right:
                    parts.append(memoryview(tape)[:right])
        return self.nodes[j], gain


class _Index:
    def __init__(self, size, step, work):
        self.edges = _decode(size, step, work)
        degree = [0] * size
        children = [[] for _ in range(size)]
        for v, _, _ in self.edges:
            degree[v] += 1
        queue = [v for v in range(size) if degree[v] == 0]
        work.visits += 2 * size
        # Strip the incoming trees. Save reverse edges only for those trees.
        for v in queue:
            parent = self.edges[v][0]
            children[parent].append(v)
            degree[parent] -= 1
            if not degree[parent]:
                queue.append(parent)
            work.visits += 1

        self.entry = [None] * size
        stack = []
        for v in range(size):
            work.visits += 1
            if degree[v]:
                ring = _Ring(v, degree, self.edges, self.entry, work)
                stack.extend(ring.nodes)

        self.depth = [0] * size
        self.gain = [0] * size
        self.emit = [-1] * size
        self.order = []
        self.stamp = [0] * size
        self.levels = []
        # Preorder in the forest rooted at cycle vertices.
        while stack:
            v = stack.pop()
            if self.entry[v] is None:
                parent, delta, label = self.edges[v]
                self.entry[v] = self.entry[parent]
                self.depth[v] = self.depth[parent] + 1
                self.gain[v] = delta + self.gain[parent]
                self.emit[v] = v if label else self.emit[parent]
            d = self.depth[v]
            if d == len(self.levels):
                self.levels.append([])
            self.stamp[v] = len(self.order)
            self.levels[d].append(len(self.order))
            self.order.append(v)
            stack.extend(children[v])
            work.visits += 1

    def ancestor(self, v, depth, work):
        row = self.levels[depth]
        lo, hi = 0, len(row)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            work.comparisons += 1
            if row[mid] <= self.stamp[v]:
                lo = mid
            else:
                hi = mid
        return self.order[row[lo]]

    def run(self, start, length, total, work, budget):
        work.jumps += 1
        d = self.depth[start]
        stop = max(0, d - length)
        parts = []
        v = self.emit[start]
        while v != -1 and self.depth[v] > stop:
            parent, _, label = self.edges[v]
            parts.append(label)
            v = self.emit[parent]
            work.links += 1
        total += self.gain[start]
        if stop:
            work.searches += 1
            end = self.ancestor(start, stop, work)
            total -= self.gain[end]
        else:
            ring, i = self.entry[start]
            end, extra = ring.read(i, length - d, parts, work, budget)
            total += extra
        return end, total, _finish(parts, work)


class Runs:
    """One immutable action rule shared by all callers. See idea.md for the domain."""

    def __init__(self, size, step, limit=4096, block_bytes=2048):
        self.size = size
        self.step = step
        self.limit = limit
        self.block_bytes = block_bytes
        self.work = Work()
        self.index = None
        self.credit = 0

    def run(self, start, length, total=0):
        if length == 0:
            return start, total, b""
        if self.index is None:
            self.work.gates += 1
            if length >= 8 and self.size <= self.limit:
                self.credit += length
            if self.credit < 8 * self.size:
                return direct(self.step, start, length, total, self.work)
            self.index = _Index(self.size, self.step, self.work)
            self.credit = 0
        return self.index.run(start, length, total, self.work, self.block_bytes)


def layout(s):
    # Next-fit lines of width 24. Report completed line widths in order.
    widths = (5, 13, 7, 9, 3)
    phase, used = divmod(s, 25)
    width = widths[phase]
    wrap = used + width > 24
    label = bytes((used,)) if wrap else b""
    used = width if wrap else used + width
    return (phase + 1) % len(widths) * 25 + used, int(wrap), label


def scan(s):
    # Count overlapping "aba" in a repeated text, retaining the matched prefix.
    text = b"baababab"
    phase, prefix = divmod(s, 3)
    a = text[phase] == 97
    hit = int(a and prefix == 2)
    prefix = 1 if a else (2 if prefix == 1 else 0)
    return (phase + 1) % len(text) * 3 + prefix, hit, b""


def inventory(s):
    # Capacity 31. Count unfilled demand and report shortage/spill events.
    changes = (12, -9, 17, -13, -18, 8, 10, -12)
    phase, stock = divmod(s, 32)
    raw = stock + changes[phase]
    stock = min(31, max(0, raw))
    label = b""
    if stock != raw:
        label = bytes((ord("S") if raw < 0 else ord("X"), abs(stock - raw)))
    return (phase + 1) % len(changes) * 32 + stock, max(0, -raw), label


def _compare(name, size, step, requests, compare_blocks=False):
    plain, cached, memo = Work(), Work(), Work()
    answers = {}
    lookup = _decode(size, step, cached).__getitem__
    shared = Runs(size, step)
    raw = Runs(size, step, block_bytes=0) if compare_blocks else None
    for request in requests:
        x = direct(step, *request, plain)
        y = direct(lookup, *request, cached)
        z = shared.run(*request)
        s, n, base = request
        key = s, n
        answer = answers.get(key)
        if answer is None:
            answer = answers[key] = direct(step, s, n, 0, memo)
        end, delta, data = answer
        if x != y or x != z or (end, base + delta, data) != x:
            raise AssertionError((name, request))
        if raw and raw.run(*request) != x:
            raise AssertionError((name, request))
    print(name, len(requests), "requests")
    print(" direct", plain)
    print(" cached", cached)
    print(" memo", len(answers), "keys, miss work", memo)
    print(" shared", shared.work)
    if raw:
        print(" no blocks", raw.work)


def demo():
    lengths = (3, 4097, 0, 1, 8, 32, 2, 385, 9, 63, 4096, 31, 512,
               13, 7, 2049, 3, 4097)
    for name, size, step in (("layout", 125, layout), ("scan", 24, scan),
                             ("inventory", 256, inventory)):
        queries = [(u * size // 16, n, 101 * u - j)
                   for j, n in enumerate(lengths) for u in range(16)]
        _compare(name, size, step, queries)

    def dense(s):
        return (s + 1) % 7, s - 3, bytes((65 + s,)) * 8

    def bystanders(s):
        return s, s, bytes((s,)) * 64 if s else b""

    def tree(s):
        return s // 2, 1, bytes((s,)) if s else b""

    _compare("dense", 7, dense, [(i % 7, 4096 + i, i) for i in range(16)], True)
    _compare("tree", 256, tree, [(255, 2048, 0)] +
             [(128 + i % 128, 1 + i // 128, i) for i in range(512)])
    _compare("late", 256, bystanders, [(0, 8, i) for i in range(256)])
    _compare("tiny", 256, bystanders, [(0, 1, i) for i in range(256)])


if __name__ == "__main__":
    demo()
