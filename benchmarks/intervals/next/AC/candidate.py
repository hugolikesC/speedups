"""Online ordered reductions with demand-driven array and cycle indexes."""

from functools import reduce
from itertools import accumulate


class _Cycle:
    """One orientation and one doubling ladder shared by every starting phase."""

    __slots__ = ("states", "values", "join", "prefix", "suffix", "powers", "laps")

    def __init__(self, states, values, join):
        self.states = states
        self.values = values
        self.join = join
        self.prefix = list(accumulate(values, join))
        self.suffix = [values[-1]]
        self.powers = [self.prefix[-1]]
        self.laps = {}

    def _whole(self, count):
        if count == 1:
            return self.powers[0]
        if count in self.laps:
            return self.laps[count]
        join, powers = self.join, self.powers
        top = count.bit_length() - 1
        while len(powers) <= top:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[top]
        rest = count ^ (1 << top)
        while rest:
            bit = rest.bit_length() - 1
            value = join(value, powers[bit])
            rest ^= 1 << bit
        if len(self.laps) == 32:
            self.laps.clear()
        self.laps[count] = value
        return value

    def run(self, phase, count):
        n = len(self.states)
        if phase:
            tail = n - phase
            if count < tail:
                stop = phase + count
                return self.states[stop], reduce(self.join, self.values[phase:stop])
            # Extend suffixes only when a rotated start actually wraps.
            suffix = self.suffix
            while len(suffix) < tail:
                suffix.append(self.join(self.values[-len(suffix) - 1], suffix[-1]))
            left = suffix[tail - 1]
            if count == tail:
                return self.states[0], left
            count -= tail

        laps, end = divmod(count, n)
        if laps:
            result = self._whole(laps)
            if end:
                result = self.join(result, self.prefix[end - 1])
        else:
            result = self.prefix[end - 1]
        if phase:
            result = self.join(left, result)
        return self.states[end], result


