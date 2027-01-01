"""Online interval summaries for pure callbacks and trusted inputs."""


class _Cycle:
    """One canonical lap and its ordered prefixes, shared by every entry point."""

    __slots__ = ("prefix", "powers", "recent")

    def __init__(self, prefix):
        self.prefix = prefix
        self.powers = [prefix[-1][1]]
        self.recent = {}

    def complete(self, rounds, join):
        if rounds in self.recent:
            return self.recent[rounds]
        powers = self.powers
        k = rounds.bit_length() - 1
        while len(powers) <= k:
            powers.append(join(powers[-1], powers[-1]))
        total = powers[k]
        rest = rounds - (1 << k)
        while rest:
            k = rest.bit_length() - 1
            total = join(total, powers[k])
            rest -= 1 << k
        if len(self.recent) >= 16:
            self.recent.clear()
        self.recent[rounds] = total
        return total


class _Atom:
    """Powers of one position, with a shared origin for each discovered cycle."""

    __slots__ = ("index", "piece", "levels", "routes", "recent")

    def __init__(self, index, item):
        self.index = index
        self.piece = (item,)
        self.levels = [{}]
        self.routes = {}
        self.recent = {}

    def power(self, engine, k, state):
        while len(self.levels) <= k:
            self.levels.append({})
        row = self.levels[k]
        pair = row.get(state)
        if pair is None:
            if k == 0:
                pair = engine.scan(self.piece, self.index, state)
            else:
                a = self.power(engine, k - 1, state)
                b = self.power(engine, k - 1, a[0])
                pair = b[0], engine.join(a[1], b[1])
            row[state] = pair
        return pair

    def trace(self, engine, state):
        # This path is used only for counts at least as large as the state set.
        seen = {}
        path = []
        edges = self.levels[0]
        routes = self.routes
        join = engine.join
        while state not in routes and state not in seen:
            seen[state] = len(path)
            path.append(state)
            state = self.power(engine, 0, state)[0]

        if state not in routes:
            prefix = [(state, engine.identity)]
            for source in path[seen[state]:]:
                dest, weight = edges[source]
                value = weight if len(prefix) == 1 else join(prefix[-1][1], weight)
                prefix.append((dest, value))
            routes[state] = 0, engine.identity, _Cycle(prefix)

        # Every route ends at the same anchor as its successor. Skip the anchor
        # itself, whose route is empty even when its successor is on the cycle.
        for source in reversed(path):
            if source in routes:
                continue
            dest, weight = edges[source]
            steps, tail, cycle = routes[dest]
            routes[source] = steps + 1, join(weight, tail) if steps else weight, cycle

    def repeat(self, engine, count, state):
        if count == 1:
            return self.power(engine, 0, state)
        key = state, count
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        join = engine.join
        if count >= engine.states and count >= 8:
            if state not in self.routes:
                self.trace(engine, state)
            steps, total, cycle = self.routes[state]
            rounds, left = divmod(count - steps, len(cycle.prefix) - 1)
            if rounds:
                value = cycle.complete(rounds, join)
                total = join(total, value) if steps else value
            state, end = cycle.prefix[left]
            if left:
                total = join(total, end)
        else:
            k = count.bit_length() - 1
            state, total = self.power(engine, k, state)
            count -= 1 << k
            while count:
                k = count.bit_length() - 1
                state, part = self.power(engine, k, state)
                total = join(total, part)
                count -= 1 << k
        if len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = result = state, total
        return result


