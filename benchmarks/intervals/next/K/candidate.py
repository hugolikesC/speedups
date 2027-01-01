"""A compact ordered reduction tree and a finite-orbit repeater."""


class _Orbit:
    """One position. Store only reached transitions and discovered cycles."""

    __slots__ = ("at", "unit", "step", "route", "last")

    def __init__(self, at, item):
        self.at = at
        self.unit = (item,)
        self.step = {}
        self.route = {}
        self.last = {}

    def _prepend(self, path, route, join):
        # Summaries to a common cycle entry, built from right to left.
        distance, value, cycle = route
        for q in reversed(path):
            part = self.step[q][1]
            value = join(part, value) if distance else part
            distance += 1
            route = self.route[q] = (distance, value, cycle)
        return route

    def _cycle(self, path, cut, join, identity):
        # One rotation shared by all starting states entering this cycle.
        anchor = path[cut]
        prefix = [(anchor, identity)]
        value = identity
        for q in path[cut:]:
            end, part = self.step[q]
            value = part if len(prefix) == 1 else join(value, part)
            prefix.append((end, value))
        route = self.route[anchor] = (0, identity, (prefix, [value]))
        self._prepend(path[cut + 1:], route, join)
        del path[cut:]
        return route

    def solve(self, state, count, scan, join, identity):
        if count == 1:
            found = self.step.get(state)
            if found is None:
                found = self.step[state] = scan(self.unit, self.at, state)
            return found

        route = self.route.get(state)
        if route is None:
            path = []
            first = {}
            q = state
            while len(path) < count and q not in first:
                first[q] = len(path)
                path.append(q)
                step = self.step.get(q)
                if step is None:
                    step = self.step[q] = scan(self.unit, self.at, q)
                q = step[0]
                route = self.route.get(q)
                if route is not None:
                    break
            if q in first:
                route = self._cycle(path, first[q], join, identity)
            if route is not None:
                if len(path) + route[0] <= count:
                    route = self._prepend(path, route, join)
                else:
                    route = None

        if route is None or count < route[0]:
            # A path ending before the anchor has no complete turn to skip.
            state, total = self.step[state]
            for _ in range(1, count):
                state, part = self.step[state]
                total = join(total, part)
            return state, total

        distance, total, (prefix, powers) = route
        turns, tail = divmod(count - distance, len(prefix) - 1)
        if not distance and not turns:
            return prefix[tail]
        while len(powers) < turns.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        if not distance:
            bit = turns.bit_length() - 1
            total = powers[bit]
            turns -= 1 << bit
        while turns:
            bit = turns.bit_length() - 1
            total = join(total, powers[bit])
            turns -= 1 << bit
        end, part = prefix[tail]
        return end, join(total, part) if tail else total


