"""Online leftmost range minima with scan-funded block indexes."""

_BLOCK = 32
_STRIDE = 64 * _BLOCK  # All indexes share the same block boundaries.
_CACHE_LIMIT = 2048
_INFINITY = (10**9 + 1, 0)


def _scan(values, left, right):
    value = min(values[left:right])
    return value, values.index(value, left, right)


def _build(values, start, stop):
    # Both window boundaries are block-aligned except possibly the array end.
    row = [_scan(values, i, min(i + _BLOCK, stop))
           for i in range(start, stop, _BLOCK)]
    rows = [row]
    step = 1
    while step * 2 <= len(rows[0]):
        row = [a if a <= b else b for a, b in zip(row, row[step:])]
        rows.append(row)
        step *= 2
    return rows


def _span(rows, first, stop):
    """Minimum of a nonempty span of whole blocks."""
    level = (stop - first).bit_length() - 1
    row = rows[level]
    a, b = row[first], row[stop - (1 << level)]
    return a if a <= b else b


class _Engine:
    def __init__(self, spec):
        self.values = spec
        self.cache = {}
        self.prefix = {}
        self.suffix = {}
        self.windows = {}
        self.remaining = len(spec)
        self.rows = None
        self.last = None

    def _indexed(self, rows, base, left, right):
        # Width > one block guarantees distinct end blocks.
        first = (left - base) // _BLOCK
        last = (right - 1 - base) // _BLOCK
        best = _span(rows, first, last + 1)
        if left <= best[1] < right:
            return best
        if self.values[left] == best[0]:
            return best[0], left

        # A whole end block bounds its clipped part from below. Scan only
        # competitive parts whose own block winner was clipped off.
        best = _span(rows, first + 1, last) if first + 1 < last else _INFINITY
        blocks = rows[0]
        a = blocks[first]
        if a < best:
            if a[1] < left:
                a = self.suffix.get(left)
                if a is None:
                    end = base + (first + 1) * _BLOCK
                    a = self.suffix[left] = _scan(self.values, left, end)
            if a < best:
                best = a
        b = blocks[last]
        if b < best:
            if b[1] >= right:
                b = self.prefix.get(right)
                if b is None:
                    start = base + last * _BLOCK
                    b = self.prefix[right] = _scan(self.values, start, right)
            if b < best:
                best = b
        return best

    def _learn(self, left, right, width):
        # A previous enclosing scan may already certify this answer.
        if self.last is not None:
            lo, hi, pair = self.last
            if lo <= left and right <= hi and left <= pair[1] < right:
                return pair

        window = None
        n = len(self.values)
        if n >= 4 * _STRIDE and width <= _STRIDE:
            base = left - left % _STRIDE
            window = self.windows.get(base)
            if window is None:
                window = [min(2 * _STRIDE, n - base), None]
                self.windows[base] = window
            if window[1] is not None:
                return self._indexed(window[1], base, left, right)

        # Count only the excess over a small direct scan, on unsolved misses.
        charge = width - _BLOCK
        self.remaining -= charge
        if self.remaining <= 0:
            self.rows = _build(self.values, 0, n)
            self.windows.clear()
            self.last = None
            return self._indexed(self.rows, 0, left, right)
        if window is not None:
            window[0] -= charge
            if window[0] <= 0:
                window[1] = _build(self.values, base, min(base + 2 * _STRIDE, n))
                return self._indexed(window[1], base, left, right)

        pair = _scan(self.values, left, right)
        self.last = left, right, pair
        return pair

    def apply(self, request):
        answers = []
        cache = self.cache
        values = self.values
        for interval in request:
            pair = cache.get(interval)
            if pair is None:
                left, right = interval
                width = right - left
                if width == 0:
                    pair = (None, None)
                elif width == 1:
                    pair = values[left], left
                elif width == 2:
                    i = left if values[left] <= values[left + 1] else left + 1
                    pair = values[i], i
                elif width <= _BLOCK:
                    pair = _scan(values, left, right)
                elif self.rows is None:
                    pair = self._learn(left, right, width)
                else:
                    pair = self._indexed(self.rows, 0, left, right)
                if len(cache) >= _CACHE_LIMIT:
                    cache.clear()
                cache[interval] = pair
            answers.append(pair)
        return tuple(answers)


def make(spec):
    return _Engine(spec)
