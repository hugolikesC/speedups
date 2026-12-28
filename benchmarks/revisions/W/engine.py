"""Summarize successive byte strings using exact matches at two scales."""

_BLOCK = 512
_FANOUT = 12
_GROUP = _BLOCK * _FANOUT
_WINDOW = 4


def _probe(data, start, stop, old, first, last):
    """Earliest full match in the new window, preferring earlier old pieces."""
    winner, offset = last, stop
    for index in range(first, last):
        at = data.find(old[index][0], start, stop)
        if 0 <= at < offset:
            winner, offset = index, at
            if at == start:
                break
    return winner, offset


def _matches(data, start, stop, old, limit):
    """Yield increasing (old index, new offset) pairs and an end marker."""
    i, j = 0, len(old)
    while i < j and data.startswith(old[i][0], start, stop):
        yield i, start
        start += len(old[i][0])
        i += 1

    end = stop
    while i < j and data.endswith(old[j - 1][0], start, end):
        j -= 1
        end -= len(old[j][0])

    if i < j and start < end:
        # Where old[i] would start if the remaining pieces ended at end.
        aligned = end - sum(len(old[k][0]) for k in range(i, j))
        wide = True
        while i < j and start < end:
            at = start
            if not data.startswith(old[i][0], start, end):
                last = min(i + _WINDOW, j)
                bound = min(end, start + (_WINDOW + 1) * limit)
                hit, at = _probe(data, start, bound, old, i, last)
                if hit == last and wide and bound < end:
                    # Allow one long resynchronization search per interval.
                    wide = False
                    hit, at = _probe(data, start, end, old, i, last)
                while i < hit:
                    aligned += len(old[i][0])
                    i += 1
                if i == last:
                    start = max(start, aligned)
                    continue

            yield i, at
            size = len(old[i][0])
            aligned += size
            start = at + size
            i += 1

    for index in range(j, len(old)):
        yield index, end
        end += len(old[index][0])
    yield len(old), stop


# Every piece is (exact bytes, summary, children). Only groups have children.
def _put(out, piece, limit, merge):
    """Keep adjacent pieces too large to fit together, even after tiny edits."""
    if not out or len(out[-1][0]) + len(piece[0]) > limit:
        out.append(piece)
        return

    a, x, left = out[-1]
    b, y, right = piece
    if left:
        # Only the seam between these two groups can need compaction.
        left = left.copy()
        _put(left, right[0], _BLOCK, merge)
        left.extend(right[1:])
    out[-1] = a + b, merge(x, y), left


def _fold(pieces, merge):
    value = pieces[0][1]
    for _, part, _ in pieces[1:]:
        value = merge(value, part)
    return value


def _rebuild(data, start, stop, old, grouped, scan, merge):
    limit = _GROUP if grouped else _BLOCK
    out = []
    previous = 0
    for index, at in _matches(data, start, stop, old, limit):
        if start < at:
            if grouped:
                # Descend only into gaps between reused groups.
                blocks = [p for g in old[previous:index] for p in g[2]]
                new = _rebuild(data, start, at, blocks, False, scan, merge)
                for k in range(0, len(new), _FANOUT):
                    batch = new[k:k + _FANOUT]
                    raw = b''.join(p[0] for p in batch)
                    _put(out, (raw, _fold(batch, merge), batch), limit, merge)
            else:
                for k in range(start, at, limit):
                    raw = data[k:min(k + limit, at)]
                    _put(out, (raw, scan(raw), ()), limit, merge)

        if index < len(old):
            piece = old[index]
            _put(out, piece, limit, merge)
            start = at + len(piece[0])
            previous = index + 1
    return out


class _Engine:
    __slots__ = ('_scan', '_merge', '_data', '_groups', '_answer')

    def __init__(self, scan, merge):
        self._scan = scan
        self._merge = merge
        self._data = None
        self._groups = []
        self._answer = None

    def apply(self, data):
        if data == self._data:
            return self._answer
        groups = _rebuild(data, 0, len(data), self._groups, True,
                          self._scan, self._merge)
        answer = _fold(groups, self._merge) if groups else self._scan(data)
        self._groups = groups
        self._data = data
        self._answer = answer
        return answer


def make(scan, merge):
    """Return an independent snapshot engine for the supplied callbacks."""
    return _Engine(scan, merge)
