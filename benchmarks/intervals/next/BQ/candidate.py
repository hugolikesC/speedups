"""Editable ordered intervals and lazy cycle summaries for repeated items."""


class _Cycle:
    __slots__ = ("prefix", "squares", "totals")

    def __init__(self, prefix, lap):
        self.prefix = prefix
        self.squares = [lap]
        self.totals = {}

    def laps(self, count, join):
        # All starts on this component share the same orientation at the anchor.
        squares = self.squares
        if count == 1:
            return squares[0]
        totals = self.totals
        if count in totals:
            return totals[count]
        level = count.bit_length() - 1
        while len(squares) <= level:
            last = squares[-1]
            squares.append(join(last, last))
        value = squares[level]
        left = count - (1 << level)
        while left:
            level = left.bit_length() - 1
            value = join(value, squares[level])
            left -= 1 << level
        if len(totals) >= 32:
            totals.clear()
        totals[count] = value
        return value


class _Action:
    """A lazy functional graph for a single absolute position."""

    __slots__ = ("index", "piece", "scan", "join", "identity", "states",
                 "routes", "lifts", "answers")

    def __init__(self, engine, index):
        self.index = index
        self.piece = (engine.items[index],)
        self.scan = engine.scan
        self.join = engine.join
        self.identity = engine.identity
        self.states = engine.states
        self.routes = {}
        self.lifts = [{}]
        self.answers = {}

    def _lift(self, state, level):
        # Short requests need not pay for a complete orbit.
        lifts = self.lifts
        while len(lifts) <= level:
            lifts.append({})
        row = lifts[level]
        pair = row.get(state)
        if pair is None:
            if level == 0:
                pair = self.scan(self.piece, self.index, state)
            else:
                mid, left = self._lift(state, level - 1)
                end, right = self._lift(mid, level - 1)
                pair = end, self.join(left, right)
            row[state] = pair
        return pair

    def _discover(self, start):
        # Stop at a known path or at the first repeated state in this walk.
        routes, edges, join = self.routes, self.lifts[0], self.join
        path, positions = [], {}
        s = start
        while s not in routes and s not in positions:
            positions[s] = len(path)
            path.append(s)
            if s not in edges:
                edges[s] = self.scan(self.piece, self.index, s)
            s = edges[s][0]

        if s not in routes:
            # Make s the anchor. Prefix r stops r steps along the oriented lap.
            prefix = [(s, self.identity)]
            lap = edges[s][1]
            cut = positions[s]
            for v in path[cut + 1:]:
                prefix.append((v, lap))
                lap = join(lap, edges[v][1])
            routes[s] = (0, self.identity, _Cycle(prefix, lap))
            # Leave the other cycle starts unplanned. A later walk from one
            # of them can follow the saved edges to this anchor without scans.
            del path[cut:]

        distance, suffix, cycle = routes[s]
        for v in reversed(path):
            edge = edges[v][1]
            suffix = join(edge, suffix) if distance else edge
            distance += 1
            routes[v] = distance, suffix, cycle
        return routes[start]

    def evaluate(self, state, count):
        route = self.routes.get(state)
        if route is None and count >= self.states:
            route = self._discover(state)
        if route is None or count < route[0]:
            level = count.bit_length() - 1
            pair = self._lift(state, level)
            left = count - (1 << level)
            while left:
                level = left.bit_length() - 1
                end, part = self._lift(pair[0], level)
                pair = end, self.join(pair[1], part)
                left -= 1 << level
            return pair

        distance, before, cycle = route
        turns, rem = divmod(count - distance, len(cycle.prefix))
        end, tail = cycle.prefix[rem]
        if not turns:
            if not distance:
                return end, tail
            return end, self.join(before, tail) if rem else before
        value = cycle.laps(turns, self.join)
        if distance:
            value = self.join(before, value)
        if rem:
            value = self.join(value, tail)
        return end, value


class _Engine:
    __slots__ = ("items", "scan", "join", "identity", "states", "width",
                 "leaves", "capacity", "actions", "ranges", "tree")

    def __init__(self, items, scan, join, identity, width, states):
        self.items, self.scan, self.join = items, scan, join
        self.identity, self.states, self.width = identity, states, width
        blocks = (len(items) + width - 1) // width
        self.leaves = 1 << max(0, blocks - 1).bit_length()
        self.capacity = max(1, min(256, 65536 // states))
        self.clear()

    def clear(self):
        self.actions = {}
        self.ranges = {}
        self.tree = None

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        actions = self.actions
        action = actions.get(index)
        if action is None:
            if len(actions) >= self.capacity:
                del actions[next(iter(actions))]
            action = actions[index] = _Action(self, index)
        if count == 1:
            steps = action.lifts[0]
            pair = steps.get(state)
            if pair is None:
                pair = steps[state] = self.scan(action.piece, index, state)
            return pair
        key = state, count
        answers = action.answers
        result = answers.get(key)
        if result is None:
            result = action.evaluate(state, count)
            if len(answers) >= 512:
                answers.clear()
            answers[key] = result
        return result

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.items[lo:hi]), lo, state)

    def _cover(self, node, begin, size, lo, hi, state):
        # Aligned nodes can be clipped only at the physical right edge.
        full = lo == begin and (hi == begin + size or hi == len(self.items))
        if full:
            key = node if self.states == 1 else (node, state)
            hit = self.tree.get(key)
            if hit is not None:
                return hit
        if size == self.width or (not full and hi - lo <= self.width):
            pair = self._raw(lo, hi, state)
        else:
            half = size // 2
            mid = begin + half
            if hi <= mid:
                pair = self._cover(2 * node, begin, half, lo, hi, state)
            elif lo >= mid:
                pair = self._cover(2 * node + 1, mid, half, lo, hi, state)
            else:
                t, a = self._cover(2 * node, begin, half, lo, mid, state)
                u, b = self._cover(2 * node + 1, mid, half, mid, hi, t)
                pair = u, self.join(a, b)
        if full:
            self.tree[key] = pair
        return pair

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if length < 2 * self.width and length != len(self.items):
            return self._raw(lo, hi, state)
        key = lo, hi, state
        cached = self.ranges.get(key)
        if cached is not None:
            return cached
        if self.tree is None or length <= self.width:
            self.tree = {}
            pair = self._raw(lo, hi, state)
        else:
            pair = self._cover(1, 0, self.leaves * self.width, lo, hi, state)
            if len(self.tree) > max(16384, 2 * self.leaves):
                self.tree = {}
        if len(self.ranges) >= 256:
            self.ranges.clear()
        self.ranges[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        self.ranges.clear()
        if self.states > 1 or len(edits) * 2 >= self.leaves:
            self.tree = None
        tree, actions, items = self.tree, self.actions, self.items
        for pos, value in edits:
            items[pos] = value
            if actions:
                actions.pop(pos, None)
            if tree:
                node = self.leaves + pos // self.width
                while tree.pop(node, None) is not None:
                    node //= 2


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
