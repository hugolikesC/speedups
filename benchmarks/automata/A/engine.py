"""Incremental finite-state scanning with ordered, local checkpoints."""

from bisect import bisect_left, bisect_right
from itertools import accumulate


_MIN = 256
_BLOCK = 512
_MAX = 768
_PAGE = 16
_FEW = 8
_MANY = 24


class _Block:
    __slots__ = ("data", "memo")

    def __init__(self, data):
        self.data = data
        self.memo = None


def _split(data):
    n = len(data)
    if n <= _MAX:
        return [_Block(data)] if n else []
    # Leave at least _MIN bytes for the last block.
    cut = (n - _MIN) // _BLOCK * _BLOCK
    blocks = [_Block(data[i:i + _BLOCK]) for i in range(0, cut, _BLOCK)]
    blocks.append(_Block(data[cut:]))
    return blocks


def _middle(head, data, tail):
    if len(data) <= _MAX:
        return _split(head + data + tail)
    # The first and last blocks are distinct. Attach the two cut fragments
    # separately so a large insertion needs no contiguous padded copy.
    blocks = _split(data)
    if head:
        blocks[:1] = _split(head + blocks[0].data)
    if tail:
        blocks[-1:] = _split(blocks[-1].data + tail)
    return blocks


def _repair(blocks, path, index, old, state, step, states):
    """Change a suffix's entry state, returning the difference in local scores."""
    change = 0
    for i in range(index, len(blocks)):
        block = blocks[i]
        previous = path[i]
        memo = block.memo
        if memo is None:
            memo = block.memo = [None] * states
            memo[old] = previous
        result = memo[state]
        if result is None:
            result = memo[state] = step(block.data, state)
        path[i] = result
        change += result[1] - previous[1]
        old, state = previous[0], result[0]
        if state == old:
            break
    return change


class _Page:
    """One path is active. Other paths exist only for observed entry states."""

    __slots__ = ("blocks", "ends", "path", "score", "routes")

    def __init__(self, blocks, path):
        self.blocks = blocks
        self.ends = list(accumulate(len(b.data) for b in blocks))
        self.path = path
        self.score = sum(cost for _, cost in path)
        self.routes = None

    def enter(self, old, state, step, states):
        routes = self.routes
        if routes is None:
            routes = self.routes = [None] * states
            routes[old] = self.path, self.score
        route = routes[state]
        if route is None:
            path = self.path.copy()
            change = _repair(self.blocks, path, 0, old, state, step, states)
            route = routes[state] = path, self.score + change
        self.path, self.score = route


def _pages(blocks, path):
    if not blocks:
        return [_Page([_Block(b"")], [(0, 0)])]
    n = len(blocks)
    if n <= _MANY:
        return [_Page(blocks, path)]
    cut = (n - _FEW) // _PAGE * _PAGE
    pages = [_Page(blocks[i:i + _PAGE], path[i:i + _PAGE])
             for i in range(0, cut, _PAGE)]
    pages.append(_Page(blocks[cut:], path[cut:]))
    return pages


