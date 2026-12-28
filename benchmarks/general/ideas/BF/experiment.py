"""Editable ordered actions with exact, position-relative replay summaries."""

from dataclasses import dataclass
from itertools import chain


@dataclass
class Counts:
    leaves: int = 0
    branches: int = 0
    slots: int = 0
    temporary: int = 0
    edge: int = 0
    joins: int = 0
    probes: int = 0
    comparisons: int = 0
    hits: int = 0
    skipped: int = 0
    saves: int = 0
    calls: int = 0
    logged: int = 0
    links: int = 0
    rebases: int = 0
    trace_visits: int = 0
    writes: int = 0
    bypasses: int = 0
    walks: int = 0


def _scan(actions, state, step, base, out):
    for i, action in enumerate(actions, base):
        state, events = step(state, action)
        for event in events:
            out.append((i, event))
    return state


def direct(actions, state, step):
    """Straight scan over the current list, returning the complete result."""
    out = []
    state = _scan(actions, state, step, 0, out)
    return state, out


class _Node:
    __slots__ = "n", "h", "block", "l", "r", "memo"

    def __init__(self, meter, block=None, l=None, r=None):
        self.l, self.r, self.block, self.memo = l, r, block, None
        if block is not None:
            self.n, self.h = len(block), 1
            meter.leaves += 1
            meter.slots += self.n
        else:
            self.n, self.h = l.n + r.n, 1 + max(l.h, r.h)
            meter.branches += 1


def _pack(m, data, lo, hi, size):
    if lo == hi:
        return None
    if hi - lo <= 2 * size:
        return _Node(m, data[lo:hi])
    mid = (lo + hi) // 2
    return _Node(m, None, _pack(m, data, lo, mid, size),
                 _pack(m, data, mid, hi, size))


def _pair(m, l, r):
    return _Node(m, None, l, r)


def _balance(m, a, b):
    # Both subtrees are AVL, with heights differing by at most two.
    if a.h > b.h + 1:
        x, y = a.l, a.r
        if x.h >= y.h:
            return _pair(m, x, _pair(m, y, b))
        return _pair(m, _pair(m, x, y.l), _pair(m, y.r, b))
    if b.h > a.h + 1:
        x, y = b.l, b.r
        if y.h >= x.h:
            return _pair(m, _pair(m, a, x), y)
        return _pair(m, _pair(m, a, x.l), _pair(m, x.r, y))
    return _pair(m, a, b)


def _join(m, a, b):
    m.joins += 1
    if not a or not b:
        return a or b
    if a.h > b.h + 1:
        return _balance(m, a.l, _join(m, a.r, b))
    if b.h > a.h + 1:
        return _balance(m, _join(m, a, b.l), b.r)
    return _pair(m, a, b)


def _prefix(m, t, stop):
    """Retain [0, stop), exposing the final leaf as a fresh list."""
    if stop == 0:
        return None, []
    m.edge += 1
    if t.block is not None:
        m.temporary += stop
        return None, t.block[:stop]
    if stop <= t.l.n:
        return _prefix(m, t.l, stop)
    a, last = _prefix(m, t.r, stop - t.l.n)
    return _join(m, t.l, a), last


def _suffix(m, t, start):
    """Retain [start, n), exposing the first leaf as a fresh list."""
    if not t or start == t.n:
        return [], None
    m.edge += 1
    if t.block is not None:
        m.temporary += t.n - start
        return t.block[start:], None
    if start >= t.l.n:
        return _suffix(m, t.r, start - t.l.n)
    first, b = _suffix(m, t.l, start)
    return first, _join(m, b, t.r)


# A nonempty trace is (base, body). A body is a leaf log or a fork
# (left_body, distance_between_bases, right_body). No unary forks.
def _combine(m, left, width, right):
    if not right:
        return left
    base = width + right[0]
    if not left:
        m.rebases += 1
        return base, right[1]
    m.links += 1
    return left[0], (left[1], base - left[0], right[1])


def _write(m, body, base, out):
    m.trace_visits += 1
    if isinstance(body, list):
        for i, event in body:
            out.append((base + i, event))
    else:
        left, distance, right = body
        _write(m, left, base, out)
        _write(m, right, base + distance, out)


