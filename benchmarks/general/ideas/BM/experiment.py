"""Ordered, editable scans with reusable entry conditions and write patches."""

from collections import Counter

PAGE = 32
INF = float("inf")


class State:
    def __init__(self, values, counts):
        self.v = values
        self.c = counts

    def read(self, i):
        self.c["ops"] += 1
        return self.v[i]

    def ge(self, i, threshold):
        self.c["ops"] += 1
        return self.v[i] >= threshold

    def put(self, i, value):
        self.c["ops"] += 1
        self.v[i] = value


def direct(step, records, initial, c):
    s = State(list(initial), c)
    out = []
    c["calls"] += len(records)
    for pos, record in enumerate(records):
        value = step(s, record)
        if value is not None:
            out.append((pos, value))
    c["outputs"] += len(out)
    return tuple(s.v), tuple(out)


class Certificate(State):
    def __init__(self, values, c):
        super().__init__(values, c)
        self.bounds = {}
        self.patch = {}

    def require(self, i, lo, hi):
        if i not in self.patch:
            if i in self.bounds:
                a, b = self.bounds[i]
                lo, hi = max(a, lo), min(b, hi)
            self.bounds[i] = lo, hi

    def read(self, i):
        x = super().read(i)
        self.require(i, x, x)
        return x

    def ge(self, i, threshold):
        yes = super().ge(i, threshold)
        if yes:
            self.require(i, threshold, INF)
        else:
            self.require(i, -INF, threshold - 1)
        return yes

    def put(self, i, value):
        super().put(i, value)
        self.patch[i] = value

    def close(self):
        return self.bounds, self.patch


class Exact(Certificate):
    """Control using the identical tree and exact reads for all comparisons."""
    def ge(self, i, threshold):
        return self.read(i) >= threshold


def compose(left, right, c):
    a, p = left
    b, q = right
    c["combined"] += len(a) + len(b) + len(p) + len(q)
    result = Certificate(None, c)
    result.bounds = a.copy()
    result.patch = p.copy()
    for i, (lo, hi) in b.items():
        result.require(i, lo, hi)
    result.patch.update(q)
    return result.close()


def replay(memo, v, c):
    bounds, patch = memo
    for i, (lo, hi) in bounds.items():
        c["tests"] += 1
        if not lo <= v[i] <= hi:
            return False
    c["hits"] += 1
    c["writes"] += len(patch)
    for i, value in patch.items():
        v[i] = value
    return True


# An AVL rope. Unchanged subtrees retain their certificates. There is no
# sharing between occurrences, even when the underlying records are equal.
class Node:
    __slots__ = "left", "right", "rows", "height", "size", "memo", "out"

    def __init__(self, c, left=None, right=None, rows=None):
        c["nodes"] += 1
        self.left, self.right, self.rows = left, right, rows
        self.memo = self.out = None
        if rows is None:
            self.size = left.size + right.size
            self.height = 1 + max(left.height, right.height)
        else:
            self.size, self.height = len(rows), 1
            c["refs"] += self.size


def build(rows, c, lo=0, hi=None):
    if hi is None:
        hi = len(rows)
    if hi == lo:
        return None
    if hi - lo <= PAGE:
        return Node(c, rows=rows[lo:hi])
    mid = (lo + hi) // 2
    return Node(c, build(rows, c, lo, mid), build(rows, c, mid, hi))


def balance(a, b, c):
    if a.height > b.height + 1:
        x, y = a.left, a.right
        if x.height >= y.height:
            return Node(c, x, Node(c, y, b))
        return Node(c, Node(c, x, y.left), Node(c, y.right, b))
    if b.height > a.height + 1:
        x, y = b.left, b.right
        if y.height >= x.height:
            return Node(c, Node(c, a, x), y)
        return Node(c, Node(c, a, x.left), Node(c, x.right, y))
    return Node(c, a, b)


