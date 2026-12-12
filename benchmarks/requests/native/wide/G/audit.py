"""Independent black-box checks for checked nested queries over wide tables."""

import gc
import sys
import weakref


LIMIT = 10**18


def _require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def _matches(actual, expected, label):
    _require(type(actual) is tuple, f"{label} expected a plain tuple")
    _require(len(actual) == len(expected), f"{label} wrong result count")
    for i, (x, y) in enumerate(zip(actual, expected)):
        if type(x) is not type(y) or x != y:
            raise AssertionError(f"{label} answer {i} expected {y!r}, got {x!r}")


def _unchanged(batch, pins, label):
    _require(len(pins) == len(batch) and all(
        i is j and x is y for (i, x), (j, y) in zip(pins, batch.items())
    ), f"{label} changed edits")


def _raises(kind, label, fn, *args):
    try:
        fn(*args)
    except kind:
        return
    except Exception as exc:
        raise AssertionError(f"{label} expected {kind.__name__}, got {type(exc).__name__}") from exc
    raise AssertionError(f"{label} missing {kind.__name__}")


class _Page:
    """Compute from current inputs only. Each memo entry includes logical height."""

    def __init__(self, inputs, count, compute):
        self.inputs, self.count, self.compute = inputs, count, compute
        self.memo = {}

    def read(self, i):
        _require(type(i) is int and 0 <= i < len(self.inputs), "invalid fixture read")
        return self.inputs[i]

    def visit(self, q):
        _require(type(q) is int and 0 <= q < self.count, "invalid fixture request")
        if q in self.memo:
            return self.memo[q]
        height = 1

        def ask(p):
            nonlocal height
            _require(type(p) is int and 0 <= p < q, "invalid fixture edge")
            value, child_height = self.visit(p)
            height = max(height, 1 + child_height)
            return value

        answer = self.compute(q, self.read, ask)
        _require(height <= 24, "invalid fixture depth")
        _require(answer is None or type(answer) is str or type(answer) is bytes or
                 (type(answer) is int and -LIMIT <= answer <= LIMIT), "invalid fixture answer")
        self.memo[q] = answer, height
        return answer, height


class _Run:
    def __init__(self, make):
        self.make = make
        self.held = []
        self.counts = dict(frames=0, empty=0, answers=0, max_depth=0, clears=0,
                           construction_errors=0, batch_errors=0, compute_errors=0,
                           lifetime_checks=0)

    def finish(self):
        for label, actual, expected in self.held:
            _matches(actual, expected, label + " retained")
        return self.counts


class _Case:
    def __init__(self, run, name, initial, count, compute):
        self.run, self.name = run, name
        self.inputs, self.count, self.compute = list(initial), count, compute
        try:
            self.engine = run.make(initial, count, compute)
        except Exception as exc:
            raise AssertionError(f"{name} construction raised {type(exc).__name__}") from exc
        self.batch = {}
        self.serial = 0

    def page(self, edits, requests, anchor=None):
        self.serial += 1
        label = f"{self.name} frame {self.serial}"
        # The same caller dictionary is cleared and reused even for empty calls.
        self.batch.clear()
        self.batch.update(edits)
        pins = tuple(self.batch.items())
        for i, value in pins:
            self.inputs[i] = value
        oracle = _Page(self.inputs, self.count, self.compute)
        expected = tuple(oracle.visit(q)[0] for q in requests)
        if anchor is not None:
            _matches(expected, anchor, label + " oracle")
        try:
            result = self.engine.apply(self.batch, requests)
        except Exception as exc:
            raise AssertionError(f"{label} raised {type(exc).__name__}") from exc
        _unchanged(self.batch, pins, label)
        self.batch.clear()
        if self.inputs:
            self.batch[0] = b"recycled"
        _matches(result, expected, label)
        self.run.held.append((label, result, expected))
        stats = self.run.counts
        stats["frames"] += 1
        stats["empty"] += int(not requests)
        stats["answers"] += len(result)
        height = max((h for _, h in oracle.memo.values()), default=0)
        stats["max_depth"] = max(stats["max_depth"], height)

    def reject(self, edits, requests, kind, *, during=False):
        # Validation precedes the commit. Escaping computation errors follow it.
        category = "compute_errors" if during else "batch_errors"
        label = f"{self.name} {category} {self.run.counts[category]}"
        pins = tuple(edits.items())
        if during:
            for i, value in pins:
                self.inputs[i] = value
        _raises(kind, label, self.engine.apply, edits, requests)
        _unchanged(edits, pins, label)
        self.run.counts[category] += 1

    def clear(self):
        try:
            self.engine.clear()
        except Exception as exc:
            raise AssertionError(f"{self.name} clear raised {type(exc).__name__}") from exc
        self.run.counts["clears"] += 1


