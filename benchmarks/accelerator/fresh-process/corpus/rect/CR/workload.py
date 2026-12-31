"""Physical Markdown line counts and UTF-8 byte totals by directory."""

from collections import Counter, deque
import re


_MAX_INT = (1 << 31) - 1
_BANDS = (
    (0, 1),
    (1, 41),
    (41, 81),
    (81, 101),
    (101, 121),
    (121, 161),
    (161, 241),
    (241, _MAX_INT),
)


def _lines(files):
    for data in files:
        start = 0
        # A CRLF is one terminator. EOF closes only an unfinished line.
        for boundary in re.finditer(rb"\r\n?|\n|\Z", data):
            stop = boundary.end()
            size = stop - start
            if 0 < size < _MAX_INT:
                length = len(data[start:boundary.start()].decode("utf-8"))
                yield length, size
            start = stop


def build(docs):
    """Return one contiguous range per selected directory, in report order."""
    parents = tuple(path.rpartition("/")[0] for path, _, _ in docs)
    files = {}
    referring_files = Counter()
    for directory, (_, content, targets) in zip(parents, docs):
        if content:
            files.setdefault(directory, []).append(content)
        # Each source file votes once for each directory it links into.
        destinations = dict.fromkeys(parents[target] for target in targets)
        referring_files.update(destinations.keys())

    order = sorted(files, key=lambda d: (-referring_files[d], d))[:128]
    blocks = [[] for _ in order]
    pending = deque((block, _lines(files[d])) for block, d in zip(blocks, order))
    remaining = 64_000
    while pending and remaining:
        block, stream = pending.popleft()
        row = next(stream, None)
        if row is not None:
            block.append(row)
            remaining -= 1
            pending.append((block, stream))

    rows = []
    requests = []
    # An entirely empty collection still has one report of eight zeroes.
    for block in blocks or ((),):
        left = len(rows)
        rows.extend(block)
        right = len(rows)
        requests.extend((left, right, low, high) for low, high in _BANDS)
    return tuple(rows), tuple(requests)
