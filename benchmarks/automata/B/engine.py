"""Lazy finite-state scanning after splices in binary data."""

from itertools import chain
from math import isqrt


_ZERO = (0, 0)
_FLOOR = 16384


class _Piece:
    """One immutable byte range and only the transitions reached so far."""
    __slots__ = ("data", "key", "pair", "more", "edge")

    def __init__(self, data, key, pair, edge=None):
        self.data = data
        self.key = key
        self.pair = pair
        self.more = None
        self.edge = edge

    def run(self, state, step, states):
        if state == self.key:
            return self.pair
        entries = self.more
        if entries is None:
            self.more = entries = [None] * states
        hit = entries[state]
        if hit is None:
            entries[state] = hit = step(self.data, state)
        return hit


class _Editor:
    # Left pieces run in document order, right pieces in reverse order.
    # Each left edge stores the whole prefix answer through this piece.
    # Each right edge memoizes this piece through EOF by entering state.
    __slots__ = ("__weakref__", "_step", "_states", "_left", "_right", "_cut", "_size",
                 "_grain", "_reference", "_answer", "_start", "_end", "_hot")

    def __init__(self, initial, step, states):
        self._step = step
        self._states = states
        self._reset(initial)

    def _reset(self, text):
        self._size = self._cut = len(text)
        self._reference = max(_FLOOR, len(text))
        self._grain = 4 * isqrt(self._reference)
        self._left = []
        self._right = []
        self._start = self._end = len(text)
        self._hot = None
        self._answer = self._append(text)
        return self._answer

    def _append(self, text):
        """Scan a replacement region once on its actual prefix trajectory."""
        left = self._left
        before = left[-1].edge if left else _ZERO
        if not text:
            return before
        width = 2 * self._grain
        size = len(text)
        cut = (size - self._grain) // width * width if size > 2 * width else 0
        pos = 0
        while pos < size:
            # Leave no tiny trailing fragment.
            end = pos + width if pos < cut else size
            data = text[pos:end]
            if left and left[-1].data == data:
                # Equal neighbors may share bytes and local transitions.
                # The edge is position-dependent and must remain separate.
                neighbor = left[-1]
                if neighbor.more is None and self._states > 1:
                    neighbor.more = [None] * self._states
                pair = neighbor.run(before[0], self._step, self._states)
                item = _Piece(neighbor.data, neighbor.key, neighbor.pair)
                item.more = neighbor.more
            else:
                pair = self._step(data, before[0])
                item = _Piece(data, before[0], pair)
            item.edge = before = (pair[0], before[1] + pair[1])
            left.append(item)
            pos = end
        return before

    def _finish(self, before):
        """Follow the suffix until an exact cached transition applies."""
        if not self._right:
            return before
        state, score = before
        missed = None
        for piece in reversed(self._right):
            tail = piece.edge
            if type(tail) is tuple:
                # Initially there is just one known incoming state.
                if tail[0] == state:
                    state, score = tail[1], score + tail[2]
                    break
                table = [None] * self._states
                table[tail[0]] = (tail[1], tail[2])
                piece.edge = tail = table
            else:
                hit = tail[state]
                if hit is not None:
                    state, score = hit[0], score + hit[1]
                    break
            if missed is None:
                missed = []
            missed.append((tail, state, score))
            state, delta = piece.run(state, self._step, self._states)
            score += delta

        # Score is additive. A suffix result never contains a prefix cost.
        if missed is not None:
            for table, incoming, prefix in missed:
                table[incoming] = (state, score - prefix)
        return state, score

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self._answer
        if not self._size:
            return self._reset(data)
        diff = len(data) - (stop - start)
        left, cut = self._left, self._cut
        if self._hot is not None:
            pre, _, body, _, tail = self._hot
            length = cut - self._start + len(pre) + diff
            if (self._start <= start and stop <= self._end and
                    0 < length <= 4 * self._grain and
                    (length >= self._grain or (len(left) == 1 and not self._right))):
                return self._repeat(start, stop, data, diff)
            # Moving away. The active piece already knows its real
            # transition, so assembling the bytes needs no callback.
            left[-1].data = b"".join((pre, body, tail.data if tail else b""))
            self._hot = None

        if left and stop <= cut:
            old = left[-1]
            base = cut - len(old.data)
            length = len(old.data) + diff
            if (start >= base and 0 < length <= 4 * self._grain and
                    (length >= self._grain or (len(left) == 1 and not self._right))):
                a, b = start - base, stop - base
                if not diff and old.data.startswith(data, a):
                    return self._answer
                if stop == self._end and (start == stop or start == self._start):
                    return self._repeat(start, stop, data, diff)
                blob = old.data[:a] + data + old.data[b:]
                before = left[-2].edge if len(left) > 1 else _ZERO
                self._start = start
                pair = self._step(blob, before[0])
                after = pair[0], before[1] + pair[1]
                left[-1] = _Piece(blob, before[0], pair, after)
                self._end = start + len(data)
                self._size += diff
                self._cut += diff
                self._answer = self._finish(after)
                return self._answer

        if start == 0 and stop == self._size:
            if not data:
                return self._reset(data)
            # Keep exact matching end pieces on a full resend.
            limit = len(data)
            for p in chain(left, reversed(self._right)):
                if not data.startswith(p.data, start):
                    break
                start += len(p.data)
            if start == stop == limit:
                return self._answer
            for p in chain(self._right, reversed(left)):
                if start == stop or not data.endswith(p.data, start, limit):
                    break
                stop -= len(p.data)
                limit -= len(p.data)
            if not start and stop == self._size:
                return self._reset(data)
            data = data[start:limit]
        return self._splice(start, stop, data, self._size + diff)

    def _repeat(self, start, stop, data, diff):
        """A repeated field edit or continued typing inside the active piece."""
        left = self._left
        old = left[-1]
        before = left[-2].edge if len(left) > 1 else _ZERO
        rest = b""
        if self._hot is None:
            # Isolate an inner suffix only after locality is observed.
            base = self._cut - len(old.data)
            pre, body, rest = old.data[:start - base], data, old.data[stop - base:]
            if start == self._cut:
                prefix = old.edge
            elif pre:
                q, gain = self._step(pre, before[0])
                prefix = q, before[1] + gain
            else:
                prefix = before
            self._start = start
            source = prefix
            tail = None
            if start == stop and rest:
                # The prior prefix and old end determine this transition.
                known = old.edge[0], old.edge[1] - prefix[1]
                tail = _Piece(rest, prefix[0], known)
        else:
            pre, prefix, body, end, tail = self._hot
            if start == stop == self._end:
                source = end
                if type(body) is bytes:
                    body = bytearray(body)
                body.extend(data)
            else:
                a, b = start - self._start, stop - self._start
                if not diff and body.startswith(data, a):
                    return self._answer
                if a or b < len(body):
                    # Patching within this field preserves its outer context.
                    data = b"".join((body[:a], data, body[b:]))
                source, body = prefix, data

        if data:
            state, gain = self._step(data, source[0])
            changed = state, source[1] + gain
        else:
            changed = source

        if rest and tail is None:
            tail = _Piece(rest, changed[0], self._step(rest, changed[0]))
        if tail is not None:
            q, gain = tail.run(changed[0], self._step, self._states)
            after = q, changed[1] + gain
        else:
            after = changed
        self._hot = (pre, prefix, body, changed, tail)
        # The three live byte ranges replace the old bytes. Invalidate
        # every other incoming state, even if this answer did not change.
        old.data, old.key, old.more = None, before[0], None
        old.pair, old.edge = (after[0], after[1] - before[1]), after
        self._end = self._start + len(body)
        self._size += diff
        self._cut += diff
        self._answer = self._finish(after)
        return self._answer

    def _splice(self, start, stop, data, size):
        left, right = self._left, self._right
        cut = self._cut
        self._hot = None
        # Move only intact pieces between the previous cut and this edit.
        # When moving left, the old final answer seeds the untouched suffix.
        while cut > stop and cut - len(left[-1].data) >= stop:
            piece = left.pop()
            cut -= len(piece.data)
            q, z = left[-1].edge if left else _ZERO
            piece.edge = q, self._answer[0], self._answer[1] - z
            right.append(piece)
        while cut < start and cut + len(right[-1].data) <= start:
            piece = right.pop()
            cut += len(piece.data)
            q, z = left[-1].edge if left else _ZERO
            state, gain = piece.run(q, self._step, self._states)
            piece.edge = state, z + gain
            left.append(piece)

        # Equal replacements in a remote piece can retain its transitions.
        if size == self._size:
            if stop <= cut:
                part = left[-1].data
                offset = len(part) + start - cut
            elif start >= cut:
                part = right[-1].data
                offset = start - cut
            else:
                offset = -1
            if offset >= 0 and part.startswith(data, offset):
                self._cut = cut
                return self._answer

        # Discard the touched pieces, keeping only the boundary bytes.
        pre = right[-1].data[:start - cut] if cut < start else b""
        post = left[-1].data[stop - cut:] if cut > stop else b""
        lo = hi = cut
        while lo > start:
            part = left.pop().data
            lo -= len(part)
            if lo < start:
                pre = part[:start - lo]
        while hi < stop:
            part = right.pop().data
            hi += len(part)
            if hi > stop:
                post = part[stop - hi:]

        if size > 4 * self._reference or (self._reference > _FLOOR and
                                          4 * size < self._reference):
            return self._reset(b"".join([p.data for p in left] + [pre, data, post] +
                                        [p.data for p in reversed(right)]))
        text = pre + data + post
        # A previously tiny single-piece document also needs absorbing
        # when a large insertion lands exactly at one of its ends.
        if left and (0 < len(text) < self._grain or len(left[-1].data) < self._grain):
            part = left.pop().data
            lo -= len(part)
            text = part + text
        elif right and (0 < len(text) < self._grain or len(right[-1].data) < self._grain):
            text += right.pop().data

        self._start, self._end = start, start + len(data)
        self._cut, self._size = lo + len(text), size
        self._answer = self._finish(self._append(text))
        return self._answer


def make(initial, scan, merge, step, states):
    """Use only the positional single-state callback for a valid scanner."""
    return _Editor(initial, step, states)