class _Intervals:
    __slots__ = (
        "data", "n", "scan", "join", "identity", "w", "states", "blocks", "cap",
        "tree", "dirty", "direct", "recent", "halves", "atoms", "editable",
        "fringe", "pending",
    )

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.editable = False
        self.n = n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.states = states
        self.w = w = max(width, (n + 32767) // 32768)
        self.blocks = (n + w - 1) // w
        self.cap = 1 << (max(self.blocks, 4) - 1).bit_length()
        self.clear()

    def clear(self):
        self.tree = self.dirty = None
        self.direct = False
        self.pending = 0
        self.fringe = -1
        self.recent = {}
        self.halves = {}
        self.atoms = {}

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) >= 128:
                self.atoms.clear()
            self.atoms[index] = atom = _Atom(index, self.data[index])
        return atom.repeat(self, count, state)

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, i, lo, size, state):
        slot = self.tree[i]
        if slot is not None:
            if self.states == 1:
                return slot
            pair = slot.get(state)
            if pair is not None:
                return pair

        # A cold or widely edited page scans four blocks together. A single
        # changed block promotes it to four independently reusable children.
        page = size == 4 * self.w
        if page:
            p = i - (self.cap >> 2)
            split = self.dirty[p].bit_count() == 1
        if size == self.w or (page and not split):
            pair = self._raw(lo, lo + size, state)
        else:
            half = size >> 1
            a = self._node(i * 2, lo, half, state)
            if lo + half >= self.n:
                pair = a
            else:
                b = self._node(i * 2 + 1, lo + half, half, a[0])
                pair = b[0], self.join(a[1], b[1])

        if page:
            self.dirty[p] = 0
        if self.states == 1:
            self.tree[i] = pair
        elif slot is None or len(slot) >= 4:
            self.tree[i] = {state: pair}
        else:
            slot[state] = pair
        return pair

    def _settle(self, repair):
        # A stateless complete tree with one changed page can retain the old
        # path until the next read. Partial reads just invalidate that path.
        tree, i = self.tree, self.pending
        self.pending = 0
        if not repair:
            while i:
                tree[i] = None
                i >>= 1
            return

        old = tree[i]
        tree[i] = None
        size = 4 * self.w
        try:
            new = self._node(i, (i - (self.cap >> 2)) * size, size, 0)
            while i > 1 and new[1] is not old[1]:
                i >>= 1
                old = tree[i]
                a, b = tree[i * 2], tree[i * 2 + 1]
                new = a if b is None else (0, self.join(a[1], b[1]))
                tree[i] = new
        except BaseException:
            self.tree = self.dirty = None
            raise

    def _fold(self, start, stop, state):
        """Consume a nonempty range of complete blocks in forward order."""
        result = None
        while start < stop:
            span = start & -start
            if not span or span > stop - start:
                span = 1 << ((stop - start).bit_length() - 1)
            i = (self.cap + start) // span
            pair = self.tree[i] if self.states == 1 else None
            if pair is None:
                pair = self._node(i, start * self.w, span * self.w, state)
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
            start += span
        return result

    def _middle(self, first, stop, state):
        # For one state the two sides of a split can be reused independently.
        # At a given height, the block number determines both side and midpoint.
        last = stop - 1
        height = (first ^ last).bit_length()
        if self.states != 1 or height <= 2:
            return self._fold(first, stop, state)
        halves = self.halves
        if len(halves) >= 2 * self.cap:
            halves.clear()
        mid = ((first >> height) << height) + (1 << (height - 1))
        offset = height * self.cap
        left = halves.get(offset + first)
        if left is None:
            halves[offset + first] = left = self._fold(first, mid, 0)
        right = halves.get(offset + last)
        if right is None:
            halves[offset + last] = right = self._fold(mid, stop, 0)
        return 0, self.join(left[1], right[1])

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        w = self.w
        whole = lo == 0 and hi == self.n
        if self.pending:
            self._settle(whole)
        length = hi - lo
        direct = length <= 2 * w or (whole and self.direct)
        if not whole and 2 * w < length < 8 * w:
            # No complete page means a first visit could only build small
            # fragments. Remember one boundary in case the next visit is near.
            boundary = hi // (4 * w)
            if boundary * (4 * w) - lo < 4 * w:
                direct = boundary != self.fringe
                self.fringe = boundary
        if direct:
            pair = self._raw(lo, hi, state)
        else:
            if self.tree is None:
                self.tree = [None] * (2 * self.cap)
                self.dirty = bytearray(self.cap >> 2)
            if whole:
                pair = self._node(1, 0, self.cap * w, state)
            else:
                first, stop = (lo + w - 1) // w, hi // w
                if first * w > lo:
                    state, head = self._raw(lo, first * w, state)
                    end, body = self._middle(first, stop, state)
                    pair = end, self.join(head, body)
                else:
                    pair = self._middle(first, stop, state)
                if stop * w < hi:
                    end, tail = self._raw(stop * w, hi, pair[0])
                    pair = end, self.join(pair[1], tail)
        if len(self.recent) >= 256:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if not self.editable:
            self.data = list(self.data)
            self.editable = True
        touched = {}
        first, last = self.n, -1
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            if self.atoms:
                self.atoms.pop(pos, None)
            block = pos // self.w
            page = block >> 2
            touched[page] = touched.get(page, 0) | (1 << (block & 3))
            if pos < first:
                first = pos
            if pos > last:
                last = pos
        if not touched:
            return

        self.halves.clear()
        if len(self.recent) > 16:
            self.recent.clear()
        else:
            for key in tuple(self.recent):
                if key[0] <= last and key[1] > first:
                    del self.recent[key]

        self.direct = (8 * len(touched) >= self.blocks and
                       2 * sum(m.bit_count() for m in touched.values()) >= self.blocks)
        if self.direct:
            self.pending = 0
            self.tree = self.dirty = None
            self.fringe = -1
            return
        tree = self.tree
        if tree is None:
            return
        if self.pending:
            self._settle(False)
        defer = self.states == 1 and len(touched) == 1 and tree[1] is not None
        for page, mask in touched.items():
            base = self.cap + 4 * page
            i = base >> 2
            if tree[i] is not None or self.dirty[page]:
                self.dirty[page] |= mask
            # The page may exist even if leaves were never materialized.
            while mask:
                leaf = base + mask.bit_length() - 1
                tree[leaf] = tree[leaf >> 1] = None
                mask ^= 1 << (leaf - base)
            if defer:
                self.pending = i
                return
            while i and tree[i] is not None:
                tree[i] = None
                i >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width, states)
