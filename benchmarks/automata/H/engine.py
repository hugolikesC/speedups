"""Incremental finite-state scoring of editable byte strings."""

from bisect import bisect_left, bisect_right


_PAGE = 2048
_LIMIT = 2 * _PAGE
_DIRECT = 512
_HALO = 64


class _Sum:
    """One state makes every byte contribution independent of its neighbors."""

    __slots__ = ("step", "front", "back", "answer", "__weakref__")

    def __init__(self, raw, step):
        self.step = step
        self.front = bytearray()  # stored backwards to make prepends cheap
        self.back = bytearray(raw)
        self.answer = step(raw, 0)

    def value(self):
        return self.answer

    def _range(self, i, j):
        k = len(self.front)
        score = 0
        if i < k:
            # Direction is immaterial only for this one-state scanner.
            score = self.step(bytes(self.front[max(k - j, 0):k - i]), 0)[1]
        if j > k:
            score += self.step(bytes(self.back[max(i - k, 0):j - k]), 0)[1]
        return score

    def replace(self, start, stop, data):
        front, back = self.front, self.back
        k = len(front)
        size = k + len(back)
        cut = stop - start
        if not cut and not data:
            return self.answer
        if not start and stop == size:
            self.front.clear()
            self.back = bytearray(data)
            self.answer = self.step(data, 0)
            return self.answer
        if cut == len(data) and start >= k and back.startswith(data, start - k):
            return self.answer

        score = self.answer[1]
        if cut > size - cut:
            score = self._range(0, start) if start else 0
            if stop < size:
                score += self._range(stop, size)
        elif cut:
            score -= self._range(start, stop)
        if data:
            score += self.step(data, 0)[1]
        if not stop:
            front.extend(data[::-1])
        elif start == size:
            back.extend(data)
        elif start >= k:
            back[start - k:stop - k] = data
        elif stop <= k:
            front[k - stop:k - start] = data[::-1]
        else:
            del front[:k - start]
            back[:stop - k] = data
        self.answer = (0, score)
        return self.answer


class _Block:
    __slots__ = ("raw", "pair", "rows")

    def __init__(self, raw, pair):
        self.raw = raw
        self.pair = pair
        self.rows = None


class _Window:
    """A fixed prefix and suffix within one repeatedly edited block."""

    __slots__ = ("begin", "tail", "prefix", "rows")

    def __init__(self, block, state, begin, end, states, step):
        raw = block.raw
        self.begin, self.tail = begin, len(raw) - end
        self.prefix = step(raw[:begin], state) if begin else (state, 0)
        if self.tail:
            self.rows = [None] * states
            mid, cost = step(raw[begin:end], self.prefix[0]) if begin < end else (self.prefix[0], 0)
            # The old full result determines one suffix row by subtraction.
            self.rows[mid] = (block.pair[0], block.pair[1] - self.prefix[1] - cost)

    def run(self, raw, step):
        state, score = self.prefix
        end = len(raw) - self.tail
        if self.begin < end:
            state, extra = step(raw[self.begin:end], state)
            score += extra
        if self.tail:
            pair = self.rows[state]
            if pair is None:
                pair = self.rows[state] = step(raw[end:], state)
            state, extra = pair
            score += extra
        return state, score