class _Engine:
    __slots__ = ("_step", "_states", "_pages", "_ends", "_gap", "_shift",
                 "_answer", "__weakref__")

    def __init__(self, initial, step, states):
        self._step = step
        self._states = states
        blocks = _split(initial)
        state = 0
        path = []
        for block in blocks:
            result = step(block.data, state)
            path.append(result)
            state = result[0]
        self._pages = pages = _pages(blocks, path)
        self._ends = list(accumulate(p.ends[-1] for p in pages))
        self._gap = 0
        self._shift = 0
        self._answer = state, sum(p.score for p in pages)

    def value(self):
        return self._answer

    def _locate(self, pos, right=False):
        # Absolute ends before the gap. Add one common shift after it.
        ends, gap = self._ends, self._gap
        find = bisect_right if right else bisect_left
        if len(ends) == 1:
            local = self._pages[0].ends
            if len(local) == 1:
                return 0, 0, pos
            p = 0
        else:
            if gap and (pos < ends[gap - 1] or (not right and pos == ends[gap - 1])):
                p = find(ends, pos, 0, gap)
            else:
                pos -= self._shift
                p = find(ends, pos, gap)
            local = self._pages[p].ends
            pos += local[-1] - ends[p]
        i = find(local, pos)
        return p, i, pos - local[i - 1] if i else pos

    def _move(self, index, delta):
        # Move the offset adjustment only across intervening pages. Repeated
        # resizes in the same page need no suffix-wide offset rewrites.
        shift, gap, ends = self._shift, self._gap, self._ends
        if shift:
            if index < gap:
                for i in range(index, gap):
                    ends[i] -= shift
            else:
                for i in range(gap, index):
                    ends[i] += shift
        self._gap = index
        self._shift = shift + delta

    def _match(self, cursor, data, limit, reverse):
        """Exact common bytes up to block boundaries in a broad replacement."""
        p, i, offset = cursor
        blocks = self._pages[p].blocks
        matched = 0
        while matched < limit:
            block = blocks[i].data
            part = block[:offset] if reverse else block[offset:]
            n = len(part)
            if n > limit - matched:
                break
            at = len(data) - matched - n if reverse else matched
            if not data.startswith(part, at):
                break
            matched += n
            if matched == limit:
                break
            if reverse:
                if i == 0:
                    p -= 1
                    blocks = self._pages[p].blocks
                    i = len(blocks)
                i -= 1
                offset = len(blocks[i].data)
            else:
                i += 1
                if i == len(blocks):
                    p += 1
                    blocks = self._pages[p].blocks
                    i = 0
                offset = 0
        return matched

    def _finish(self, last, old, total):
        pages = self._pages
        state = pages[last].path[-1][0]
        if state != old:
            for j in range(last + 1, len(pages)):
                page = pages[j]
                previous = page.path[-1][0]
                before = page.score
                page.enter(old, state, self._step, self._states)
                total += page.score - before
                state = page.path[-1][0]
                if state == previous:
                    break
                old = previous
        self._answer = pages[-1].path[-1][0], total
        return self._answer

    def replace(self, start, stop, data):
        width = stop - start
        if not (width or data):
            return self._answer
        # At a seam, a nonempty write begins in the following block.
        cursor = self._locate(start, width > 0)
        p, i, lo = cursor
        page = self._pages[p]
        block = page.blocks[i]
        raw = block.data
        if data and lo + width > len(raw):
            limit = min(width, len(data))
            front = self._match(cursor, data, limit, False)
            back = 0
            if front < limit:
                back = self._match(self._locate(stop), data, limit - front, True)
            if front or back:
                start += front
                stop -= back
                data = data[front:len(data) - back]
                width = stop - start
                if not (width or data):
                    return self._answer
                p, i, lo = self._locate(start, width > 0)
                page = self._pages[p]
                block = page.blocks[i]
                raw = block.data

        hi = lo + width
        delta = len(data) - width
        size = len(raw) + delta
        if (hi > len(raw) or size > _MAX or
                (size < _MIN and (len(self._pages) != 1 or len(page.blocks) != 1))):
            return self._splice(p, i, lo, stop, data, delta)

        if not delta and raw.startswith(data, lo):
            return self._answer
        new = raw[:lo] + data + raw[hi:]
        path = page.path
        old_exit = path[-1][0]
        old, cost = path[i]
        if not new:
            result = (0, 0)
        elif not width and lo == len(raw):
            # At a seam the exact state preceding the insertion is known.
            state, gain = self._step(data, old)
            result = state, cost + gain
        elif not width and not start:
            state, gain = self._step(data, 0)
            if state == 0:
                result = old, gain + cost
            else:
                pair = block.memo[state] if block.memo is not None else None
                if pair is None:
                    pair = self._step(raw, state)
                result = pair[0], gain + pair[1]
        elif self._states == 1 and len(data) + width < len(new):
            # With just one state the score is an additive byte sum.
            added = self._step(data, 0)[1] if data else 0
            lost = self._step(raw[lo:hi], 0)[1] if width else 0
            result = 0, cost + added - lost
        else:
            entry = path[i - 1][0] if i else (self._pages[p - 1].path[-1][0] if p else 0)
            result = self._step(new, entry)

        block.data, block.memo = new, None
        page.routes = None
        path[i] = result
        change = result[1] - cost
        if result[0] != old:
            change += _repair(page.blocks, path, i + 1, old, result[0],
                              self._step, self._states)
        page.score += change
        if delta:
            self._move(p, delta)
            for j in range(i, len(path)):
                page.ends[j] += delta
        return self._finish(p, old_exit, self._answer[1] + change)

    def _splice(self, a, i, lo, stop, data, delta):
        """Repack the cut and its boundary pages, preserving untouched blocks."""
        pages = self._pages
        b, j, hi = self._locate(stop)
        left, right = pages[a], pages[b]
        first, last = left.blocks[i].data, right.blocks[j].data
        head, tail = first[:lo], last[hi:]
        if lo == len(first) and lo >= _MIN:
            i += 1
            head = b""
        if hi or len(last) < _MIN:
            j += 1
        else:
            tail = b""
        prefix, path = left.blocks[:i], left.path[:i]
        suffix, rest = right.blocks[j:], right.path[j:]
        old = right.path[j - 1][0] if j else 0
        size = len(head) + len(data) + len(tail)

        # Keep enough blocks for a whole page, unless this is the only one.
        if len(prefix) + len(suffix) < _FEW and size < _FEW * _MAX:
            if a:
                a -= 1
                prefix = pages[a].blocks + prefix
                path = pages[a].path + path
            elif b + 1 < len(pages):
                b += 1
                suffix += pages[b].blocks
                rest += pages[b].path

        if 0 < size < _MIN:
            if prefix:
                head = prefix.pop().data + head
                path.pop()
            elif suffix:
                tail += suffix.pop(0).data
                old = rest.pop(0)[0]

        old_exit = pages[b].path[-1][0]
        total = self._answer[1] - sum(pages[k].score for k in range(a, b + 1))
        state = path[-1][0] if path else (pages[a - 1].path[-1][0] if a else 0)
        middle = _middle(head, data, tail)
        for block in middle:
            result = self._step(block.data, state)
            path.append(result)
            state = result[0]
        if state != old:
            _repair(suffix, rest, 0, old, state, self._step, self._states)
        rebuilt = _pages(prefix + middle + suffix, path + rest)
        total += sum(page.score for page in rebuilt)

        self._move(a, delta)
        end = self._ends[a - 1] if a else 0
        ends = []
        for page in rebuilt:
            end += page.ends[-1]
            ends.append(end)
        pages[a:b + 1] = rebuilt
        self._ends[a:b + 1] = ends
        self._gap = a + len(rebuilt)
        return self._finish(self._gap - 1, old_exit, total)


def make(initial, scan, merge, step, states):
    """Build one independent scanner. Only single-state steps are needed."""
    return _Engine(initial, step, states)