def join(a, b, c):
    c["paths"] += 1
    if not a or not b:
        return a or b
    if a.height > b.height + 1:
        return balance(a.left, join(a.right, b, c), c)
    if b.height > a.height + 1:
        return balance(join(a, b.left, c), b.right, c)
    return Node(c, a, b)


def split(t, k, c):
    c["paths"] += 1
    if not k:
        return None, t
    if k == t.size:
        return t, None
    if t.rows is not None:
        return Node(c, rows=t.rows[:k]), Node(c, rows=t.rows[k:])
    if k < t.left.size:
        a, b = split(t.left, k, c)
        return a, join(b, t.right, c)
    if k == t.left.size:
        return t.left, t.right
    a, b = split(t.right, k - t.left.size, c)
    return join(t.left, a, c), b


def evaluate(t, step, v, c, recorder):
    c["visits"] += 1
    if t.memo is not None and replay(t.memo, v, c):
        return
    if t.rows is not None:
        s = recorder(v, c)
        before = c["ops"]
        t.out = []
        c["calls"] += t.size
        for j, row in enumerate(t.rows):
            value = step(s, row)
            if value is not None:
                t.out.append((j, value))
        c["logged"] += c["ops"] - before
        c["saved"] += len(t.out)
        t.memo = s.close()
    else:
        evaluate(t.left, step, v, c, recorder)
        evaluate(t.right, step, v, c, recorder)
        t.memo = compose(t.left.memo, t.right.memo, c)
        t.out = bool(t.left.out or t.right.out)
    c["certs"] += 1
    c["entries"] += len(t.memo[0]) + len(t.memo[1])


def collect(t, base, out, c):
    c["collect"] += 1
    if not t.out:
        return
    if t.rows is not None:
        for j, value in t.out:
            out.append((base + j, value))
    else:
        collect(t.left, base, out, c)
        collect(t.right, base + t.left.size, out, c)


def scan(t, step, s, base, out):
    """Bypass all validation and recording while reusing the input tree."""
    s.c["visits"] += 1
    if t.rows is None:
        scan(t.left, step, s, base, out)
        scan(t.right, step, s, base + t.left.size, out)
    else:
        s.c["calls"] += t.size
        for j, row in enumerate(t.rows):
            value = step(s, row)
            if value is not None:
                out.append((base + j, value))


class Editable:
    def __init__(self, step, records, setup, adaptive=True, recorder=Certificate):
        self.step = step
        self.recorder = recorder
        self.root = build(records, setup)
        self.adaptive = adaptive
        self.bad = self.skip = 0

    def splice(self, pos, remove, insert, maintenance):
        left, tail = split(self.root, pos, maintenance)
        _, right = split(tail, remove, maintenance)
        middle = build(insert, maintenance)
        self.root = join(join(left, middle, maintenance), right, maintenance)

    def query(self, initial, c):
        v, out = list(initial), []
        t = self.root
        if t and self.skip:
            self.skip -= 1
            c["bypass"] += 1
            scan(t, self.step, State(v, c), 0, out)
        elif t:
            before = c["calls"]
            evaluate(t, self.step, v, c, self.recorder)
            collect(t, 0, out, c)
            if self.adaptive:
                self.bad = self.bad + 1 if 8 * (c["calls"] - before) >= 7 * t.size else 0
                if self.bad == 2:
                    self.bad, self.skip = 0, 4
        c["outputs"] += len(out)
        return tuple(v), tuple(out)


# Applications. Each callback may emit one immutable value at its record.
def wrap(s, advance):
    """Report each paragraph's line count and last line width."""
    if advance == 0:
        end = s.read(2) + 1, s.read(1)
        s.put(1, 0)
        s.put(2, 0)
        return end
    new = s.read(1) + advance
    if not s.ge(0, new):
        s.put(2, s.read(2) + 1)
        new = advance
    s.put(1, new)


