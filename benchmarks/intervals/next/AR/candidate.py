"""Promote recurring sparse edits to a short ordered list of mutable ranges."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width, states)


class _Intervals:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.capacity = 1 << max(0, self.blocks - 1).bit_length()
        self.single = states == 1
        self.node_limit = max(1, 8192 // self.capacity)
        self.clear()

    def clear(self):
        self.tree = None
        self.whole = None
        self.recent = {}
        self.pending = {}
        self.previous = None
        self.plan = None
        self.powers = {}

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        dirty = self.pending
        powers = self.powers
        width = self.width
        for i, item in edits:
            if data[i] is item:
                continue
            data[i] = item
            if powers:
                powers.pop(i, None)
            block = i // width
            span = dirty.get(block)
            if span is None:
                dirty[block] = [i, i + 1]
            elif i < span[0]:
                span[0] = i
            elif i >= span[1]:
                span[1] = i + 1
        if dirty:
            self.whole = None
            self.recent.clear()

    def _node(self, k, lo, size, state):
        tree = self.tree
        slot = tree[k]
        if slot is not None:
            if self.single:
                return slot
            cached = slot.get(state)
            if cached is not None:
                return cached
        if k >= self.capacity:
            result = self.scan(tuple(self.data[lo:lo + size]), lo, state)
        else:
            half = size // 2
            result = self._node(2 * k, lo, half, state)
            if lo + half < self.n:
                end, value = self._node(2 * k + 1, lo + half, half, result[0])
                result = end, self.join(result[1], value)
        if self.single:
            tree[k] = result
        elif slot is None or len(slot) == self.node_limit:
            tree[k] = {state: result}
        else:
            slot[state] = result
        return result

    def _range(self, lo, hi, state):
        """Nonempty range, decomposed in forward order."""
        width = self.width
        if hi - lo < 2 * width:
            return self.scan(tuple(self.data[lo:hi]), lo, state)
        cap = self.capacity
        if self.tree is None:
            self.tree = [None] * (2 * cap)
        if lo == 0 and hi == self.n:
            return self._node(1, 0, width * cap, state)

        block = (lo + width - 1) // width
        stop = hi // width
        answer = None
        if block * width > lo:
            answer = self.scan(tuple(self.data[lo:block * width]), lo, state)
            state = answer[0]
        while block < stop:
            take = (block & -block) if block else cap
            if take > stop - block:
                take = 1 << ((stop - block).bit_length() - 1)
            node = (cap + block) // take
            part = self._node(node, block * width, take * width, state)
            state = part[0]
            answer = part if answer is None else (state, self.join(answer[1], part[1]))
            block += take
        if stop * width < hi:
            lo = stop * width
            end, value = self.scan(tuple(self.data[lo:hi]), lo, state)
            answer = end, self.join(answer[1], value)
        return answer

    def _compile(self, dirty, previous):
        # Keep a repeated span tight. Allow movement inside an unstable block.
        mask = {}
        spans = []
        for b in sorted(dirty):
            if dirty[b] == previous[b]:
                lo, hi = dirty[b]
            else:
                lo = b * self.width
                hi = min(self.n, lo + self.width)
            mask[b] = lo, hi
            if spans and spans[-1][1] == lo:
                spans[-1] = spans[-1][0], hi
            else:
                spans.append((lo, hi))
        if 2 * sum(hi - lo for lo, hi in spans) >= self.n:
            return None
        parts = []
        end = 0
        for lo, hi in spans:
            if end < lo:
                parts.append((end, lo, {}))
            parts.append((lo, hi, None))
            end = hi
        if end < self.n:
            parts.append((end, self.n, {}))
        return mask, parts

    def _repair_one(self, block):
        """A valid single-state root implies every present sibling is cached."""
        tree = self.tree
        lo = block * self.width
        pair = self.scan(tuple(self.data[lo:lo + self.width]), lo, 0)
        k = self.capacity + block
        while pair[1] is not tree[k][1]:
            tree[k] = pair
            if k == 1:
                break
            sibling = tree[k ^ 1]
            if sibling is not None:
                if k & 1:
                    pair = 0, self.join(sibling[1], pair[1])
                else:
                    pair = 0, self.join(pair[1], sibling[1])
            k //= 2

    def _sync(self, whole):
        # Delay invalidation so that a burst of writes pays once per block.
        dirty, self.pending = self.pending, {}
        dense = len(dirty) * 2 >= self.blocks and len(dirty) > 1
        prior = self.previous
        self.previous = dirty if whole and len(dirty) <= 8 else None
        if self.plan is not None:
            mask = self.plan[0]
            for b, (lo, hi) in dirty.items():
                span = mask.get(b)
                if span is None or lo < span[0] or hi > span[1]:
                    self.plan = None
                    break
        if (self.plan is None and self.previous is not None and prior is not None
                and dirty.keys() == prior.keys()):
            self.plan = self._compile(dirty, prior)
        tree = self.tree
        if dense:
            self.tree = None
        elif tree is not None:
            if (whole and self.plan is None and self.single
                    and len(dirty) == 1 and tree[1] is not None):
                self._repair_one(next(iter(dirty)))
            else:
                for b in dirty:
                    k = self.capacity + b
                    while k and tree[k] is not None:
                        tree[k] = None
                        k //= 2
        return dense

    def _splice(self, state):
        # A gap can be reused only for the actual state reaching its left edge.
        answer = None
        for lo, hi, saved in self.plan[1]:
            if saved is None:
                piece = (self.data[lo],) if hi == lo + 1 else tuple(self.data[lo:hi])
                part = self.scan(piece, lo, state)
            else:
                part = saved.get(state)
                if part is None:
                    part = self._range(lo, hi, state)
                    saved[state] = part
            state = part[0]
            answer = part if answer is None else (state, self.join(answer[1], part[1]))
        return answer

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if lo == 0 and hi == self.n:
            if self.whole is not None and self.whole[0] == state:
                return self.whole[1]
            dense = self.pending and self._sync(True)
            if self.plan is not None:
                result = self._splice(state)
            elif dense:
                result = self.scan(tuple(self.data), 0, state)
            else:
                result = self._range(0, hi, state)
            self.whole = state, result
            return result
        if self.pending:
            self._sync(False)
        key = lo, hi, state
        found = self.recent.get(key)
        if found is not None:
            return found
        result = self._range(lo, hi, state)
        if len(self.recent) == 64:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _grow(self, index, table, state, level):
        chain = table.get(state)
        if chain is None:
            chain = [self.scan((self.data[index],), index, state)]
            table[state] = chain
        while len(chain) <= level:
            k = len(chain) - 1
            mid, left = chain[k]
            right = table.get(mid)
            if right is None or len(right) <= k:
                right = self._grow(index, table, mid, k)
            end, value = right[k]
            chain.append((end, self.join(left, value)))
        return chain

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        table = self.powers.get(index)
        if table is None:
            if len(self.powers) == 32:
                self.powers.pop(next(iter(self.powers)))
            table = self.powers[index] = {}
        result = None
        while count:
            level = count.bit_length() - 1
            chain = table.get(state)
            if chain is None or len(chain) <= level:
                chain = self._grow(index, table, state, level)
            part = chain[level]
            state = part[0]
            result = part if result is None else (state, self.join(result[1], part[1]))
            count -= 1 << level
        return result
