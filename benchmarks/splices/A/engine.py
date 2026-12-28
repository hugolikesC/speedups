"""An AVL rope for byte splices and opaque, ordered summaries."""

_MIN = 256
_TARGET = 768
_MAX = 1024


class _Leaf:
    __slots__ = ("data", "size", "summary")
    height = 0
    dirty = False

    def __init__(self, data, scan):
        self.data = data
        self.size = len(data)
        self.summary = scan(data)


class _Branch:
    __slots__ = ("left", "right", "size", "height", "summary", "dirty")

    def __init__(self, left, right):
        self.left = left
        self.right = right
        self.size = left.size + right.size
        self.height = 1 + max(left.height, right.height)
        self.dirty = True


def _finish(node, merge):
    # Rotations can discard intermediate branches. Only merge surviving ones.
    if node.dirty:
        node.summary = merge(_finish(node.left, merge), _finish(node.right, merge))
        node.dirty = False
    return node.summary


def _balance(a, b):
    """Join two nonempty trees whose heights differ by at most two."""
    if a.height > b.height + 1:
        x, y = a.left, a.right
        if x.height >= y.height:
            return _Branch(x, _Branch(y, b))
        return _Branch(_Branch(x, y.left), _Branch(y.right, b))
    if b.height > a.height + 1:
        x, y = b.left, b.right
        if y.height >= x.height:
            return _Branch(_Branch(a, x), y)
        return _Branch(_Branch(a, x.left), _Branch(x.right, y))
    return _Branch(a, b)


def _join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a.height > b.height + 1:
        return _balance(a.left, _join(a.right, b))
    if b.height > a.height + 1:
        return _balance(_join(a, b.left), b.right)
    return _Branch(a, b)


def _prefix(node, n, peel=False):
    """Keep the first n bytes as whole leaves and an unscanned right edge."""
    if n == 0:
        return None, b""
    if n == node.size and not peel:
        return node, b""
    if not node.height:
        return None, node.data[:n]
    cut = node.left.size
    if n <= cut:
        return _prefix(node.left, n, peel)
    kept, edge = _prefix(node.right, n - cut, peel)
    return _join(node.left, kept), edge


def _suffix(node, n, peel=False):
    """Keep bytes from offset n as an unscanned left edge and whole leaves."""
    if n == node.size:
        return b"", None
    if n == 0 and not peel:
        return b"", node
    if not node.height:
        return node.data[n:], None
    cut = node.left.size
    if n >= cut:
        return _suffix(node.right, n - cut, peel)
    edge, kept = _suffix(node.left, n, peel)
    return edge, _join(kept, node.right)


def _matching_edge(node, skip, data, limit, reverse):
    """Compare from one end of the replaced range, stopping at leaf seams."""
    pending = []
    matched = 0
    while matched < limit:
        while node.height:
            first, second = (node.right, node.left) if reverse else (node.left, node.right)
            if skip >= first.size:
                skip -= first.size
                node = second
            else:
                pending.append(second)
                node = first
        size = node.size - skip
        if matched + size > limit:
            break
        part = node.data[:size] if reverse else node.data[skip:]
        offset = len(data) - matched - size if reverse else matched
        if not data.startswith(part, offset):
            break
        matched += size
        if not pending:
            break
        node = pending.pop()
        skip = 0
    return matched


def _pack(head, data, tail, lo, hi, count, scan):
    # Coordinates are relative to the start of data. Negative positions
    # fall in head. Avoid concatenating a large insertion just to split it.
    if count == 1:
        if lo >= 0 and hi <= len(data):
            block = bytes(data[lo:hi])
        else:
            block = bytes(data[max(0, lo):max(0, hi)])
            if lo < 0:
                block = head[len(head) + lo:len(head) + hi] + block
            if hi > len(data):
                block += tail[max(0, lo - len(data)):hi - len(data)]
        return _Leaf(block, scan)
    k = count // 2
    mid = lo + (hi - lo) * k // count
    return _Branch(_pack(head, data, tail, lo, mid, k, scan),
                   _pack(head, data, tail, mid, hi, count - k, scan))


def _build(data, scan, head=b"", tail=b""):
    size = len(head) + len(data) + len(tail)
    if size <= _MAX:
        return _Leaf(head + data + tail, scan)
    count = (size + _TARGET - 1) // _TARGET
    return _pack(head, data, tail, -len(head), len(data) + len(tail), count, scan)


