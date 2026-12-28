"""Ordered interval scans with replaceable strips inside frequently edited blocks."""

from bisect import bisect_left
from collections import OrderedDict


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Band:
    __slots__ = ('lo', 'hi', 'delay', 'retry', 'left', 'right')

    def __init__(self, lo, hi, delay):
        self.lo, self.hi = lo, hi
        self.delay = self.retry = delay
        self.left = self.right = None


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.mutable = False
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.w = width
        self.blocks = (self.n + width - 1) // width
        self.root_size = 1 << (max(1, self.blocks) - 1).bit_length()
        self.power_budget = max(16384, 128 * states)
        self.clear()

    def clear(self):
        self.nodes = {}
        self.bands = {}
        self.recent = {}
        self.cold = self.n
        self.bypass = False
        self.powers = OrderedDict()
        self.entries = 0

    def _raw(self, lo, hi, state):
        part = self.items[lo:hi]
        return self.scan(tuple(part) if self.mutable else part, lo, state)

    def _leaf(self, lo, hi, state):
        band = self.bands.get(lo // self.w)
        if band is None or band.delay:
            return self._raw(lo, hi, state)
        a, b = band.lo, band.hi
        left, right = band.left, band.right
        reused = False
        if lo < a:
            if left is None or left[0] != state:
                left = band.left = (state, self._raw(lo, a, state))
            else:
                reused = True
            mid, prefix = left[1]
            state, body = self._raw(a, b, mid)
            value = self.join(prefix, body)
        else:
            state, value = self._raw(a, b, state)
        if b < hi:
            if right is None or right[0] != state:
                right = band.right = (state, self._raw(b, hi, state))
            else:
                reused = True
            state, suffix = right[1]
            value = self.join(value, suffix)
        # If neither side paid off, require more evidence at the next site.
        band.retry = 1 if reused else min(self.w, 2 * band.retry)
        return state, value

    def _walk(self, node, start, size, lo, hi, state):
        # Only a complete (possibly clipped) node can be looked up or stored.
        full = start == lo and (hi == start + size or hi == self.n)
        if full:
            cached = self.nodes.get(node)
            if cached is not None and cached[0] == state:
                return cached[1]
        elif hi - lo <= self.w:
            return self._raw(lo, hi, state)
        if size == self.w:
            answer = self._leaf(lo, hi, state)
        else:
            half = size >> 1
            cut = start + half
            if hi <= cut:
                answer = self._walk(2 * node, start, half, lo, hi, state)
            elif lo >= cut:
                answer = self._walk(2 * node + 1, cut, half, lo, hi, state)
            else:
                mid, left = self._walk(2 * node, start, half, lo, cut, state)
                end, right = self._walk(2 * node + 1, cut, half, cut, hi, mid)
                answer = end, self.join(left, right)
        if full:
            self.nodes[node] = state, answer
        return answer

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if length < 2 * self.w:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        result = self.recent.get(key)
        if result is not None:
            return result
        if length <= self.cold or (self.bypass and length * 2 >= self.n):
            self.cold = max(0, self.cold - length)
            self.bypass = False
            result = self._raw(lo, hi, state)
        else:
            self.cold = 0
            result = self._walk(1, 0, self.root_size * self.w, lo, hi, state)
        if len(self.recent) >= 32:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _learn(self, block, lo, hi):
        # Only train on narrow regions. Widening a band invalidates the side
        # whose boundary moved. A distant edit retires the whole split.
        limit = self.w // 8
        band = self.bands.get(block)
        if band is not None:
            a, b = min(lo, band.lo), max(hi, band.hi)
            if b - a <= limit:
                if a != band.lo:
                    band.lo, band.left = a, None
                if b != band.hi:
                    band.hi, band.right = b, None
                if band.delay:
                    band.delay -= 1
                return not band.delay
        if hi - lo <= limit:
            self.bands[block] = _Band(lo, hi, band.retry if band else 1)
        elif band is not None:
            del self.bands[block]
        return False

    def replace(self, edits):
        if not edits:
            return
        if not self.mutable:
            self.items = list(self.items)
            self.mutable = True
        data = self.items
        track = self.recent or self.nodes or self.bands
        if not track and not self.powers:
            for i, value in edits:
                data[i] = value
            return
        dirty = {}
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            if self.powers:
                removed = self.powers.pop(i, None)
                if removed is not None:
                    self.entries -= len(removed)
            if not track:
                continue
            block = i // self.w
            bounds = dirty.get(block)
            if bounds is None:
                dirty[block] = [i, i + 1]
            elif i < bounds[0]:
                bounds[0] = i
            elif i >= bounds[1]:
                bounds[1] = i + 1
        if not dirty:
            return

        # Test exact query intervals, even for edits inside their edge blocks.
        if self.recent:
            if len(self.recent) == 1 and next(iter(self.recent))[:2] == (0, self.n):
                self.recent.clear()
            else:
                # The two extremes per block suffice since a cached range
                # spans at least two block widths.
                positions = sorted(i for a, b in dirty.values() for i in (a, b - 1))
                for key in tuple(self.recent):
                    lo, hi, _ = key
                    j = bisect_left(positions, lo)
                    if j < len(positions) and positions[j] < hi:
                        del self.recent[key]

        untrained = len(dirty)
        if len(dirty) == self.blocks:
            self.nodes.clear()
        for block, (lo, hi) in dirty.items():
            if self._learn(block, lo, hi):
                untrained -= 1
            # A cached parent implies all its real child nodes are present.
            if self.nodes:
                node = self.root_size + block
                while self.nodes.pop(node, None) is not None:
                    node >>= 1
        self.bypass = 2 * untrained >= self.blocks

    def _power(self, memo, index, size, state):
        key = size, state
        pair = memo.get(key)
        if pair is None:
            if size == 1:
                pair = self.scan((self.items[index],), index, state)
            else:
                half = size >> 1
                mid, a = self._power(memo, index, half, state)
                end, b = self._power(memo, index, half, mid)
                pair = end, self.join(a, b)
            memo[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        memo = self.powers.get(index)
        if memo is None:
            self.powers[index] = memo = {}
        else:
            self.powers.move_to_end(index)
        key = count, state
        hit = memo.get(key)
        if hit is not None:
            return hit
        before = len(memo)
        bit = count & -count
        result = self._power(memo, index, bit, state)
        rest = count - bit
        if rest:
            state, total = result
            while rest:
                bit = rest & -rest
                state, tail = self._power(memo, index, bit, state)
                total = self.join(total, tail)
                rest -= bit
            result = state, total
            # Give an index limited space for non-power answers.
            if len(memo) < 256:
                memo[key] = result
        self.entries += len(memo) - before
        while self.entries > self.power_budget:
            _, old = self.powers.popitem(last=False)
            self.entries -= len(old)
        return result
