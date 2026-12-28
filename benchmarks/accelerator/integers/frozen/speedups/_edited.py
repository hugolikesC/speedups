"""Exact ordered projection and reduction over complete tuples or explicit splices."""
from __future__ import annotations

from collections import OrderedDict
from typing import NamedTuple

from .accelerator import _stamp

__all__ = ("Edited", "EditStats")

_BLOCK = 32
_MIN = _BLOCK // 2
_PENDING = object()
_EMPTY = ((), (), ())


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


class _Block:
    __slots__ = ("items", "keys", "values", "size", "answer", "prior")
    height = 1

    def __init__(self, items, keys, values, prior=None):
        self.items, self.keys, self.values = items, keys, values
        self.size = len(items)
        self.answer = _PENDING
        self.prior = prior

    def part(self, a, b):
        return self.items[a:b], self.keys[a:b], self.values[a:b]


class _Pair:
    __slots__ = ("left", "right", "size", "height", "answer", "prior")

    def __init__(self, left, right, prior=None):
        self.left, self.right = left, right
        self.size = left.size + right.size
        self.height = max(left.height, right.height) + 1
        self.answer = _PENDING
        self.prior = prior


def _build(items, keys, values, a, b):
    if a == b:
        return None
    if b - a <= _BLOCK:
        entries = (_PENDING,) * (b - a) if values is None else values[a:b]
        return _Block(items[a:b], keys[a:b], entries)
    mid = (a + b) // 2
    return _Pair(_build(items, keys, values, a, mid), _build(items, keys, values, mid, b))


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


def _overwrite(node, at, items, keys, off, size):
    """Keep the topology and old summaries when lengths agree."""
    prior = node.prior if node.answer is _PENDING else node
    if node.height == 1:
        end = at + size
        new = keys[off:off + size]
        prev = node.keys[at:end]
        if new == prev:
            return node
        values = tuple(v if x == y else _PENDING
                       for x, y, v in zip(prev, new, node.values[at:end]))
        return _Block(node.items[:at] + items[off:off + size] + node.items[end:],
                      node.keys[:at] + new + node.keys[end:],
                      node.values[:at] + values + node.values[end:], prior)
    left, right = node.left, node.right
    first = max(0, min(size, left.size - at))
    if first:
        left = _overwrite(left, at, items, keys, off, first)
    if size > first:
        right = _overwrite(right, max(0, at - left.size), items, keys, off + first, size - first)
    if left is node.left and right is node.right:
        return node
    return _Pair(left, right, prior)


def _change(node, a, b, items, keys):
    if b - a == len(items):
        return _overwrite(node, a, items, keys, 0, len(items)) if items else node
    if node is None or (a == 0 and b == node.size):
        return _build(items, keys, None, 0, len(items))
    if node.size < _MIN:
        left, right = None, None
        x, y = node.part(0, a), node.part(b, node.size)
    else:
        left, x, y, right = _cut(node, a, b)
    middle = (x[0] + items + y[0], x[1] + keys + y[1], x[2] + (_PENDING,) * len(items) + y[2])
    # Keep every block at least half full except a sole small root.
    if 0 < len(middle[0]) < _MIN:
        if left:
            left, edge = _edge(left, True)
            middle = tuple(u + v for u, v in zip(edge, middle))
        elif right:
            right, edge = _edge(right, False)
            middle = tuple(u + v for u, v in zip(middle, edge))
    mid = _build(*middle, 0, len(middle[0]))
    return _join(_join(left, mid), right)


def _blocks(root, back=False):
    stack = [root] if root else []
    while stack:
        node = stack.pop()
        if node.height == 1:
            yield node
        elif back:
            stack.extend((node.left, node.right))
        else:
            stack.extend((node.right, node.left))


def _common(root, keys, limit, back=False):
    """Maximal matching edge with no overlap between the two ends."""
    seen = 0
    for block in _blocks(root, back):
        n = min(block.size, limit - seen)
        if not n:
            break
        if back:
            old = block.keys[-n:]
            new = keys[len(keys) - seen - n:len(keys) - seen]
        else:
            old = block.keys[:n]
            new = keys[seen:seen + n]
        if old == new:
            seen += n
            continue
        for i in (reversed(range(n)) if back else range(n)):
            if old[i] != new[i]:
                return seen
            seen += 1
    return seen


def _snapshot(root, items, keys):
    n = len(items)
    if not root:
        return _build(items, keys, None, 0, n), n
    limit = min(root.size, n)
    a = _common(root, keys, limit)
    tail = _common(root, keys, limit - a, True)
    return _change(root, a, root.size - tail, items[a:n - tail], keys[a:n - tail]), n - a - tail


def _same(a, b):
    return a is b or _stamp(a) == _stamp(b)


