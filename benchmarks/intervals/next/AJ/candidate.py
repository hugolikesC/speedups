"""Share finite-state orbits and ordered cycle products across requests."""


class _Cycle:
    __slots__ = ("prefix", "small", "parts")

    def __init__(self, prefix, product):
        self.prefix = prefix
        self.small = {1: product}
        self.parts = {}

    def power(self, n, join):
        """Product for n complete trips, with reusable groups of count bits."""
        if n in self.small:
            return self.small[n]
        if n in self.parts:
            return self.parts[n]

        high = n.bit_length() - 1
        low = (n & -n).bit_length() - 1
        if low == high:
            half = self.power(n >> 1, join)
            value = join(half, half)
        else:
            # Split the smallest aligned binary interval of bit positions
            # containing both extremes. Both subcounts are strictly positive.
            half_width = 1 << ((high ^ low).bit_length() - 1)
            boundary = high & -half_width
            left = (n >> boundary) << boundary
            value = join(self.power(left, join), self.power(n - left, join))
        if high // 4 == low // 4:
            self.small[n] = value
        else:
            if len(self.parts) == 512:
                self.parts.clear()
            self.parts[n] = value
        return value


class _Action:
    """Keys refer to states or lengths for a single absolute item position."""

    __slots__ = ("steps", "routes", "answers", "pending", "limit", "used")

    def __init__(self, states):
        self.steps = {}
        self.routes = {}
        self.answers = {}
        self.pending = {}
        self.limit = states
        self.used = 0

    def link(self, start, count, index, query, join, identity):
        # Resume an unfinished walk when possible. Bound their combined
        # lengths by the number of possible states for this position.
        partial = self.pending.get(start)
        if partial is not None:
            path, seen, replies = partial
            if count <= len(path):
                return replies[count - 1]
            self.used -= len(path)
            del self.pending[start]
            state = replies[-1][0]
        else:
            path, seen, replies = [], {}, []
            state = start
        while len(path) < count and state not in self.routes and state not in seen:
            seen[state] = len(path)
            path.append(state)
            step = self.steps.get(state)
            if step is None:
                step = self.steps[state] = query(index, index + 1, state)
            state = step[0]

        # A previously linked path may still end beyond this request.
        if state in self.routes and count - len(path) < self.routes[state][0]:
            while len(path) < count:
                path.append(state)
                state = self.steps[state][0]

        if len(path) == count and (state not in seen or state in self.routes):
            for s in path[len(replies):]:
                after, value = self.steps[s]
                if replies:
                    value = join(replies[-1][1], value)
                replies.append((after, value))
            if self.used + count > self.limit:
                self.pending.clear()
                self.used = 0
            self.used += count
            self.pending[start] = path, seen, replies
            return replies[-1]

        if state not in self.routes:
            # The first repeated state is the common cycle anchor.
            # Older unfinished walks can straddle this new anchor.
            self.pending.clear()
            self.used = 0
            prefix = [(state, identity)]
            product = self.steps[state][1]
            for s in path[seen[state] + 1:]:
                prefix.append((s, product))
                product = join(product, self.steps[s][1])
            self.routes[state] = 0, identity, _Cycle(prefix, product)

        # Every other point on this cycle reaches the same anchor by
        # consuming its suffix. Incoming branches use the same rule.
        for s in reversed(path):
            if s not in self.routes:
                after, edge = self.steps[s]
                distance, tail, cycle = self.routes[after]
                head = join(edge, tail) if distance else edge
                self.routes[s] = distance + 1, head, cycle
        return None

    def evaluate(self, state, count, index, query, join, identity):
        route = self.routes.get(state)
        if route is None or count < route[0]:
            short = self.link(state, count, index, query, join, identity)
            if short is not None:
                return short
            route = self.routes[state]

        distance, head, cycle = route
        cycles, extra = divmod(count - distance, len(cycle.prefix))
        end, tail = cycle.prefix[extra]
        if cycles:
            whole = cycle.power(cycles, join)
            total = join(head, whole) if distance else whole
            return end, join(total, tail) if extra else total
        if not distance:
            return end, tail
        return end, join(head, tail) if extra else head


class _Engine:
    __slots__ = ("_base", "query", "_join", "_identity", "_active", "_capacity", "_states")

    def __init__(self, source, join, identity, states):
        self._base = source
        self.query = source.query
        self._join = join
        self._identity = identity
        self._active = {}
        self._states = states
        self._capacity = max(1, min(256, 8192 // states))

    def repeat(self, index, count, state=0):
        if not count:
            return state, self._identity
        action = self._active.get(index)
        if action is None:
            if len(self._active) >= self._capacity:
                self._active.clear()
            action = self._active[index] = _Action(self._states)

        if count == 1:
            pair = action.steps.get(state)
            if pair is None:
                pair = action.steps[state] = self.query(index, index + 1, state)
            return pair
        key = state, count
        answer = action.answers.get(key)
        if answer is None:
            # Keep active prefixes when another short start could evict
            # them all. The base can share its binary spans across starts.
            if (count < self._states < action.used + count
                    and state not in action.pending and state not in action.routes):
                answer = self._base.repeat(index, count, state)
            else:
                answer = action.evaluate(state, count, index, self.query,
                                         self._join, self._identity)
            if len(action.answers) == 256:
                action.answers.clear()
            action.answers[key] = answer
        return answer

    def replace(self, edits):
        self._base.replace(edits)
        if self._active:
            for index, _ in edits:
                self._active.pop(index, None)

    def clear(self):
        self._active.clear()
        self._base.clear()


def make(base, items, scan, join, identity, *, width=128, states=1):
    source = base(items, scan, join, identity, width=width, states=states)
    return _Engine(source, join, identity, states)
