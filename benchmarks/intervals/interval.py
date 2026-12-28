"""Lazy stateful reductions over editable intervals and repeated atoms."""

__all__ = ("Interval",)


def _index(value, limit, what):
    if type(value) is not int:
        raise TypeError(f"{what} must be a plain integer")
    if not 0 <= value < limit:
        raise ValueError(f"{what} out of range")


class Interval:
    """Compose a bounded-state scan with an associative contribution reducer.

    scan(piece, offset, state) receives an immutable tuple of consecutive
    items and returns (end_state, contribution). A repeated item always
    retains its original offset. join(a, b) combines contributions in order.
    Both callbacks must be pure. See README.md for the concatenation law.
    """

    __slots__ = ("_data", "_n", "_scan", "_join", "_identity", "_width", "_states",
                 "_blocks", "_height", "_limit", "_busy", "_nodes", "_entries",
                 "_recent", "_seen", "_repeated", "__weakref__")

    def __init__(self, items, scan, join, identity, *, width=128, states=1):
        if type(items) is not tuple:
            raise TypeError("items must be a plain tuple")
        if not callable(scan) or not callable(join):
            raise TypeError("scan and join must be callable")
        if type(width) is not int or type(states) is not int:
            raise TypeError("width and states must be plain integers")
        if width < 1 or states < 1:
            raise ValueError("width and states must be positive")
        self._data = items
        self._n = len(items)
        self._scan = scan
        self._join = join
        self._identity = identity
        self._width = width
        self._states = states
        self._blocks = (self._n + width - 1) // width
        self._height = max(0, self._blocks - 1).bit_length()
        self._limit = max(16_384, 4 * self._blocks, 63 * states)
        self._busy = False
        self._reset()

    def _reset(self):
        self._nodes = {}
        self._entries = 0
        self._recent = {}
        self._seen = set()
        self._repeated = False

    def clear(self):
        """Release all cached answers and admission history, keeping current items."""
        if self._busy:
            raise RuntimeError("reentrant operation")
        self._reset()

    def cache_info(self):
        """Current storage counts, with no running hit counters or timings."""
        return dict(nodes=len(self._nodes), entries=self._entries, entry_limit=self._limit,
                    recent=len(self._recent), indexed=self._seen is None)

    def _raw(self, lo, hi, state):
        piece = self._data[lo:hi]
        if type(piece) is not tuple:
            piece = tuple(piece)
        pair = self._scan(piece, lo, state)
        if type(pair) is not tuple or len(pair) != 2:
            raise TypeError("scan must return a plain (end_state, contribution) tuple")
        _index(pair[0], self._states, "returned state")
        return pair

    def _node(self, origin, level, state):
        # Nonnegative origins name aligned array spans. A negative origin
        # ~i names a power of the item at i, giving two identical children.
        key = origin, level
        slot = self._nodes.get(key)
        if slot is not None:
            if self._states == 1:
                return slot
            found = slot.get(state)
            if found is not None:
                return found

        if level == 0:
            if origin < 0:
                i = ~origin
                result = self._raw(i, i + 1, state)
            else:
                result = self._raw(origin, origin + self._width, state)
        else:
            lower = level - 1
            mid = origin if origin < 0 else origin + (self._width << lower)
            first = self._node(origin, lower, state)
            if mid >= self._n:  # Missing right half of a clipped final block.
                result = first
            else:
                second = self._node(mid, lower, first[0])
                result = second[0], self._join(first[1], second[1])

        if self._states == 1:
            self._nodes[key] = result
        elif slot is None:
            self._nodes[key] = {state: result}
        else:
            slot[state] = result
        self._entries += 1
        return result

    def _spans(self, lo, hi, state):
        if lo == 0 and hi == self._n:
            return self._node(0, self._height, state)

        width = self._width
        first = (lo + width - 1) // width
        stop = hi // width
        # Compose the prefix, maximal aligned full nodes and suffix in order.
        total = self._identity
        if lo < first * width:
            state, total = self._raw(lo, first * width, state)
        while first < stop:
            size = 1 << ((stop - first).bit_length() - 1)
            if first:
                size = min(size, first & -first)
            state, value = self._node(first * width, size.bit_length() - 1, state)
            total = self._join(total, value)
            first += size
        if stop * width < hi:
            state, value = self._raw(stop * width, hi, state)
            total = self._join(total, value)
        return state, total

    def query(self, lo, hi, state=0):
        """Reduce [lo, hi) from state, returning (end_state, contribution)."""
        if self._busy:
            raise RuntimeError("reentrant operation")
        _index(lo, self._n + 1, "left endpoint")
        _index(hi, self._n + 1, "right endpoint")
        _index(state, self._states, "state")
        if hi < lo:
            raise ValueError("reversed interval")
        if hi == lo:
            return state, self._identity
        self._busy = True
        try:
            if hi - lo < 2 * self._width:
                return self._raw(lo, hi, state)
            key = lo, hi, state
            cached = self._recent.get(key)
            if cached is not None:
                return cached
            # Serve new regions directly. A second long miss beginning in
            # one region, or a ninth distinct region, admits the lazy tree.
            seen = self._seen
            region = lo // (8 * self._width)
            if seen is not None and len(seen) < 8 and region not in seen:
                seen.add(region)
                result = self._raw(lo, hi, state)
            else:
                self._seen = None
                result = self._spans(lo, hi, state)
            if len(self._recent) == 32:
                self._recent.clear()
            self._recent[key] = result
            return result
        finally:
            if self._entries > self._limit:
                self._reset()
            self._busy = False

    def repeat(self, index, count, state=0):
        """Visit one position count times. Count is in [0, 2**63 - 1]."""
        if self._busy:
            raise RuntimeError("reentrant operation")
        _index(index, self._n, "position")
        _index(count, 1 << 63, "count")
        _index(state, self._states, "state")
        if count == 0:
            return state, self._identity
        self._busy = True
        try:
            self._repeated = True
            origin = ~index
            level = count.bit_length() - 1
            state, total = self._node(origin, level, state)
            count -= 1 << level
            while count:
                level = count.bit_length() - 1
                state, value = self._node(origin, level, state)
                total = self._join(total, value)
                count -= 1 << level
            return state, total
        finally:
            if self._entries > self._limit:
                self._reset()
            self._busy = False

    def _drop_path(self, origin):
        level = 0
        while True:
            slot = self._nodes.pop((origin, level), None)
            if slot is None:
                break
            self._entries -= 1 if self._states == 1 else len(slot)
            level += 1
            if origin >= 0:
                size = self._width << level
                origin -= origin % size

    def replace(self, edits):
        """Apply a tuple of (position, new_value) pairs in order, validating first."""
        if self._busy:
            raise RuntimeError("reentrant operation")
        if type(edits) is not tuple:
            raise TypeError("edits must be a plain tuple")
        if not edits:
            return
        for pair in edits:
            if type(pair) is not tuple or len(pair) != 2:
                raise TypeError("each edit must be a plain pair")
            _index(pair[0], self._n, "position")
        self._busy = True
        try:
            if type(self._data) is tuple:
                self._data = list(self._data)
            dirty = set()
            for pos, value in edits:
                old = self._data[pos]
                if old is value or (type(old) is int and type(value) is int and old == value):
                    continue
                self._data[pos] = value
                dirty.add(pos // self._width)
                if self._repeated:
                    self._drop_path(~pos)
            if not dirty:
                return
            if 2 * len(dirty) >= self._blocks:
                self._reset()
            else:
                self._recent.clear()
                if self._nodes:
                    for block in dirty:
                        self._drop_path(block * self._width)
        except BaseException:
            self._reset()
            raise
        finally:
            self._busy = False
