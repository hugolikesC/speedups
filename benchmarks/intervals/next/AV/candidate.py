"""Online ordered reductions with reusable intervals on both sides of a cut."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.size = len(items)
        self.blocks = (self.size + width - 1) // width
        self.leaf = 1 << max(0, self.blocks - 1).bit_length()
        self.single = states == 1
        self.limit = max(4096, 4 * self.blocks, 64 * states)
        self.clear()

    def clear(self):
        self.recent = {}
        self.allowance = 16
        self.center = None
        self.tree = {}
        self.tree_size = 0
        self.dense = False
        self.powers = {}
        self.power_size = 0

    def _scan(self, lo, hi, state):
        # tuple() shares an existing tuple slice and freezes a list slice.
        return self.scan(tuple(self.items[lo:hi]), lo, state)

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if length <= 8:
            return self.scan(tuple(self.items[lo:hi]), lo, state)

        key = lo, hi, state
        memo = self.recent
        result = memo.get(key)
        if result is not None:
            return result
        if len(memo) >= 1024:
            memo.clear()
            self.allowance = 16

        if length >= 2 * self.width:
            if self.dense:
                # One bulk read before indexing again after a broad rewrite.
                self.dense = False
                result = self._scan(lo, hi, state)
            else:
                result = self._range(lo, hi, state)
                if self.tree_size > self.limit:
                    self.tree.clear()
                    self.tree_size = 0
        elif length >= 48 and self.allowance:
            # The highest differing bit assigns nearby endpoints the same cut.
            last = hi - 1
            mid = last & -(1 << ((lo ^ last).bit_length() - 1))
            left_key = lo, mid, state
            left = memo.get(left_key)
            missed_both = left is None
            if left is None:
                left = self._scan(lo, mid, state)
                memo[left_key] = left
            right_key = mid, hi, left[0]
            right = memo.get(right_key)
            if right is None:
                right = self._scan(mid, hi, left[0])
                memo[right_key] = right
            else:
                missed_both = False
            if missed_both:
                self.allowance -= 1
            elif self.allowance < 16:
                self.allowance += 1
            result = right[0], self.join(left[1], right[1])
        elif length >= 96 and self.single:
            result = self._window(lo, hi, length)
        else:
            result = self.scan(tuple(self.items[lo:hi]), lo, state)
        memo[key] = result
        return result

    def _window(self, lo, hi, length):
        # Moving windows may share neither endpoint. Only a single-state
        # scan can freely transplant the cached center after any new prefix.
        center = self.center
        if center is not None:
            a, b, pair = center
            if lo <= a and b <= hi and 2 * (b - a) >= length:
                total = pair[1]
                if lo < a:
                    total = self.join(self._scan(lo, a, 0)[1], total)
                if b < hi:
                    total = self.join(total, self._scan(b, hi, 0)[1])
                return 0, total
            if abs(lo - a) + abs(hi - b) <= length // 2:
                pad = length >> 3
                a, b = lo + pad, hi - pad
                left = self._scan(lo, a, 0)
                pair = self._scan(a, b, 0)
                self.center = a, b, pair
                right = self._scan(b, hi, 0)
                return 0, self.join(self.join(left[1], pair[1]), right[1])
        result = self._scan(lo, hi, 0)
        self.center = lo, hi, result
        return result

    def _node(self, pos, state):
        # Heap numbers identify aligned spans. Only the final span may be short.
        bucket = self.tree.get(pos)
        if bucket is not None:
            if self.single:
                return bucket
            hit = bucket.get(state)
            if hit is not None:
                return hit
        if pos >= self.leaf:
            start = (pos - self.leaf) * self.width
            if start >= self.size:
                return None
            result = self._scan(start, start + self.width, state)
        else:
            a = self._node(pos * 2, state)
            if a is None:
                return None
            b = self._node(pos * 2 + 1, a[0])
            result = a if b is None else (b[0], self.join(a[1], b[1]))
        if self.single:
            self.tree[pos] = result
        elif bucket is None:
            self.tree[pos] = {state: result}
        else:
            bucket[state] = result
        self.tree_size += 1
        return result

    def _range(self, lo, hi, state):
        if not lo and hi == self.size:
            return self._node(1, state)
        width = self.width
        first = -(-lo // width)
        stop = self.blocks if hi == self.size else hi // width
        a, b = self.leaf + first, self.leaf + stop
        # Discover from both ends. Defer all right scans until their states
        # are known, even if their addresses were discovered first.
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
        if lo == first * width:
            state, total = self._node(left[0], state)
            del left[0]
        else:
            state, total = self._scan(lo, first * width, state)
        for pos in left:
            state, part = self._node(pos, state)
            total = self.join(total, part)
        if stop * width < hi:
            state, part = self._scan(stop * width, hi, state)
            total = self.join(total, part)
        return state, total

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        cache = self.powers.get(index)
        if cache is None:
            cache = self.powers[index] = {}
        result = self._run(cache, index, count, state)
        if self.power_size > self.limit:
            self.powers.clear()
            self.power_size = 0
        return result

    def _run(self, cache, index, count, state):
        key = count, state
        answer = cache.get(key)
        if answer is not None:
            return answer
        if count == 1:
            answer = self.scan((self.items[index],), index, state)
        else:
            # The largest power of two strictly below count halves exact powers.
            m = 1 << ((count - 1).bit_length() - 1)
            a = self._run(cache, index, m, state)
            b = self._run(cache, index, count - m, a[0])
            answer = b[0], self.join(a[1], b[1])
        cache[key] = answer
        self.power_size += 1
        return answer

    def replace(self, edits):
        if not edits:
            return
        data = self.items
        if type(data) is tuple:
            self.items = data = list(data)
        dirty = set()
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            dirty.add(i // self.width)
            if self.powers:
                self.power_size -= len(self.powers.pop(i, ()))
        if not dirty:
            return
        # For small edits and a small working set, keep the untouched side.
        # Coarsening several edited positions to their hull is conservative.
        memo = self.recent
        if len(edits) <= 8 and (self.center is not None or 1 < len(memo) <= 32):
            low = high = edits[0][0]
            for index, _ in edits:
                if index < low:
                    low = index
                elif index > high:
                    high = index
            if len(memo) <= 32:
                for key in tuple(memo):
                    if key[0] <= high and low < key[1]:
                        del memo[key]
            else:
                memo.clear()
            if self.center is not None:
                a, b, _ = self.center
                if a <= high and low < b:
                    self.center = None
        else:
            memo.clear()
            self.center = None
        self.dense = 2 * len(dirty) >= self.blocks
        if self.dense:
            self.tree.clear()
            self.tree_size = 0
            return
        if not self.tree:
            return
        for block in dirty:
            pos = self.leaf + block
            while pos:
                bucket = self.tree.pop(pos, None)
                if bucket is None:
                    break
                self.tree_size -= 1 if self.single else len(bucket)
                pos >>= 1
