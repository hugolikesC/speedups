"""Online interval and fixed-position repeat evaluation for trusted inputs."""

from collections import OrderedDict, defaultdict


class _Powers:
    """One position. Row s holds the consecutive powers already used from s."""
    __slots__ = "rows", "answers", "last"

    def __init__(self, states):
        self.rows = [()] * states if states <= 256 else defaultdict(tuple)
        self.answers = {}
        self.last = [None] * states if states <= 16 else None


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.n = len(items)
        self.pages = (self.n + width - 1) // width
        self.base = 1 << max(0, self.pages - 1).bit_length()
        # Limit the number of whole power banks. Allocate rows on demand.
        self.banks = max(1, min(256, 4096 // states))
        self.clear()

    def clear(self):
        self.tree = None
        self.credit = 0
        self.recent = {}
        self.older = {}
        self.parts = {}
        self.start, self.stop = self.n, 0
        self.last = [None] * self.states if self.states <= 16 else None
        self.powers = OrderedDict()

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, pos, page, length, state):
        """A heap-indexed aligned span with a clipped right edge."""
        slot = self.tree[pos]
        if slot is not None:
            if self.states == 1:
                return slot
            hit = slot[state] if self.states <= 16 else slot.get(state)
            if hit is not None:
                return hit

        if length == 1:
            lo = page * self.width
            pair = self._raw(lo, lo + self.width, state)
        else:
            half = length >> 1
            left = self._node(2 * pos, page, half, state)
            mid = page + half
            if mid >= self.pages:
                pair = left
            else:
                right = self._node(2 * pos + 1, mid, half, left[0])
                pair = right[0], self.join(left[1], right[1])

        if self.states == 1:
            self.tree[pos] = pair
        else:
            if slot is None:
                slot = [None] * self.states if self.states <= 16 else {}
                self.tree[pos] = slot
            elif self.states > 16 and len(slot) == 16:
                # Keep the node present so invalidation can walk through it.
                slot.clear()
            slot[state] = pair
        return pair

    def _range(self, lo, hi, state):
        w = self.width
        i = (lo + w - 1) // w
        stop = self.pages if hi == self.n else hi // w
        result = None
        if lo < i * w:
            result = self._raw(lo, i * w, state)
            state = result[0]
        while i < stop:
            span = 1 << ((stop - i).bit_length() - 1)
            if i & (span - 1):
                span = i & -i
            part = self._node((self.base + i) // span, i, span, state)
            state = part[0]
            result = part if result is None else (state, self.join(result[1], part[1]))
            i += span
        if stop * w < hi:
            part = self._raw(stop * w, hi, state)
            result = part if result is None else (part[0], self.join(result[1], part[1]))
        return result

    def _indexed(self, lo, hi, state):
        # The highest differing page bit supplies a canonical interior cut.
        # An endpoint can recur with a new partner even when the pair is cold.
        w = self.width
        right = (hi - 1) // w
        shift = (right ^ (lo // w)).bit_length() - 1
        cut = ((right >> shift) << shift) * w
        parts = self.parts
        if len(parts) > 254:
            parts.clear()
        key = lo, cut, state
        left = parts.get(key)
        if left is None:
            left = parts[key] = self._range(lo, cut, state)
        key = cut, hi, left[0]
        tail = parts.get(key)
        if tail is None:
            tail = parts[key] = self._range(cut, hi, left[0])
        return tail[0], self.join(left[1], tail[1])

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        size = hi - lo
        if size == self.n and self.tree is not None:
            return self._node(1, 0, self.base, state)

        key = lo, hi, state
        result = self.recent.get(key)
        if result is not None:
            return result
        if self.older:
            result = self.older.get(key)
        # Preserve a separate frontier for each of a few interleaved states.
        # The old interval must be an exact prefix, or a stateless suffix.
        if result is None and self.last is not None:
            previous = self.last[state]
            if previous is not None:
                a, b, saved = previous
                if a == lo and 0 < hi - b <= self.width:
                    end, part = self._raw(b, hi, saved[0])
                    result = end, self.join(saved[1], part)
                elif self.states == 1 and b == hi and 0 < a - lo <= self.width:
                    _, part = self._raw(lo, a, state)
                    result = state, self.join(part, saved[1])
        if result is None:
            if size >= 2 * self.width:
                if self.tree is None:
                    self.credit += size
                    if self.credit >= self.n:
                        self.tree = [None] * (2 * self.base)
                if self.tree is not None:
                    if size == self.n:
                        return self._node(1, 0, self.base, state)
                    result = self._indexed(lo, hi, state)
            if result is None:
                result = self._raw(lo, hi, state)
        if len(self.recent) == 128:
            self.older, self.recent = self.recent, {}
        self.recent[key] = result
        if lo < self.start:
            self.start = lo
        if hi > self.stop:
            self.stop = hi
        if self.last is not None:
            self.last[state] = lo, hi, result
        return result

    def _extend(self, rows, index, state, level):
        path = rows[state]
        if not path:
            path = rows[state] = [self.scan((self.data[index],), index, state)]
        while len(path) <= level:
            middle, left = path[-1]
            j = len(path) - 1
            tail = rows[middle]
            if len(tail) <= j:
                tail = self._extend(rows, index, middle, j)
            end, right = tail[j]
            path.append((end, self.join(left, right)))
        return path

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        bank = self.powers.get(index)
        if bank is None:
            if len(self.powers) == self.banks:
                self.powers.popitem(last=False)
            bank = self.powers[index] = _Powers(self.states)
        elif len(self.powers) == self.banks:
            self.powers.move_to_end(index)

        rows = bank.rows
        if count == 1:
            path = rows[state]
            if not path:
                path = rows[state] = [self.scan((self.data[index],), index, state)]
            return path[0]
        key = state, count
        hit = bank.answers.get(key)
        if hit is not None:
            return hit
        remaining = count
        result = None
        if bank.last is not None:
            previous = bank.last[state]
            if previous is not None:
                delta = count - previous[0]
                # Reuse a shorter prefix if its extension needs fewer joins.
                if delta > 0 and delta.bit_count() + 1 < count.bit_count():
                    remaining, result = delta, previous[1]
                    state = result[0]
        while remaining:
            j = remaining.bit_length() - 1
            path = rows[state]
            if len(path) <= j:
                path = self._extend(rows, index, state, j)
            part = path[j]
            state = part[0]
            result = part if result is None else (state, self.join(result[1], part[1]))
            remaining -= 1 << j
        if len(bank.answers) == 128:
            bank.answers.clear()
        bank.answers[key] = result
        if bank.last is not None:
            bank.last[key[0]] = count, result
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        low, high = self.n, -1
        dirty = set()
        for i, value in edits:
            if self.data[i] is value:
                continue
            self.data[i] = value
            if self.powers:
                self.powers.pop(i, None)
            if i < low:
                low = i
            if i > high:
                high = i
            dirty.add(i // self.width)
        if not dirty:
            return
        self.parts.clear()
        # An edit just beyond a growing prefix should cost no cache walk.
        if low < self.stop and high >= self.start:
            if self.last is not None:
                for s, saved in enumerate(self.last):
                    if saved is not None and saved[0] <= high and saved[1] > low:
                        self.last[s] = None
            if self.recent:
                self.recent = {k: v for k, v in self.recent.items()
                               if k[1] <= low or k[0] > high}
            if self.older:
                self.older = {k: v for k, v in self.older.items()
                              if k[1] <= low or k[0] > high}
        if 2 * len(dirty) >= self.pages:
            self.tree = None
            self.credit = -self.n
        elif self.tree is not None:
            tree = self.tree
            for page in dirty:
                pos = self.base + page
                while pos and tree[pos] is not None:
                    tree[pos] = None
                    pos >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