def invoice(s, item):
    """Price ordered charges, percentage adjustments and tier discounts."""
    op, n = item
    if op == "open":
        s.put(1, n)
    elif op == "add":
        s.put(1, s.read(1) + n)
    elif op == "rate":
        s.put(1, s.read(1) * n // 100)
    elif op == "tier":
        if s.ge(0, n):
            s.put(1, max(0, s.read(1) - 50))
    else:
        return s.read(1)


def lighting(s, lux):
    """Emit switches of a lamp with a dead band around the setpoint."""
    old = s.read(1)
    if s.ge(0, lux + 5):
        new = 1
    elif not s.ge(0, lux - 4):
        new = 0
    else:
        return
    if new != old:
        s.put(1, new)
        return new


def delta(s, x):
    """Cheap alternating difference. A changed entry affects every prefix."""
    s.put(0, x - s.read(0))


def trials():
    # Each positive data set has one local threshold crossed by the changing
    # initial parameter, even before accounting for the splice sequence.
    words = tuple(4 * (1 + j % 3) if j % 64 != 63 else 0 for j in range(2048))
    words = words[:3] + (9,) + words[4:]  # First four advances sum to 33.
    yield "wrap", wrap, words, (32, 0, 0), 12, 4
    bill = (("open", 15),) + (("add", 101), ("rate", 95), ("tier", 4)) * 10
    bill += (("close", 0),)
    bills = bill * 64
    bills = bills[:3] + (("tier", 6),) + bills[4:]
    yield "invoice", invoice, bills, (4, 0), ("add", 99), ("rate", 150)
    light = (30,) + (49, 51) * 15 + (53,) + (70,) + (50,) * 31
    readings = light * 32
    readings = readings[:40] + (46,) + readings[41:]
    yield "lighting", lighting, readings, (50, 0), 70, 30
    yield "delta", delta, tuple(range(2048)), (1,), 3, 7


def audit(t, live):
    """Independent final accounting, excluded from query and update work."""
    if not t:
        return
    live["nodes"] += 1
    if t.memo is not None:
        live["certs"] += 1
        live["entries"] += len(t.memo[0]) + len(t.memo[1])
    if t.rows is not None:
        live["refs"] += t.size
        live["saved"] += len(t.out or ())
    else:
        audit(t.left, live)
        audit(t.right, live)


def demonstrate(name, step, records, initial, x, y, adaptive=True, recorder=Certificate):
    setup, edits, flat_edits, cold, cached, plain, live = (Counter() for _ in range(7))
    tree = Editable(step, records, setup, adaptive, recorder)
    flat = list(records)
    old = tree.query(initial, cold)
    cold_direct = Counter()
    expected = direct(step, flat, initial, cold_direct)
    assert old == expected
    for i in range(24):
        # Insert duplicate occurrences, change one, remove both, then vary only input.
        pos = (37 + 311 * (i // 4)) % len(records)
        remove, insert = ((0, (x, x)), (1, (y,)), (2, ()), (0, ()))[i % 4]
        if name != "delta" and (remove or insert):
            tree.splice(pos, remove, insert, edits)
            if remove != len(insert):
                flat_edits["shifted"] += len(flat) - pos - remove
            flat_edits["inserted"] += len(insert)
            flat[pos:pos + remove] = insert
        k = i + 1 if name == "delta" else (i + 1) % 3
        init = (initial[0] + k,) + initial[1:]
        answer = tree.query(init, cached)
        reference = direct(step, flat, init, plain)
        assert answer == reference, (name, i)
    assert old == expected and cached["outputs"] == plain["outputs"]
    audit(tree.root, live)
    print(name, "exact" if recorder is Exact else "interval",
          "adaptive" if adaptive else "always record")
    for label, counts in (("setup", setup), ("flat setup", {"refs": len(records)}),
                          ("cold direct", cold_direct), ("cold", cold),
                          ("flat edits", flat_edits), ("edits", edits),
                          ("direct", plain), ("reuse", cached), ("live", live)):
        print(" ", label, dict(counts))


if __name__ == "__main__":
    for case in trials():
        demonstrate(*case)
        if case[0] == "delta":
            demonstrate(*case, adaptive=False)
        else:
            demonstrate(*case, recorder=Exact)
