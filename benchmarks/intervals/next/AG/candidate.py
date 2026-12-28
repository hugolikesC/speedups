"""Adaptive interval summaries with an editable window between two scans."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width, states)


class _Intervals:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.empty = scan, join, identity
        self.w = width
        self.stateless = states == 1
        self.blocks = (self.n + width - 1) // width
        self.leaves = 1 << (max(1, self.blocks) - 1).bit_length()
        self.track_limit = max(1024, 2 * states)
        self.clear()

    def clear(self):
        self.recent = {}
        self.volume = 0
        self.window = None
        self.tree = None
        self.dirty = set()
        self.point = None
        self.ladders = {}
        self.tracks = 0

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        dirty, ladders = self.dirty, self.ladders
        limit = self.blocks // 2
        changed = False
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            changed = True
            if ladders:
                retired = ladders.pop(pos, None)
                if retired is not None:
                    self.tracks -= len(retired)
            if dirty is not None:
                if not dirty:
                    self.point = pos
                elif pos != self.point:
                    self.point = None
                dirty.add(pos // self.w)
                if len(dirty) > limit:
                    dirty = None
        if changed:
            self.recent.clear()
            # Keep a dense local edit eligible for a window. Scattered
            # changes to more than a third of the blocks forfeit the index.
            if dirty is None or (3 * len(dirty) > self.blocks and
                                 max(dirty) - min(dirty) + 1 > limit):
                self.volume = 0
                self.window = self.tree = self.dirty = None

    def _remember(self, key, answer):
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def _scan(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _focused(self, dirty, state):
        # Never build a window wider than half the blocks, or with more
        # clean blocks than changed ones. Reuse it while edits stay inside.
        if self.window is None:
            first, stop = min(dirty), max(dirty) + 1
            if stop - first > min(self.blocks // 2, 2 * len(dirty)):
                return None
            before, after, last, narrow = {}, {}, None, None
        else:
            first, stop, before, after, last, narrow = self.window
            if dirty and (min(dirty) < first or max(dirty) >= stop):
                return None
        lo = first * self.w
        hi = min(self.n, stop * self.w)
        p = self.point
        if self.stateless and p is not None and p == last:
            # Refine a repeated point using only the already exposed block.
            if narrow is None:
                a, b = before[0][1], after[0][1]
                if lo < p:
                    a = self.join(a, self._scan(lo, p, 0)[1])
                if p + 1 < hi:
                    b = self.join(self._scan(p + 1, hi, 0)[1], b)
                narrow = a, b
                self.window = first, stop, before, after, p, narrow
            value = self.scan((self.data[p],), p, 0)[1]
            return 0, self.join(self.join(narrow[0], value), narrow[1])

        left = before.get(state)
        if left is None:
            left = self._scan(0, lo, state) if lo else (state, self.empty)
            if len(before) == 4:
                before.clear()
            before[state] = left
        middle = self._scan(lo, hi, left[0])
        q = middle[0]
        right = after.get(q)
        if right is None:
            right = self._scan(hi, self.n, q) if hi < self.n else (q, self.empty)
            if len(after) == 4:
                after.clear()
            after[q] = right
        self.window = first, stop, before, after, p, None
        value = self.join(left[1], middle[1]) if lo else middle[1]
        if hi < self.n:
            value = self.join(value, right[1])
        return right[0], value

    def _node(self, slot, lo, size, state):
        record = self.tree[slot]
        if record is not None and record[0] == state:
            return record[1]
        if size == self.w:
            answer = self._scan(lo, lo + size, state)
        else:
            half = size >> 1
            left = self._node(slot * 2, lo, half, state)
            if lo + half < self.n:
                right = self._node(slot * 2 + 1, lo + half, half, left[0])
                answer = right[0], self.join(left[1], right[1])
            else:
                answer = left
        self.tree[slot] = state, answer
        return answer

    def _indexed(self, lo, hi, state):
        leaves, w = self.leaves, self.w
        if self.tree is None:
            self.window = None
            self.tree = [None] * (2 * leaves)
        else:
            for block in self.dirty:
                slot = leaves + block
                while slot and self.tree[slot] is not None:
                    self.tree[slot] = None
                    slot >>= 1
        if lo == 0 and hi == self.n:
            return self._node(1, 0, leaves * w, state)

        first = (lo + w - 1) // w
        stop = hi // w
        result = self._scan(lo, first * w, state) if lo < first * w else None
        if result is not None:
            state = result[0]
        while first < stop:
            p = leaves + first
            count = min(p & -p, 1 << ((stop - first).bit_length() - 1))
            state, value = self._node(p // count, first * w, count * w, state)
            if result is not None:
                value = self.join(result[1], value)
            result = state, value
            first += count
        if stop * w < hi:
            state, value = self._scan(stop * w, hi, state)
            result = state, self.join(result[1], value)
        return result

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.empty
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        if size < 2 * self.w or self.blocks < 3:
            return self._remember(key, self._scan(lo, hi, state))

        whole = size == self.n
        dirty = self.dirty
        if whole and self.tree is None and (dirty or self.window is not None):
            answer = self._focused(dirty, state)
        if answer is None:
            if (self.tree is not None or self.volume >= 2 * self.n or
                    (whole and dirty and self.volume >= self.n)):
                answer = self._indexed(lo, hi, state)
            elif whole:
                self.window = None
                answer = self.scan(tuple(self.data), 0, state)
            else:
                answer = self._scan(lo, hi, state)

        if whole or self.tree is not None or dirty is None:
            self.dirty = set()
        if self.tree is None:
            self.volume = min(2 * self.n, self.volume + size)
        return self._remember(key, answer)

    def _jump(self, index, by_state, state, level):
        # One list per reached state. Entry j represents 2**j copies.
        row = by_state.get(state)
        if row is None:
            row = [self.scan((self.data[index],), index, state)]
            by_state[state] = row
            self.tracks += 1
        while len(row) <= level:
            middle, first = row[-1]
            j = len(row) - 1
            following = by_state.get(middle)
            if following is None or len(following) <= j:
                end, second = self._jump(index, by_state, middle, j)
            else:
                end, second = following[j]
            row.append((end, self.join(first, second)))
        return row[level]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.empty
        key = ~index, count, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        if self.tracks > self.track_limit:
            self.ladders.clear()
            self.tracks = 0
        by_state = self.ladders.get(index)
        if by_state is None:
            by_state = self.ladders[index] = {}
        bit = count.bit_length() - 1
        state, acc = self._jump(index, by_state, state, bit)
        count ^= 1 << bit
        while count:
            bit = count.bit_length() - 1
            row = by_state.get(state)
            if row is None or len(row) <= bit:
                state, value = self._jump(index, by_state, state, bit)
            else:
                state, value = row[bit]
            acc = self.join(acc, value)
            count ^= 1 << bit
        return self._remember(key, (state, acc))