def _splice(root, start, stop, data, scan):
    if start == 0 and stop == root.size:
        return _build(data, scan)
    if root.size < _MIN:
        # Only a short sole root must be repacked even for an aligned
        # insertion. A full leaf can survive as an unchanged child.
        return _build(data, scan, root.data[:start], root.data[stop:])
    left, head = _prefix(root, start)
    tail, right = _suffix(root, stop)
    size = len(head) + len(data) + len(tail)
    if not size:
        return _join(left, right)

    # Borrow a whole neighbor only when the two edges and insertion together
    # would produce an undersized leaf. One neighbor always suffices.
    if size < _MIN:
        if left is not None:
            left, edge = _prefix(left, left.size, True)
            head = edge + head
        elif right is not None:
            edge, right = _suffix(right, 0, True)
            tail += edge
    return _join(_join(left, _build(data, scan, head, tail)), right)


class _Rope:
    __slots__ = ("_root", "_scan", "_merge", "__weakref__")

    def __init__(self, initial, scan, merge):
        self._scan = scan
        self._merge = merge
        self._root = _build(initial, scan)
        _finish(self._root, merge)

    def value(self):
        return self._root.summary

    def _overwrite(self, node, start, stop, data, offset):
        """Fixed-width edits keep the shape, even across many leaves."""
        if not node.height:
            if start == 0 and stop == node.size:
                if data.startswith(node.data, offset):
                    return False
                new = data[offset:offset + node.size]
            else:
                part = data[offset:offset + stop - start]
                if node.data.startswith(part, start):
                    return False
                new = node.data[:start] + part + node.data[stop:]
            node.data = new
            node.summary = self._scan(new)
            return True

        left, right = node.left, node.right
        cut = left.size
        if stop <= cut:
            changed = self._overwrite(left, start, stop, data, offset)
        elif start >= cut:
            changed = self._overwrite(right, start - cut, stop - cut, data, offset)
        else:
            a = self._overwrite(left, start, cut, data, offset)
            b = self._overwrite(right, 0, stop - cut, data, offset + cut - start)
            changed = a or b
        if changed:
            node.summary = self._merge(left.summary, right.summary)
        return changed

    def replace(self, start, stop, data):
        root = self._root
        removed = stop - start
        delta = len(data) - removed
        if not delta:
            if data:
                self._overwrite(root, start, stop, data, 0)
            return root.summary

        # A caller may send a whole revised buffer for a localized edit.
        # Trim disjoint, byte-identical ends without touching any summaries.
        if removed >= _MAX and len(data) >= _MAX:
            overlap = min(removed, len(data))
            front = _matching_edge(root, start, data, overlap, False)
            back = _matching_edge(root, root.size - stop, data, overlap - front, True)
            if front or back:
                start += front
                stop -= back
                end = len(data) - back
                # Only the bulk packer sees a temporary view. Every leaf
                # owns plain bytes, so a small tail cannot pin a large input.
                if end - front > _MAX:
                    data = memoryview(data)[front:end]
                else:
                    data = data[front:end]

        # Confined resizes keep all nodes when the leaf still fits.
        path = []
        node = root
        base = 0
        while node.height:
            cut = base + node.left.size
            if stop <= cut:
                path.append(node)
                node = node.left
            elif start >= cut:
                path.append(node)
                node = node.right
                base = cut
            else:
                break
        size = node.size + delta
        if not node.height and size <= _MAX and (not path or size >= _MIN):
            new = node.data[:start - base] + data + node.data[stop - base:]
            node.data = new
            node.size = size
            node.summary = self._scan(new)
        else:
            # Widen the cut for a too-small result or a very large insertion.
            # The latter bounds height growth while rejoining the outer path.
            while path and (node.size + delta < _MIN or len(data) > max(_MAX, node.size)):
                parent = path.pop()
                if node is parent.right:
                    base -= parent.left.size
                node = parent

            new = _splice(node, start - base, stop - base, data, self._scan)
            while path and new.height != node.height:
                parent = path.pop()
                if node is parent.left:
                    new = _join(new, parent.right)
                else:
                    new = _join(parent.left, new)
                node = parent
            _finish(new, self._merge)
            if not path:
                self._root = new
                return new.summary
            parent = path[-1]
            if node is parent.left:
                parent.left = new
            else:
                parent.right = new

        # The replaced subtree now has its previous height.
        for parent in reversed(path):
            parent.size += delta
            parent.summary = self._merge(parent.left.summary, parent.right.summary)
        return root.summary


def make(initial, scan, merge):
    """Create an independent engine for zero-based, half-open byte edits."""
    return _Rope(initial, scan, merge)
