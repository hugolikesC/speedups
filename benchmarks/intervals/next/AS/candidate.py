"""Demand-driven interval summaries for trusted, pure callbacks."""

from bisect import bisect_left
from functools import reduce
from math import isqrt


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.single = states == 1
        self.arm_limit = max(1024, 4 * self.blocks)
        self.step_limit = max(2048, 2 * states)
        self.clear()

    def clear(self):
        self.recent = {}
        self.arms = {}
        self.fills = 0
        self.tree = None
        self.full = None
        self.last_block = None
        self.sides = None
        self.dirty = set()
        self.graphs = {}
        self.steps = 0
        self.runs = {}

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        items = self.items
        changed = False
        for pos, value in edits:
            if items[pos] is value:
                continue
            changed = True
            items[pos] = value
            if self.single:
                self.dirty.add(pos // self.width)
            if self.graphs:
                graph = self.graphs.pop(pos, None)
                if graph is not None:
                    self.steps -= len(graph[0])
        if changed:
            self.recent.clear()
            self.arms.clear()
            self.fills = 0
            self.full = None
            self.runs.clear()

    def _arm(self, pivot, length, state, left):
        # Store distances from a common seam. A shorter arm ends strictly
        # inside this one. The closest such arm leaves the smallest gap.
        key = pivot, state, left
        arm = self.arms.get(key)
        if arm is None:
            arm = self.arms[key] = ([], {})
        distances, results = arm
        pair = results.get(length)
        if pair is not None:
            return pair

        # Extending backwards can change the state entering the old suffix.
        if left and not self.single:
            lo = pivot - length
            pair = self.scan(tuple(self.items[lo:pivot]), lo, state)
            results[length] = pair
            self.fills += 1
            return pair

        i = bisect_left(distances, length)
        prior = distances[i - 1] if i else 0
        gap = length - prior
        # A shorter request cannot trim a longer summary. On the first
        # contraction into a wide gap, retain a few interior checkpoints.
        stride = gap
        if i < len(distances) and gap > 8 * self.width:
            stride = isqrt(gap * self.width)
        while prior < length:
            end = min(length, prior + stride)
            if left:
                lo = pivot - end
                pair = self.scan(tuple(self.items[lo:pivot - prior]), lo, state)
                if prior:
                    pair = 0, self.join(pair[1], results[prior][1])
            else:
                if prior:
                    state, prefix = results[prior]
                lo = pivot + prior
                pair = self.scan(tuple(self.items[lo:pivot + end]), lo, state)
                if prior:
                    pair = pair[0], self.join(prefix, pair[1])
            distances.insert(i, end)
            results[end] = pair
            self.fills += 1
            prior = end
            i += 1
        return pair

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.identity
        if size == self.n and self.single:
            if self.full is None:
                self.full = self._whole()
            return self.full
        if size <= self.width:
            return self.scan(tuple(self.items[lo:hi]), lo, state)
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is None:
            if self.fills >= self.arm_limit:
                self.arms.clear()
                self.fills = 0
            # Highest differing address bit splits the two included endpoints.
            high = hi - 1
            pivot = high & -(1 << ((lo ^ high).bit_length() - 1))
            q, a = self._arm(pivot, pivot - lo, state, True)
            r, b = self._arm(pivot, hi - pivot, q, False)
            answer = r, self.join(a, b)
            if len(self.recent) >= 256:
                self.recent.clear()
            self.recent[key] = answer
        return answer

    def _whole(self):
        # Repeated sparse edits warrant a tree for the two sides of each edit.
        blocks, w, dirty = self.blocks, self.width, self.dirty
        if not dirty or 2 * len(dirty) >= blocks:
            self.tree = None
            self.last_block = self.sides = None
            dirty.clear()
            return self.scan(tuple(self.items), 0, 0)

        # Leaves of an unpadded heap in left-to-right order occupy
        # [turn, 2*blocks) followed by [blocks, turn).
        turn = 1 << (blocks - 1).bit_length()
        join, scan, items = self.join, self.scan, self.items
        tree = self.tree
        one = next(iter(dirty)) if len(dirty) == 1 else None
        if one is not None and one == self.last_block:
            # Consecutive edits to one block leave both surroundings intact.
            if self.sides is None:
                leaf = turn + one
                if leaf >= 2 * blocks:
                    leaf -= blocks
                self.sides = _surroundings(tree, leaf, join)
            lo = one * w
            center = scan(tuple(items[lo:lo + w]), lo, 0)[1]
            if one:
                center = join(self.sides[0], center)
            if one + 1 < blocks:
                center = join(center, self.sides[1])
            # Keep this leaf dirty. Changing neighborhoods will also repair it.
            return 0, center

        self.last_block = one
        self.sides = None
        if tree is None:
            tree = [None] * (2 * blocks)
            for b in range(blocks):
                leaf = turn + b
                if leaf >= 2 * blocks:
                    leaf -= blocks
                lo = b * w
                tree[leaf] = scan(tuple(items[lo:lo + w]), lo, 0)[1]
            parents = range(blocks - 1, 0, -1)
        else:
            paths = set()
            for b in dirty:
                leaf = turn + b
                if leaf >= 2 * blocks:
                    leaf -= blocks
                lo = b * w
                tree[leaf] = scan(tuple(items[lo:lo + w]), lo, 0)[1]
                parent = leaf // 2
                while parent and parent not in paths:
                    paths.add(parent)
                    parent //= 2
            parents = sorted(paths, reverse=True)
        for parent in parents:
            tree[parent] = join(tree[2 * parent], tree[2 * parent + 1])
        self.tree = tree
        dirty.clear()
        return 0, tree[1]

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        key = index, count, state
        result = self.runs.get(key)
        if result is not None:
            return result
        if self.steps >= self.step_limit:
            self.graphs.clear()
            self.steps = 0
        graph = self.graphs.get(index)
        if graph is None:
            # Outgoing transitions, cycle locations, paths to the first cycle.
            graph = self.graphs[index] = ({}, {}, {})
        if count == 1:
            result = graph[0].get(state)
            if result is None:
                result = graph[0][state] = self.scan((self.items[index],), index, state)
                self.steps += 1
        else:
            result = self._walk(index, count, state, *graph)
        if len(self.runs) >= 256:
            self.runs.clear()
        self.runs[key] = result
        return result

    def _walk(self, index, count, state, steps, locations, tails):
        path = []
        seen = {}
        distance = 0
        prefix = self.identity
        while count and state not in locations:
            jump = tails.get(state)
            if jump is not None and jump[0] <= count:
                distance, state, prefix = jump
                count -= distance
                break
            if state in seen:
                start = seen[state]
                cycle = path[start:]
                del path[start:]
                count += len(cycle)
                _install(cycle, steps, locations, self.join)
                break
            seen[state] = len(path)
            path.append(state)
            step = steps.get(state)
            if step is None:
                step = steps[state] = self.scan((self.items[index],), index, state)
                self.steps += 1
            state = step[0]
            count -= 1

        # Fold towards the entry point. Cache only complete paths to a cycle.
        join = self.join
        at_cycle = state in locations
        for s in reversed(path):
            value = steps[s][1]
            prefix = join(value, prefix) if distance else value
            distance += 1
            if at_cycle:
                tails[s] = distance, state, prefix
        if not count:
            return state, prefix

        order, before, after, powers, pos = locations[state]
        size = len(order)
        parts = [prefix] if distance else []
        if pos:
            # A run entirely within one turn cannot subtract a prefix.
            if count < size - pos:
                for i in range(pos, pos + count):
                    parts.append(steps[order[i]][1])
                return order[pos + count], reduce(join, parts)
            parts.append(after[pos])
            count -= size - pos
        turns, end = divmod(count, size)
        while len(powers) < turns.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        while turns:
            bit = turns & -turns
            parts.append(powers[bit.bit_length() - 1])
            turns -= bit
        if end:
            parts.append(before[end])
        return order[end], reduce(join, parts)


def _surroundings(tree, leaf, join):
    left, right = [], []
    while leaf > 1:
        if leaf & 1:
            left.append(tree[leaf - 1])
        else:
            right.append(tree[leaf + 1])
        leaf //= 2
    return (reduce(join, reversed(left)) if left else None,
            reduce(join, right) if right else None)


def _install(order, steps, locations, join):
    # A single cycle has one canonical cut, shared by all entry positions.
    size = len(order)
    before = [None, steps[order[0]][1]]
    for i in range(1, size):
        before.append(join(before[-1], steps[order[i]][1]))
    after = [None] * size
    after[-1] = steps[order[-1]][1]
    for i in range(size - 2, 0, -1):
        after[i] = join(steps[order[i]][1], after[i + 1])
    powers = [before[-1]]
    for pos, s in enumerate(order):
        locations[s] = order, before, after, powers, pos
