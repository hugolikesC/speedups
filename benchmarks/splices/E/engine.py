"""An ordered reduction tree for editable bytes and opaque summaries."""

from bisect import bisect_left, bisect_right


_MIN_BYTES = 512
_TARGET = 1024
_MAX_BYTES = 2048
_MIN_FANOUT = 3
_MAX_FANOUT = 8


class _Leaf:
    __slots__ = ("data", "size", "total")
    kids = None

    def __init__(self, data, scan):
        self.data = data
        self.size = len(data)
        self.total = scan(data)


class _Branch:
    __slots__ = ("kids", "size", "ends", "tree", "total")

    def __init__(self, kids, merge):
        self.kids = kids
        # Child summaries occupy [base, base + count). Array positions,
        # never the summaries themselves, determine which slots are live.
        base = 1 << (len(kids) - 1).bit_length()
        tree = [None] * base
        ends = []
        size = 0
        for child in kids:
            size += child.size
            ends.append(size)
            tree.append(child.total)
        self.size = size
        self.ends = ends
        self.tree = tree
        limit = len(tree)
        while base > 1:
            for i in range(base, limit - 1, 2):
                tree[i >> 1] = merge(tree[i], tree[i + 1])
            if limit & 1:
                tree[limit >> 1] = tree[limit - 1]
            base >>= 1
            limit = (limit + 1) >> 1
        self.total = tree[1]

    def refresh(self, index, delta, merge):
        """Recompute just the reduction path from one child."""
        if delta:
            self.size += delta
            ends = self.ends
            for j in range(index, len(ends)):
                ends[j] += delta
        tree = self.tree
        limit = len(tree)
        pos = limit - len(self.kids) + index
        result = self.kids[index].total
        tree[pos] = result
        while pos > 1:
            if pos & 1:
                result = merge(tree[pos - 1], result)
            elif pos + 1 < limit:
                result = merge(result, tree[pos + 1])
            pos >>= 1
            limit = (limit + 1) >> 1
            tree[pos] = result
        self.total = result


def _small(node):
    if node.kids is None:
        return node.size < _MIN_BYTES
    return len(node.kids) < _MIN_FANOUT


def _pieces(node, start, stop, backwards):
    """Visit the overlapping bytes in leaf order or reverse leaf order."""
    kids = node.kids
    if kids is None:
        yield node.data[start:stop]
        return
    ends = node.ends
    first = bisect_right(ends, start)
    last = bisect_left(ends, stop)
    indices = range(last, first - 1, -1) if backwards else range(first, last + 1)
    for i in indices:
        base = ends[i - 1] if i else 0
        yield from _pieces(kids[i], max(start - base, 0),
                           min(stop, ends[i]) - base, backwards)


def _trim(root, start, stop, data):
    """Leave matching boundary pieces in the tree, including on full rewrites."""
    lo = 0
    hi = len(data)
    for piece in _pieces(root, start, stop, False):
        if not data.startswith(piece, lo):
            break
        lo += len(piece)
    start += lo
    if start < stop and lo < hi:
        for piece in _pieces(root, start, stop, True):
            if not data.endswith(piece, lo, hi):
                break
            hi -= len(piece)
        stop -= len(data) - hi
    return start, stop, data[lo:hi]


