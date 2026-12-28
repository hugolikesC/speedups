"""Editable bytes with a local window between two stacks of summarized trees."""

_BLOCK = 2048
_MARGIN = 128
_MIN = 64


class _Leaf:
    __slots__ = ("data", "size", "summary", "cursor")
    height = 0

    def __init__(self, data, summary, cursor=-_BLOCK):
        self.data = data
        self.cursor = cursor
        self.size = len(data)
        self.summary = summary


class _Pair:
    __slots__ = ("left", "right", "size", "height", "summary")

    def __init__(self, left, right, merge):
        self.left = left
        self.right = right
        self.size = left.size + right.size
        self.height = max(left.height, right.height) + 1
        self.summary = merge(left.summary, right.summary)


def _build(data, lo, hi, scan, merge):
    if hi - lo <= _BLOCK:
        chunk = data[lo:hi]
        return _Leaf(chunk, scan(chunk))
    mid = (lo + hi) // 2
    return _Pair(_build(data, lo, mid, scan, merge),
                 _build(data, mid, hi, scan, merge), merge)


def _balance(a, b, merge):
    """AVL rotations with the leaves kept in document order."""
    if a.height > b.height + 1:
        c, d = a.left, a.right
        if c.height >= d.height:
            return _Pair(c, _Pair(d, b, merge), merge)
        return _Pair(_Pair(c, d.left, merge), _Pair(d.right, b, merge), merge)
    if b.height > a.height + 1:
        c, d = b.left, b.right
        if d.height >= c.height:
            return _Pair(_Pair(a, c, merge), d, merge)
        return _Pair(_Pair(a, c.left, merge), _Pair(c.right, d, merge), merge)
    return _Pair(a, b, merge)


def _join(a, b, merge):
    if a is None:
        return b
    if b is None:
        return a
    if a.height > b.height + 1:
        return _balance(a.left, _join(a.right, b, merge), merge)
    if b.height > a.height + 1:
        return _balance(_join(a, b.left, merge), b.right, merge)
    return _Pair(a, b, merge)


def _cut(tree, pos, keep_left, keep_right, merge):
    """Return retained trees, the cut leaf (if any) and offset inside it."""
    if not tree.height:
        return None, tree, pos, None
    x, y = tree.left, tree.right
    if pos == x.size:
        return x if keep_left else None, None, 0, y if keep_right else None
    if pos < x.size:
        left, leaf, k, right = _cut(x, pos, keep_left, keep_right, merge)
        return left, leaf, k, _join(right, y, merge) if keep_right else None
    left, leaf, k, right = _cut(y, pos - x.size, keep_left, keep_right, merge)
    return _join(x, left, merge) if keep_left else None, leaf, k, right


def _extend(tree, front, data, part, scan, merge):
    """Absorb a tiny window into the nearest leaf of a moving subtree."""
    if tree.height:
        if front:
            x = _extend(tree.left, True, data, part, scan, merge)
            return _balance(x, tree.right, merge)
        y = _extend(tree.right, False, data, part, scan, merge)
        return _balance(tree.left, y, merge)
    chunk = data + tree.data if front else tree.data + data
    if len(chunk) > _BLOCK:
        return _build(chunk, 0, len(chunk), scan, merge)
    s = merge(part, tree.summary) if front else merge(tree.summary, part)
    return _Leaf(chunk, s)


class _Stack:
    """Far to near. Heights strictly decrease except at the top."""

    __slots__ = ("items", "right", "merge")

    def __init__(self, right, merge):
        self.items = []
        self.right = right
        self.merge = merge

    def _combine(self, far, near):
        if self.right:
            return _join(near, far, self.merge)
        return _join(far, near, self.merge)

    def push(self, tree, *known_total):
        items = self.items
        # Defer integrating the top tree until the next push. A return
        # jump can move it back without joining and then splitting it.
        if len(items) >= 2 and items[-2][0].height <= items[-1][0].height:
            tip, size, summary = items.pop()
            small = items.pop()[0]
            while items and items[-1][0].height <= tip.height:
                small = self._combine(items.pop()[0], small)
            tip = self._combine(small, tip)
            while items and items[-1][0].height <= tip.height:
                tip = self._combine(items.pop()[0], tip)
            items.append((tip, size, summary))

        size, summary = tree.size, tree.summary
        if items:
            _, length, outside = items[-1]
            size += length
            if known_total:
                summary = known_total[0]  # The argument can itself be None.
            elif self.right:
                summary = self.merge(summary, outside)
            else:
                summary = self.merge(outside, summary)
        items.append((tree, size, summary))

    def take(self, distance, move=False):
        """Move or discard a positive number of bytes from the near end."""
        tip = moved = None
        a = b = b""
        narrow = False
        while True:
            tree = self.items.pop()[0]
            if distance < tree.size:
                if self.right:
                    near, leaf, k, far = _cut(tree, distance, move, True, self.merge)
                else:
                    far, leaf, k, near = _cut(tree, tree.size - distance, True, move, self.merge)
                if far is not None:
                    self.push(far)
                if move and near is not None:
                    moved = self._combine(near, moved)
                if leaf is not None:
                    a = leaf.data[:k] if move or not self.right else b""
                    b = leaf.data[k:] if move or self.right else b""
                    narrow = move and abs(k - leaf.cursor) <= _MARGIN
                break
            if move:
                if tip is None:
                    tip = tree
                else:
                    moved = self._combine(tree, moved)
            distance -= tree.size
            if not distance:
                break
        # All other whole trees came off in increasing height. Combining
        # the first tree just once avoids repeated tall joins.
        if tip is not None:
            moved = self._combine(moved, tip)
        return moved, a, b, narrow


