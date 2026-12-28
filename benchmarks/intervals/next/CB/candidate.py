"""Editable reductions with shared whole-cycle powers for repeated actions."""

_EAGER = 128  # Bound consecutive prefix/suffix aggregates for growing values.


class _Action:
    """One original position. All paths to the same cycle share its anchor."""

    __slots__ = ("item", "offset", "scan", "join", "identity", "levels",
                 "routes", "probe", "recent", "size")

    def __init__(self, engine, index):
        self.item = (engine.data[index],)
        self.offset = index
        self.scan, self.join, self.identity = engine.scan, engine.join, engine.identity
        self.levels = [{}]
        self.routes = {}
        self.probe = 32
        self.recent = {}
        self.size = 1

    def _span(self, q, level):
        """Lazy powers for short requests and paths ending before an anchor."""
        cache = self.levels[level]
        pair = cache.get(q)
        if pair is None:
            if level:
                middle, left = self._span(q, level - 1)
                end, right = self._span(middle, level - 1)
                pair = end, self.join(left, right)
            else:
                pair = self.scan(self.item, self.offset, q)
            cache[q] = pair
            self.size += 1
        return pair

    def _trace(self, start, count):
        """Spend at most one quarter of the requested span on discovery."""
        positions, path = {}, []
        q = start
        budget = count // 4
        while q not in self.routes and q not in positions:
            if len(path) == budget:
                self.probe = 2 * count
                return
            positions[q] = len(path)
            path.append(q)
            q = self._span(q, 0)[0]

        steps = self.levels[0]
        join = self.join
        if q in positions:
            # Long paths use balanced spans instead of retaining every
            # incrementally growing prefix of an opaque contribution.
            period = len(path) - positions[q]
            prefix = []
            if period <= _EAGER:
                prefix.append((q, self.identity))
                lap = steps[q][1]
                for i in range(positions[q] + 1, len(path)):
                    s = path[i]
                    prefix.append((s, lap))
                    lap = join(lap, steps[s][1])
            else:
                lap = self._walk(q, period)[1]
            cycle = q, period, prefix, [lap], {}
            self.routes[q] = cycle, 0, self.identity
            self.size += len(prefix) + 9

        # Walk backward, prepending each edge. At the anchor the distance
        # becomes zero again, even if we just processed the rest of its lap.
        cycle, distance, head = self.routes[q]
        for s in reversed(path):
            if s == q:
                distance, head = 0, self.identity
            else:
                if distance < _EAGER:
                    first = steps[s][1]
                    head = join(first, head) if distance else first
                else:
                    head = self.identity  # Resolved on demand.
                distance += 1
                self.routes[s] = cycle, distance, head
        self.size += len(path)
        return self.routes[start]

    def _laps(self, powers, memo, n):
        if n in memo:
            return memo[n]
        join = self.join
        top = n.bit_length() - 1
        while len(powers) <= top:
            powers.append(join(powers[-1], powers[-1]))
            self.size += 1
        total = powers[top]
        rest = n ^ (1 << top)
        while rest:
            bit = rest.bit_length() - 1
            total = join(total, powers[bit])
            rest ^= 1 << bit
        if len(memo) == 8:
            memo.clear()
        memo[n] = total
        return total

    def evaluate(self, state, count, states):
        if count == 1:
            return self._span(state, 0)
        route = self.routes.get(state)
        if route is None and (count >= 4 * states or count >= self.probe):
            route = self._trace(state, count)
        if route is None or count < route[1]:
            return self._walk(state, count)
        (anchor, period, prefix, powers, memo), distance, head = route
        if distance > _EAGER:
            head = self._walk(state, distance)[1]
        laps, rest = divmod(count - distance, period)
        if laps:
            value = self._laps(powers, memo, laps)
            head = self.join(head, value) if distance else value
        if not rest:
            return anchor, head
        end, tail = prefix[rest] if prefix else self._walk(anchor, rest)
        return end, self.join(head, tail) if distance or laps else tail

    def _walk(self, state, count):
        level = count.bit_length() - 1
        while len(self.levels) <= level:
            self.levels.append({})
        state, total = self._span(state, level)
        count ^= 1 << level
        while count:
            level = count.bit_length() - 1
            state, part = self._span(state, level)
            total = self.join(total, part)
            count ^= 1 << level
        return state, total


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.bottom = 1 << max(0, self.blocks - 1).bit_length()
        self.limit = max(16384, 4 * self.blocks, 128 * states)
        self.clear()

    def _reset_ranges(self):
        self.nodes = {}
        self.entries = 0
        self.answers = {}
        self.previous = None
        self.indexed = False

    def clear(self):
        self._reset_ranges()
        self.actions = {}
        self.load = 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        action = self.actions.get(index)
        if action is None:
            action = self.actions[index] = _Action(self, index)
            self.load += action.size
        key = state, count
        reply = action.recent.get(key)
        if reply is not None:
            return reply
        before = action.size
        reply = action.evaluate(state, count, self.states)
        if len(action.recent) == 64:
            action.recent.clear()
            action.size -= 64
        action.recent[key] = reply
        action.size += 1
        self.load += action.size - before
        if self.load > self.limit:
            self.actions.clear()
            self.load = 0
        return reply

    def _raw(self, a, b, q):
        return self.scan(tuple(self.data[a:b]), a, q)

    def _block(self, slot, first, length, q):
        cache = self.nodes.get(slot)
        if cache is not None:
            if self.states == 1:
                return cache
            answer = cache.get(q)
            if answer is not None:
                return answer
        if length == 1:
            a = first * self.width
            answer = self._raw(a, a + self.width, q)
        else:
            half = length >> 1
            answer = self._block(2 * slot, first, half, q)
            if first + half < self.blocks:
                end, right = self._block(2 * slot + 1, first + half, half, answer[0])
                answer = end, self.join(answer[1], right)
        if self.states == 1:
            self.nodes[slot] = answer
        elif cache is None:
            self.nodes[slot] = {q: answer}
        else:
            cache[q] = answer
        self.entries += 1
        return answer

    def _range(self, lo, hi, state):
        if not lo and hi == self.n:
            return self._block(1, 0, self.bottom, state)
        w = self.width
        left = (lo + w - 1) // w
        stop = hi // w
        pair = self._raw(lo, left * w, state) if lo < left * w else None
        while left < stop:
            length = left & -left
            if not length or length > stop - left:
                length = 1 << ((stop - left).bit_length() - 1)
            slot = (self.bottom + left) // length
            new = self._block(slot, left, length, state if pair is None else pair[0])
            pair = new if pair is None else (new[0], self.join(pair[1], new[1]))
            left += length
        if stop * w < hi:
            end, value = self._raw(stop * w, hi, pair[0])
            pair = end, self.join(pair[1], value)
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if hi - lo < 2 * self.width:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        answer = self.answers.get(key)
        if answer is not None:
            return answer
        if not self.indexed:
            prior = self.previous
            self.previous = lo, hi
            self.indexed = prior is not None and lo < prior[1] and prior[0] < hi
        if self.indexed:
            answer = self._range(lo, hi, state)
            if self.entries > self.limit:
                self._reset_ranges()
        else:
            answer = self._raw(lo, hi, state)
        if len(self.answers) == 64:
            self.answers.clear()
        self.answers[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            dirty.add(pos // self.width)
            if self.actions:
                action = self.actions.pop(pos, None)
                if action is not None:
                    self.load -= action.size
        if not dirty:
            return
        if 2 * len(dirty) >= self.blocks:
            self._reset_ranges()
        else:
            self.answers.clear()
            for block in dirty:
                slot = self.bottom + block
                while slot in self.nodes:
                    removed = self.nodes.pop(slot)
                    self.entries -= 1 if self.states == 1 else len(removed)
                    slot >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