class _Engine:
    __slots__ = ("_scan", "_merge", "_root", "__weakref__")

    def __init__(self, initial, scan, merge):
        self._scan = scan
        self._merge = merge
        self._root = self._finish(self._leaves(initial))

    def value(self):
        return self._root.total

    def _leaves(self, data):
        n = len(data)
        if n <= _MAX_BYTES:
            return [_Leaf(data, self._scan)] if n else []
        # Leave slack for subsequent inserts. Even cuts avoid a short tail.
        count = (n + _TARGET // 2) // _TARGET
        return [_Leaf(data[n * i // count:n * (i + 1) // count], self._scan)
                for i in range(count)]

    def _parents(self, kids):
        n = len(kids)
        if n <= _MAX_FANOUT:
            return [_Branch(kids, self._merge)] if n else []
        count = (n + _MAX_FANOUT - 1) // _MAX_FANOUT
        return [_Branch(kids[n * i // count:n * (i + 1) // count], self._merge)
                for i in range(count)]

    def _finish(self, nodes):
        if not nodes:
            return _Leaf(b"", self._scan)
        while len(nodes) > 1:
            nodes = self._parents(nodes)
        root = nodes[0]
        while root.kids is not None and len(root.kids) == 1:
            root = root.kids[0]
        return root

    def _repair(self, nodes):
        """Pool a short node with a neighbor, repairing their seam first."""
        i = 0
        while len(nodes) > 1 and i < len(nodes):
            if not _small(nodes[i]):
                i += 1
                continue
            i = max(0, i - 1)
            a, b = nodes[i:i + 2]
            if a.kids is None:
                if a.size + b.size <= _MAX_BYTES:
                    # These are adjacent surviving bytes, both already scanned.
                    a.data += b.data
                    a.size += b.size
                    a.total = self._merge(a.total, b.total)
                    pair = [a]
                else:
                    pair = self._leaves(a.data + b.data)
            else:
                pair = self._parents(self._repair(a.kids + b.kids))
            nodes[i:i + 2] = pair
        return nodes

    def _splice(self, node, start, stop, data):
        """Return None for no change, the updated node, or a same-level list."""
        if not data and start == 0 and stop == node.size:
            return []
        delta = len(data) + start - stop
        kids = node.kids
        if kids is None:
            old = node.data
            if not delta and old.startswith(data, start):
                return None
            size = node.size + delta
            if size <= _MAX_BYTES and (size >= _MIN_BYTES or node is self._root):
                node.data = old[:start] + data + old[stop:]
                if start == stop and node.size >= _MIN_BYTES and start in (0, node.size):
                    # An edge insertion preserves the entire old block.
                    added = self._scan(data)
                    node.total = (self._merge(node.total, added) if start
                                  else self._merge(added, node.total))
                else:
                    node.total = self._scan(node.data)
                node.size = size
                return node
            if start == stop and min(node.size, len(data)) >= _MIN_BYTES:
                if start == 0:
                    return self._leaves(data) + [node]
                if start == node.size:
                    return [node] + self._leaves(data)
            return self._leaves(old[:start] + data + old[stop:])

        # An insertion at the end belongs to the last child. An exclusive
        # stop on a boundary keeps the following child completely intact.
        ends = node.ends
        i = bisect_right(ends, start, 0, len(kids) - 1)
        left = kids[i]
        lo = start - (ends[i - 1] if i else 0)
        if stop <= ends[i]:
            part = self._splice(left, lo, stop - start + lo, data)
            if part is None:
                return None
            if part is left or (len(part) == 1 and not _small(part[0])):
                if part is not left:
                    kids[i] = part[0]
                node.refresh(i, delta, self._merge)
                return node
            j = i
        else:
            j = bisect_left(ends, stop, i + 1)
            right = kids[j]
            hi = stop - ends[j - 1]
            if left.kids is None:
                part = self._leaves(left.data[:lo] + data + right.data[hi:])
            else:
                # Only the two boundary paths are visited. Interior subtrees
                # drop out as units, including all their cached summaries.
                a = self._splice(left, lo, left.size, data)
                b = self._splice(right, 0, hi, b"")
                part = a if isinstance(a, list) else [left]
                part.extend(b if isinstance(b, list) else [right])
        return self._parents(self._repair(kids[:i] + part + kids[j + 1:]))

    def replace(self, start, stop, data):
        root = self._root
        if stop - start >= _MAX_BYTES and len(data) >= _MAX_BYTES:
            start, stop, data = _trim(root, start, stop, data)
        if start == stop and not data:
            return root.total
        if start == 0 and stop == root.size and root.kids is not None:
            self._root = self._finish(self._leaves(data))
        else:
            part = self._splice(root, start, stop, data)
            if isinstance(part, list):
                self._root = self._finish(part)
        return self._root.total


def make(initial, scan, merge):
    """Create an independent editor using the caller's ordered reduction."""
    return _Engine(initial, scan, merge)
