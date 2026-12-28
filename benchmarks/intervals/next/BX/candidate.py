"""Demand-driven interval partitions and per-position repetition ladders."""


class _Powers:
    __slots__ = ("position", "piece", "ladders", "recent", "entries", "routes")

    def __init__(self, position, value):
        self.position = position
        self.piece = (value,)
        self.ladders = {}
        self.recent = {}
        self.entries = 0
        self.routes = {}

    def grow(self, state, level, scan, join):
        # Rung j represents 2**j visits from the same starting state.
        ladders = self.ladders
        line = ladders.get(state)
        if line is None:
            line = ladders[state] = [scan(self.piece, self.position, state)]
            self.entries += 1
        while len(line) <= level:
            k = len(line) - 1
            middle, left = line[k]
            other = ladders.get(middle)
            if other is None or len(other) <= k:
                other = self.grow(middle, k, scan, join)
            end, right = other[k]
            line.append((end, join(left, right)))
            self.entries += 1
        return line

    def walk(self, state, count, scan, join):
        result = None
        while count:
            level = count.bit_length() - 1
            line = self.ladders.get(state)
            if line is None or len(line) <= level:
                line = self.grow(state, level, scan, join)
            part = line[level]
            state = part[0]
            result = part if result is None else (state, join(result[1], part[1]))
            count ^= 1 << level
        return result

    def orbit(self, state, count, scan, join):
        # For large counts, give all rotations of a cycle one common anchor.
        # A route stores the forward distance to that anchor, the cycle
        # length and a shared list of powers of its ordered contribution.
        routes = self.routes
        if state not in routes:
            path = {}
            s = state
            while s not in routes and s not in path:
                path[s] = len(path)
                line = self.ladders.get(s)
                if line is None:
                    line = self.grow(s, 0, scan, join)
                s = line[0][0]
            if s in path:
                pivot = path[s]
                period, powers = len(path) - pivot, []
            else:
                extra, period, powers = routes[s]
                pivot = len(path) + extra
            for s, pos in path.items():
                dist = pivot - pos if pos <= pivot else len(path) - pos
                routes[s] = dist, period, powers

        dist, period, powers = routes[state]
        rounds, tail = divmod(count - dist, period)
        result = self.walk(state, dist, scan, join) if dist else None
        anchor = result[0] if dist else state
        if not powers:
            powers.append(self.walk(anchor, period, scan, join))
            self.entries += 1
        while len(powers) < rounds.bit_length():
            value = powers[-1][1]
            powers.append((anchor, join(value, value)))
            self.entries += 1
        while rounds:
            level = rounds.bit_length() - 1
            part = powers[level]
            result = part if result is None else (anchor, join(result[1], part[1]))
            rounds ^= 1 << level
        if tail:
            end, value = self.walk(anchor, tail, scan, join)
            result = end, join(result[1], value)
        return result


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.single = states == 1
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << max(0, self.blocks - 1).bit_length()
        self.range_limit = max(4096, 4 * self.blocks)
        self.orbit_threshold = max(64, 8 * states)
        self.power_limit = max(8192, 126 * states)
        self.clear()

    def clear(self):
        self.nodes = {}
        self.states_cached = 0
        self.recent = {}
        self.older = {}
        self.front = self.reply = None
        self.areas = set()
        self.atoms = {}
        self.power_count = 0

    def _raw(self, lo, hi, state):
        data = self.data
        piece = data if lo == 0 and hi >= self.n else data[lo:hi]
        return self.scan(tuple(piece), lo, state)

    def _node(self, key, lo, span, state):
        # None = untouched, False = changed path, otherwise a pair or state map.
        nodes = self.nodes
        slot = nodes.get(key)
        if slot is not None and slot is not False:
            if self.single:
                return slot
            result = slot.get(state)
            if result is not None:
                return result

        child = key << 1
        if span == self.width or (slot is not False and
                                  child not in nodes and child + 1 not in nodes):
            # A cold subtree can be one scan, even if it contains many blocks.
            result = self._raw(lo, lo + span, state)
        else:
            half = span >> 1
            result = self._node(child, lo, half, state)
            if lo + half < self.n:
                end, right = self._node(child + 1, lo + half, half, result[0])
                result = end, self.join(result[1], right)

        if self.single:
            nodes[key] = result
        else:
            if slot is None or slot is False:
                slot = nodes[key] = {}
            slot[state] = result
            self.states_cached += 1
        return result

    def _cover(self, lo, hi, state):
        w = self.width
        first = (lo + w - 1) // w
        stop = hi // w
        pair = None
        if first * w > lo:
            pair = self._raw(lo, first * w, state)
            state = pair[0]
        nodes, base, single, join = self.nodes, self.base, self.single, self.join
        while first < stop:
            span = first & -first
            left = stop - first
            if not span or span > left:
                span = 1 << (left.bit_length() - 1)
            key = (base + first) >> (span.bit_length() - 1)
            part = nodes.get(key) if single else None
            if part is None or part is False:
                part = self._node(key, first * w, span * w, state)
            state = part[0]
            pair = part if pair is None else (state, join(pair[1], part[1]))
            first += span
        if stop * w < hi:
            end, right = self._raw(stop * w, hi, state)
            pair = end, join(pair[1], right)
        return pair

    def _miss(self, lo, hi, state):
        front = self.front
        if front is not None:
            a, b, q = front
            if a == lo and q == state and b < hi <= b + self.width:
                end, part = self._raw(b, hi, self.reply[0])
                return end, self.join(self.reply[1], part)
            if b == hi and lo < a <= lo + self.width:
                end, part = self._raw(lo, a, state)
                if end == q:
                    return self.reply[0], self.join(part, self.reply[1])
                # This prefix changes the state entering the cached interval.
                end, rest = self._raw(a, hi, end)
                return end, self.join(part, rest)
        length = hi - lo
        if length < 2 * self.width:
            return self._raw(lo, hi, state)
        if front is None or a >= hi or b <= lo:
            # Any two requests in one bucket overlap. A working set can
            # return to a bucket after arbitrarily many unrelated requests.
            scale = length.bit_length() - 1
            area = (lo >> scale, scale)
            if area not in self.areas:
                self.areas.add(area)
                return self._raw(lo, hi, state)
        return self._cover(lo, hi, state)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if lo == 0 and hi == self.n:
            result = self._node(1, 0, self.base * self.width, state)
        else:
            key = lo, hi, state
            result = self.recent.get(key)
            if result is not None:
                return result
            result = self.older.get(key)
            if result is None:
                result = self._miss(lo, hi, state)
            self.front = key
            self.reply = result
            if len(self.recent) >= 128:
                self.older, self.recent = self.recent, {}
            self.recent[key] = result
        if self.states_cached > self.range_limit:
            self.nodes = {}
            self.states_cached = 0
        return result

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            atom = self.atoms[index] = _Powers(index, self.data[index])
        key = state, count
        cached = atom.recent.get(key)
        if cached is not None:
            return cached

        before = atom.entries
        if count >= self.orbit_threshold and not self.single:
            result = atom.orbit(state, count, self.scan, self.join)
        else:
            result = atom.walk(state, count, self.scan, self.join)
        if len(atom.recent) == 32:
            atom.recent.clear()
        atom.recent[key] = result
        self.power_count += atom.entries - before
        while self.power_count > self.power_limit:
            # Reclaim old ladders without dropping the current position.
            victim = next(iter(self.atoms))
            old = self.atoms.pop(victim)
            if victim == index:
                self.atoms[index] = atom
            else:
                self.power_count -= old.entries
        return result

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        atoms = self.atoms
        dirty = set()
        width = self.width
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            dirty.add(i // width)
            if atoms:
                atom = atoms.pop(i, None)
                if atom is not None:
                    self.power_count -= atom.entries
        if not dirty:
            return
        self.recent.clear()
        self.older.clear()
        if self.front is not None:
            a, b, _ = self.front
            if max(dirty) < a // width or min(dirty) > (b - 1) // width:
                self.recent[self.front] = self.reply
            else:
                self.front = self.reply = None
        nodes = self.nodes
        if len(dirty) > 1 and 3 * len(dirty) >= self.blocks:
            self.nodes = {}
            self.states_cached = 0
            self.areas.clear()
            return
        if not nodes:
            return
        for block in dirty:
            key = self.base + block
            while key:
                old = nodes.get(key)
                if old is False:
                    break
                if not self.single and old is not None:
                    self.states_cached -= len(old)
                nodes[key] = False
                key >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
