"""Share pure per-piece transforms and ordered reductions across live documents."""

from collections import OrderedDict
from dataclasses import dataclass, field
from typing import NamedTuple
from weakref import WeakValueDictionary

__all__ = ("Store", "Stats")


class Stats(NamedTuple):
    hits: int
    misses: int
    evictions: int
    entries: int


@dataclass(frozen=True, eq=False, repr=False)
class _Op:
    name: str
    function: object
    parent: object
    reduction: bool
    empty: object
    tag: object = field(default_factory=object, init=False)


class _Leaf:
    __slots__ = ("data", "tag", "__weakref__")
    size = height = 1

    def __init__(self, data):
        self.data, self.tag = data, object()


class _Branch:
    __slots__ = ("left", "right", "size", "height", "tag", "__weakref__")

    def __init__(self, left, right):
        self.left, self.right = left, right
        self.size = left.size + right.size
        self.height = max(left.height, right.height) + 1
        self.tag = object()


class _Trees:
    """Persistent AVL sequences. Only a live node keeps its canonical entry alive."""

    def __init__(self):
        self.leaves = WeakValueDictionary()
        self.pairs = WeakValueDictionary()

    def pieces(self, stream):
        if isinstance(stream, bytes):
            raise TypeError("pass an iterable of pieces, for example [data]")
        result = []
        for data in stream:
            if type(data) is not bytes:
                raise TypeError("each piece must be plain bytes")
            node = self.leaves.get(data)
            if node is None:
                node = self.leaves[data] = _Leaf(data)
            result.append(node)
        return result

    def branch(self, a, b):
        key = a.tag, b.tag
        node = self.pairs.get(key)
        if node is None:
            node = self.pairs[key] = _Branch(a, b)
        return node

    def build(self, items, lo, hi):
        if lo == hi:
            return None
        if hi == lo + 1:
            return items[lo]
        mid = (lo + hi) // 2
        return self.branch(self.build(items, lo, mid), self.build(items, mid, hi))

    def patch(self, root, offset, items):
        """Equal-length substitution preserves shape. Offset is relative to this node."""
        if root.height == 1:
            return items[-offset]
        a, b = root.left, root.right
        cut = a.size
        if offset < cut:
            a = self.patch(a, offset, items)
        if offset + len(items) > cut:
            b = self.patch(b, offset - cut, items)
        return root if a is root.left and b is root.right else self.branch(a, b)

    def balance(self, a, b):
        # A join changed one child's height by at most one.
        node = self.branch
        if a.height > b.height + 1:
            x, y = a.left, a.right
            if x.height >= y.height:
                return node(x, node(y, b))
            return node(node(x, y.left), node(y.right, b))
        if b.height > a.height + 1:
            x, y = b.left, b.right
            if y.height >= x.height:
                return node(node(a, x), y)
            return node(node(a, x.left), node(x.right, y))
        return node(a, b)

    def join(self, a, b):
        if a is None or b is None:
            return b if a is None else a
        if a.height > b.height + 1:
            return self.balance(a.left, self.join(a.right, b))
        if b.height > a.height + 1:
            return self.balance(self.join(a, b.left), b.right)
        return self.branch(a, b)

    def split(self, root, i):
        if i == 0:
            return None, root
        if i == root.size:
            return root, None
        a, b = root.left, root.right
        if i < a.size:
            prefix, rest = self.split(a, i)
            return prefix, self.join(rest, b)
        if i > a.size:
            rest, suffix = self.split(b, i - a.size)
            return self.join(a, rest), suffix
        return a, b


