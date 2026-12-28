"""Batch repairs for editable associative scans over opaque items."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.pages = (self.n + width - 1) // width
        self.single = states == 1
        self.limit = max(8192, 63 * states)
        self.clear()

    def clear(self):
        self.levels = []
        self.flat = None
        self.recent = {}
        self.changes = {}
        self.cuts = {}
        self.powers = {}
        self.power_count = 0

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, width, changes = self.data, self.width, self.changes
        powers = self.powers
        for i, item in edits:
            if data[i] is item:
                continue
            data[i] = item
            if powers:
                powers.pop(i, None)
            page = i // width
            span = changes.get(page)
            if span is None:
                changes[page] = [i, i + 1]
            elif i < span[0]:
                span[0] = i
            elif i >= span[1]:
                span[1] = i + 1

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _leaf(self, page, state):
        lo = page * self.width
        hi = min(lo + self.width, self.n)
        cut = self.cuts.get(page)
        if cut is None or not cut[2]:
            return self._raw(lo, hi, state)

        # A recurring edit window splits the page into two guards and a core.
        start, end, _, left, right = cut
        if lo < start:
            if left is None or left[0] != state:
                left = cut[3] = (state, self._raw(lo, start, state))
            state, prefix = left[1]
        state, value = self._raw(start, end, state)
        if lo < start:
            value = self.join(prefix, value)
        if end < hi:
            if right is None or right[0] != state:
                right = cut[4] = (state, self._raw(end, hi, state))
            state, suffix = right[1]
            value = self.join(value, suffix)
        return state, value

    def _repair(self, pages):
        # A warm one-state root implies all its children are materialized.
        # Only a changed output reference can require a parent join.
        lower = self.levels[0]
        dirty = set()
        for page in pages:
            new = self._leaf(page, 0)
            if new[1] is not lower[page][1]:
                lower[page] = new
                dirty.add(page >> 1)
        join = self.join
        for upper in self.levels[1:]:
            if not dirty:
                break
            next_dirty = set()
            for p in dirty:
                j = p << 1
                value = lower[j][1]
                if j + 1 < len(lower):
                    value = join(value, lower[j + 1][1])
                if value is not upper[p][1]:
                    upper[p] = (0, value)
                    next_dirty.add(p >> 1)
            lower, dirty = upper, next_dirty

    def _sync(self, whole):
        changes = self.changes
        self.flat = None
        # Ordered, disjoint envelopes also allow exact replies outside them
        # to survive. The last envelope starting before hi suffices.
        if self.recent:
            spans = sorted(changes.values())
            starts = [s[0] for s in spans]
            for key in tuple(self.recent):
                lo, hi, _ = key
                i = bisect_left(starts, hi)
                if i and spans[i - 1][1] > lo:
                    del self.recent[key]

        stable = 0
        for p, (a, b) in changes.items():
            cut = self.cuts.get(p)
            length = min(self.width, self.n - p * self.width)
            if cut is not None:
                # Admit two nearby edit batches. Growing one side leaves
                # the opposite fragment valid at its recorded entry state.
                start, end = min(a, cut[0]), max(b, cut[1])
                if 4 * (end - start) <= length:
                    if start != cut[0]:
                        cut[0], cut[3] = start, None
                    if end != cut[1]:
                        cut[1], cut[4] = end, None
                    cut[2] = True
                    stable += 1
                    continue
            if 4 * (b - a) <= length:
                self.cuts[p] = [a, b, False, None, None]
            else:
                self.cuts.pop(p, None)

        if whole and 4 * (len(changes) - stable) >= 3 * self.pages:
            # Too few reusable pages. Keep the cut observations for later.
            self.levels = []
            changes.clear()
            return True
        if whole and self.single and self.levels and self.levels[-1][0] is not None:
            try:
                self._repair(changes)
            except BaseException:
                self.clear()
                raise
        else:
            # Defer all scans until a request reaches the invalidated cells.
            frontier = changes
            for layer in self.levels:
                parents = set()
                for p in frontier:
                    if layer[p] is not None:
                        layer[p] = None
                        parents.add(p >> 1)
                if not parents:
                    break
                frontier = parents
        changes.clear()
        return False

    def _cell(self, height, index, state):
        row = self.levels[height]
        entry = row[index]
        if entry is not None:
            if self.single:
                return entry
            if entry[0] == state:
                return entry[1]
        if height == 0:
            result = self._leaf(index, state)
        else:
            j = index << 1
            h = height - 1
            result = self._cell(h, j, state)
            if j + 1 < len(self.levels[h]):
                stop, right = self._cell(h, j + 1, result[0])
                result = stop, self.join(result[1], right)
        row[index] = result if self.single else (state, result)
        return result

    def _range(self, lo, hi, state):
        width = self.width
        start, stop = (lo + width - 1) // width, hi // width
        answer = None
        if lo < start * width:
            answer = self._raw(lo, start * width, state)
            state = answer[0]
        while start < stop:
            height = (stop - start).bit_length() - 1
            if start:
                height = min(height, (start & -start).bit_length() - 1)
            index = start >> height
            part = self.levels[height][index] if self.single else None
            if part is None:
                part = self._cell(height, index, state)
            state = part[0]
            answer = part if answer is None else (state, self.join(answer[1], part[1]))
            start += 1 << height
        if stop * width < hi:
            state, tail = self._raw(stop * width, hi, state)
            answer = state, self.join(answer[1], tail)
        return answer

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        whole = lo == 0 and hi == self.n
        if self.changes and self._sync(whole):
            result = self._raw(lo, hi, state)
            self.flat = state, result
            return result
        if whole and self.flat is not None and self.flat[0] == state:
            return self.flat[1]
        if not whole:
            key = lo, hi, state
            hit = self.recent.get(key)
            if hit is not None:
                return hit
        if not whole and hi - lo < 2 * self.width:
            result = self._raw(lo, hi, state)
        else:
            if not self.levels:
                size = self.pages
                while size > 1:
                    self.levels.append([None] * size)
                    size = (size + 1) >> 1
                self.levels.append([None])
            if whole:
                return self._cell(len(self.levels) - 1, 0, state)
            result = self._range(lo, hi, state)
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _power(self, bank, index, state, level):
        chain = bank.get(state)
        if chain is None:
            chain = [self.scan((self.data[index],), index, state)]
            bank[state] = chain
            self.power_count += 1
        while len(chain) <= level:
            mid, left = chain[-1]
            if mid == state:
                stop, right = mid, left
            else:
                stop, right = self._power(bank, index, mid, len(chain) - 1)
            chain.append((stop, self.join(left, right)))
            self.power_count += 1
        return chain[level]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        if self.power_count > self.limit:
            self.powers.clear()
            self.power_count = 0
        slot = self.powers.get(index)
        if slot is None:
            slot = self.powers[index] = ({}, {})
        bank, replies = slot
        key = None
        if count & (count - 1):
            key = state, count
            hit = replies.get(key)
            if hit is not None:
                return hit
        answer = None
        while count:
            level = count.bit_length() - 1
            chain = bank.get(state)
            if chain is None or level >= len(chain):
                part = self._power(bank, index, state, level)
            else:
                part = chain[level]
            state = part[0]
            answer = part if answer is None else (state, self.join(answer[1], part[1]))
            count ^= 1 << level
        if key is not None:
            replies[key] = answer
            self.power_count += 1
        return answer
