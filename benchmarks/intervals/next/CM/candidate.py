"""Use a shared cycle origin for repeated actions with ordered contributions."""


def _digit(powers, n, join):
    # n is a positive count with all set bits in one aligned byte.
    if n in powers:
        return powers[n]
    low = n & -n
    if low == n:
        half = _digit(powers, n >> 1, join)
        value = join(half, half)
    else:
        value = join(_digit(powers, n - low, join), _digit(powers, low, join))
    powers[n] = value
    return value


def _power(powers, n, join):
    # The keys are numbers of whole laps, not states within the cycle.
    if n in powers:
        return powers[n]
    shift = (n.bit_length() - 1) & ~7
    first = (n >> shift) << shift
    result = _digit(powers, first, join)
    left = n - first
    while left:
        shift = (left.bit_length() - 1) & ~7
        part = (left >> shift) << shift
        result = join(result, _digit(powers, part, join))
        left -= part
    powers[n] = result
    return result


class _Action:
    """Reachable portion of one position's deterministic state graph."""

    __slots__ = ('edges', 'routes', 'answers', 'entries', 'bridge')

    def __init__(self):
        self.edges = {}
        self.routes = {}
        self.answers = {}
        self.entries = 0
        self.bridge = None

    def discover(self, index, count, state, query, join, identity):
        # Walk only as far as requested. Stop earlier on a known route
        # or the first repeated state. Dict order records the path.
        path = {}
        edges, routes = self.edges, self.routes
        current = state
        bridge = self.bridge
        if bridge is not None and state in bridge[0]:
            bridge = None  # This start already failed the temporary origin test.
        while len(path) < count:
            path[current] = len(path)
            edge = edges.get(current)
            if edge is None:
                edge = query(index, index + 1, current)
                edges[current] = edge
                self.entries += 1
            current = edge[0]
            if current in routes:
                distance, lead, ring = routes[current]
                break
            if current in path:
                # Choose this return state as the unique origin of the ring.
                # prefix[r] represents exactly r steps from that origin.
                prefix = [(current, identity)]
                lap = edges[current][1]
                for v in list(path)[path[current] + 1:]:
                    prefix.append((v, lap))
                    lap = join(lap, edges[v][1])
                ring = prefix, {1: lap}
                self.entries += len(prefix) + 1
                distance, lead = 0, identity
                break
            if bridge is not None and current in bridge[0]:
                left, _, reach = bridge
                distance, lead, ring = left[current]
                if 0 <= count - len(path) - distance <= reach:
                    routes = left
                    break
                bridge = None
        else:
            if count < 8:
                return None
            # No return yet. Center a temporary origin on this simple path
            # so starts can slide either way while still reaching it.
            if self.bridge is not None:
                old, right, _ = self.bridge
                self.entries -= len(old) + len(right)
            vertices = list(path)
            current = vertices[count // 2]
            path = vertices[:count // 2]
            right = [(current, identity)]
            ring = right, None
            distance, lead = 0, identity
            routes = {current: (distance, lead, ring)}
            self.bridge = routes, right, count
            self.entries += 2

        # Walk backwards to summarize paths TO the origin. Reaching the
        # origin in reverse starts a new path for any incoming tail.
        for v in reversed(path):
            if v == current:
                distance, lead = 0, identity
            else:
                value = edges[v][1]
                lead = join(value, lead) if distance else value
                distance += 1
            routes[v] = distance, lead, ring
        self.entries += len(path)
        return routes[state]

    def evaluate(self, index, count, state, query, join, identity):
        route = self.routes.get(state)
        if self.bridge is not None and (route is None or count < route[0]):
            left, _, reach = self.bridge
            entry = left.get(state)
            if entry is not None and 0 <= count - entry[0] <= reach:
                route = entry
        if route is None:
            route = self.discover(index, count, state, query, join, identity)
        if route is None or count < route[0]:
            # All needed edges have already been obtained. No full path
            # to an origin lies inside this particular request.
            edges = self.edges
            end, total = edges[state]
            for _ in range(1, count):
                end, value = edges[end]
                total = join(total, value)
            return end, total

        distance, lead, (prefix, powers) = route
        if powers is None:
            # Extend the right side only on demand, by at most the length
            # of the original simple path. There is no presumed cycle.
            tail = count - distance
            while len(prefix) <= tail:
                last, value = prefix[-1]
                edge = self.edges.get(last)
                if edge is None:
                    edge = query(index, index + 1, last)
                    self.edges[last] = edge
                    self.entries += 1
                end, part = edge
                prefix.append((end, join(value, part) if len(prefix) > 1 else part))
                self.entries += 1
            if not distance:
                return prefix[tail]
            end, part = prefix[tail]
            return end, join(lead, part) if tail else lead

        laps, tail = divmod(count - distance, len(prefix))
        if not laps:
            if not distance:
                return prefix[tail]
            total = lead
        else:
            before = len(powers)
            total = _power(powers, laps, join)
            self.entries += len(powers) - before
            if distance:
                total = join(lead, total)
        end, last = prefix[tail]
        return end, join(total, last) if tail else total


class _Engine:
    __slots__ = ('view', 'query', 'join', 'identity', 'actions', 'used', 'limit')

    def __init__(self, base, items, scan, join, identity, width, states):
        self.view = base(items, scan, join, identity, width=width, states=states)
        self.query = self.view.query
        self.join = join
        self.identity = identity
        self.actions = {}
        self.used = 0
        self.limit = max(16384, 4 * states + 256)

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        action = self.actions.get(index)
        if action is None:
            action = self.actions[index] = _Action()
        if count == 1:
            answer = action.edges.get(state)
            if answer is None:
                answer = self.query(index, index + 1, state)
                action.edges[state] = answer
                action.entries += 1
                self.used += 1
        else:
            key = state, count
            answer = action.answers.get(key)
            if answer is None:
                before = action.entries
                answer = action.evaluate(index, count, state, self.query,
                                         self.join, self.identity)
                action.answers[key] = answer
                action.entries += 1
                self.used += action.entries - before
        if self.used > self.limit:
            self.actions.clear()
            self.used = 0
        return answer

    def replace(self, edits):
        self.view.replace(edits)
        if self.actions:
            for index, _ in edits:
                removed = self.actions.pop(index, None)
                if removed is not None:
                    self.used -= removed.entries

    def clear(self):
        self.view.clear()
        self.actions.clear()
        self.used = 0


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
