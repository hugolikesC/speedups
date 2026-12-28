"""Ordered summaries for valid calls with opaque immutable contributions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states == 1)


class _Engine:
    __slots__ = ('data', 'n', 'scan', 'join', 'identity', 'width', 'scalar',
                 'blocks', 'recent', 'credit', 'cuts', 'leaves', 'whole',
                 'dirty', 'frame', 'tree', 'powers', 'entries')

    def __init__(self, items, scan, join, identity, width, scalar):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.scalar = width, scalar
        self.blocks = (self.n + width - 1) // width
        self.clear()

    def clear(self):
        self.recent = {}
        self.cuts, self.leaves = {}, {}
        self.credit = min(self.n, 64 * self.width)
        self.dirty = self.whole = self.frame = self.tree = None
        self.powers, self.entries = {}, 0

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        dirty, w, powers = self.dirty, self.width, self.powers
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed = True
            if dirty is not None:
                dirty.add(i // w)
            if powers:
                removed = powers.pop(i, None)
                if removed is not None:
                    self.entries -= len(removed)
        if changed:
            self.whole = None
            self.recent.clear()
            self.cuts.clear()
            self.leaves.clear()
            self.credit = min(self.n, 64 * w)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.scalar and lo == 0 and hi == self.n:
            if self.whole is None:
                self.whole = self._total()
                self.dirty = set()
            return self.whole

        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        size = hi - lo
        if self.scalar and size >= 3 * self.width and self.credit <= 0:
            answer = self._range(lo, hi)
        else:
            answer = self.scan(tuple(self.data[lo:hi]), lo, state)
            if self.scalar and size >= 3 * self.width:
                self.credit -= size
        if len(self.recent) >= 512:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def _block(self, i):
        pair = self.leaves.get(i)
        if pair is None:
            lo = i * self.width
            pair = self.scan(tuple(self.data[lo:lo + self.width]), lo, 0)
            self.leaves[i] = pair
        return pair[1]

    def _range(self, lo, hi):
        # The highest differing bit separates the two endpoint blocks.
        w, join = self.width, self.join
        a, b = (lo + w - 1) // w, hi // w - 1
        mid = b & (-1 << ((a ^ b).bit_length() - 1))
        sides = self.cuts.get(mid)
        if sides is None:
            sides = self.cuts[mid] = ([], [])
        left, right = sides
        while len(left) < mid - a:
            x = self._block(mid - len(left) - 1)
            left.append(join(x, left[-1]) if left else x)
        while len(right) <= b - mid:
            x = self._block(mid + len(right))
            right.append(join(right[-1], x) if right else x)
        value = join(left[mid - a - 1], right[b - mid])
        # An endpoint fixes its fragment up to the adjacent block boundary.
        # Signed integer keys are disjoint from the exact-query tuple keys.
        memo = self.recent
        if lo < a * w:
            edge = memo.get(lo)
            if edge is None:
                edge = memo[lo] = self.scan(tuple(self.data[lo:a*w]), lo, 0)
            value = join(edge[1], value)
        end = (b + 1) * w
        if end < hi:
            edge = memo.get(-hi)
            if edge is None:
                edge = memo[-hi] = self.scan(tuple(self.data[end:hi]), end, 0)
            value = join(value, edge[1])
        return 0, value

    def _total(self):
        dirty, count = self.dirty, self.blocks
        data, scan, join, w = self.data, self.scan, self.join, self.width
        if dirty is None or 2 * len(dirty) >= count:
            self.tree = self.frame = None
            return scan(tuple(data), 0, 0)

        # Local edits to one block can reuse the two entire exteriors.
        frame = self.frame
        if self.tree is None and len(dirty) == 1:
            block = next(iter(dirty))
            lo, hi = block * w, (block + 1) * w
            if frame is None:
                left = scan(tuple(data[:lo]), 0, 0) if lo else None
                right = scan(tuple(data[hi:]), hi, 0) if hi < self.n else None
                self.frame = frame = block, left, right
            if frame[0] == block:
                value = scan(tuple(data[lo:hi]), lo, 0)[1]
                if frame[1] is not None:
                    value = join(frame[1][1], value)
                if frame[2] is not None:
                    value = join(value, frame[2][1])
                return 0, value

        # Dispersed edits need a tree. Write each affected parent only once.
        base = 1 << (count - 1).bit_length()
        tree = self.tree
        if tree is None:
            self.frame = None
            tree = [self.identity] * (2 * base)
            for i in range(count):
                lo = i * w
                tree[base + i] = scan(tuple(data[lo:lo+w]), lo, 0)[1]
            for p in range(base - 1, 0, -1):
                tree[p] = join(tree[2*p], tree[2*p + 1])
            self.tree = tree
        else:
            parents = set()
            for i in dirty:
                lo = i * w
                tree[base + i] = scan(tuple(data[lo:lo+w]), lo, 0)[1]
                parents.add((base + i) >> 1)
            while len(parents) > 1:
                for p in parents:
                    tree[p] = join(tree[2*p], tree[2*p + 1])
                parents = {p >> 1 for p in parents}
            p = parents.pop()
            while p:
                tree[p] = join(tree[2*p], tree[2*p + 1])
                p >>= 1
        return 0, tree[1]

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        memo = self.powers.get(index)
        if memo is None:
            memo = self.powers[index] = {}
        key = count, state
        answer = memo.get(key)
        if answer is not None:
            return answer
        size = len(memo)
        answer = self._build(index, memo, key)
        self.entries += len(memo) - size
        if self.entries > 65536:
            self.powers.clear()
            self.entries = 0
        return answer

    def _build(self, index, memo, key):
        count, state = key
        if count == 1:
            answer = self.scan((self.data[index],), index, state)
        else:
            # Peel a nonzero base-16 digit. Inside one digit peel a single
            # set bit. Powers of two bottom out by equal bisection.
            low = count & -count
            if count == low:
                tail = count >> 1
            else:
                tail = count & (15 << ((low.bit_length() - 1) & ~3))
                if tail == count:
                    tail = low
            first = count - tail, state
            a = memo.get(first)
            if a is None:
                a = self._build(index, memo, first)
            second = tail, a[0]
            b = memo.get(second)
            if b is None:
                b = self._build(index, memo, second)
            answer = b[0], self.join(a[1], b[1])
        memo[key] = answer
        return answer