class _Editor:
    __slots__ = ("scan", "merge", "left", "right", "window", "part",
                 "base", "previous", "cursor", "prefix", "answer", "__weakref__")

    def __init__(self, initial, scan, merge):
        self.scan = scan
        self.merge = merge
        self.left = _Stack(False, merge)
        self.right = _Stack(True, merge)
        self.previous = self.cursor = -_BLOCK
        if len(initial) > _BLOCK:
            edge = len(initial) - _BLOCK // 2
            self.left.push(_build(initial, 0, edge, scan, merge))
            initial = initial[edge:]
        self._publish(initial, scan(initial))

    def value(self):
        return self.answer

    def _publish(self, window, part):
        left, right = self.left.items, self.right.items
        self.base = left[-1][1] if left else 0
        self.window = window
        self.part = part
        result = part
        if left:
            result = self.merge(left[-1][2], result) if window else left[-1][2]
        self.prefix = result
        if right:
            result = self.merge(result, right[-1][2]) if window or left else right[-1][2]
        self.answer = result
        return result

    def _freeze(self, side, old_cursor):
        leaf = _Leaf(self.window, self.part, old_cursor)
        if side is self.left:
            side.push(leaf, self.prefix)
        elif not self.base:
            side.push(leaf, self.answer)
        else:
            side.push(leaf)

    def _install(self, window, pos, exact=False):
        # Surround the last insertion by a small margin. Rewriting the same
        # range needs no margin, so isolate it where the chunk floor permits.
        n = len(window)
        if exact:
            lo, hi = pos - (self.cursor - self.previous), pos
        else:
            lo, hi = pos - _MARGIN, pos + _MARGIN
        if lo >= _MIN:
            self.left.push(_build(window, 0, lo, self.scan, self.merge))
        else:
            lo = 0
        if n - hi >= _MIN:
            self.right.push(_build(window, hi, n, self.scan, self.merge))
        else:
            hi = n
        window = window[lo:hi]
        return self._publish(window, self.scan(window))

    def _move(self, a, b, data, old_cursor):
        w = self.window
        n = len(w)
        left, right = self.left, self.right
        narrow = abs(a - old_cursor) <= _MARGIN
        if a > n or b < 0:
            forward = a > n
            dest, source = (left, right) if forward else (right, left)
            distance = a - n if forward else -b
            moved, head, tail, narrow = source.take(distance, True)

            # Keep both sides of a short boundary crossing in one window.
            # Only the window may be shorter than the frozen chunk floor.
            if w and moved is None and (distance <= _MIN or n < _MIN):
                if forward:
                    head = w + head
                else:
                    tail += w
                narrow = True
            elif w and n < _MIN:
                moved = _extend(moved, forward, w, self.part, self.scan, self.merge)
            elif w:
                self._freeze(dest, old_cursor)
            if moved is not None:
                dest.push(moved)

            remove = b - a
            if forward:
                if remove > len(tail):
                    tail = right.take(remove - len(tail))[2]
                else:
                    tail = tail[remove:]
            elif remove > len(head):
                head = left.take(remove - len(head))[1]
            else:
                head = head[:len(head) - remove]
        else:
            head = left.take(-a)[1] if a < 0 else w[:a]
            tail = right.take(b - n)[2] if b > n else w[b:]

        updated = b"".join((head, data, tail)) if head or tail else data
        if len(updated) > _BLOCK or (narrow and len(updated) > 4 * _MARGIN):
            return self._install(updated, len(head) + len(data))
        return self._publish(updated, self.scan(updated))

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        w = self.window
        n = len(w)
        a, b = start - self.base, stop - self.base
        width = len(data)
        exact = start == self.previous and stop == self.cursor and width <= _MARGIN
        near = abs(start - self.cursor) <= _MARGIN
        old_cursor = self.cursor - self.base
        self.previous, self.cursor = start, start + width
        if a < 0 or b > n:
            return self._move(a, b, data, old_cursor)
        if b - a == width and w.startswith(data, a):
            return self.answer

        # Small edge insertions scan only their own bytes.
        if a == b and n and (not a or a == n):
            if n >= 4 * _MARGIN or (n >= _MIN and n + width > _BLOCK):
                side = self.left if a else self.right
                self._freeze(side, old_cursor)
                if width > _BLOCK:
                    return self._install(data, width)
                return self._publish(data, self.scan(data))
            if n + width <= _BLOCK:
                part = self.scan(data)
                if a:
                    return self._publish(w + data, self.merge(self.part, part))
                return self._publish(data + w, self.merge(part, self.part))

        if width > _BLOCK and a and b < n:
            updated = b"".join((w[:a], data, w[b:]))
        else:
            updated = w[:a] + data + w[b:]
        if (len(updated) > _BLOCK or (near and len(updated) > 4 * _MARGIN)
                or (exact and (a >= _MIN or n - b >= _MIN))):
            # Keep a margin on the first visit to a large chunk. This
            # avoids repeatedly detaching a large neighbor on a slow walk.
            isolate = exact and len(updated) <= 4 * _MARGIN
            return self._install(updated, a + width, isolate)
        return self._publish(updated, self.scan(updated))


def make(initial, scan, merge):
    """Build a fresh editor for an associative ordered summary of bytes."""
    return _Editor(initial, scan, merge)