def _route(q, read, ask):
    if q < 3:
        return read((1023, 2047, 8192)[q])
    if q == 1023:
        return read(65)
    if q == 4096:
        return ask(ask(1023))
    if q == 8192:
        return ask(4096)
    if q == 16384:
        return ask(8192)
    return read(q)


def _switches(run):
    raw = [0] * 16385
    raw[1023] = raw[2047] = raw[8192] = 7
    initial = tuple(raw)
    a = _Case(run, "switch", initial, len(raw), _route)
    b = _Case(run, "sibling", initial, len(raw), _route)
    _require(a.engine is not b.engine, "factory reused an engine")
    top, child = 16384, 4096
    a.page({}, (top, 0, top), (7, 7, 7))
    b.page({1023: b"peer"}, (top,), (b"peer",))
    # The first two input addresses collide modulo 1024. The third does not.
    a.page({65: 1}, (top,), (7,))
    a.page({2047: 8}, (top, 0, 1, top), (8, 7, 8, 8))
    a.page({8192: 8}, (2,))
    a.page({65: 2}, (child, top), (8, 8))
    a.page({8192: 9}, (top, child, top), (9, 9, 9))
    b.clear()
    b.page({}, (top, 2), (b"peer", 7))
    a.page({1023: 100, 2047: 101}, (top,), (9,))
    # One relevant edit followed by only disjoint effective changes. Neither
    # the active leaf nor its parents appear again until the end of each gap.
    tick = 0
    for gap, value in zip((0, 1, 11, 12, 13, 64, 129, 257),
                          (None, b"", "", b"x\0y", "x\0y", "λ🙂", -LIMIT, LIMIT)):
        a.page({8192: value}, ())
        for j in range(gap):
            tick += 1
            a.page({62: tick}, (62,) if j % 17 == 0 else ())
        a.page({}, (top, 0, top, child, 62), (value, 100, value, value, tick))
    a.page({65: 0, 1023: None, 2047: 5}, ())
    a.page({65: 0}, (top, 1, top), (None, 5, None))
    a.clear()
    a.clear()
    a.page({}, (top, 2, 1), (None, LIMIT, 5))
    # Refresh a shared child under a new selector without asking its parent.
    # A subsequent independent change must survive that staggered validation.
    a.page({1023: 42, 8192: 42}, (top, child), (42, 42))
    a.page({65: 2}, (child,), (42,))
    a.page({}, (top,), (42,))
    a.page({8192: 43}, (2, child, 8192), (43, 43, 43))
    a.page({62: tick + 1}, ())
    a.page({}, (top, 0, child), (43, 42, 43))
    b.page({}, (0, top), (b"peer", b"peer"))


def _fold(q, read, ask):
    # Pack 16 independent bits sharing the same residue into one exact integer.
    if q < 1024:
        return sum(read(q + 1024*k) << k for k in range(16))
    if q >= 15360:
        r = q - 15360
        return r + ask(r) + 65536 * ask(r)
    return read(q)


def _collisions(run):
    case = _Case(run, "fold", (0,) * 16384, 16384, _fold)
    residues = tuple(64*w + end for w in range(16) for end in (0, 63))
    parents = tuple(15360 + r for r in residues)

    def all_parents(edits, word):
        case.page(edits, parents, tuple(r + 65537*word for r in residues))

    case.page({}, residues, (0,) * 32)
    all_parents({}, 0)
    for i, r in enumerate(residues):
        p = parents[i]
        case.page({p: 1}, (p, parents[(i+1) % 32], p))
    for k in range(15):
        all_parents({r + 1024*k: 1 for r in residues}, 32768 + (2 << k) - 1)
    for k in range(0, 14, 2):
        # Two simultaneous writes to the very same folded bit must not cancel.
        edits = {r + 1024*j: 0 for r in residues for j in (k, k+1)}
        all_parents(edits, 65536 - (4 << k))
    for i, r in enumerate(residues):
        p = parents[i]
        case.page({p-1024: 0, p: 0}, (p, parents[(i+1) % 32], p))
    all_parents({}, 0)