class _Walk:
    """Only a witnessed return to a state justifies building its cycle."""

    __slots__ = ("item", "index", "scan", "join", "steps", "routes", "recent")

    def __init__(self, item, index, scan, join):
        self.item = (item,)
        self.index = index
        self.scan = scan
        self.join = join
        self.steps = {}
        self.routes = {}
        self.recent = {}

    def step(self, state):
        found = self.steps.get(state)
        if found is None:
            found = self.steps[state] = self.scan(self.item, self.index, state)
        return found

    def _trace(self, state, count):
        routes = self.routes
        link = routes.get(state)
        if link is None:
            order, parts, seen = [], [], {}
            current = state
            while len(order) < count:
                link = routes.get(current)
                if link is not None:
                    break
                split = seen.get(current)
                if split is not None:
                    cycle = _Cycle(order[split:], parts[split:], self.join)
                    for phase, s in enumerate(cycle.states):
                        routes[s] = (cycle, phase, 0, None)
                    link = routes[current]
                    del order[split:], parts[split:]
                    break
                seen[current] = len(order)
                order.append(current)
                current, part = self.step(current)
                parts.append(part)
            else:
                return current, reduce(self.join, parts)

            # Link transient states to the first phase they reach, preserving
            # the ordered product along the entire path to that phase.
            cycle, phase, distance, lead = link
            for s, part in zip(reversed(order), reversed(parts)):
                lead = self.join(part, lead) if distance else part
                distance += 1
                link = routes[s] = (cycle, phase, distance, lead)

        cycle, phase, distance, lead = link
        if count < distance:
            return self._linear(state, count)
        if count == distance:
            return cycle.states[phase], lead
        end, value = cycle.run(phase, count - distance)
        return (end, self.join(lead, value)) if distance else (end, value)

    def _linear(self, state, count):
        state, value = self.step(state)
        for _ in range(count - 1):
            state, right = self.step(state)
            value = self.join(value, right)
        return state, value

    def run(self, state, count):
        if count == 1:
            return self.step(state)
        key = state, count
        found = self.recent.get(key)
        if found is None:
            if count <= 5:
                found = self._linear(state, count)
            else:
                found = self._trace(state, count)
            if len(self.recent) == 64:
                self.recent.clear()
            self.recent[key] = found
        return found


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width = width
        self.multiple = states > 1
        self.blocks = (self.n + width - 1) // width
        self.leaf = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.walks = {}
        self.replies = {}
        self.anchors = set()
        self.credit = 0
        self.tree = None

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        walk = self.walks.get(index)
        if walk is None:
            if len(self.walks) == 64:
                del self.walks[next(iter(self.walks))]
            walk = self.walks[index] = _Walk(self.data[index], index, self.scan, self.join)
        return walk.run(state, count)

    def _scan(self, lo, hi, state):
        data = self.data
        if type(data) is tuple:
            piece = data[lo:hi]
        elif lo == 0 and hi == self.n:
            piece = tuple(data)
        else:
            piece = tuple(data[lo:hi])
        return self.scan(piece, lo, state)

    def _node(self, i, state):
        # A single incoming state per node bounds storage even for large
        # machines. A changed trajectory can rejoin an unchanged suffix.
        tree = self.tree
        if i >= len(tree):
            return None
        old = tree[i]
        if old is not None and old[0] == state:
            return old[1]
        if i >= self.leaf:
            start = (i - self.leaf) * self.width
            result = self._scan(start, start + self.width, state)
        else:
            left = self._node(2 * i, state)
            if left is None:
                return None
            right = self._node(2 * i + 1, left[0])
            result = left if right is None else (right[0], self.join(left[1], right[1]))
        tree[i] = state, result
        return result

    def _range(self, lo, hi, state):
        if lo == 0 and hi == self.n:
            return self._node(1, state)
        w = self.width
        first = (lo + w - 1) // w
        stop = self.blocks if hi == self.n else hi // w
        a, b = first + self.leaf, stop + self.leaf
        left, right = [], []
        while a < b:
            if a & 1:
                left.append(a)
                a += 1
            if b & 1:
                b -= 1
                right.append(b)
            a >>= 1
            b >>= 1
        left.extend(reversed(right))

        result = None
        if lo < first * w:
            result = self._scan(lo, first * w, state)
            state = result[0]
        for node in left:
            state, value = self._node(node, state)
            if result is not None:
                value = self.join(result[1], value)
            result = state, value
        if stop * w < hi:
            state, value = self._scan(stop * w, hi, state)
            result = state, self.join(result[1], value)
        return result

    def _save(self, key, result):
        if len(self.replies) == 64:
            self.replies.clear()
        self.replies[key] = result
        return result

    def _probe(self, lo, hi, state):
        # Check for convergence after one partial or full block. Distinct
        # entering states may still have exactly the same remaining work.
        cut = (lo // self.width + 1) * self.width
        mid, left = self._scan(lo, cut, state)
        key = cut, hi, mid
        right = self.replies.get(key)
        if right is None:
            anchor = cut, mid
            if anchor in self.anchors:
                self.tree = [None] * (self.leaf + self.blocks)
                right = self._range(cut, hi, mid)
            else:
                if len(self.anchors) == 64:
                    self.anchors.clear()
                self.anchors.add(anchor)
                right = self._scan(cut, hi, mid)
            self._save(key, right)
        return right[0], self.join(left, right[1])

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.identity
        if size < self.width and size != self.n:
            return self._scan(lo, hi, state)
        key = lo, hi, state
        found = self.replies.get(key)
        if found is not None:
            return found

        if size >= 2 * self.width:
            if self.tree is None:
                self.credit = min(self.n + 1, self.credit + size)
                if self.credit > self.n:
                    if self.multiple:
                        return self._save(key, self._probe(lo, hi, state))
                    self.tree = [None] * (self.leaf + self.blocks)
            if self.tree is not None:
                found = self._range(lo, hi, state)
        if found is None:
            found = self._scan(lo, hi, state)
        return self._save(key, found)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for i, item in edits:
            if self.data[i] is item:
                continue
            self.data[i] = item
            self.walks.pop(i, None)
            dirty.add(i // self.width)
        if not dirty:
            return
        self.replies.clear()
        if 4 * len(dirty) >= self.blocks:
            self.credit = 0
            self.anchors.clear()
            self.tree = None
        elif self.tree is None:
            self.credit = max(0, self.credit - len(dirty) * self.width)
        else:
            for block in dirty:
                i = self.leaf + block
                while i and self.tree[i] is not None:
                    self.tree[i] = None
                    i >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Build a fresh evaluator for trusted valid operations."""
    return _Engine(items, scan, join, identity, width, states)
