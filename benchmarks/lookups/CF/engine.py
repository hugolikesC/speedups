"""First-minimum queries with a bounded memo and lazy block minima."""

_SHIFT = 5
_BLOCK = 1 << _SHIFT
_LIMIT = 4096


class _Ranges(dict):
    __slots__ = ("_values", "_rows")

    def __init__(self, values):
        self._values = values
        blocks = (len(values) + _BLOCK - 1) >> _SHIFT
        self._rows = tuple({} for _ in range(blocks.bit_length()))

    def apply(self, request):
        return tuple(map(self.__getitem__, request))

    def _scan(self, left, right):
        values = self._values
        value = min(values[left:right])
        return value, values.index(value, left, right)

    def _tile(self, level, start):
        """Winner of 2**level blocks beginning at block start."""
        row = self._rows[level]
        pair = row.get(start)
        if pair is None:
            if level:
                half = 1 << (level - 1)
                pair = min(self._tile(level - 1, start),
                           self._tile(level - 1, start + half))
            else:
                left = start << _SHIFT
                pair = self._scan(left, min(left + _BLOCK, len(self._values)))
            row[start] = pair
        return pair

    def _blocks(self, start, stop):
        """Cover nonempty [start, stop) with one or two overlapping tiles."""
        level = (stop - start).bit_length() - 1
        tail = stop - (1 << level)
        first = self._tile(level, start)
        if start == tail:
            return first
        return min(first, self._tile(level, tail))

    def _wide(self, left, right):
        first = left >> _SHIFT
        last = (right - 1) >> _SHIFT
        pair = self._blocks(first, last + 1)
        if left <= pair[1] < right:
            return pair
        if self._values[left] == pair[0]:
            return pair[0], left

        # More than two blocks' worth of items implies a nonempty interior.
        return min(self._scan(left, (first + 1) << _SHIFT),
                   self._blocks(first + 1, last),
                   self._scan(last << _SHIFT, right))

    def __missing__(self, bounds):
        left, right = bounds
        if left == right:
            pair = (None, None)
        elif right == left + 1:
            pair = self._values[left], left
        elif right - left <= 2 * _BLOCK:
            pair = self._scan(left, right)
        else:
            pair = self._wide(left, right)
        if len(self) == _LIMIT:
            self.clear()
        self[bounds] = pair
        return pair


def make(spec):
    return _Ranges(spec)
