"""Exact ordered projection and reduction over complete tuples or explicit splices."""
from __future__ import annotations

from collections import OrderedDict
from functools import reduce
from itertools import chain
from operator import add, indexOf, is_
from typing import NamedTuple

from .accelerator import _stamp

__all__ = ("Edited", "EditStats")

_BLOCK = 32
_MIN = _BLOCK // 2
_PENDING = object()
_EMPTY = ((), ())


class EditStats(NamedTuple):
    """Successful cumulative work, live cache and sequence sizes, and last route."""

    calls: int = 0
    edits: int = 0
    direct_items: int = 0
    projected: int = 0
    hits: int = 0
    reused: int = 0
    merges: int = 0
    verified_items: int = 0
    entries: int = 0
    length: int = 0
    strategy: str = "empty"


def _check(value):
    """Validate without building a nested key or invoking unknown methods."""
    kind = type(value)
    if kind is int or kind is str or kind is bytes or value is None:
        return
    if kind is tuple:
        for item in value:
            if type(item) is not int:
                _check(item)
    elif kind is not float and kind is not bool and kind is not complex:
        raise TypeError("expected plain immutable values")


def _same(a, b):
    # At least one operand is already valid. Equal implies both are valid.
    if a is b:
        return True
    kind = type(a)
    if kind is not type(b):
        return False
    if kind is tuple:
        if len(a) != len(b):
            return False
        for x, y in zip(a, b):
            if x is not y and not _same(x, y):
                return False
        return True
    if kind is float or kind is complex:
        return _stamp(a) == _stamp(b)
    return a == b


def _edge_match(a, b, limit, back=False):
    # Let CPython's iterator loop compare reused objects before testing values.
    pairs = map(is_, reversed(a), reversed(b)) if back else map(is_, a, b)
    try:
        i = indexOf(pairs, False)
    except ValueError:
        return limit
    while i < limit:
        k = -1 - i if back else i
        if not _same(a[k], b[k]):
            break
        i += 1
    return min(i, limit)


class _Plain:
    """Python implementations of the optional extension's checked operations."""

    check = staticmethod(_check)
    same = staticmethod(_same)

    @staticmethod
    def edges(a, b):
        limit = min(len(a), len(b))
        head = _edge_match(a, b, limit)
        tail = _edge_match(a, b, limit - head, True) if head < limit else 0
        return head, tail

    @staticmethod
    def retain(a, b, values, missing):
        if all(map(is_, a, b)):
            return True
        if values is None:
            return True if _same(a, b) else None
        result = []
        changed = kept = False
        for x, y, value in zip(a, b, values):
            if x is y or (x == y if type(x) is int and type(y) is int else _same(x, y)):
                result.append(value)
                kept = True
            else:
                result.append(missing)
                changed = True
        if not changed:
            return True
        return tuple(result) if kept else None

    @staticmethod
    def cached(items, pending, committed):
        # These are the only keys where a raw value is its own exact stamp.
        for item in items:
            if type(item) is not int and type(item) is not str and item is not None:
                return None
        try:
            return tuple(map((pending or committed).__getitem__, items))
        except KeyError:
            return None

    @staticmethod
    def project(fn, items):
        # A plain map(fn, items) would swallow a callback's StopIteration.
        result = []
        for item in items:
            value = fn(item)
            if type(value) is not int:
                _check(value)
            result.append(value)
        return tuple(result)

    @staticmethod
    def fold(merge, values):
        it = iter(values)
        result = next(it)
        for value in it:
            result = merge(result, value)
            if type(result) is not int:
                _check(result)
        return result


class _Block:
    __slots__ = ("items", "values", "size", "answer", "prior")
    height = 1

    def __init__(self, items, values=None, prior=None):
        self.items, self.values = items, values
        self.size = len(items)
        self.answer = _PENDING
        self.prior = prior

    def part(self, a, b):
        return (self.items[a:b],
                (_PENDING,) * (b - a) if self.values is None else self.values[a:b])


