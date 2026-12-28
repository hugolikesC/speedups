"""Ordered views of pure discrete processes. Run this file for the comparison."""

from collections import Counter, OrderedDict


class Direct:
    """A fresh forward sweep per nonempty view, sharing work within that view."""

    def __init__(self, start, step):
        self.start, self.step = start, step
        self.cost = Counter()

    def _advance(self, key, state, left, right):
        self.cost["spans"] += 1
        self.cost["steps"] += right - left
        for i in range(left, right):
            state = self.step(key, i, state)
        return state

    def sample(self, key, points):
        """Return a tuple of states and expose just this call's work in cost."""
        self.cost.clear()
        return self._sample(key, points)

    def _sample(self, key, points):
        if not points:
            return ()
        self.cost["starts"] += 1
        self.cost["emitted"] += len(points)
        pos, state = 0, self.start(key)
        result = []
        for t in points:
            state = self._advance(key, state, pos, t)
            result.append(state)
            pos = t
        return tuple(result)


class Exact(Direct):
    """Whole-view LRU, budgeted by number of state references in replies."""

    def __init__(self, start, step, budget):
        super().__init__(start, step)
        self.budget, self.used = budget, 0
        self.memo = OrderedDict()

    def _sample(self, key, points):
        if not points or len(points) > self.budget:
            return super()._sample(key, points)
        request = key, points
        c = self.cost
        c["probes"] += 1
        c["key_points"] += len(points)
        hit = self.memo.get(request)
        if hit is not None:
            self.memo.move_to_end(request)
            c["hits"] += 1
            return hit
        result = super()._sample(key, points)
        while self.used + len(points) > self.budget:
            self.used -= len(self.memo.popitem(last=False)[1])
            c["evictions"] += 1
        self.memo[request] = result
        self.used += len(points)
        c["installs"] += 1
        return result


class _Line:
    __slots__ = ("key", "grid", "shift", "high", "tip", "last", "cursor")

    def __init__(self, key, initial):
        self.key, self.grid = key, [initial]
        self.shift = self.high = self.last = 0
        self.tip = self.cursor = initial


class Shared(Direct):
    """A thinning grid, high-water state and last answer per admitted key."""

    def __init__(self, start, step, lanes=4, slots=32):
        super().__init__(start, step)
        if lanes < 1 or slots < 2 or slots & (slots - 1):
            raise ValueError("positive lanes and power-of-two slots >= 2 required")
        self.bits = slots.bit_length() - 1
        self.rows = [None] * lanes
        self.pending = [None] * lanes

    def _sample(self, key, points):
        if not points:
            return ()
        c = self.cost
        lane = key % len(self.rows)
        row = self.rows[lane]
        c["probes"] += 1
        if row is None or row.key != key:
            if self.pending[lane] != key:
                self.pending[lane] = key
                c["declines"] += 1
                return super()._sample(key, points)
            if row is not None:
                c["evictions"] += 1
                c["released"] += len(row.grid)
            c["installs"] += 1
            c["starts"] += 1
            row = self.rows[lane] = _Line(key, self.start(key))
            self.pending[lane] = None

        c["emitted"] += len(points)
        result = []
        pos, state = row.last, row.cursor
        for t in points:
            if t > row.high:
                # Drop obsolete checkpoints, but never lose the exact frontier.
                shift = max(0, t.bit_length() - self.bits)
                if shift > row.shift:
                    old_size = len(row.grid)
                    factor = 1 << (shift - row.shift)
                    row.grid = row.grid[::factor]
                    row.shift = shift
                    c["thins"] += 1
                    c["copied"] += len(row.grid)
                    c["released"] += old_size
                pos, state = row.high, row.tip
                while (edge := len(row.grid) << shift) <= t:
                    state = self._advance(key, state, pos, edge)
                    row.grid.append(state)
                    pos = edge
                    c["appends"] += 1
                state = self._advance(key, state, pos, t)
                row.high, row.tip = t, state
                c["extensions"] += 1
            elif t == row.high:
                state = row.tip
                c["tip_hits"] += 1
            else:
                index = t >> row.shift
                edge = index << row.shift
                if not edge <= pos <= t:
                    pos, state = edge, row.grid[index]
                    c["reads"] += 1
                else:
                    c["cursor_uses"] += 1
                state = self._advance(key, state, pos, t)
            pos = t
            result.append(state)
        row.last, row.cursor = pos, state
        return tuple(result)


# Three independent processes. Each integer key determines a small fixed input.
def rest(key):
    return key, 0


def motion(key, tick, state):
    position, velocity = state
    target = 300 if (tick + key) % 37 < 13 else -200
    velocity += (target - position - 3 * velocity) // 8
    return position + velocity, velocity


def beginning(key):
    return False, False, 1


def fields(key, offset, state):
    quoted, escaped, count = state
    text = r'a,"b,c",d,"escaped\" quote",e,'
    char = text[(key + offset) % len(text)]
    if escaped:
        return quoted, False, count
    if char == "\\":
        return quoted, True, count
    if char == '"':
        return not quoted, False, count
    return quoted, False, count + int(char == "," and not quoted)


def queue(key, tick, state):
    waiting, completed = state
    waiting += (3, 1, 0, 5, 2)[(tick + key) % 5]
    served = min(waiting, (2, 4, 1)[tick % 3])
    return waiting - served, completed + served


def cases():
    views = []
    for user in range(48):
        size = 1 + user % 8
        end = 65 + (53 * user) % 157
        points = tuple(j * end // size for j in range(1, size + 1))
        views.extend((key, points) for key in range(4))
    yield "motion", rest, motion, views
    windows = []
    for user in range(64):
        first = (201 + 73 * user) % 503
        offsets = tuple(range(first, first + 1 + user % 12))
        windows.extend((key, offsets) for key in range(2))
    yield "fields", beginning, fields, windows
    reports = [(k, tuple(range(7, 7 * weeks + 1, 7)))
               for weeks in range(1, 19) for k in range(3) for _ in range(2)]
    yield "queue", rest, queue, reports

    yield "dense", rest, motion, [(0, tuple(range(n))) for n in range(1, 33)]
    yield "one-off", rest, queue, [(key, (1, 15, 63)) for key in range(48)]
    yield "conflict", rest, queue, [(key, (1, 15, 63)) for key in (0, 4)] * 24
    short = (0, tuple(range(1, 17)))
    yield "outlier", rest, motion, [short, short, (0, (1024,))] + [short] * 24
    yield "repeat", rest, motion, [(0, tuple(range(1, 129)))] * 16


def main():
    for name, start, step, requests in cases():
        print(name, len(requests), "views,", sum(len(p) for _, p in requests), "outputs")
        methods = (Direct(start, step), Exact(start, step, 4 * 34), Shared(start, step))
        for method in methods:
            replies, total, peak = [], Counter(), 0
            for key, points in requests:
                replies.append(method.sample(key, points))
                total.update(method.cost)
                # Observe retained state references only between calls.
                if isinstance(method, Shared):
                    live = sum(len(r.grid) + 2 for r in method.rows if r is not None)
                    peak = max(peak, live)
                elif isinstance(method, Exact):
                    peak = max(peak, method.used)
            if method is methods[0]:
                expected = replies
            elif replies != expected:
                raise AssertionError((name, type(method).__name__))
            print(" ", type(method).__name__, "peak refs", peak, dict(total))


if __name__ == "__main__":
    main()
