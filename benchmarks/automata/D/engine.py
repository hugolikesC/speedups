"""Incremental weighted byte scanning with a movable, single-state cursor."""

_BLOCK = 2048
_LIMIT = 2 * _BLOCK
_MIN = 64
_MARGIN = 128


class _Cursor:
    __slots__ = ("step", "states", "left", "right", "base", "before",
                 "window", "after", "answer", "previous", "cursor", "__weakref__")

    def __init__(self, initial, step, states):
        self.step = step
        self.states = states
        self.left = []
        self.right = []
        self.base = 0
        self.before = (0, 0)
        self.previous = self.cursor = -_LIMIT
        if len(initial) > _LIMIT:
            self._grow_left(initial, len(initial) - _BLOCK // 2)
            initial = initial[self.base:]
        self._evaluate(initial)

    def value(self):
        return self.answer

    # Both stacks keep the nearest block last. Each record consists of
    # (bytes, local rows, context). The context is a prefix checkpoint on
    # the left or a table of transformations of the entire suffix on the right.
    def _grow_left(self, buf, end):
        i = 0
        prefix = self.before
        while i < end:
            j = i + _BLOCK if end - i >= _BLOCK + _MIN else end
            block = buf[i:j]
            state, total = prefix
            rows = [None] * self.states
            row = rows[state] = self.step(block, state)
            self.left.append((block, rows, prefix))
            prefix = (row[0], total + row[1])
            i = j
        self.before = prefix
        self.base += end

    def _grow_right(self, buf, start):
        end = len(buf)
        while end > start:
            i = end - _BLOCK if end - start >= _BLOCK + _MIN else start
            self.right.append((buf[i:end], [None] * self.states, [None] * self.states))
            end = i

    def _fill(self, state):
        # Walk only to the next known boundary in this state. Record the
        # running cost there so each visited suffix can subtract its prefix.
        pending = []
        total = 0
        for block, rows, suffix in reversed(self.right):
            hit = suffix[state]
            if hit is not None:
                state = hit[0]
                total += hit[1]
                break
            pending.append((suffix, state, total))
            row = rows[state]
            if row is None:
                row = rows[state] = self.step(block, state)
            state = row[0]
            total += row[1]
        for suffix, entry, prior in pending:
            suffix[entry] = (state, total - prior)
        return state, total

    def _publish(self, window, after):
        self.window = window
        self.after = after
        if self.right:
            state, score = after
            tail = self.right[-1][2][state]
            if tail is None:
                tail = self._fill(state)
            result = (tail[0], score + tail[1])
        else:
            result = after
        self.answer = result
        return result

    def _evaluate(self, window):
        if not window:
            return self._publish(window, self.before)
        state, score = self.before
        end, change = self.step(window, state)
        return self._publish(window, (end, score + change))

    def _focus(self, buf, lo, hi):
        if lo >= _MIN:
            self._grow_left(buf, lo)
        else:
            lo = 0
        if len(buf) - hi >= _MIN:
            self._grow_right(buf, hi)
        else:
            hi = len(buf)
        return self._evaluate(buf[lo:hi])

    def _to_right(self, block, rows, before):
        # The following bytes are all unchanged. The old run supplies one
        # complete suffix row, even if several states map to the same state.
        suffix = [None] * self.states
        suffix[before[0]] = (self.answer[0], self.answer[1] - before[1])
        self.right.append((block, rows, suffix))

    def _seal(self, block, before, after, forward):
        # Absorbing a tiny window can overfill a block. One step at the
        # new cut gives both rows by subtraction, in either direction.
        if len(block) > _LIMIT:
            a, b = block[:_BLOCK], block[_BLOCK:]
            state, price = self.step(a, before[0])
            mid = (state, before[1] + price)
            if forward:
                self._seal(a, before, mid, True)
                self._seal(b, mid, after, True)
            else:
                self._seal(b, mid, after, False)
                self._seal(a, before, mid, False)
            return
        rows = [None] * self.states
        rows[before[0]] = (after[0], after[1] - before[1])
        if forward:
            self.left.append((block, rows, before))
        else:
            self._to_right(block, rows, before)

    def _seek(self, start, stop):
        """Move the window until it touches the edit, before changing any bytes."""
        base, before = self.base, self.before
        w, after = self.window, self.after
        if start > base + len(w):
            if 0 < len(w) < _MIN:
                piece, rows, _ = self.right.pop()
                row = rows[after[0]]
                after = (row[0], after[1] + row[1])
                w += piece
            if start > base + len(w):
                if w:
                    self._seal(w, before, after, True)
                base += len(w)
                before = after
                w = b""
                while base < start:
                    piece, rows, _ = self.right.pop()
                    if base + len(piece) > start:
                        w = piece
                        break
                    # Every complete answer has a cached local row for
                    # every block on its actual path, including suffix hits.
                    self.left.append((piece, rows, before))
                    row = rows[before[0]]
                    before = (row[0], before[1] + row[1])
                    base += len(piece)
        elif stop < base:
            if 0 < len(w) < _MIN:
                piece, _, before = self.left.pop()
                w = piece + w
                base -= len(piece)
            if stop < base:
                if w:
                    self._seal(w, before, after, False)
                w = b""
                while stop < base:
                    piece, rows, before = self.left.pop()
                    base -= len(piece)
                    if base < stop:
                        w = piece
                        break
                    self._to_right(piece, rows, before)
        self.before = before
        self.base = base
        return w

    def _splice(self, start, stop, data):
        w = self._seek(start, stop)
        a, b = start - self.base, stop - self.base
        if a < 0:
            while a < 0:
                block, _, self.before = self.left.pop()
                self.base -= len(block)
                a += len(block)
            head = block[:a]
        else:
            head = w[:a]
        if b > len(w):
            b -= len(w)
            while b > 0:
                block = self.right.pop()[0]
                b -= len(block)
            tail = block[len(block) + b:]
        else:
            tail = w[b:]
        buf = b"".join((head, data, tail)) if head or tail else data
        return buf, len(head)

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        w = self.window
        a, b = start - self.base, stop - self.base
        n, width = len(w), len(data)
        exact = self.previous == start and self.cursor == stop and width <= _MARGIN
        nearby = abs(start - self.cursor) <= _MARGIN
        self.previous, self.cursor = start, start + width

        if a < 0 or b > n:
            buf, a = self._splice(start, stop, data)
        elif b - a == width and w.startswith(data, a):
            return self.answer
        elif a == b == n and n + width <= _LIMIT:
            state, score = self.after
            end, change = self.step(data, state)
            return self._publish(w + data, (end, score + change))
        elif (self.states == 1 and b - a + width <= n // 2
              and n - (b - a) + width <= _LIMIT):
            # A one-state machine has additive scores for arbitrary slices.
            change = self.step(data, 0)[1] if width else 0
            if b > a:
                change -= self.step(w[a:b], 0)[1]
            self.window = w[:a] + data + w[b:]
            self.after = (0, self.after[1] + change)
            self.answer = (0, self.answer[1] + change)
            return self.answer
        elif (a == b and (not a or a == n) and n >= _MIN
              and (n >= 4 * _MARGIN or n + width > _LIMIT)):
            forward = a == n
            self._seal(w, self.before, self.after, forward)
            if forward:
                self.base += n
                self.before = self.after
            buf, a = data, 0
        elif not a and b == n:
            buf = data
        else:
            buf = b"".join((w[:a], data, w[b:]))

        # Narrow after nearby edits. A repeated rewrite inside a small
        # window can isolate just the replacement, leaving both sides fixed.
        size = len(buf)
        if size > _LIMIT or (nearby and size > 4 * _MARGIN):
            pos = a + width
            return self._focus(buf, pos - _MARGIN, pos + _MARGIN)
        if exact and (a >= _MIN or size - a - width >= _MIN):
            return self._focus(buf, a, a + width)
        return self._evaluate(buf)


def make(initial, scan, merge, step, states):
    """Start in state zero. Only the single-state callback is needed."""
    return _Cursor(initial, step, states)