def _plain(m, t, state, step, base, out):
    m.walks += 1
    if t.block is not None:
        return _scan(t.block, state, step, base, out)
    mid = _plain(m, t.l, state, step, base, out)
    return _plain(m, t.r, mid, step, base + t.l.n, out)


class Replay:
    """Run one pure step function over an editable list of immutable actions."""

    def __init__(self, actions, step, size=32, guard=True):
        if type(actions) is not list:
            raise TypeError("actions must be a list")
        if type(size) is not int or size < 1:
            raise ValueError("size must be a positive integer")
        self.step, self.size, self.guard = step, size, guard
        self.m = Counts()
        self.root = _pack(self.m, actions, 0, len(actions), size)
        self.strikes = self.rest = 0

    def splice(self, at, remove, insert):
        n = self.root.n if self.root else 0
        if at < 0 or remove < 0 or at + remove > n:
            raise IndexError("splice outside the action sequence")
        if type(insert) is not list:
            raise TypeError("insert must be a list")
        if not remove and not insert:
            return
        m = self.m
        if not self.root or remove == self.root.n:
            self.root = _pack(m, insert, 0, len(insert), self.size)
            return
        a, x = _prefix(m, self.root, at)
        y, b = _suffix(m, self.root, at + remove)
        # Borrow a whole neighbor if both boundary fragments are short.
        if len(x) + len(insert) + len(y) < self.size:
            if a:
                a, extra = _prefix(m, a, a.n)
                m.temporary += len(x)
                extra.extend(x)
                x = extra
            elif b:
                extra, b = _suffix(m, b, 0)
                m.temporary += len(extra)
                y.extend(extra)
        m.temporary += len(insert) + len(y)
        x.extend(insert)
        x.extend(y)
        middle = _pack(m, x, 0, len(x), self.size)
        self.root = _join(m, _join(m, a, middle), b)

    def _run(self, t, state):
        m = self.m
        m.probes += 1
        if t.memo is not None:
            m.comparisons += 1
            if state == t.memo[0]:
                m.hits += 1
                m.skipped += t.n
                return t.memo
        if t.block is not None:
            end, log = direct(t.block, state, self.step)
            m.calls += t.n
            m.logged += len(log)
            trace = (0, log) if log else None
        else:
            _, mid, left = self._run(t.l, state)
            _, end, right = self._run(t.r, mid)
            trace = _combine(m, left, t.l.n, right)
        t.memo = state, end, trace
        m.saves += 1
        return t.memo

    def run(self, state):
        t, m = self.root, self.m
        if not t:
            return state, []
        out = []
        # A populated root can answer a repeated query with one lookup.
        if self.guard and (t.h == 1 or (self.rest and t.memo is None)):
            self.rest = max(0, self.rest - 1)
            m.bypasses += 1
            m.calls += t.n
            end = _plain(m, t, state, self.step, 0, out)
        else:
            before = m.skipped
            _, end, trace = self._run(t, state)
            if trace:
                _write(m, trace[1], trace[0], out)
            if self.guard:
                poor = 4 * (m.skipped - before) < t.n
                self.strikes = self.strikes + 1 if poor else 0
                if not poor:
                    self.rest = 0
                elif self.strikes >= 2:
                    self.strikes, self.rest = 0, 4
        m.writes += len(out)
        return end, out


# Three pure state machines. Events carry no absolute input coordinate.
def fields(state, c):
    # Bit 0 means quoted and bit 1 escapes the next character.
    if state & 2:
        return state & 1, ()
    if c == "\\":
        return state | 2, ()
    if c == '"':
        return state ^ 1, ()
    return state, ("field",) if c == ";" and not state else ()


def stock(balance, change):
    if change is None:  # Physical recount
        return 24, ()
    balance += change
    if balance < 0:
        return 0, (("short", -balance),)
    return balance, ()


