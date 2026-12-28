"""Editable weighted finite automata with demand-filled transformation tables."""

from bisect import bisect_left, bisect_right


_BLOCK = 1024
_LOW = 512
_HIGH = 2048
_WIDTH = 8
_MIN_WIDTH = 3
_HEADER = 16
_EMPTY = -1
_MANY = -2


class _Page:
    __slots__ = ("data", "length", "rows", "single", "head")
    children = None

    def __init__(self, data, states):
        self.data = data
        self.length = len(data)
        self.rows = [None] * states
        self.single = _EMPTY
        self.head = None

    def seed(self, state, result):
        self.rows[state] = result
        self.single = state

    def spread(self, middle, end, rest):
        # Every entry that reaches 'middle' has the very same suffix.
        for source, (target, cost) in enumerate(self.head):
            if target == middle:
                self.rows[source] = (end, cost + rest)


class _Band:
    __slots__ = ("children", "length", "ends", "rows", "single")

    def __init__(self, children, states):
        self.children = children
        self.ends = []
        length = 0
        for child in children:
            length += child.length
            self.ends.append(length)
        self.length = length
        self.rows = [None] * states
        self.single = _EMPTY


def _pages(data, states):
    n = len(data)
    if n <= _HIGH:
        return [_Page(data, states)] if n else []
    pages = []
    count = (n + _BLOCK // 2) // _BLOCK
    for i in range(count):
        end = (i + 1) * _BLOCK if i + 1 < count else n
        raw = data[i * _BLOCK:end]
        # Page contents are immutable. Edits always install a new page.
        if pages and pages[-1].data == raw:
            pages.append(pages[-1])
        else:
            pages.append(_Page(raw, states))
    return pages


def _bands(children, states):
    n = len(children)
    if n <= _WIDTH:
        return [_Band(children, states)] if n else []
    count = (n + _WIDTH - 1) // _WIDTH
    return [_Band(children[i * n // count:(i + 1) * n // count], states)
            for i in range(count)]


def _short(node):
    if node.children is None:
        return node.length < _LOW
    return len(node.children) < _MIN_WIDTH


def _balance(nodes, states):
    """Rejoin short boundary nodes. A lone short node moves up for repair."""
    i = 0
    while len(nodes) > 1 and i < len(nodes):
        if not _short(nodes[i]):
            i += 1
            continue
        i = max(0, i - 1)
        left, right = nodes[i:i + 2]
        if left.children is None:
            pair = _pages(left.data + right.data, states)
        else:
            joined = _balance(left.children + right.children, states)
            pair = _bands(joined, states)
        nodes[i:i + 2] = pair
    return nodes


def _edge_length(root, data, limit, backwards):
    """Match whole pages from one end without crossing the other match."""
    pending = [root]
    length = 0
    while pending and length < limit:
        node = pending.pop()
        if node.children is not None:
            pending.extend(node.children if backwards else reversed(node.children))
            continue
        if length + node.length > limit:
            break
        if backwards:
            if not data.endswith(node.data, 0, len(data) - length):
                break
        elif not data.startswith(node.data, length):
            break
        length += node.length
    return length


class _Editor:
    __slots__ = ("_scan", "_merge", "_step", "_states", "_root", "_reply",
                 "__weakref__")

    def __init__(self, initial, scan, merge, step, states):
        self._scan = scan
        self._merge = merge
        self._step = step
        self._states = states
        if len(initial) <= _HIGH:
            self._direct(initial)
        else:
            self._install(_pages(initial, states))

    def value(self):
        return self._reply

    def _direct(self, data):
        self._root = data
        self._reply = self._step(data, 0) if data else (0, 0)
        return self._reply

    def _install(self, level):
        if not level:
            return self._direct(b"")
        while len(level) > 1:
            level = _bands(level, self._states)
        node = level[0]
        while node.children is not None and len(node.children) == 1:
            node = node.children[0]
        self._root = node.data if node.children is None else node
        result = node.rows[0]
        if result is None:
            result = self._miss(node, 0)
        self._reply = result
        return result

    def _miss(self, node, source):
        """Materialize a missing row of an exact all-state transformation."""
        if node.children is not None:
            state = source
            score = 0
            for child in node.children:
                row = child.rows[state]
                if row is None:
                    row = self._miss(child, state)
                state, cost = row
                score += cost
            result = (state, score)
            node.rows[source] = result
            node.single = source if node.single == _EMPTY else _MANY
            return result

        if node.single == _EMPTY:
            result = self._step(node.data, source)
            node.seed(source, result)
            return result

        # A second entry state justifies an all-state header. Subtract the
        # header cost from the row we have, even when that cost is negative.
        if node.head is None:
            node.head = self._scan(node.data[:_HEADER])
            first = node.single
            middle, paid = node.head[first]
            end, total = node.rows[first]
            node.spread(middle, end, total - paid)
            node.single = _MANY
        if node.rows[source] is None:
            middle, _ = node.head[source]
            end, rest = self._step(node.data[_HEADER:], middle)
            node.spread(middle, end, rest)
        if None not in node.rows:
            node.rows = tuple(node.rows)
            node.head = None
        return node.rows[source]

    def _additive(self, score, raw, start, stop, data):
        # A single state cannot change the entry to the untouched suffix.
        if start != stop:
            score -= self._step(raw[start:stop], 0)[1]
        if data:
            score += self._step(data, 0)[1]
        return (0, score)

    def _change_page(self, old, start, stop, data):
        raw = old.data
        n = old.length
        width = stop - start
        if len(data) == width and raw.startswith(data, start):
            return None
        if n - width + len(data) > _HIGH:
            if not width and len(data) >= _LOW:
                if start == n:
                    return [old] + _pages(data, self._states)
                if start == 0:
                    return _pages(data, self._states) + [old]
            return _pages(raw[:start] + data + raw[stop:], self._states)

        page = _Page(raw[:start] + data + raw[stop:], self._states)
        if page.length < _LOW:
            return [page]
        entry = old.single
        if entry >= 0:
            # All live uses of this page currently have this input.
            end, score = old.rows[entry]
            if self._states == 1 and 2 * (width + len(data)) < page.length:
                result = self._additive(score, raw, start, stop, data)
            elif start == n:
                final, extra = self._step(data, end)
                result = (final, score + extra)
            else:
                result = self._step(page.data, entry)
            page.seed(entry, result)
        elif (type(old.rows) is tuple and not width and start in (0, n)
              and len(data) * self._states <= n // 2):
            # Two complete tables. One ordered merge preserves every
            # entry without stepping the old bytes again.
            extra = self._scan(data)
            page.rows = (self._merge(old.rows, extra) if start
                         else self._merge(extra, old.rows))
            page.single = _MANY
        return page

    def _write(self, node, start, stop, data):
        """Return None for equality, one replacement node, or a new level."""
        if not data and start == 0 and stop == node.length:
            return []
        children = node.children
        if children is None:
            return self._change_page(node, start, stop, data)

        ends = node.ends
        i = bisect_right(ends, start, 0, len(children) - 1)
        left = children[i]
        lo = start - (ends[i - 1] if i else 0)
        if stop <= ends[i]:
            entry = left.single
            before = left.rows[entry] if entry >= 0 else None
            replacement = self._write(left, lo, lo + stop - start, data)
            if replacement is None:
                return None
            if type(replacement) is not list:
                children[i] = replacement
                delta = start + len(data) - stop
                if delta:
                    node.length += delta
                    for k in range(i, len(ends)):
                        ends[k] += delta
                # A sole parent row used the child's sole entry. If its
                # exit is unchanged, every following child keeps its entry.
                if before is not None and node.single >= 0:
                    after = replacement.rows[entry]
                    if after is not None and after[0] == before[0]:
                        final, total = node.rows[node.single]
                        node.rows[node.single] = (final, total + after[1] - before[1])
                        return node
                node.rows = [None] * self._states
                node.single = _EMPTY
                return node
            middle = replacement
            j = i
        else:
            j = bisect_left(ends, stop, i + 1)
            right = children[j]
            hi = stop - ends[j - 1]
            if left.children is None:
                middle = _pages(left.data[:lo] + data + right.data[hi:], self._states)
            else:
                # Fully covered children between the cuts can be dropped.
                a = self._write(left, lo, left.length, data)
                b = self._write(right, 0, hi, b"")
                middle = a if type(a) is list else [left]
                middle.extend(b if type(b) is list else [right])
        level = _balance(children[:i] + middle + children[j + 1:], self._states)
        return _bands(level, self._states)

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self._reply
        root = self._root
        if type(root) is bytes:
            if len(data) == stop - start and root.startswith(data, start):
                return self._reply
            if start == 0 and stop == len(root):
                return self._direct(data)
            updated = root[:start] + data + root[stop:]
            if len(updated) > _HIGH:
                return self._install(_pages(updated, self._states))
            if start == len(root):
                end, extra = self._step(data, self._reply[0])
                self._reply = (end, self._reply[1] + extra)
            elif (self._states == 1 and len(updated) >= _LOW
                  and 2 * (stop - start + len(data)) < len(updated)):
                self._reply = self._additive(self._reply[1], root, start, stop, data)
            else:
                return self._direct(updated)
            self._root = updated
            return self._reply

        if start == 0 and stop == root.length:
            # A whole rewrite may differ in just one small interval.
            # Trim if matching pages cover at least half of each version.
            common = min(stop, len(data))
            threshold = (max(stop, len(data)) + 1) // 2
            if common < threshold:
                return self._direct(data)
            left = _edge_length(root, data, common, False)
            right = _edge_length(root, data, common - left, True)
            if left + right < threshold:
                return self._direct(data)
            start, stop = left, stop - right
            data = data[left:len(data) - right]
            if start == stop and not data:
                return self._reply
        result = self._write(root, start, stop, data)
        if result is None:
            return self._reply
        if type(result) is list:
            return self._install(result)
        row = root.rows[0]
        if row is None:
            row = self._miss(root, 0)
        self._reply = row
        return row


def make(initial, scan, merge, step, states):
    """Create an editor, binding one scanner to one binary document."""
    return _Editor(initial, scan, merge, step, states)