class _Index:
    __slots__ = ("data", "n", "scan", "join", "zero", "width", "single",
                 "blocks", "pivot", "budget", "tree", "dirty", "recent",
                 "whole", "credit", "runs", "steps", "positions", "prior", "plan")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.zero = scan, join, identity
        self.width = width
        self.single = states == 1
        self.blocks = (self.n + width - 1) // width
        self.pivot = 1 << (max(1, self.blocks) - 1).bit_length()
        self.budget = max(4096, 4 * self.blocks, states)
        self.clear()

    def clear(self):
        self.tree = None
        self.dirty = set()
        self.recent = {}
        self.positions = self.prior = self.plan = None
        self.whole = None
        self.credit = 0
        self.runs = {}
        self.steps = 0

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        dirty = self.dirty
        points = self.positions
        if not dirty and self.single:
            points = set()
        changed = False
        for i, item in edits:
            if data[i] is item:
                continue
            if type(data) is tuple:
                data = self.data = list(data)
            data[i] = item
            changed = True
            dirty.add(i // self.width)
            if points is not None:
                points.add(i)
                if len(points) > self.blocks.bit_length():
                    points = None
            if self.runs:
                run = self.runs.pop(i, None)
                if run is not None:
                    self.steps -= len(run.step)
        if changed:
            self.positions = points
            self.whole = None
            self.recent.clear()

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        run = self.runs.get(index)
        if run is None:
            run = self.runs[index] = _Orbit(index, self.data[index])
        last = run.last.get(state)
        if last is not None and last[0] == count:
            return last[1]
        before = len(run.step)
        try:
            answer = run.solve(state, count, self.scan, self.join, self.zero)
        except BaseException:
            del self.runs[index]
            self.steps -= before
            raise
        run.last[state] = (count, answer)
        self.steps += len(run.step) - before
        if self.steps > self.budget:
            self.runs.clear()
            self.steps = 0
        return answer

    def _node(self, slot, state):
        tree = self.tree
        hit = tree[slot]
        if hit is not None:
            if self.single:
                return hit
            if hit[0] == state:
                return hit[1]
        if slot >= self.blocks:
            block = slot - self.pivot
            if block < 0:
                block += self.blocks
            start = block * self.width
            pair = self.scan(tuple(self.data[start:start + self.width]), start, state)
        else:
            mid, left = self._node(2 * slot, state)
            end, right = self._node(2 * slot + 1, mid)
            pair = (end, self.join(left, right))
        tree[slot] = pair if self.single else (state, pair)
        return pair

    def _build(self):
        # In a complete tree the deeper leaves precede the shallower leaves.
        blocks = self.blocks
        tree = [None] * (2 * blocks)
        i = self.pivot
        scan, data, width = self.scan, self.data, self.width
        for offset in range(0, self.n, width):
            tree[i] = scan(tuple(data[offset:offset + width]), offset, 0)
            i += 1
            if i == 2 * blocks:
                i = blocks
        join = self.join
        for p in range(blocks - 1, 0, -1):
            tree[p] = (0, join(tree[2 * p][1], tree[2 * p + 1][1]))
        self.tree = tree

    def _repair(self):
        # Fold all changed leaves once. Two frontiers handle uneven depths.
        tree, blocks, pivot = self.tree, self.blocks, self.pivot
        scan, data, width, join = self.scan, self.data, self.width, self.join
        if len(self.dirty) == 1:
            block = next(iter(self.dirty))
            p = pivot + block
            if p >= 2 * blocks:
                p -= blocks
            offset = block * width
            pair = scan(tuple(data[offset:offset + width]), offset, 0)
            while pair[1] is not tree[p][1]:
                tree[p] = pair
                if p == 1:
                    break
                p >>= 1
                pair = (0, join(tree[2 * p][1], tree[2 * p + 1][1]))
            return
        now, later = set(), set()
        for block in self.dirty:
            slot = pivot + block
            if slot >= 2 * blocks:
                slot -= blocks
            offset = block * width
            pair = scan(tuple(data[offset:offset + width]), offset, 0)
            if pair[1] is not tree[slot][1]:
                tree[slot] = pair
                (now if slot >= pivot else later).add(slot >> 1)
        if not now:
            now, later = later, now
        while now:
            for p in now:
                value = join(tree[2 * p][1], tree[2 * p + 1][1])
                if value is not tree[p][1]:
                    tree[p] = (0, value)
                    if p > 1:
                        later.add(p >> 1)
            now.clear()
            now, later = later, now

    def _patch(self):
        # Only spans crossing an edit may be stale. Cache each unchanged
        # gap and retain the dirty leaves until an edit leaves this set.
        plan = self.plan
        if plan is None:
            plan = []
            cursor = 0
            for i in sorted(self.prior):
                if cursor < i:
                    plan.append((cursor, i, self._gap(cursor, i)))
                if plan and plan[-1][2] is None:
                    plan[-1] = (plan[-1][0], i + 1, None)
                else:
                    plan.append((i, i + 1, None))
                cursor = i + 1
            if cursor < self.n:
                plan.append((cursor, self.n, self._gap(cursor, self.n)))
            self.plan = plan
        total = None
        for lo, hi, piece in plan:
            if piece is None:
                items = (self.data[lo],) if hi == lo + 1 else tuple(self.data[lo:hi])
                piece = self.scan(items, lo, 0)
            total = piece if total is None else (0, self.join(total[1], piece[1]))
        return total

    def _gap(self, lo, hi):
        if self.tree is None or hi - lo < 2 * self.width:
            return self.scan(tuple(self.data[lo:hi]), lo, 0)
        return self._range(lo, hi, 0)

    def _prepare(self, full):
        if self.dirty:
            self.prior = self.positions if full else None
            self.positions = self.plan = None
            if 2 * len(self.dirty) > self.blocks:
                self.tree = None
                self.dirty.clear()
                self.credit = 0
                return False
            if self.tree is not None:
                if full and self.single and self.tree[1] is not None:
                    try:
                        self._repair()
                    except BaseException:
                        self.tree = None
                        raise
                else:
                    for block in self.dirty:
                        p = self.pivot + block
                        if p >= 2 * self.blocks:
                            p -= self.blocks
                        while p and self.tree[p] is not None:
                            self.tree[p] = None
                            p >>= 1
            self.dirty.clear()
        if self.blocks < 2:
            return False
        if self.tree is None:
            if full and self.single:
                self._build()
            else:
                self.tree = [None] * (2 * self.blocks)
        return True

    def _range(self, lo, hi, state):
        width = self.width
        first = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        if first * width > lo:
            state, total = self.scan(tuple(self.data[lo:first * width]), lo, state)
        else:
            total = self.zero

        # Shallow leaves occupy two positions on the deepest virtual level.
        start = first + self.pivot
        end = stop + self.pivot
        if start >= 2 * self.blocks:
            start = (start - self.blocks) * 2
        if end >= 2 * self.blocks:
            end = (end - self.blocks) * 2
        while start < end:
            span = start & -start
            if span > end - start:
                span = 1 << ((end - start).bit_length() - 1)
            slot = start >> (span.bit_length() - 1)
            cached = self.tree[slot] if self.single else None
            state, value = self._node(slot, state) if cached is None else cached
            total = value if total is self.zero else self.join(total, value)
            start += span
        if stop * width < hi:
            at = stop * width
            state, value = self.scan(tuple(self.data[at:hi]), at, state)
            total = self.join(total, value)
        return state, total

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.zero
        full = lo == 0 and hi == self.n
        if full and self.single:
            if self.whole is not None:
                return self.whole
            if self.positions and self.prior and self.positions <= self.prior:
                pair = self._patch()
            elif self._prepare(True):
                pair = self.tree[1]
                if pair is None:
                    pair = self._node(1, state)
            else:
                pair = self.scan(tuple(self.data), 0, state)
            self.whole = pair
            return pair

        key = lo, hi, state
        cached = self.recent.get(key)
        if cached is not None:
            return cached
        if self.tree is None and self.credit < self.blocks:
            self.credit += length
        if full and self._prepare(True):
            pair = self._node(1, state)
        elif (full or length < 2 * self.width or
              (self.tree is None and self.credit < self.blocks) or
              not self._prepare(False)):
            pair = self.scan(tuple(self.data[lo:hi]), lo, state)
        else:
            pair = self._range(lo, hi, state)
        if len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = pair
        return pair


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)
