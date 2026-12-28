"""Independent correctness probes for incremental finite-state byte scanners."""

import sys
import weakref
from random import Random


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def _require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def _pair(answer, n):
    return (type(answer) is tuple and len(answer) == 2 and
            type(answer[0]) is int and 0 <= answer[0] < n and type(answer[1]) is int)


def _table(n, cell):
    """Make the two ordinary row-major tables from a transition rule."""
    rows = tuple(tuple(cell(s, b) for b in range(256)) for s in range(n))
    return tuple(tuple(t for t, _ in row) for row in rows), tuple(
        tuple(w for _, w in row) for row in rows)


def _oracle(tables, data):
    transitions, costs = tables
    if len(transitions) == 1:
        return 0, sum(map(costs[0].__getitem__, data))
    state = score = 0
    for b in data:
        score += costs[state][b]
        state = transitions[state][b]
    return state, score


class _Callback:
    """Expose only the positional call protocol. Record violations even if caught."""

    __slots__ = ("_invoke", "_errors", "_arity", "__weakref__")
    __hash__ = None

    def __init__(self, invoke, errors, arity):
        self._invoke, self._errors, self._arity = invoke, errors, arity

    def __call__(self, *args, **kwargs):
        if kwargs or len(args) != object.__getattribute__(self, "_arity"):
            object.__getattribute__(self, "_errors").append("callback arguments")
            raise TypeError("expected positional callback arguments")
        return object.__getattribute__(self, "_invoke")(*args)

    def __getattribute__(self, name):
        if name in ("__call__", "__weakref__"):
            return object.__getattribute__(self, name)
        # Ordinary wrappers can ask for optional metadata such as __name__.
        # Deny every lookup, but only report probes for implementation data.
        if name in ("_invoke", "_errors", "_arity", "__code__", "__closure__",
                    "__globals__", "transitions", "costs", "tables"):
            object.__getattribute__(self, "_errors").append("callback inspection")
        raise AttributeError(name)

    def __bool__(self):
        return False


def _callbacks(tables, errors):
    transitions, costs = tables
    n = len(transitions)
    # The callbacks walk byte-major pairs. The independent oracle uses the
    # original, separate state-major arrays and always starts at state zero.
    columns = tuple(tuple((transitions[s][b], costs[s][b]) for s in range(n))
                    for b in range(256))
    sparse = tuple((bytes([b]), w) for b, w in enumerate(costs[0]) if w)

    def check(ok, reason):
        if not ok:
            errors.append(reason)
            raise TypeError(reason)

    def walk(data, state):
        if n == 1 and len(sparse) <= 4:
            return 0, sum(data.count(key) * w for key, w in sparse)
        score = 0
        for b in data:
            state, charge = columns[b][state]
            score += charge
        return state, score

    def step(data, state):
        check(type(data) is bytes, "step needs bytes")
        check(type(state) is int and 0 <= state < n, "invalid start state")
        return walk(data, state)

    def scan(data):
        check(type(data) is bytes, "scan needs bytes")
        return tuple(walk(data, s) for s in range(n))

    def merge(left, right):
        for summary in (left, right):
            check(type(summary) is tuple and len(summary) == n and
                  all(_pair(item, n) for item in summary), "invalid merge summary")
        return tuple((right[t][0], w + right[t][1]) for t, w in left)

    return (_Callback(scan, errors, 1), _Callback(merge, errors, 2),
            _Callback(step, errors, 2))


def _immediate():
    if sys.implementation.name != "cpython":
        return False
    from sysconfig import get_config_var
    return get_config_var("Py_GIL_DISABLED") not in (1, "1")