class Store:
    """One shared, bounded LRU. Keep operation handles alive while using a plan."""

    def __init__(self, max_entries=65536):
        if type(max_entries) is not int or max_entries < 0:
            raise ValueError("expected a nonnegative integer capacity")
        self._limit = max_entries
        self._ops = WeakValueDictionary()
        self._trees = _Trees()
        self._cache = OrderedDict()
        self._busy = False
        self.clear()

    def _idle(self):
        if self._busy:
            raise RuntimeError("nested store mutation or evaluation")

    @property
    def stats(self):
        return Stats(self._hits, self._misses, self._evictions, len(self._cache))

    def clear(self):
        """Forget all result entries and reset counters. Documents and plans survive."""
        self._idle()
        self._busy = True
        try:
            self._cache.clear()
            self._hits = self._misses = self._evictions = 0
        finally:
            self._busy = False

    def _check(self, op, reduction):
        if type(op) is not _Op or op.reduction != reduction or self._ops.get(op.name) is not op:
            raise ValueError("wrong operation kind or store")

    def _register(self, name, fn, parent, reduction, empty):
        self._idle()
        if type(name) is not str or not name or name in self._ops:
            raise ValueError("supply a unique nonempty operation name")
        if not callable(fn):
            raise TypeError("expected a callable")
        if reduction or parent is not None:
            self._check(parent, False)
        op = self._ops[name] = _Op(name, fn, parent, reduction, empty)
        return op

    def map(self, name, function, parent=None):
        """Apply function to each piece, or to the result of its parent map."""
        return self._register(name, function, parent, False, None)

    def reduce(self, name, source, merge, empty):
        """Reduce a map's outputs in order with an associative merge and identity."""
        return self._register(name, merge, source, True, empty)

    def document(self, pieces=()):
        self._idle()
        self._busy = True
        try:
            items = self._trees.pieces(pieces)
            return _Document(self, self._trees.build(items, 0, len(items)))
        finally:
            self._busy = False

    def _hit(self, key):
        if key in self._cache:
            self._cache.move_to_end(key)
            self._hits += 1
            return True
        self._misses += 1
        return False

    def _save(self, key, answer):
        if self._limit:
            self._cache[key] = answer
            if len(self._cache) > self._limit:
                self._cache.popitem(last=False)
                self._evictions += 1
        return answer

    def _mapped(self, leaf, op, local):
        pending = []
        while op is not None:
            if local is not None and op in local:
                value = local[op]
                break
            key = op.tag, leaf.tag
            if self._hit(key):
                value = self._cache[key]
                if local is not None:
                    local[op] = value
                break
            pending.append((op, key))
            op = op.parent
        else:
            value = leaf.data
        for op, key in reversed(pending):
            value = self._save(key, op.function(value))
            if local is not None:
                local[op] = value
        return value

    def _one(self, node, op):
        if node.height == 1:
            return self._mapped(node, op.parent, None)
        key = op.tag, node.tag
        if self._hit(key):
            return self._cache[key]
        answer = op.function(self._one(node.left, op), self._one(node.right, op))
        return self._save(key, answer)

    def _many(self, node, ops):
        if len(ops) == 1:
            return [self._one(node, ops[0])]
        if node.height == 1:
            # Even with a zero-size LRU, evaluate a shared prefix once at this leaf.
            local = {}
            return [self._mapped(node, op.parent, local) for op in ops]
        result = [None] * len(ops)
        missing, slots = [], []
        for i, op in enumerate(ops):
            key = op.tag, node.tag
            if self._hit(key):
                result[i] = self._cache[key]
            else:
                missing.append(op)
                slots.append(i)
        if missing:
            a = self._many(node.left, missing)
            b = self._many(node.right, missing)
            for i, op, x, y in zip(slots, missing, a, b):
                result[i] = self._save((op.tag, node.tag), op.function(x, y))
        return result


def _walk(root):
    if root is None:
        return
    if root.height == 1:
        yield root.data
    else:
        yield from _walk(root.left)
        yield from _walk(root.right)


def _position(index, end):
    if type(index) is not int:
        raise TypeError("piece offsets must be plain integers")
    if not 0 <= index <= end:
        raise IndexError("piece offset out of bounds")


class _Document:
    def __init__(self, store, root):
        self._store, self._root = store, root

    def __iter__(self):
        return _walk(self._root)

    def __len__(self):
        return self._root.size if self._root is not None else 0

    def fork(self):
        """Start an independent document at the same immutable root."""
        return _Document(self._store, self._root)

    def replace(self, start, stop, pieces=()):
        """Replace the half-open range of pieces. Validate before changing the root."""
        store = self._store
        store._idle()
        _position(stop, len(self))
        _position(start, stop)
        store._busy = True
        try:
            tree = store._trees
            items = tree.pieces(pieces)
            if len(items) == stop - start:
                if items:
                    self._root = tree.patch(self._root, start, items)
                return
            added = tree.build(items, 0, len(items))
            left, rest = tree.split(self._root, start)
            _, right = tree.split(rest, stop - start)
            self._root = tree.join(tree.join(left, added), right)
        finally:
            store._busy = False

    def move(self, start, stop, dest):
        """Insert [start, stop) at dest in the sequence after its removal."""
        self._store._idle()
        _position(stop, len(self))
        _position(start, stop)
        n = stop - start
        _position(dest, len(self) - n)
        if n and dest != start:
            tree = self._store._trees
            a, b = tree.split(self._root, start)
            moved, c = tree.split(b, n)
            a, b = tree.split(tree.join(a, c), dest)
            self._root = tree.join(tree.join(a, moved), b)

    def results(self, *reductions):
        """Return an ordered tuple, sharing work even across different reductions."""
        store = self._store
        store._idle()
        for op in reductions:
            store._check(op, True)
        if not reductions:
            return ()
        if self._root is None:
            return tuple(op.empty for op in reductions)
        store._busy = True
        try:
            if len(reductions) == 1:
                return (store._one(self._root, reductions[0]),)
            unique = list(dict.fromkeys(reductions))
            result = store._many(self._root, unique)
            if len(unique) == len(reductions):
                return tuple(result)
            by_op = dict(zip(unique, result))
            return tuple(by_op[op] for op in reductions)
        finally:
            store._busy = False
