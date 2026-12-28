"""Ordered interval reductions with shared endpoints at binary cuts."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.unit = identity
        self.single = states == 1
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.limit = max(8192, 4 * self.blocks, 63 * states)
        self.clear()

    def clear(self):
        self.answers = {}
        self.cuts = {}
        self.used = 0
        self.whole = None
        self.warm = False
        self.tree = None
        self.powers = {}
        self.built = 0

    def _raw(self, lo, hi, state=0):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.unit
        if self.single and lo == 0 and hi == self.n:
            if self.whole is None:
                self.whole = self._full()
            return self.whole

        key = (lo, hi) if self.single else (lo, hi, state)
        answers = self.answers
        pair = answers.get(key)
        if pair is not None:
            return pair
        if self.single and hi - lo >= 16:
            pair = self._cross(lo, hi)
        else:
            pair = self._raw(lo, hi, state)
        if len(answers) >= 4096:
            answers.clear()
        answers[key] = pair
        return pair

    def _cross(self, lo, hi):
        # At their highest differing bit, lo is on the left, hi-1 on the right.
        last = hi - 1
        shift = (lo ^ last).bit_length() - 1
        mid = (last >> shift) << shift
        if self.used >= self.limit:
            self.cuts.clear()
            self.used = 0
        cell = self.cuts.get(mid)
        if cell is None:
            # Record endpoint positions only. An exact replay is handled above.
            self.cuts[mid] = ({lo, last}, None, None)
            self.used += 3
            return self._raw(lo, hi)
        ends, left, right = cell
        if left is None:
            # Short requests need evidence that an endpoint can be reused.
            # Long ones can share whole blocks even with distinct endpoints.
            if hi - lo < 2 * self.width and lo not in ends and last not in ends:
                ends.add(lo)
                ends.add(last)
                self.used += 2
                return self._raw(lo, hi)
            self.used -= len(ends)
            ends, left, right = self.cuts[mid] = ({}, [], [])
        # Element indices on opposite sides cannot alias, even at the cut.
        a = ends.get(lo)
        if a is None:
            a = ends[lo] = self._arm(lo, mid, left, True)
        b = ends.get(last)
        if b is None:
            b = ends[last] = self._arm(mid, hi, right, False)
        return 0, self.join(a[1], b[1])

    def _arm(self, lo, hi, blocks, backward):
        # Grow only as far as requested. The list holds cumulative results
        # at width-spaced boundaries, ordered outward from this cut.
        w = self.width
        self.used += 1
        if hi - lo < w:
            return self._raw(lo, hi)
        count, tail = divmod(hi - lo, w)
        while len(blocks) < count:
            d = len(blocks) * w
            at = hi - d - w if backward else lo + d
            value = self._raw(at, at + w)[1]
            if blocks:
                prev = blocks[-1]
                value = self.join(value, prev) if backward else self.join(prev, value)
            blocks.append(value)
            self.used += 1
        value = blocks[count - 1]
        if tail:
            if backward:
                value = self.join(self._raw(lo, lo + tail)[1], value)
            else:
                value = self.join(value, self._raw(hi - tail, hi)[1])
        return 0, value

    def _full(self):
        # Build an editable reduction only on a subsequent changed snapshot.
        if not self.warm or self.blocks < 3:
            self.warm = True
            return self.scan(tuple(self.data), 0, 0)
        leaves = 1 << (self.blocks - 1).bit_length()
        if self.tree is None:
            self.tree = [None] * (2 * leaves)
        return self._fill(1, 0, leaves * self.width)

    def _fill(self, node, lo, hi):
        answer = self.tree[node]
        if answer is None:
            if hi - lo == self.width:
                answer = self._raw(lo, hi)
            else:
                mid = (lo + hi) >> 1
                answer = self._fill(node * 2, lo, mid)
                if mid < self.n:
                    other = self._fill(node * 2 + 1, mid, hi)
                    answer = 0, self.join(answer[1], other[1])
            self.tree[node] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        changed = False
        for index, item in edits:
            if self.data[index] is item:
                continue
            if not changed:
                changed = True
                if type(self.data) is tuple:
                    self.data = list(self.data)
                self.answers.clear()
                self.cuts.clear()
                self.used = 0
                self.whole = None
                if len(edits) * 2 >= self.blocks:
                    self.tree = None
                    self.warm = False
                tree = self.tree
            self.data[index] = item
            self.powers.pop(index, None)
            if tree is not None:
                node = len(tree) // 2 + index // self.width
                while node and tree[node] is not None:
                    tree[node] = None
                    node >>= 1

    def _grow(self, rows, index, state, level):
        # Entry k is the ordered result of 2**k visits from this incoming state.
        row = rows.get(state)
        if row is None:
            row = rows[state] = [self.scan((self.data[index],), index, state)]
            self.built += 1
        while len(row) <= level:
            k = len(row) - 1
            middle, a = row[k]
            second = rows.get(middle)
            if second is None or len(second) <= k:
                second = self._grow(rows, index, middle, k)
            end, b = second[k]
            row.append((end, self.join(a, b)))
            self.built += 1
        return row

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        if self.built >= self.limit:
            self.powers.clear()
            self.built = 0
        rows = self.powers.get(index)
        if rows is None:
            rows = self.powers[index] = {}
        level = count.bit_length() - 1
        row = rows.get(state)
        if row is None or len(row) <= level:
            row = self._grow(rows, index, state, level)
        pair = row[level]
        count -= 1 << level
        if not count:
            return pair
        state, total = pair
        while count:
            level = count.bit_length() - 1
            row = rows.get(state)
            if row is None or len(row) <= level:
                row = self._grow(rows, index, state, level)
            state, value = row[level]
            total = self.join(total, value)
            count -= 1 << level
        return state, total
