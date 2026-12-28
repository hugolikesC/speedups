"""Ordered interval reductions and shared cycles for repeated actions."""


class _Cycle:
    __slots__ = ("prefix", "powers", "quotients")

    def __init__(self, path, first, links, join, identity):
        # prefix[r] includes exactly r steps from the chosen anchor.
        anchor = path[first]
        prefix = [(anchor, identity)]
        pair = links[anchor]
        for i in range(first + 1, len(path)):
            prefix.append(pair)
            end, value = links[path[i]]
            pair = end, join(pair[1], value)
        self.prefix = prefix
        self.powers = [pair[1]]
        self.quotients = {}

    def copies(self, n, join):
        """Fold n positive copies of this cycle in the same orientation."""
        memo = self.quotients
        if n in memo:
            return memo[n]
        powers = self.powers
        top = n.bit_length() - 1
        while len(powers) <= top:
            powers.append(join(powers[-1], powers[-1]))
        result = powers[top]
        remaining = n - (1 << top)
        while remaining:
            i = remaining.bit_length() - 1
            result = join(result, powers[i])
            remaining -= 1 << i
        if len(memo) == 16:
            memo.clear()
        memo[n] = result
        return result


class _Action:
    __slots__ = ("index", "piece", "links", "routes", "recent", "partial")

    def __init__(self, index, item):
        self.index = index
        self.piece = (item,)
        self.links = {}
        self.routes = {}
        self.recent = {}
        self.partial = None

    def edge(self, state, scan):
        pair = self.links.get(state)
        if pair is None:
            pair = scan(self.piece, self.index, state)
            self.links[state] = pair
        return pair

    def walk(self, state, count, scan, join):
        state, value = self.edge(state, scan)
        for _ in range(1, count):
            state, part = self.edge(state, scan)
            value = join(value, part)
        return state, value

    def discover(self, state, count, scan, join, identity):
        """Stop at the request end, an indexed path, or the first cycle."""
        path, seen = [], {}
        routes = self.routes
        while state not in routes and state not in seen:
            seen[state] = len(path)
            path.append(state)
            state = self.edge(state, scan)[0]
            if len(path) == count:
                return

        if state in seen:
            first = seen[state]
            loop = _Cycle(path, first, self.links, join, identity)
            routes[state] = (0, identity, loop)
            # Other rotations only need a route if a future walk uses one.
            del path[first:]
        distance, head, loop = routes[state]
        for start in reversed(path):
            weight = self.links[start][1]
            head = join(weight, head) if distance else weight
            distance += 1
            routes[start] = distance, head, loop

    def evaluate(self, state, count, scan, join, identity):
        if count == 1:
            return self.edge(state, scan)
        key = state, count
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        route = self.routes.get(state)
        prior = self.partial
        extend = (route is None and prior is not None and prior[0] == state
                  and prior[1] < count)
        if extend:
            count -= prior[1]
            state = prior[2][0]
            route = self.routes.get(state)
        if route is None and count > 8:
            self.discover(state, count, scan, join, identity)
            route = self.routes.get(state)
        if route is None or count < route[0]:
            answer = self.walk(state, count, scan, join)
        else:
            distance, head, loop = route
            turns, tail = divmod(count - distance, len(loop.prefix))
            end, value = loop.prefix[tail]
            if turns:
                whole = loop.copies(turns, join)
                value = join(whole, value) if tail else whole
            if distance:
                value = join(head, value) if count > distance else head
            answer = end, value
        if extend:
            answer = answer[0], join(prior[2][1], answer[1])
        if route is None or extend:
            self.partial = key[0], key[1], answer
        if len(self.recent) == 32:
            self.recent.clear()
        self.recent[key] = answer
        return answer


class _Engine:
    __slots__ = ("data", "scan", "join", "identity", "width", "blocks",
                 "stateful", "capacity", "tree", "credit", "ranges", "actions")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.blocks = (len(items) + width - 1) // width
        self.capacity = 1 << max(0, self.blocks - 1).bit_length()
        self.stateful = states != 1
        self.clear()

    def clear(self):
        self.tree = None
        self.credit = 0
        self.ranges = {}
        self.actions = {}

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        action = self.actions.get(index)
        if action is None:
            if len(self.actions) == 128:
                self.actions.clear()
            action = self.actions[index] = _Action(index, self.data[index])
        return action.evaluate(state, count, self.scan, self.join, self.identity)

    def _scan(self, lo, hi, state):
        piece = self.data[lo:hi]
        return self.scan(tuple(piece), lo, state)

    def _node(self, i):
        tree = self.tree
        pair = tree[i]
        if pair is None:
            if i >= self.capacity:
                start = (i - self.capacity) * self.width
                pair = self._scan(start, start + self.width, 0)
            else:
                left = self._node(2 * i)
                right = self._node(2 * i + 1)
                pair = 0, self.join(left[1], right[1])
            tree[i] = pair
        return pair

    def _range(self, lo, hi):
        # Only stateless ranges reach this two-ended decomposition.
        width = self.width
        a = (lo + width - 1) // width
        b = self.blocks if hi == len(self.data) else hi // width
        left = self._scan(lo, a * width, 0) if lo < a * width else None
        right = self._scan(b * width, hi, 0) if hi > b * width else None
        a += self.capacity
        b += self.capacity
        while a < b:
            if a & 1:
                item = self._node(a)
                left = item if left is None else (0, self.join(left[1], item[1]))
                a += 1
            if b & 1:
                b -= 1
                item = self._node(b)
                right = item if right is None else (0, self.join(item[1], right[1]))
            a >>= 1
            b >>= 1
        if left is None:
            return right
        if right is None:
            return left
        return 0, self.join(left[1], right[1])

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        key = lo, hi, state
        answer = self.ranges.get(key)
        if answer is not None:
            return answer

        if self.stateful or length < 2 * self.width or self.blocks < 4:
            answer = self._scan(lo, hi, state)
        else:
            if self.tree is None:
                self.credit += length
                if self.credit > len(self.data):
                    self.tree = [None] * (2 * self.capacity)
            answer = (self._range(lo, hi) if self.tree is not None
                      else self._scan(lo, hi, state))
        if len(self.ranges) == 64:
            self.ranges.clear()
        self.ranges[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            dirty.add(pos // self.width)
            self.actions.pop(pos, None)
        if not dirty:
            return
        self.ranges.clear()
        if 3 * len(dirty) >= self.blocks:
            self.credit = 0
            self.tree = None
        elif self.tree is not None:
            tree = self.tree
            for block in dirty:
                i = self.capacity + block
                while i and tree[i] is not None:
                    tree[i] = None
                    i >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Construct an evaluator for valid calls under the Interval contract."""
    return _Engine(items, scan, join, identity, width, states)