# Question numbers decrease strictly but can cross large gaps and word boundaries.
NODES = (0, 63, 64, 65, 127, 128, 129, 255, 256, 257, 511, 512, 513,
         1023, 1024, 1025, 2047, 2048, 2049, 4095, 4096, 4097, 8191,
         8192, 16383, 16384)


def _path(q, read, ask):
    if q not in NODES:
        return read(q)
    i = NODES.index(q)
    if i == 0:
        return 0
    if i == 1:
        return read(16384)
    if i == 23 and read(65) == 0:
        return read(1023)
    value = ask(NODES[i-1])
    if i == 24:
        return value + ask(0)  # Shorter sibling last. Height uses the maximum.
    return value


def _depth(run):
    raw = [0] * 16385
    raw[65], raw[16384], raw[1023] = 1, 11, 11
    case = _Case(run, "height", tuple(raw), len(raw), _path)
    gate, legal, extra = NODES[23:]
    case.page({}, (legal,), (11,))
    case.page({65: 0}, (gate, legal, extra), (11, 11, 11))
    case.page({1023: 15}, (extra,), (15,))
    case.page({16384: 15, 65: 1}, (gate, legal), (15, 15))
    case.reject({}, (extra,), ValueError, during=True)
    case.page({}, (legal,), (15,))
    case.reject({1023: 99}, (extra,), ValueError, during=True)
    case.page({65: 0}, (extra,), (99,))
    case.clear()
    case.reject({65: 1}, (extra,), ValueError, during=True)
    # Seed every possible nonempty proper suffix of the 25-high path. Try
    # hits in the same batch and across batches with an unrelated change.
    for i, child in enumerate(NODES[1:25], 1):
        case.clear()
        if i % 2:
            case.page({}, (child,))
            case.reject({62: i}, (extra,), ValueError, during=True)
        else:
            case.reject({}, (child, extra), ValueError, during=True)
        case.page({}, (child, legal), (15, 15))