class _Run:
    def __init__(self, make):
        self.make = make
        self.held = []
        self.errors = []
        self.sizes = set()
        self.immediate = _immediate()
        self.stats = dict(engines=0, state_counts=0, edits=0, values=0, replies=0,
                          oracle_bytes=0, peak_bytes=0, release_checks=0)

    def clean(self, label):
        if self.errors:
            raise AssertionError(f"{label} invalid use of callbacks, {self.errors[0]}")

    def call(self, label, fn, *args):
        try:
            result = fn(*args)
        except Exception as exc:
            self.clean(label)
            raise AssertionError(f"{label} raised {type(exc).__name__}") from exc
        self.clean(label)
        return result

    def record(self, label, n, got, expected):
        _require(_pair(got, n), f"{label} expected a plain state and score pair")
        _require(got == expected, f"{label} expected {expected}, got {got}")
        self.held.append((label, got, expected))

    def finish(self):
        self.clean("release")
        for label, answer, expected in self.held:
            _require(answer == expected, f"{label} saved reply changed")
        self.stats["state_counts"] = len(self.sizes)
        self.stats["replies"] = len(self.held)
        return self.stats


class _Case:
    def __init__(self, run, tag, tables, initial, anchor=None, *, callbacks=None, first=True):
        self.run, self.tag, self.tables = run, tag, tables
        self.n, self.revision = len(tables[0]), 0
        self.doc = bytearray(initial)
        if callbacks is None:
            callbacks = _callbacks(tables, run.errors)
        self.refs = tuple(weakref.ref(f) for f in callbacks)
        self.engine = run.call(tag + " make", run.make, initial, *callbacks, self.n)
        run.stats["engines"] += 1
        run.sizes.add(self.n)
        self.rescan(anchor)
        if first:
            self.peek(2)

    def rescan(self, anchor):
        self.expected = _oracle(self.tables, self.doc)
        if anchor is not None:
            _require(self.expected == anchor, f"{self.tag} oracle disagreement at {self.revision}")
        stats = self.run.stats
        stats["oracle_bytes"] += len(self.doc)
        stats["peak_bytes"] = max(stats["peak_bytes"], len(self.doc))

    def peek(self, times=1):
        label = f"{self.tag} value after {self.revision}"
        for _ in range(times):
            got = self.run.call(label, lambda: self.engine.value())
            self.run.record(label, self.n, got, self.expected)
            self.run.stats["values"] += 1

    def edit(self, i, j, data, anchor=None):
        _require(type(i) is int and type(j) is int and 0 <= i <= j <= len(self.doc) and
                 type(data) is bytes, "invalid fixture edit")
        self.doc[i:j] = data
        self.revision += 1
        self.rescan(anchor)
        label = f"{self.tag} replace {self.revision} [{i},{j}) with {len(data)} bytes"
        got = self.run.call(label, lambda: self.engine.replace(i, j, data))
        self.run.record(label, self.n, got, self.expected)
        self.run.stats["edits"] += 1
        if self.revision % 7 not in (1, 2):
            self.peek(1 + int(self.revision % 5 == 0))

    def close(self, last_owner=True):
        self.peek(2)
        self.engine = None
        self.run.clean(self.tag + " release")
        if last_owner and self.run.immediate:
            _require(all(ref() is None for ref in self.refs), self.tag + " retained a callback")
            self.run.stats["release_checks"] += 1


def _balanced(n):
    def cell(s, b):
        # Bytes below n reset to their own number. Every remaining byte
        # permutes the states. Each state thus has 256 incoming edges.
        t = b if b < n else ((s+b+1) % n if b & 1 else (b-s) % n)
        k = 128*s + b//2
        return t, HIGH-k if b & 1 else LOW+k

    return _table(n, cell)


def _circuit(transitions):
    # Hierholzer's algorithm. Multiplication by 73 permutes the 256 labels.
    used = [0] * len(transitions)
    stack, trail = [(0, -1)], bytearray()
    while stack:
        s, incoming = stack[-1]
        if used[s] == 256:
            stack.pop()
            if incoming >= 0:
                trail.append(incoming)
        else:
            b = (73*used[s] + 29*s) % 256
            used[s] += 1
            stack.append((transitions[s][b], b))
    trail.reverse()
    return bytes(trail)


def _all_states(run):
    for n in range(1, 17):
        tables = _balanced(n)
        word = _circuit(tables[0])
        # Each neighboring even/odd pair of charges sums to -1 per row.
        full = (0, -128*n)
        c = _Case(run, f"circuit {n}", tables, word, full)
        length = len(word)
        for k in range(7, -1, -1):
            new = n << k
            c.edit(new, length, b"")
            length = new
        c.edit(0, n, b"", (0, 0))
        length = 0
        for k in range(9):
            new = n << k
            c.edit(length, length, word[length:new], full if k == 8 else None)
            length = new
        for s in range(n):
            c.edit(0, length, bytes([s]), (s, tables[1][0][s]))
            length = 1
        c.close()


