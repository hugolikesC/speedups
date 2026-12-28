"""Exact fixed-block reuse for successive bytes snapshots."""

_BLOCK = 1024
_GROUP = 16 * _BLOCK


class _Table:
    """Two generations, each bounded in both entry count and key size."""

    __slots__ = ("width", "limit", "recent", "older")

    def __init__(self, width, limit):
        self.width = width
        self.limit = limit
        self.recent = {}
        self.older = {}

    def put(self, key, record):
        if len(self.recent) == self.limit:
            self.older, self.recent = self.recent, {}
        self.recent[key] = record

    def get(self, key):
        record = self.recent.get(key)
        if record is None:
            record = self.older.get(key)
            if record is not None:
                self.put(key, record)
        return record

    def take(self, data, start, phase):
        """Consume a fixed block, a tail, or a gap before a verified block."""
        end = start + self.width
        key = data[start:end]
        record = self.get(key)
        if record is None:
            gap = (phase - start) % self.width
            if gap and end + gap <= len(data):
                ahead = data[start + gap:end + gap]
                if ahead in self.recent or ahead in self.older:
                    key = key[:gap]
                    record = self.get(key)
        return key, record


def _join(parts, merge):
    """Reduce adjacent ranges in order, carrying odd tails to the next round."""
    while len(parts) > 1:
        n = len(parts)
        pairs = [merge(parts[i], parts[i + 1]) for i in range(0, n - 1, 2)]
        if n % 2:
            pairs.append(parts[-1])
        parts = pairs
    return parts[0]


class _Engine:
    __slots__ = ("scan", "merge", "blocks", "groups", "last", "tail")

    def __init__(self, scan, merge):
        self.scan = scan
        self.merge = merge
        self.blocks = _Table(_BLOCK, 256)
        self.groups = _Table(_GROUP, 16)
        self.last = None
        self.tail = 0

    def _group(self, data, phase):
        parts = []
        pos = 0
        while pos < len(data):
            key, record = self.blocks.take(data, pos, phase)
            if record is None:
                record = (self.scan(key),)
                self.blocks.put(key, record)
            parts.append(record[0])
            pos += len(key)
        # Remember the final block's alignment, even on a group cache hit.
        grid = (pos - len(key)) % _BLOCK
        return _join(parts, self.merge), grid

    def apply(self, data):
        if self.last is not None and data == self.last[0]:
            return self.last[1]
        if not data:
            answer = self.scan(data)
            self.tail = 0
        else:
            # Predict the old trailing grid translated by the length change.
            phase = (len(data) - self.tail) % _GROUP if self.tail else 0
            parts = []
            pos = 0
            while pos < len(data):
                key, record = self.groups.take(data, pos, phase)
                if record is None:
                    record = self._group(key, phase - pos)
                    self.groups.put(key, record)
                parts.append(record[0])
                pos += len(key)
            self.tail = len(key) - record[1]
            answer = _join(parts, self.merge)
        self.last = (data, answer)
        return answer


def make(scan, merge):
    """Create an independent engine for a composable bytes summary."""
    return _Engine(scan, merge)