def _fold(project, merge, identity, items):
    """Reference fold. A callback's StopIteration must propagate to the caller."""
    if not items:
        return identity
    it = iter(items)
    result = project(next(it))
    _stamp(result)
    for item in it:
        value = project(item)
        _stamp(value)
        result = merge(result, value)
        _stamp(result)
    return result


class _Work:
    """One transaction. Only newly allocated nodes can have pending answers."""
    __slots__ = ("source", "capacity", "pending", "probe", "calls", "hits", "merges")

    def __init__(self, source, touched):
        self.source = source
        self.capacity = source._capacity
        self.pending = OrderedDict()
        self.probe = source._strategy == "auto" and touched > self.capacity
        self.calls = self.hits = self.merges = 0

    def project(self, item, key):
        if self.capacity:
            value = self.pending.get(key, _PENDING)
            if value is _PENDING:
                value = self.source._cache.get(key, _PENDING)
            if value is not _PENDING:
                self.hits += 1
                return value
        self.calls += 1
        value = self.source._project(item)
        _stamp(value)
        if self.capacity:
            if self.probe and self.calls == 32 and not self.hits:
                # A long run of distinct misses need not evict useful rows.
                self.capacity = 0
                self.pending.clear()
            else:
                if len(self.pending) >= self.capacity:
                    self.pending.popitem(last=False)
                self.pending[key] = value
        return value

    def merge(self, a, b):
        self.merges += 1
        result = self.source._merge(a, b)
        _stamp(result)
        return result

    def finish(self, node):
        if node is None:
            return self.source._identity
        if node.answer is not _PENDING:
            return node.answer
        prior = node.prior
        if node.height == 1:
            values = list(node.values)
            for i, value in enumerate(values):
                if value is _PENDING:
                    if prior and node.keys[i] == prior.keys[i]:
                        values[i] = prior.values[i]
                    else:
                        values[i] = self.project(node.items[i], node.keys[i])
            node.values = tuple(values)
            if prior and all(_same(x, y) for x, y in zip(values, prior.values)):
                result = prior.answer
            else:
                result = values[0]
                for value in values[1:]:
                    result = self.merge(result, value)
        else:
            a, b = self.finish(node.left), self.finish(node.right)
            if prior and a is prior.left.answer and b is prior.right.answer:
                result = prior.answer
            else:
                result = self.merge(a, b)
        if prior and _same(result, prior.answer):
            result = prior.answer
        node.answer, node.prior = result, None
        return result


class _Version(NamedTuple):
    root: _Block | _Pair | None
    items: tuple | None
    answer: object


def _keys(items):
    if type(items) is not tuple:
        raise TypeError("items must be a plain tuple")
    return tuple(map(_stamp, items))


class Edited:
    """Map then reduce an ordered sequence over snapshots and atomic splice batches.

    Callbacks must be pure and total over supported immutable values. The
    merge must be associative with a two-sided identity. Order is significant.
    Capacity bounds extra projection caching beyond the active sequence.
    Use one caller at a time.
    """

    __slots__ = ("_project", "_merge", "_identity", "_strategy", "_verify",
                 "_cache", "_capacity", "_current", "_busy", "__weakref__")

    def __init__(self, project, merge, identity, *, strategy="auto", verify=False, capacity=4096):
        if not callable(project) or not callable(merge):
            raise TypeError("project and merge must be callable")
        _stamp(identity)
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
        touched = 0
        if items is None:
            if old is None:
                raise RuntimeError("apply an initial sequence before editing")
            if direct or self._verify:
                items = old.items
                if items is None:
                    items = tuple(x for block in _blocks(root) for x in block.items)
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
                keys = _keys(data)
                if items is not None:
                    items = items[:a] + data + items[b:]
                if not direct:
                    root = _change(root, a, b, data, keys)
                n += len(data) - (b - a)
                touched += len(data)
        else:
            n = len(items)
            if direct or not old or items is not old.items:
                keys = _keys(items)
                if not direct:
                    root, touched = _snapshot(root, items, keys)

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
            if not direct and (tuple(k for block in _blocks(root) for k in block.keys)
                               != _keys(items)):
                raise AssertionError("incorrect sequence after edits")
            check = _fold(self._project, self._merge, self._identity, items)
            if not (_same(check, answer) and _same(self._merge(self._identity, check), check)
                    and _same(self._merge(check, self._identity), check)):
                raise AssertionError("check associativity, identity and purity")

        # Publish only after every validation, projection, merge and check.
        cache = self._cache
        for key, value in work.pending.items():
            if len(cache) >= self._capacity:
                cache.popitem(last=False)
            cache[key] = value
        report = EditStats(
            stats.calls + 1, stats.edits + len(edits), stats.direct_items + n,
            stats.projected + work.calls, stats.hits + work.hits,
            stats.reused + n - work.calls - work.hits, stats.merges + work.merges,
            stats.verified_items + (n if self._verify else 0), len(cache), n, route,
        )
        self._current = _Version(root, items, answer), report
        return answer
