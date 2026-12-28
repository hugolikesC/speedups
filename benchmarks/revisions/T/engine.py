"""Incremental ordered summaries of immutable bytes snapshots."""

_BLOCK = 2048
_SHORT = _BLOCK // 2
_WINDOW = 256


def _edges(a, b):
    """Longest common prefix, then longest nonoverlapping common suffix."""
    if len(a) > len(b):
        a, b = b, a
    n, m = len(a), len(b)
    if b.startswith(a):
        return n, 0

    # Only probe the as-yet undecided interval. Finish its last window
    # with the position of the highest differing bit, rounded to bytes.
    p = 0
    if a[0] == b[0]:
        hi = n
        while hi - p > _WINDOW:
            mid = (p + hi) // 2
            if b.startswith(a[p:mid], p):
                p = mid
            else:
                hi = mid
        diff = int.from_bytes(a[p:hi], "big") ^ int.from_bytes(b[p:hi], "big")
        p = hi - (diff.bit_length() + 7) // 8

    if a[-1] != b[-1]:
        return p, 0
    if not p and b.endswith(a):
        return 0, n
    s, hi = 0, n - p
    while hi - s > _WINDOW:
        mid = (s + hi) // 2
        if b.endswith(a[n - mid:n - s], 0, m - s):
            s = mid
        else:
            hi = mid
    diff = (int.from_bytes(a[n - hi:n - s], "little") ^
            int.from_bytes(b[m - hi:m - s], "little"))
    return p, hi - (diff.bit_length() + 7) // 8


# AVL nodes are (left, right, byte length, height, opaque summary).
# None denotes a missing node, independently of the summary value.
def _leaf(size, value):
    return None, None, size, 1, value


def _link(a, b, merge):
    return a, b, a[2] + b[2], 1 + max(a[3], b[3]), merge(a[4], b[4])


def _balance(a, b, merge):
    if a[3] > b[3] + 1:
        x, y = a[:2]
        if x[3] >= y[3]:
            return _link(x, _link(y, b, merge), merge)
        return _link(_link(x, y[0], merge), _link(y[1], b, merge), merge)
    if b[3] > a[3] + 1:
        x, y = b[:2]
        if y[3] >= x[3]:
            return _link(_link(a, x, merge), y, merge)
        return _link(_link(a, x[0], merge), _link(x[1], y, merge), merge)
    return _link(a, b, merge)


def _join(a, b, merge):
    if a is None:
        return b
    if b is None:
        return a
    if a[3] > b[3] + 1:
        return _balance(a[0], _join(a[1], b, merge), merge)
    if b[3] > a[3] + 1:
        return _balance(_join(a, b[0], merge), b[1], merge)
    return _link(a, b, merge)


def _build(data, lo, hi, scan, merge):
    if hi - lo <= _BLOCK:
        return _leaf(hi - lo, scan(data[lo:hi]))
    mid = (lo + hi) // 2
    return _link(_build(data, lo, mid, scan, merge),
                 _build(data, mid, hi, scan, merge), merge)


def _fringe(node, count, side):
    """Collect whole subtrees from the outside in. Side 0 is the prefix."""
    parts = []
    remaining = count
    while remaining:
        if remaining == node[2]:
            parts.append(node)
            return parts, count
        if node[0] is None:
            break
        first = node[side]
        if first[2] <= remaining:
            parts.append(first)
            remaining -= first[2]
            node = node[1 - side]
        else:
            node = first
    return parts, count - remaining


def _absorb(parts, side, middle, merge):
    """Combine short adjacent leaves without scanning their bytes again."""
    if not parts or (middle is not None and middle[2] >= _SHORT):
        return middle
    edge = parts[-1]
    while edge[0] is not None:
        edge = edge[1 - side]
    if edge[2] >= _SHORT:
        return middle
    node = parts.pop()
    while node is not edge:
        parts.append(node[side])
        node = node[1 - side]
    if middle is None:
        return edge
    a, b = (edge, middle) if side == 0 else (middle, edge)
    return _leaf(a[2] + b[2], merge(a[4], b[4]))


def _fold(parts, side, merge):
    node = None
    while parts:
        part = parts.pop()
        node = _join(part, node, merge) if side == 0 else _join(node, part, merge)
    return node


class _Editor:
    __slots__ = ("scan", "merge", "data", "root")

    def __init__(self, scan, merge):
        self.scan = scan
        self.merge = merge
        self.data = None
        self.root = None

    def _patch(self, node, data, lo, p, stop, delta):
        """Replace one leaf when possible, preserving all other branches."""
        left, right, size = node[:3]
        if left is None:
            size += delta
            if _SHORT <= size <= _BLOCK:
                return _leaf(size, self.scan(data[lo:lo + size]))
            return None
        cut = lo + left[2]
        if stop <= cut:
            part = self._patch(left, data, lo, p, stop, delta)
            if part is not None:
                return _link(part, right, self.merge)
        elif p >= cut:
            part = self._patch(right, data, cut, p, stop, delta)
            if part is not None:
                return _link(left, part, self.merge)
        return None

    def _splice(self, data, p, s):
        root, merge = self.root, self.merge
        left, lo = _fringe(root, p, 0)
        right, tail = _fringe(root, s, 1)
        hi = len(data) - tail
        middle = _build(data, lo, hi, self.scan, merge) if lo < hi else None
        if hi - lo < _SHORT:
            middle = _absorb(left, 0, middle, merge)
            middle = _absorb(right, 1, middle, merge)
        a, b = _fold(left, 0, merge), _fold(right, 1, merge)
        return _join(_join(a, middle, merge), b, merge)

    def apply(self, data):
        old, n = self.data, len(data)
        p, s = (0, 0) if old is None else _edges(old, data)
        if old is not None and p == n == len(old):
            return self.root[4]
        if not (p or s):
            tree = _build(data, 0, n, self.scan, self.merge)
        else:
            tree = None
            stop = len(old) - s
            if 0 < stop - p <= _BLOCK and n - p - s <= _BLOCK:
                tree = self._patch(self.root, data, 0, p, stop, n - len(old))
            if tree is None:
                tree = self._splice(data, p, s)
        self.data, self.root = data, tree
        return tree[4]


def make(scan, merge):
    """Return an independent editor with an apply(bytes) method."""
    return _Editor(scan, merge)