def draw(pose, command):
    x, y, dx, dy = pose
    if command == "H":
        return (0, 0, 1, 0), ()
    if command == "R":
        return (x, y, dy, -dx), ()
    if command == "L":
        return (x, y, -dy, dx), ()
    if command == "P":
        return pose, (("point", x, y),)
    return (x + command * dx, y + command * dy, dx, dy), ()


def copies(state, item):
    return item, (item, item)


def _edits(n, parts):
    for j in range(24):
        remove = (0, 2, 1, 4)[j % 4]
        at = (137 + j * 719) % (n - remove + 1)
        insert = parts[j % 4]
        yield at, remove, insert
        n += len(insert) - remove


def scenarios():
    n = 4096
    text = list("".join(('"a;b"' + str(i)).ljust(63, ".") + ";" for i in range(64)))
    ledger = [None if i % 128 == 0 else (2, -1, -1, -2, 1)[i % 5] for i in range(n)]
    path = ["H" if i % 256 == 0 else "P" if i % 29 == 0
            else (1, 2, "L", 3, "R")[i % 5] for i in range(n)]
    yield "fields", fields, 0, text, _edits(n, [list('";"'), [], list(";;"), list('x;y')])
    yield "stock", stock, 24, ledger, _edits(n, [[-3, 5, -3], [], [-2, 2], [1, 1, -5]])
    yield "drawing", draw, (0, 0, 1, 0), path, _edits(n, [["R", 3, "L"], [], ["P", "P"], [1, "L", 1]])
    yield "dense", copies, 0, [1] * n, _edits(n, [[1, 2, 1], [], [2, 2], [2, 1, 2]])
    yield "drift", stock, 0, [1] * n, [(0, 0, [1])] * 24
    yield "replace", stock, 0, [1] * n, ((0, n, [j] * n) for j in range(24))


def retained(t):
    """Live nodes, memos, leaf log records and trace forks at a query boundary."""
    if not t:
        return (0, 0, 0, 0)
    memo = t.memo
    if t.block is not None:
        logged = len(memo[2][1]) if memo and memo[2] else 0
        return (1, int(bool(memo)), logged, 0)
    left, right = retained(t.l), retained(t.r)
    fork = int(bool(memo and t.l.memo[2] and t.r.memo[2]))
    return (1 + left[0] + right[0], int(bool(memo)) + left[1] + right[1],
            left[2] + right[2], fork + left[3] + right[3])


def compare(name, step, initial, data, edits, guard=True):
    flat = list(data)
    engine = Replay(data, step, guard=guard)
    m = engine.m
    setup = (m.slots, m.leaves, m.branches)
    queries = steps = writes = added = erased = shifted = 0
    for at, remove, insert in chain([(0, 0, [])], edits):
        added += len(insert)
        erased += remove
        if len(insert) != remove:
            shifted += len(flat) - at - remove
        flat[at:at + remove] = insert
        engine.splice(at, remove, insert)
        expected = direct(flat, initial, step)
        actual = engine.run(initial)
        assert expected == actual, (name, queries)
        if queries == 0:
            cold = (m.calls, m.saves, m.logged, m.links, m.rebases)
        queries += 1
        steps += len(flat)
        writes += len(expected[1])
    assert steps == m.calls + m.skipped and writes == m.writes
    assert m.probes == m.hits + m.saves
    print(name, "guard", guard, "queries", queries, "direct calls", steps, "writes", writes)
    print("  flat added/erased/shifted", (added, erased, shifted), "setup slots/leaves/branches", setup)
    print("  cold calls/saves/logged/links/rebases", cold)
    live = retained(engine.root)
    built = (m.leaves + m.branches, m.saves, m.logged, m.links)
    discarded = tuple(a - b for a, b in zip(built, live))
    print(" ", m)
    print("  live", live, "discarded", discarded)


if __name__ == "__main__":
    for scenario in scenarios():
        compare(*scenario)
    compare("drift", stock, 0, [1] * 4096, [(0, 0, [1])] * 24, guard=False)
    for guard in (True, False):
        recover = [(0, 0, [1])] + [(4096, 1, [v]) for v in (2, 1, 2, 1)]
        compare("recover", stock, 0, [1] * 4096, recover, guard=guard)
