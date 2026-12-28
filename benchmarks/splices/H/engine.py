"""Ordered byte-splice summaries with lazy rope leaves and an active edit window."""

# A page is the initial indexing unit. A cut exposes a little editable context.
_PAGE = 4096
_MAX_PAGES = 64
_WINDOW = 256
_MARGIN = 48
_BATCH = 32


class _Leaf:
    __slots__ = ("data", "size", "known", "answer")
    height = 0

    def __init__(self, data):
        self.data = data
        self.size = len(data)
        self.known = False


class _Pair:
    __slots__ = ("left", "right", "size", "height", "known", "answer")

    def __init__(self, left, right):
        self.left = left
        self.right = right
        self.size = left.size + right.size
        self.height = 1 + max(left.height, right.height)
        self.known = False


def _balance(a, b):
    # A join can make one side taller by two. Rotate without calling merge.
    if a.height > b.height + 1:
        l, r = a.left, a.right
        if l.height >= r.height:
            return _Pair(l, _Pair(r, b))
        return _Pair(_Pair(l, r.left), _Pair(r.right, b))
    if b.height > a.height + 1:
        l, r = b.left, b.right
        if r.height >= l.height:
            return _Pair(_Pair(a, l), r)
        return _Pair(_Pair(a, l.left), _Pair(l.right, r))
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


def _tree(parts, lo, hi):
    if hi == lo + 1:
        return parts[lo]
    mid = (lo + hi) // 2
    return _Pair(_tree(parts, lo, mid), _tree(parts, mid, hi))