class _Pair:
    __slots__ = ("left", "right", "size", "height", "answer", "prior")

    def __init__(self, left, right, prior=None):
        self.left, self.right = left, right
        self.size = left.size + right.size
        self.height = max(left.height, right.height) + 1
        self.answer = _PENDING
        self.prior = prior


def _build(items, values, a, b):
    if a == b:
        return None
    if b - a <= _BLOCK:
        return _Block(items[a:b], None if values is None else values[a:b])
    mid = (a + b) // 2
    return _Pair(_build(items, values, a, mid), _build(items, values, mid, b))


def _balance(a, b):
    """Restore the AVL height bound at a join. Preserve left-to-right order."""
    if a.height > b.height + 1:
        x, y = a.left, a.right
        if x.height >= y.height:
            return _Pair(x, _Pair(y, b))
        return _Pair(_Pair(x, y.left), _Pair(y.right, b))
    if b.height > a.height + 1:
        y, z = b.left, b.right
        if z.height >= y.height:
            return _Pair(_Pair(a, y), z)
        return _Pair(_Pair(a, y.left), _Pair(y.right, z))
    return _Pair(a, b)


def _join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a.height > b.height + 1:
        return _balance(a.left, _join(a.right, b))
    if b.height > a.height + 1:
        return _balance(_join(a, b.left), b.right)
    return _Pair(a, b)


def _edge(node, last):
    if node.height == 1:
        return None, node.part(0, node.size)
    if last:
        rest, block = _edge(node.right, True)
        return _join(node.left, rest), block
    rest, block = _edge(node.left, False)
    return _join(rest, node.right), block


def _cut(node, a, b):
    """Keep untouched subtrees and the fragments of both boundary blocks."""
    if b == 0:
        return None, _EMPTY, _EMPTY, node
    if a == node.size:
        return node, _EMPTY, _EMPTY, None
    if a == 0 and b == node.size:
        return None, _EMPTY, _EMPTY, None
    if node.height == 1:
        return None, node.part(0, a), node.part(b, node.size), None
    left, right = node.left, node.right
    m = left.size
    if b <= m:
        pre, x, y, post = _cut(left, a, b)
        return pre, x, y, _join(post, right)
    if a >= m:
        pre, x, y, post = _cut(right, a - m, b - m)
        return _join(left, pre), x, y, post
    pre, x, _, _ = _cut(left, a, m)
    _, _, y, post = _cut(right, 0, b - m)
    return pre, x, y, post


def _overwrite(node, at, items, off, size, ops):
    """Patch an equal-length range and keep the order and shape of the tree."""
    prior = node.prior if node.answer is _PENDING else node
    if node.height == 1:
        new = items[off:off + size]
        if size != node.size:
            new = node.items[:at] + new + node.items[at + size:]
        base = prior if prior is not None else node
        values = ops.retain(base.items, new, base.values, _PENDING)
        if values is True:
            return base
        return _Block(new, values, prior)
    left, right = node.left, node.right
    first = max(0, min(size, left.size - at))
    if first:
        left = _overwrite(left, at, items, off, first, ops)
    if size > first:
        right = _overwrite(right, max(0, at - left.size), items, off + first, size - first, ops)
    if left is node.left and right is node.right:
        return node
    return _Pair(left, right, prior)


def _change(node, a, b, items, ops):
    if b - a == len(items):
        return _overwrite(node, a, items, 0, len(items), ops) if items else node
    if node is None or (a == 0 and b == node.size):
        return _build(items, None, 0, len(items))
    if node.size < _MIN:
        left, right = None, None
        x, y = node.part(0, a), node.part(b, node.size)
    else:
        left, x, y, right = _cut(node, a, b)
    if len(items) >= 2 * _BLOCK:
        # Only the two boundaries mix old values with pending ones. Leave the
        # wide interior entirely fresh for bulk construction and projection.
        i, j = 0, len(items)
        if x[0]:
            i = max(0, _MIN - len(x[0]))
            left = _join(left, _Block(x[0] + items[:i], x[1] + (_PENDING,) * i))
        if y[0]:
            m = max(0, _MIN - len(y[0]))
            j -= m
            right = _join(_Block(items[j:] + y[0], (_PENDING,) * m + y[1]), right)
        mid = _build(items, None, i, j)
    else:
        middle = x[0] + items + y[0], x[1] + (_PENDING,) * len(items) + y[1]
        if 0 < len(middle[0]) < _MIN:
            if left:
                left, edge = _edge(left, True)
                middle = tuple(u + v for u, v in zip(edge, middle))
            elif right:
                right, edge = _edge(right, False)
                middle = tuple(u + v for u, v in zip(middle, edge))
        mid = _build(*middle, 0, len(middle[0]))
    return _join(_join(left, mid), right)