def _pulse_rule(s, b):
    if b == 116:  # t toggles the state
        return 1-s, 0
    if b == 114:  # r resets, charging for the incoming state
        return 0, 3*s
    if b == 120:  # x charges one only while active
        return s, s
    return s, 7 if b == 43 else 0


def _resets(run):
    span = 8192
    length = span+3
    c = _Case(run, "reset", _table(2, _pulse_rule),
              b"txr" + b"x"*(span-1) + b"t", (1, 4))
    previous = 2
    for gate in (2, 8192, 63, 4097, 64, 4096, 65, 1):
        n = gate-1
        if gate != previous:
            c.edit(previous, previous+1, b"x", (0, span+1))
            c.edit(gate, gate+1, b"r", (1, n+3))
        # A common suffix sees the same state but a different accumulated score.
        c.edit(0, 1, b"+", (1, 7))
        c.edit(length, length, b"x", (1, 8))
        c.edit(0, 1, b"t", (1, n+4))
        c.edit(gate, gate+1, b".", (0, span))
        c.edit(0, 1, b".", (1, 1))
        # Restoring a reset in state zero leaves this entire answer unchanged.
        c.edit(gate, gate+1, b"r", (1, 1))
        c.edit(0, 1, b"t", (1, n+4))
        c.edit(1, 1, b"+", (1, n+11))
        c.edit(length+1, length+2, b"+", (1, n+17))
        c.edit(1, 2, b"", (1, n+10))
        c.edit(length, length+1, b"", (1, n+3))
        previous = gate
    c.close()


def _invisible(run):
    # Two toggles and two dots have equal effects from BOTH states. A later
    # insertion inside the range distinguishes the actual bytes.
    c = _Case(run, "hidden", _table(2, _pulse_rule), b"."*4098, (0, 0))
    for p in (1, 2, 63, 64, 65, 255, 256, 257, 511, 512, 1023, 1024, 1025,
              2047, 2048, 4095, 4096, 4097):
        c.edit(p-1, p+1, b"tt", (0, 0))
        c.edit(p, p, b"x", (0, 1))
        c.edit(p-1, p, b"", (1, 0))
        c.edit(p-1, p+1, b"..", (0, 0))
    c.close()


def _alignment(run):
    # An insertion inside repeated toggles leaves every equal absolute prefix
    # in the same state. The old and new suffixes start one byte apart.
    base = b"t"*8192 + b"x"*4097 + b"r" + b"x"*1025
    c = _Case(run, "alignment", _table(2, _pulse_rule), base, (0, 0))
    c.edit(0, 0, b"t", (0, 4100))
    c.edit(len(base)+1, len(base)+1, b"+", (0, 4107))
    c.edit(4096, 4097, b"", (0, 7))
    c.edit(12289, 12290, b".", (0, 7))
    c.edit(0, 0, b"t", (1, 5129))
    c.close()


def _latent(run):
    def cell(s, b):
        if b == 255:
            return (s+1) % 16, 0
        if s == 15 and b in (128, 129):
            return s, LOW if b == 128 else HIGH
        return s, 0

    n = 8193
    c = _Case(run, "dormant", _table(16, cell), bytes(n) + b"\x80"*3, (0, 0))
    c.edit(0, 0, b"\xff"*15, (15, 3*LOW))
    c.edit(n+17, n+18, b"\x81", (15, 2*LOW+HIGH))
    c.edit(0, 0, b"\xff", (0, 0))
    c.edit(n+16, n+19, b"\x81"*3, (0, 0))
    c.edit(0, 1, b"", (15, 3*HIGH))
    c.edit(0, n+18, b"", (0, 0))
    c.edit(0, 0, b"\xff", (1, 0))
    c.edit(0, 0, b"\xff"*15, (0, 0))
    c.close()