def _pages(data):
    # Limit startup to a fixed number of pieces, even for very large inputs.
    if not data:
        return None
    if len(data) <= _PAGE:
        return _Leaf(data)
    width = max(_PAGE, (len(data) + _MAX_PAGES - 1) // _MAX_PAGES)
    parts = [_Leaf(data[i:i + width]) for i in range(0, len(data), width)]
    return _tree(parts, 0, len(parts))


def _outer_pages(raw, exposed):
    # A moving cursor should not rescan almost the same large remainder at
    # every step. Bisect a nearly intact flank once, leaving its halves lazy.
    size = len(raw)
    if _WINDOW * 2 < size <= 2 * _PAGE and size * 4 > exposed * 3:
        half = size // 2
        return _Pair(_Leaf(raw[:half]), _Leaf(raw[half:]))
    return _pages(raw)


class _End:
    """An end run in arrival order. The first 'used' leaves are in the outside fold."""

    __slots__ = ("front", "parts", "used", "packed", "size")

    def __init__(self, front):
        self.front = front
        self.parts = []
        self.clear()

    def clear(self):
        self.parts.clear()
        self.used = self.packed = self.size = 0

    def _combine(self, group):
        if len(group) == 1:
            return group[0]
        if self.front:
            group.reverse()
        return _Leaf(b"".join(p.data for p in group))

    def push(self, leaf):
        parts = self.parts
        self.size += leaf.size
        parts.append(leaf)
        if len(parts) - self.packed == _BATCH:
            # Bound the metadata for long runs of tiny inserts. Never pack
            # across the boundary of a cached outside summary.
            at = self.packed
            if sum(p.size for p in parts[at:]) <= _PAGE:
                if at < self.used:
                    done = self._combine(parts[at:self.used])
                    fresh = self._combine(parts[self.used:])
                    parts[at:] = [done, fresh]
                    self.used = at + 1
                else:
                    parts[at:] = [self._combine(parts[at:])]
            self.packed = len(parts)

    def extend(self, inside, present, scan, merge):
        for i in range(self.used, len(self.parts)):
            part = _fold(self.parts[i], scan, merge)
            if not i and not present:
                inside = part
            elif self.front:
                inside = merge(part, inside)
            else:
                inside = merge(inside, part)
        self.used = len(self.parts)
        return inside

    def take(self):
        if self.front:
            self.parts.reverse()
        tree = _tree(self.parts, 0, len(self.parts))
        self.clear()
        return tree


def _keep(node, size, front):
    """Keep the first or last size bytes. Expose a cut leaf at the inner edge."""
    if size == 0:
        return None, b""
    if size == node.size:
        return node, b""
    if not node.height:
        return None, node.data[:size] if front else node.data[-size:]
    a, b = (node.left, node.right) if front else (node.right, node.left)
    if size <= a.size:
        return _keep(a, size, front)
    kept, edge = _keep(b, size - a.size, front)
    return (_join(a, kept) if front else _join(kept, a)), edge


def _fold(node, scan, merge):
    if not node.known:
        if node.height:
            node.answer = merge(_fold(node.left, scan, merge), _fold(node.right, scan, merge))
        else:
            node.answer = scan(node.data)
        node.known = True
    return node.answer


class _Editor:
    """A closed rope or one open leaf plus its ordered sibling subtrees.

    Origin is an absolute byte position. The mark for detecting repeated
    replacements is relative to that leaf, so prepends leave it valid.
    """

    __slots__ = ("scan", "merge", "root", "size", "answer", "front", "back",
                 "window", "origin", "path", "prefix", "suffix", "mark", "__weakref__")

    def __init__(self, initial, scan, merge):
        self.scan, self.merge = scan, merge
        self.front, self.back = _End(True), _End(False)
        self._reset(_pages(initial))

    def _reset(self, root):
        self.root = root
        self.size = root.size if root else 0
        self.front.clear()
        self.back.clear()
        self.path = self.prefix = self.suffix = None
        self.window = root if root and not root.height else None
        self.origin = 0
        self.mark = None
        self.answer = _fold(root, self.scan, self.merge) if root else self.scan(b"")
        return self.answer

    def value(self):
        return self.answer

    def _open(self):
        # Detach the path to one leaf. Fold outside siblings in document order.
        node, offset = self.root, self.origin - self.front.size
        path = []
        before = after = False
        while node.height:
            a, b = node.left, node.right
            if offset < a.size:
                path.append((False, b))
                self.suffix = self.merge(b.answer, self.suffix) if after else b.answer
                after = True
                node = a
            else:
                path.append((True, a))
                self.prefix = self.merge(self.prefix, a.answer) if before else a.answer
                before = True
                offset -= a.size
                node = b
        self.root = node
        self.path = path

    def _isolate(self, i, j):
        # The new edit hits exactly the previous payload. Set its margins
        # aside once, so repeated substitutions scan only the incoming bytes.
        node = self.root
        if i:
            left = _Leaf(node.data[:i])
            part = _fold(left, self.scan, self.merge)
            self.path.append((True, left))
            self.prefix = self.merge(self.prefix, part) if self.origin else part
        if j < node.size:
            right = _Leaf(node.data[j:])
            part = _fold(right, self.scan, self.merge)
            self.path.append((False, right))
            past = self.origin + node.size
            self.suffix = self.merge(part, self.suffix) if past < self.size else part
        self.origin += i

    def _close(self):
        # The window may have shrunk to an empty cursor. Restore all live
        # siblings, balancing on the way out. Fold only after the next cut.
        root = self.root if self.root.size else None
        if self.path is not None:
            for left, other in reversed(self.path):
                root = _join(other, root) if left else _join(root, other)
            self.path = self.prefix = self.suffix = None
        if self.front.size:
            root = _join(self.front.take(), root)
        if self.back.size:
            root = _join(root, self.back.take())
        self.root = root

    def _join_edit(self, a, pre, data, post, b):
        # Only the two partially retained leaves can contribute raw edges.
        if len(pre) + len(data) + len(post) > _WINDOW:
            exposed = len(pre) + len(post)
            margin = _MARGIN if len(data) <= _WINDOW - 2 * _MARGIN else 0
            if len(pre) > margin:
                p = len(pre) - margin
                a = _join(a, _outer_pages(pre[:p], exposed))
                pre = pre[p:]
            if len(post) > margin:
                b = _join(_outer_pages(post[margin:], exposed), b)
                post = post[:margin]
        raw = pre + data + post
        if not raw:
            return _join(a, b)
        if pre or post:
            self.mark = (len(pre), len(pre) + len(data))
        self.origin -= len(pre)
        self.window = _Leaf(raw)
        if a is not None and b is not None and a.height > b.height:
            return _join(a, _join(self.window, b))
        return _join(_join(a, self.window), b)

    def _splice(self, node, start, stop, data):
        if not node.height:
            if stop - start == len(data) and node.data.startswith(data, start):
                self.window = node
                self.origin -= start
                return node
            return self._join_edit(None, node.data[:start], data, node.data[stop:], None)
        a, b = node.left, node.right
        pivot = a.size
        if stop <= pivot and start < pivot:
            child = self._splice(a, start, stop, data)
            return node if child is a else _join(child, b)
        if start >= pivot and stop > pivot:
            child = self._splice(b, start - pivot, stop - pivot, data)
            return node if child is b else _join(a, child)
        left, pre = _keep(a, start, True)
        right, post = _keep(b, node.size - stop, False)
        return self._join_edit(left, pre, data, post, right)

    def _patch(self, i, j, data, delta, exact):
        leaf = self.window
        first = self.path is None
        if first:
            self._open()
        if self.front.size and self.front.used < len(self.front.parts):
            present = self.origin > self.front.size
            self.prefix = self.front.extend(self.prefix, present, self.scan, self.merge)
        if self.back.size and self.back.used < len(self.back.parts):
            present = self.origin + leaf.size + self.back.size < self.size
            self.suffix = self.back.extend(self.suffix, present, self.scan, self.merge)
        if exact:
            self._isolate(i, j)
            leaf.data = data
        elif i == 0 and j == leaf.size:
            leaf.data = data
        else:
            leaf.data = leaf.data[:i] + data + leaf.data[j:]
        # Isolate at most once per opened path. This bounds the
        # number of extra siblings even on nested replacements.
        self.mark = None
        if first and not exact and (i or j < leaf.size):
            self.mark = (i, i + len(data))
        leaf.size = len(leaf.data)
        leaf.known = bool(leaf.size)
        self.size += delta
        if leaf.size:
            result = leaf.answer = self.scan(leaf.data)
            if self.origin:
                result = self.merge(self.prefix, result)
        else:
            leaf.answer = None
            result = self.prefix
        if self.origin + leaf.size < self.size:
            if self.origin or leaf.size:
                result = self.merge(result, self.suffix)
            else:
                result = self.suffix
        self.answer = result
        return result

    def replace(self, start, stop, data):
        amount = len(data)
        if start == stop and not amount:
            return self.answer
        if start == 0 and stop == self.size:
            if (self.window is not None and self.window.size == self.size
                    and self.window.data == data):
                return self.answer
            return self._reset(_Leaf(data) if amount else None)

        if start == stop and (not start or start == self.size):
            # End insertions have an exact constant-call update, even when
            # the other end has pending pieces. Delay tree construction.
            leaf = _Leaf(data)
            leaf.answer = self.scan(data)
            leaf.known = True
            if start:
                self.back.push(leaf)
                self.answer = self.merge(self.answer, leaf.answer)
            else:
                self.front.push(leaf)
                self.origin += amount
                self.answer = self.merge(leaf.answer, self.answer)
            self.size += amount
            return self.answer

        delta = amount - (stop - start)
        leaf = self.window
        if leaf is not None:
            i, j = start - self.origin, stop - self.origin
            if 0 <= i and j <= leaf.size:
                if not delta and leaf.data.startswith(data, i):
                    return self.answer
                exact = self.mark is not None and self.mark == (i, j)
                if exact or leaf.size + delta <= _WINDOW or (not i and j == leaf.size):
                    return self._patch(i, j, data, delta, exact)

        if self.path is not None or self.front.size or self.back.size:
            self._close()
        self.window = self.mark = None
        self.origin = start
        self.root = self._splice(self.root, start, stop, data)
        self.size += delta
        self.answer = _fold(self.root, self.scan, self.merge)
        return self.answer


def make(initial, scan, merge):
    """Return an independent editor for an ordered associative summary."""
    return _Editor(initial, scan, merge)