def _blocks(root):
    stack = [root] if root else []
    while stack:
        node = stack.pop()
        if node.height == 1:
            yield node
        else:
            stack.extend((node.right, node.left))


def _sparse(old, new, lo, hi):
    """Split a few distant replacements without visiting every item in Python."""
    flags = map(is_, old[lo:hi], new[lo:hi])
    first = last = None
    result = []
    pos = lo
    for _ in range(33):
        try:
            pos += indexOf(flags, False)
        except ValueError:
            if result:
                result.append((first, last + 1, new[first:last + 1]))
                return result
            return None
        if first is None:
            first = pos
        elif pos - last > _BLOCK:
            result.append((first, last + 1, new[first:last + 1]))
            first = pos
        last = pos
        pos += 1
    return None


def _shift(old, new, lo, end, stop, ops):
    """Look for a long shared prefix-to-suffix or suffix-to-prefix window."""
    # Short probes only propose alignments. Require exact equality of the
    # entire retained region. Limit both probe count and failed full checks.
    limit = min(end, stop) - lo
    same = ops.same
    attempts = 4
    for trim in range(1, min(256, limit // 4) + 1):
        n = limit - trim
        a, b, mid = end - n, stop - n, n // 2
        if (same(old[a], new[lo]) and same(old[end - 1], new[lo + n - 1])
                and same(old[a + mid], new[lo + mid])
                and same(old[a:a + 16], new[lo:lo + 16])):
            if same(old[a:end], new[lo:lo + n]):
                return ((lo, a, ()), (lo + n, lo + n, new[lo + n:stop]))
            attempts -= 1
        if (attempts and same(old[lo], new[b]) and same(old[lo + n - 1], new[stop - 1])
                and same(old[lo + mid], new[b + mid])
                and same(old[lo:lo + 16], new[b:b + 16])):
            if same(old[lo:lo + n], new[b:stop]):
                return ((lo + n, end, ()), (lo, lo, new[lo:b]))
            attempts -= 1
        if attempts <= 0:
            break
    return None


def _discover(old, new, ops):
    if old is new:
        return ()
    lo, tail = ops.edges(old, new)
    end, stop = len(old) - tail, len(new) - tail
    if lo == end == stop:
        return ()
    if min(end, stop) - lo >= 4 * _BLOCK:
        if end == stop:
            edits = _sparse(old, new, lo, stop)
            if edits:
                return edits
        edits = _shift(old, new, lo, end, stop, ops)
        if edits:
            return edits
    return ((lo, end, new[lo:stop]),)


def _flatten(root):
    return tuple(chain.from_iterable(block.items for block in _blocks(root)))


def _fold(project, merge, identity, items):
    """Independent left fold with a check after every callback."""
    if not items:
        return identity
    it = iter(items)
    result = project(next(it))
    _check(result)
    for item in it:
        value = project(item)
        _check(value)
        result = merge(result, value)
        _check(result)
    return result


class _Work:
    """One transaction. Only newly allocated nodes can have pending answers."""
    __slots__ = ("source", "capacity", "pending", "probe", "calls", "hits", "merges",
                 "ops", "closed")

    def __init__(self, source, touched):
        self.source = source
        self.ops = source._ops
        self.capacity = source._capacity
        self.pending = OrderedDict()
        self.probe = source._strategy == "auto" and touched > self.capacity
        self.calls = self.hits = self.merges = 0
        fn = source._merge
        # These exact built-ins are closed over the allowed plain values
        # whenever they succeed. Never special-case wrappers or overloads.
        self.closed = fn is add or fn is min or fn is max

    def _one(self, item):
        if self.capacity:
            key = item if type(item) is int or type(item) is str or item is None else _stamp(item)
            value = self.pending.get(key, _PENDING)
            if value is _PENDING:
                value = self.source._cache.get(key, _PENDING)
            if value is not _PENDING:
                self.hits += 1
                return value
        self.calls += 1
        value = self.source._project(item)
        self.ops.check(value)
        if self.capacity:
            if self.probe and self.calls == 32 and not self.hits:
                self.capacity = 0
                self.pending.clear()
            else:
                if len(self.pending) >= self.capacity:
                    self.pending.popitem(last=False)
                self.pending[key] = value
        return value

    def _fill(self, items, values):
        if values is None:
            if not self.capacity:
                self.calls += len(items)
                return self.ops.project(self.source._project, items)
            if (self.ops is not _Plain and (self.hits or not self.probe)
                    and len(self.pending) + len(items) <= self.capacity):
                # The block fits even if every item misses. No eviction or
                # adaptive decision can be due before the block finishes.
                ready, misses = self.ops.memo(self.source._project, items, self.pending,
                                              self.source._cache, _stamp)
                self.calls += misses
                self.hits += len(items) - misses
                return ready
            if self.hits:
                ready = self.ops.cached(items, self.pending, self.source._cache)
                if ready is not None:
                    self.hits += len(items)
                    return ready
            return tuple([self._one(item) for item in items])
        out = list(values)
        for i, value in enumerate(out):
            if value is _PENDING:
                out[i] = self._one(items[i])
        return tuple(out)

    def finish(self, node):
        if node is None:
            return self.source._identity
        if node.answer is not _PENDING:
            return node.answer
        prior = node.prior
        if node.height == 1:
            values = node.values = self._fill(node.items, node.values)
            if prior and self.ops.same(values, prior.values):
                result = prior.answer
            else:
                self.merges += len(values) - 1
                merge = self.source._merge
                result = reduce(merge, values) if self.closed else self.ops.fold(merge, values)
        else:
            a, b = self.finish(node.left), self.finish(node.right)
            if prior and a is prior.left.answer and b is prior.right.answer:
                result = prior.answer
            else:
                self.merges += 1
                result = self.source._merge(a, b)
                if not self.closed:
                    self.ops.check(result)
        if prior and result is not prior.answer and self.ops.same(result, prior.answer):
            result = prior.answer
        node.answer, node.prior = result, None
        return result

    def publish(self):
        cache = self.source._cache
        if self.pending:
            if not cache or len(self.pending) == self.capacity:
                self.source._cache = cache = self.pending
            else:
                for _ in range(len(cache) + len(self.pending) - self.capacity):
                    cache.popitem(last=False)
                cache.update(self.pending)
        return len(cache)


class _Version(NamedTuple):
    root: _Block | _Pair | None
    items: tuple | None
    answer: object


class Edited:
    """Map then reduce an ordered sequence over snapshots and atomic splice batches.

    Callbacks must be pure and total over supported immutable values. The
    merge must be associative with a two-sided identity. Order is significant.
    Capacity bounds extra projection caching beyond the active sequence.
    Use one caller at a time.
    """

    __slots__ = ("_project", "_merge", "_identity", "_strategy", "_verify",
                 "_cache", "_capacity", "_ops", "_current", "_busy", "__weakref__")

    def __init__(self, project, merge, identity, *, strategy="auto", verify=False, capacity=4096,
                 native=None):
        if not callable(project) or not callable(merge):
            raise TypeError("project and merge must be callable")
        self._ops = _Plain if native is None else native
        self._ops.check(identity)
        if type(strategy) is not str or type(verify) is not bool or type(capacity) is not int:
            raise TypeError("expected a str strategy, bool verify and int capacity")
        if strategy not in ("auto", "direct", "reuse") or capacity < 0:
            raise ValueError("unknown strategy or negative capacity")
        self._project, self._merge, self._identity = project, merge, identity
        self._strategy, self._verify, self._capacity = strategy, verify, capacity
        self._current = None, EditStats()
        self._cache = OrderedDict()
        self._busy = False

    @property
    def backend(self):
        """Which implementation checks and reduces the individual blocks."""
        return "python" if self._ops is _Plain else "native"

    @property
    def stats(self) -> EditStats:
        return self._current[1]

    def clear(self) -> None:
        """Release the sequence and projection cache. Keep cumulative counters."""
        if self._busy:
            raise RuntimeError("Edited already in use")
        self._busy = True
        try:
            stats = self.stats._replace(length=0, entries=0, strategy="empty")
            self._cache.clear()
            self._current = None, stats
        finally:
            self._busy = False

    def apply(self, items: tuple):
        """Reduce one complete plain tuple. The empty tuple yields the identity."""
        if type(items) is not tuple:
            raise TypeError("items must be a plain tuple")
        return self._run(items, ())

    def edit(self, begin: int, end: int, replacement: tuple):
        """Replace the current half-open interval [begin, end)."""
        return self._run(None, ((begin, end, replacement),))

    def batch(self, edits: tuple):
        """Apply sequential (begin, end, replacement) triples atomically."""
        if type(edits) is not tuple:
            raise TypeError("edits must be a plain tuple")
        return self._run(None, edits)

    def _run(self, items, edits):
        if self._busy:
            raise RuntimeError("Edited already in use")
        self._busy = True
        try:
            return self._advance(items, edits)
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
        finally:
            self._busy = False

    def _advance(self, items, edits):
        old, stats = self._current
        direct = self._strategy == "direct"
        root = old.root if old else None
        ops = self._ops
        touched = 0
        if items is None:
            if old is None:
                raise RuntimeError("apply an initial sequence before editing")
            if direct or self._verify:
                items = old.items
            n = stats.length
            for edit in edits:
                if type(edit) is not tuple:
                    raise TypeError("each edit must be a plain tuple")
                if len(edit) != 3:
                    raise ValueError("each edit must contain three arguments")
                a, b, data = edit
                if type(a) is not int or type(b) is not int:
                    raise TypeError("offsets must be plain integers")
                if not 0 <= a <= b <= n:
                    raise ValueError("invalid item interval")
                if type(data) is not tuple:
                    raise TypeError("replacement must be a plain tuple")
                ops.check(data)
                if items is not None:
                    items = items[:a] + data + items[b:]
                if not direct:
                    root = _change(root, a, b, data, ops)
                n += len(data) - (b - a)
                touched += len(data)
        else:
            n = len(items)
            if direct or not old:
                ops.check(items)
                if not direct:
                    root = _build(items, None, 0, n)
                    touched = n
            else:
                prior = old.items if old.items is not None else _flatten(root)
                for a, b, data in _discover(prior, items, ops):
                    ops.check(data)
                    root = _change(root, a, b, data, ops)
                    touched += len(data)

        work = _Work(self, touched)
        if direct:
            answer = _fold(self._project, self._merge, self._identity, items)
            work.calls, work.merges = n, max(0, n - 1)
            route = "direct"
        elif old and root is old.root:
            if items is None:
                items = old.items
            answer, route = old.answer, "replay"
        else:
            answer = work.finish(root)
            route = "build" if work.calls + work.hits == n else "patch"

        if self._verify:
            if not direct and _stamp(_flatten(root)) != _stamp(items):
                raise AssertionError("incorrect sequence after edits")
            check = _fold(self._project, self._merge, self._identity, items)
            expected = _stamp(check)
            if not (expected == _stamp(answer) == _stamp(self._merge(self._identity, check))
                    == _stamp(self._merge(check, self._identity))):
                raise AssertionError("check associativity, identity and purity")

        # Publish only after every validation, projection, merge and check.
        entries = work.publish()
        report = EditStats(
            stats.calls + 1, stats.edits + len(edits), stats.direct_items + n,
            stats.projected + work.calls, stats.hits + work.hits,
            stats.reused + n - work.calls - work.hits, stats.merges + work.merges,
            stats.verified_items + (n if self._verify else 0), entries, n, route,
        )
        self._current = _Version(root, items, answer), report
        return answer