def _wide(run):
    def cell(s, b):
        if b == 255:
            return 1, 0
        if b == 128:
            return 0, HIGH
        return s, LOW if s else HIGH

    n = 65537
    c = _Case(run, "offset", _table(2, cell), bytes(n), (0, n*HIGH))
    c.edit(n-2, n-1, b"\x80", (0, n*HIGH))
    c.edit(0, 0, b"\xff", (0, (n-2)*LOW + 2*HIGH))
    c.edit(n-1, n, b"\0", (1, n*LOW))
    c.edit(n, n+1, b"\x80", (0, (n-1)*LOW + HIGH))
    c.edit(n, n+1, b"", (1, (n-1)*LOW))
    c.edit(1, n, b"", (1, 0))
    c.edit(0, 1, b"", (0, 0))
    size = 1 << 18
    c.edit(0, 0, bytes(size), (0, size*HIGH))
    c.edit(0, 1, b"\xff", (1, (size-1)*LOW))
    c.edit(0, size, b"", (0, 0))
    c.close()


def _precision(run):
    weights = {255: HIGH, 128: LOW}
    tables = _table(1, lambda s, b: (0, weights.get(b, 0)))
    c = _Case(run, "precision", tables, b"", (0, 0))
    n = 1 << 22
    # Two odd scores just beyond the consecutive-integer range of binary64.
    c.edit(0, 0, b"\xff"*(n+1), (0, (n+1)*HIGH))
    c.peek()
    # Keep the first byte. HIGH + (n+1)*LOW is exactly -(2**53)-1.
    c.edit(1, n+1, b"\x80"*(n+1), (0, n*LOW-1))
    c.peek()
    c.edit(2, n+2, b"", (0, -1))
    c.edit(0, 2, b"", (0, 0))
    c.close()


def _random_tables(n, seed):
    rng = Random(seed)
    return _table(n, lambda s, b: (rng.randrange(n), LOW + rng.getrandbits(32)))


def _patches(base, seed):
    rng = Random(seed)
    positions = (0, 1, 15, 16, 17, 63, 64, 65, 127, 128, 129, 255, 256, 257,
                 511, 512, 513, 1023, 1024, 1025)
    widths = (0, 1, 17, 63, 65, 127, 257, 513)
    for k, start in enumerate(positions):
        end = min(len(base), start + widths[k % 8])
        data = rng.randbytes(widths[(3*k+1) % 8])
        yield start, end, data
        yield start, start + len(data), base[start:end]


def _interleaved(run):
    base = bytes(range(256))*4 + b"\x80"
    for n in (1, 7, 16):
        one, two = _random_tables(n, 1), _random_tables(n, 2)
        shared = _callbacks(one, run.errors)
        a = _Case(run, f"first {n}", one, base, callbacks=shared)
        b = _Case(run, f"second {n}", two, base)
        # Share callbacks without sharing the document. Exercise both reads
        # and a first insertion on a freshly constructed empty multi-state tree.
        c = _Case(run, f"third {n}", one, base if n == 1 else b"",
                  callbacks=shared, first=n == 7)
        del shared
        for i, (left, right) in enumerate(zip(_patches(base, 1), _patches(base, 2), strict=True)):
            a.edit(*left)
            if i < 22:
                b.edit(*right)
            elif i == 22:
                b.close()
            if i < 8:
                c.edit(0, 0, b"\xff\x80\0")
            elif i == 8:
                c.edit(0, len(c.doc), b"", (0, 0))
            elif i == 9:
                c.edit(0, 0, base[::-1])
            elif i == 10:
                c.close(last_owner=False)
            if i % 6 == 0:
                a.peek()
        a.edit(0, len(base), bytes(bytearray(base)))
        a.edit(0, len(base), b"", (0, 0))
        a.edit(0, 0, b"", (0, 0))
        a.edit(0, 0, base)
        a.close()


def exercise(make) -> dict[str, int]:
    """Audit one general factory. Return integer counts or raise AssertionError."""
    run = _Run(make)
    _interleaved(run)
    _resets(run)
    _invisible(run)
    _alignment(run)
    _latent(run)
    _all_states(run)
    _wide(run)
    _precision(run)
    return run.finish()
