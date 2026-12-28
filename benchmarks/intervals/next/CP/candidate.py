"""Ordered range folds with reusable endpoints and online point edits."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.single = states == 1
        self.w = max(1, width // 4)
        self.pages = (self.n + self.w - 1) // self.w
        self.page_limit = max(8192, 8 * self.pages)
        self.power_limit = max(16384, 64 * states)
        self.chunk = 2 * width
        self.clear()

    def clear(self):
        self.bands = {}
        self.leaves = {}
        self.entries = 0
        self.recent = {}
        self.tree = None
        self.powers = {}
        self.power_entries = 0

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _leaf(self, lo, state):
        # Complete pages can participate at several different pivots.
        slot = self.leaves.get(lo)
        if self.single:
            if slot is None:
                slot = self.leaves[lo] = self._raw(lo, lo + self.w, state)
                self.entries += 1
            return slot
        if slot is None:
            slot = self.leaves[lo] = {}
        result = slot.get(state)
        if result is None:
            result = slot[state] = self._raw(lo, lo + self.w, state)
            self.entries += 1
        return result

    def _left(self, bank, lo, pivot, state):
        # Walk forward to discover the incoming state at each page boundary.
        # Unwind in reverse order to save every suffix ending at the pivot.
        path = []
        w = self.w
        while True:
            key = lo if self.single else (lo, state)
            tail = bank.get(key)
            if tail is not None:
                break
            offset = lo % w
            end = lo + w - offset
            piece = self._raw(lo, end, state) if offset else self._leaf(lo, state)
            if end == pivot:
                tail = bank[key] = piece
                break
            path.append((key, piece[1]))
            lo, state = end, piece[0]
        for key, value in reversed(path):
            tail = bank[key] = (tail[0], self.join(value, tail[1]))
        return tail

    def _right(self, bank, pivot, hi, entering):
        # Only prefixes starting in this particular pivot state are usable.
        w = self.w
        lo = hi
        head = None
        while lo > pivot:
            key = lo if self.single else (lo, entering)
            head = bank.get(key)
            if head is not None:
                break
            lo = ((lo - 1) // w) * w
        state = entering if head is None else head[0]
        while lo < hi:
            end = lo + w
            if end <= hi:
                step = self._leaf(lo, state)
            else:
                end = hi
                step = self._raw(lo, end, state)
            state = step[0]
            head = step if head is None else (state, self.join(head[1], step[1]))
            bank[end if self.single else (end, entering)] = head
            lo = end
        return head

    def _across(self, lo, hi, state):
        # The highest differing page bit selects one separating boundary.
        first, last = lo // self.w, (hi - 1) // self.w
        shift = (first ^ last).bit_length() - 1
        center = (last >> shift) << shift
        pivot = center * self.w
        # On the first request for either side, seed just that endpoint.
        # Only a second distinct endpoint or state pays for page summaries.
        left = self.bands.get(center)
        key = lo if self.single else (lo, state)
        if left is None:
            a = self._raw(lo, pivot, state)
            self.bands[center] = {key: a}
            self.entries += 1
        else:
            a = left.get(key)
            if a is None:
                before = len(left)
                a = self._left(left, lo, pivot, state)
                self.entries += len(left) - before
        right = self.bands.get(-center)
        key = hi if self.single else (hi, a[0])
        if right is None:
            b = self._raw(pivot, hi, a[0])
            self.bands[-center] = {key: b}
            self.entries += 1
        else:
            b = right.get(key)
            if b is None:
                before = len(right)
                b = self._right(right, pivot, hi, a[0])
                self.entries += len(right) - before
        if self.entries > self.page_limit:
            self.leaves.clear()
            self.bands.clear()
            self.entries = 0
        return b[0], self.join(a[1], b[1])

    def _root(self, node, lo, span):
        # A single fixed interval after point updates needs no endpoint bank.
        result = self.tree[node]
        if result is None:
            if span == self.chunk:
                result = self._raw(lo, min(lo + span, self.n), 0)
            else:
                half = span // 2
                left = self._root(node * 2, lo, half)
                if lo + half < self.n:
                    right = self._root(node * 2 + 1, lo + half, half)
                    result = (0, self.join(left[1], right[1]))
                else:
                    result = left
            self.tree[node] = result
        return result

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if length < self.w:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        result = self.recent.get(key)
        if result is not None:
            return result
        if length == self.n and self.single and type(self.data) is list:
            if self.tree is None:
                chunks = (self.n + self.chunk - 1) // self.chunk
                self.tree = [None] * (2 << (chunks - 1).bit_length())
            result = self._root(1, 0, self.chunk * (len(self.tree) // 2))
        elif length < 2 * self.w:
            result = self._raw(lo, hi, state)
        else:
            result = self._across(lo, hi, state)
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _digit(self, bank, index, count, state):
        # count has one nonzero hexadecimal digit. Build it out of powers
        # without ever moving the absolute input offset.
        key = count, state
        pair = bank.get(key)
        if pair is None:
            if count == 1:
                pair = self.scan((self.data[index],), index, state)
            else:
                part = count & -count
                if part == count:
                    part >>= 1
                a = self._digit(bank, index, part, state)
                if part * 2 == count and a[0] == state:
                    b = a
                else:
                    b = self._digit(bank, index, count - part, a[0])
                pair = b[0], self.join(a[1], b[1])
            bank[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        bank = self.powers.get(index)
        if bank is None:
            bank = self.powers[index] = {}
        key = count, state
        pair = bank.get(key)
        if pair is not None:
            return pair
        before = len(bank)
        while count:
            shift = ((count.bit_length() - 1) // 4) * 4
            piece = (count >> shift) << shift
            step = self._digit(bank, index, piece, state)
            state = step[0]
            pair = step if pair is None else (state, self.join(pair[1], step[1]))
            count -= piece
        bank[key] = pair
        self.power_entries += len(bank) - before
        if self.power_entries > self.power_limit:
            self.powers.clear()
            self.power_entries = 0
        return pair

    def _invalidate(self, page):
        slot = self.leaves.pop(page * self.w, None)
        if slot is not None:
            self.entries -= 1 if self.single else len(slot)
        # At each scale just one side of one pivot can cover this page.
        half = 1
        while half < self.pages and self.bands:
            center = (page & -(2 * half)) + half
            key = center if page < center else -center
            bank = self.bands.pop(key, None)
            if bank is not None:
                self.entries -= len(bank)
            half *= 2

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
            dirty.add(i // self.w)
            if self.powers:
                old = self.powers.pop(i, None)
                if old is not None:
                    self.power_entries -= len(old)
            if self.tree is not None:
                j = len(self.tree) // 2 + i // self.chunk
                while j and self.tree[j] is not None:
                    self.tree[j] = None
                    j //= 2
        if dirty:
            self.recent.clear()
            if 2 * len(dirty) >= self.pages:
                self.bands.clear()
                self.leaves.clear()
                self.entries = 0
            elif self.leaves or self.bands:
                for page in dirty:
                    self._invalidate(page)