def _tiles(left, a, patch, right, b):
    """Yield contiguous pieces of left[:a] + patch + right[b:] without flattening."""
    end = a + len(patch)
    size = end + len(right) - b
    width = max(_PAGE, (size + 511) // 512)
    for lo in range(0, size, width):
        hi = min(size, lo + width)
        part = left[lo:min(a, hi)] if lo < a else b""
        if lo < end and hi > a:
            part += patch[max(0, lo - a):hi - a]
        if hi > end:
            part += right[b + max(0, lo - end):b + hi - end]
        yield part


class _Machine:
    __slots__ = ("step", "states", "size", "answer", "blocks", "ends",
                 "hot", "shift", "mark", "window", "deltas", "resident", "__weakref__")

    def __init__(self, raw, step, states):
        self.step, self.states = step, states
        self._reset(raw)

    def _reset(self, raw):
        self.size = len(raw)
        self.answer = self.step(raw, 0)
        self.blocks = [_Block(raw, self.answer)] if raw else []
        self.ends = [self.size] if raw else []
        self.hot, self.shift = -1, 0
        self.window = self.mark = self.deltas = None
        return self.answer

    def value(self):
        return self.answer

    def _walk(self, i, old, state, final):
        """Change the suffix entry, stopping at the first state convergence."""
        blocks = self.blocks
        first, delta = i, 0
        while old != state and i < len(blocks):
            block = blocks[i]
            previous = block.pair
            rows = block.rows
            if rows is None:
                rows = block.rows = [None] * self.states
                rows[old] = previous
            pair = rows[state]
            if pair is None:
                pair = rows[state] = self.step(block.raw, state)
            block.pair = pair
            delta += pair[1] - previous[1]
            old, state = previous[0], pair[0]
            i += 1
        return (final if old == state else state), delta, i - first

    def _finish(self, after, old, state, delta):
        final, total = self.answer
        if old == state:
            pass
        elif after == len(self.blocks):
            final = state
        elif self.deltas is None:
            out, extra, visits = self._walk(after, old, state, final)
            if visits >= 4 and after and self.hot == after - 1:
                # Normalize the old suffix score to zero. Only differences
                # between entries are needed while the suffix stays intact.
                rows = self.deltas = [None] * self.states
                rows[old] = (final, 0)
                rows[state] = (out, extra)
                self.resident = state
            final = out
            delta += extra
        else:
            rows = self.deltas
            row = rows[state]
            if row is None:
                prior, offset = rows[self.resident]
                out, extra, _ = self._walk(after, self.resident, state, prior)
                row = rows[state] = (out, offset + extra)
                self.resident = state
            final = row[0]
            delta += row[1] - rows[old][1]
        self.answer = (final, total + delta)
        return self.answer

    def _sync(self):
        # A previous suffix hit may have bypassed the materialized block path.
        if self.deltas is not None:
            state = self.blocks[self.hot].pair[0]
            if state != self.resident:
                self._walk(self.hot + 1, self.resident, state, self.deltas[self.resident][0])
            self.deltas = None
        if self.shift:
            ends, d = self.ends, self.shift
            ends[self.hot:] = [x + d for x in ends[self.hot:]]
            self.shift = 0
        self.hot = -1
        self.window = self.mark = None

    def _append(self, data):
        if self.deltas is not None:
            self._sync()
        state, score = self.answer
        pair = self.step(data, state)
        size = len(data)
        self.size += size
        last = self.blocks[-1]
        if len(last.raw) + size <= _LIMIT:
            last.raw += data
            last.pair = (pair[0], last.pair[1] + pair[1])
            last.rows = None
            self.ends[-1] += size
            if self.hot == len(self.blocks) - 1:
                self.window = self.mark = None
        else:
            self.blocks.append(_Block(data, pair))
            self.ends.append(self.size - self.shift)
        self.answer = (pair[0], score + pair[1])
        return self.answer

    def _local(self, i, a, b, data, change):
        block = self.blocks[i]
        old = block.raw
        if not change and old.startswith(data, a):
            return self.answer
        state = self.blocks[i - 1].pair[0] if i else 0
        raw = old[:a] + data + old[b:]
        window = self.window
        if window and (a < window.begin or b > len(old) - window.tail):
            window = self.window = None
        if (not window and self.mark and len(old) > _DIRECT
                and abs(a - self.mark[0]) <= _HALO and b - a <= 2 * _HALO):
            pad = 0 if (a, b) == self.mark else _HALO
            window = self.window = _Window(block, state, max(0, a - pad),
                                          min(len(old), b + pad), self.states, self.step)
        pair = window.run(raw, self.step) if window else self.step(raw, state)
        previous = block.pair
        block.raw, block.pair, block.rows = raw, pair, None
        self.mark = (a, a + len(data))
        self.size += change
        self.shift += change
        return self._finish(i + 1, previous[0], pair[0], pair[1] - previous[1])

    def _rebuild(self, i, j, a, b, data, change):
        blocks, ends = self.blocks, self.ends
        left, right = blocks[i].raw, blocks[j].raw
        start = ends[i - 1] if i else 0
        retained = self.size + change - len(data)
        if (self.size + change <= _DIRECT or
                (retained * 2 <= self.size and len(data) >= retained)):
            pieces = [v.raw for v in blocks[:i]]
            pieces.extend((left[:a], data, right[b:]))
            pieces.extend(v.raw for v in blocks[j + 1:])
            return self._reset(b"".join(pieces))

        old = blocks[j].pair[0]
        delta = -sum(blocks[k].pair[1] for k in range(i, j + 1))
        state = blocks[i - 1].pair[0] if i else 0
        parts, offsets = [], []
        pos = start
        for raw in _tiles(left, a, data, right, b):
            pair = self.step(raw, state)
            parts.append(_Block(raw, pair))
            state = pair[0]
            delta += pair[1]
            pos += len(raw)
            offsets.append(pos)
        after = i + len(parts)
        blocks[i:j + 1] = parts
        if change:
            ends[i:] = offsets + [x + change for x in ends[j + 1:]]
        else:
            ends[i:j + 1] = offsets
        self.size += change
        if parts:
            # Retain a hint only if the insertion lives in a single new block.
            k = bisect_right(ends, start + a, i, after)
            if k < after and start + a + len(data) <= ends[k]:
                self.hot = k
                offset = start + a - (ends[k - 1] if k else 0)
                self.mark = (offset, offset + len(data))
        return self._finish(after, old, state, delta)

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        if start == 0 and stop == self.size:
            if len(self.blocks) == 1 and self.blocks[0].raw == data:
                return self.answer
            return self._reset(data)
        if start == self.size:
            return self._append(data)

        change = len(data) - (stop - start)
        ends, blocks, i = self.ends, self.blocks, self.hot
        if i >= 0:
            base = ends[i - 1] if i else 0
            if base <= start and stop <= ends[i] + self.shift:
                if 0 < len(blocks[i].raw) + change <= _LIMIT:
                    return self._local(i, start - base, stop - base, data, change)
            self._sync()

        i = bisect_right(ends, start)
        base = ends[i - 1] if i else 0
        a = start - base
        if stop <= ends[i] and 0 < len(blocks[i].raw) + change <= _LIMIT:
            self.hot = i
            return self._local(i, a, stop - base, data, change)
        if not change and stop <= ends[i] and blocks[i].raw.startswith(data, a):
            return self.answer
        j = bisect_left(ends, stop, i)
        b = stop - (ends[j - 1] if j else 0)
        return self._rebuild(i, j, a, b, data, change)


def make(initial, scan, merge, step, states):
    """Build an independent editor. Only the single-entry callback is needed."""
    return _Sum(initial, step) if states == 1 else _Machine(initial, step, states)