class _Weave:
    """Eight lanes and 24 levels embedded in a sparse question space."""

    __hash__ = None

    def __call__(self, q, read, ask):
        level, lane = divmod(q, 704)
        value = read(q)
        if level == 0 or lane >= 8:
            return value
        base = (level - 1) * 704
        value += ask(base + lane)
        if level % 4 == 1:
            offset = 1 + read(640 + 2048*(level//4) + lane) % 7
            value += ask(base + (lane + offset) % 8)
            if level == 9:
                value += ask(base + lane)
        return value


def _shared(run):
    top = 23 * 704
    size = top + 8
    case = _Case(run, "weave", (0,) * size, size, _Weave())
    roots = tuple(top + i for i in reversed(range(8)))
    # All but the last level are already requested before the roots.
    case.page({0: 1}, tuple(q for level in range(23)
                            for q in range(level*704, level*704+8)))
    case.page({}, roots)
    # Coprime steps reach each of the 192 active cells once. Every third
    # step also redirects a branch, often in an initially equal subtree.
    for t in range(192):
        level, lane = divmod((37*t + 17) % 192, 8)
        q = 704*level + lane
        edits = {q: t + 3}
        if t % 3 == 0:
            j = t//3
            edits[640 + 2048*((j//8) % 6) + j % 8] = 1 + (j + j//48) % 6
        root = top + lane
        requests = roots if t % 11 == 0 else (root, q, top + (lane+1) % 8, root)
        case.page(edits, requests)
    case.page({}, roots + roots[::-1])


def _trees(q, read, ask):
    """Two bottom-up binary reductions and a flat sum share all 2,048 leaves."""
    if q < 2048:
        return read(q if q < 1024 else q + 14336)
    if q == 16383:
        return ask(6142) + ask(10238) + ask(16382)
    if q == 16382:
        return sum(ask(i) for i in range(2048))
    for base in (4096, 8192):
        if base <= q < base + 2047:
            left = 2 * (q - base)
            if left >= 2048:
                left += base - 2048
            elif base == 8192:
                left ^= 1024
            weight = 1 if base == 4096 else 2
            return ask(left) + weight * ask(left+1)
    return read(q)


def _occupancy(run):
    case = _Case(run, "trees", (0,) * 16384, 16384, _trees)
    plain, weighted, flat, root = 6142, 10238, 16382, 16383
    wanted = (root, weighted, plain, flat, root)
    case.page({}, (plain,), (0,))
    case.page({}, (weighted,), (0,))
    case.page({}, wanted, (0,)*5)
    # The second tree swaps the two halves and doubles right edges. Leaf i
    # therefore has weight 2**popcount(i XOR 1024). Paired edits cancel in
    # both ordinary sums but remain visible to the weighted reduction.
    case.page({0: 1, 15360: -1}, wanted, (1, 1, 0, 0, 1))
    case.page({1023: 1, 16383: -1}, ())
    case.page({}, wanted, (1025, 1025, 0, 0, 1025))
    case.page({16383: 3}, wanted, (5129, 5121, 4, 4, 5129))
    case.clear()
    case.page({}, wanted, (5129, 5121, 4, 4, 5129))
    # All ones give (1+2)**11. A later interior pair has weights 64 and 32.
    ones = {r + offset: 1 for offset in (0, 15360) for r in range(1024)}
    base = 3**11
    case.page(ones, wanted, (base+4096, base, 2048, 2048, base+4096))
    case.page({341: 2, 15360+341: 0}, wanted,
              (base+4128, base+32, 2048, 2048, base+4128))


class _Fan:
    __hash__ = None

    def __init__(self, size):
        self.last = size-1

    def __call__(self, q, read, ask):
        if q == 0:
            return read(self.last)
        if q == 1:
            return sum(i * read(i) for i in range(1, read(0)+1))
        return ask(1) + ask(0)


def _spans(run):
    for n in (63, 64, 65, 127, 128, 129, 1023, 1024, 1025,
              4095, 4096, 4097, 16383, 16384, 16385):
        case = _Case(run, f"span {n}", (0,) * n, 3, _Fan(n))
        end, mid = n-1, n//2
        case.page({}, ())
        case.page({}, (1, 2, 0))
        case.page({0: end}, (2, 1), (0, 0))
        # The new interior read is distinct even after folding modulo 1024.
        case.page({end-1: 1}, (2, 1), (end-1, end-1))
        case.page({end-1: 0, mid: 2, end: 1}, (2, 0, 1), (2*mid+end+1, 1, 2*mid+end))
        case.page({0: 1, 1: 7}, (1, 2, 1), (7, 8, 7))
        case.page({mid: -1, end: 0}, ())
        case.page({0: end}, (2, 1), (7-mid, 7-mid))
        case.page({mid-3: 1}, (2, 1), (4, 4))
        if n == 4097:
            case.page({i: i % 3 for i in reversed(range(1, n))}, (0, 2, 1, 2))
            case.page({end: 77}, (2, 1, 2))


class _Number(int):
    pass


class _Text(str):
    pass


class _Blob(bytes):
    pass


class _Tuple(tuple):
    pass


class _Dict(dict):
    pass


class _Stopped(Exception):
    pass


def _constant(q, read, ask):
    return (-LIMIT, LIMIT, b"\x00", None)[q]


class _Guard:
    """In checked-error cases one input selects a single documented violation."""

    __hash__ = None
    owner = None

    def __call__(self, q, read, ask):
        if q == 0:
            return read(65536)
        if q == 1:
            return read(0)
        if q == 3:
            return read(1024)
        if q == 4:
            return ask(2)
        mode = read(0)
        if mode == 0:
            return ask(0)
        if mode == 1:
            return read(-1)
        if mode == 2:
            return read(65537)
        if mode == 3:
            return read(True)
        if mode == 4:
            return ask(-1)
        if mode == 5:
            return ask(False)
        if mode == 6:
            return ask(3)  # Higher question, already requested.
        if mode == 7:
            return ask(2)
        if mode == 8:
            return True
        if mode == 9:
            return _Blob(b"x")
        if mode == 10:
            return LIMIT+1
        if mode == 11:
            return -LIMIT-1
        if mode == 12:
            raise _Stopped("synthetic interruption")
        if mode == 13:
            self.owner.apply({}, ())
        if mode == 14:
            self.owner.clear()
        return 0


def _checked(run):
    for initial, count, compute, kind in (
        ([], 0, _constant, TypeError), (_Tuple(), 0, _constant, TypeError),
        ((True,), 1, _constant, TypeError), ((None, _Text("x")), 1, _constant, TypeError),
        ((LIMIT+1,), 1, _constant, ValueError), ((-LIMIT-1,), 1, _constant, ValueError),
        ((), True, _constant, TypeError), ((), _Number(1), _constant, TypeError),
        ((), -1, _constant, ValueError), ((), 1, None, TypeError),
    ):
        _raises(kind, "constructor", run.make, initial, count, compute)
        run.counts["construction_errors"] += 1
    zero = _Case(run, "zero", (), 0, _constant)
    zero.page({}, ())
    zero.reject({}, (0,), IndexError)
    zero.reject({0: 1}, (), IndexError)
    fixed = _Case(run, "constant", (), 4, _constant)
    fixed.page({}, (3, 2, 1, 0, 3), (None, b"\x00", LIMIT, -LIMIT, None))

    compute = _Guard()
    case = _Case(run, "checked", (0,) * 65537, 5, compute)
    full = (3, 0, 4, 1, 2)
    case.page({1024: "keep", 65536: b"high"}, full)
    prefix = {65536: "should not commit"}
    invalid = [
        (_Dict(prefix), (), TypeError), (prefix, _Tuple((1,)), TypeError),
        (prefix, [1], TypeError), ({**prefix, -1: None}, (), IndexError),
        ({**prefix, 65537: 0}, (1,), IndexError),
        ({**prefix, True: 0}, (), TypeError), ({**prefix, _Number(2): 0}, (), TypeError),
        (prefix, (0, -1), IndexError), (prefix, (3, 5), IndexError),
        (prefix, (0, True), TypeError), (prefix, (1, _Number(0)), TypeError),
    ]
    for value in (False, _Text("x"), _Number(1), _Blob(b"x"), 0.0, [], LIMIT+1, -LIMIT-1):
        kind = ValueError if type(value) is int else TypeError
        invalid.append(({**prefix, 1024: value}, (), kind))
    for edits, requests, kind in invalid:
        case.reject(edits, requests, kind)
        case.page({}, full)
        case.clear()
        case.page({}, full)

    compute.owner = case.engine
    try:
        for mode, kind in enumerate((
            IndexError, IndexError, TypeError, IndexError, TypeError, ValueError,
            ValueError, TypeError, TypeError, ValueError, ValueError, _Stopped,
            RuntimeError, RuntimeError,
        ), 1):
            case.reject({0: mode, 65536: mode + 20}, full, kind, during=True)
            case.page({}, (0, 1, 3), (mode + 20, mode, "keep"))
            case.page({0: 0}, (4, 2, 0), (mode + 20,) * 3)
    finally:
        compute.owner = None


def _refcounted():
    if sys.implementation.name != "cpython" or not hasattr(sys, "getrefcount"):
        return False
    from sysconfig import get_config_var
    return get_config_var("Py_GIL_DISABLED") not in (1, "1")


def _released(run, cyclic, refcounted):
    compute = _Fan(1025)
    case = _Case(run, "lifetime", (0,) * 1025, 3, compute)
    if cyclic:
        compute.owner = case.engine
    edits, requests = {}, tuple([2, 2])
    if refcounted:
        before = sys.getrefcount(edits), sys.getrefcount(requests)
    case.batch = edits
    case.page({0: 1024, 1024: 1}, requests, (1025, 1025))
    case.batch = {}
    case.page({1: 1}, (1,), (1025,))
    if refcounted:
        after = sys.getrefcount(edits), sys.getrefcount(requests)
        _require(after == before, "retained a prior caller frame")
    case.clear()
    case.page({}, (0, 1, 2), (1, 1025, 1026))
    return weakref.ref(compute)


def _lifetimes(run):
    refcounted = _refcounted()
    for cyclic in (False, True):
        ref = _released(run, cyclic, refcounted)
        if cyclic or not refcounted:
            gc.collect()
        _require(ref() is None, f"retained callable, cycle={cyclic}")
        run.counts["lifetime_checks"] += 1


def exercise(make):
    """Check one factory with synthetic data and return deterministic counts."""
    run = _Run(make)
    _switches(run)
    _collisions(run)
    _depth(run)
    _checked(run)
    _lifetimes(run)
    _shared(run)
    _occupancy(run)
    _spans(run)
    return run.finish()
