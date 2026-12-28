"""Replay two historical byte streams and compute exact source-layout statistics."""
from functools import partial
from hashlib import sha256
import json
from pathlib import Path

FIXTURE_SHA256 = "f23f5d56bdc229297d3d842d4b306e3a0088b73ba7d3797e28def1f7bb667b8a"
LAYOUTS = (
    ("source-layout", "tools/verify.py", b"\n", 96),
    ("report-words", "reports/README.md", b" \t\n\r\v\f", 48),
)


def records():
    """Load the initial bytes or splice alongside each commit and full-content SHA-256."""
    raw = Path(__file__).with_name("history.jsonl").read_bytes()
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError("fixture digest mismatch")
    lines = iter(raw.splitlines())
    if json.loads(next(lines))[0] != "byte-edits-v1":
        raise ValueError("unexpected fixture format")
    by_path = {path: [] for _, path, _, _ in LAYOUTS}
    for line in lines:
        path, commit, digest, *parts = json.loads(line)
        data = parts[-1].encode("utf-8")
        entry = (parts[0], parts[1], data) if by_path[path] else data
        by_path[path].append((commit, digest, entry))
    return by_path


# Summary fields are bytes, payload bytes, nonempty runs, over-wide runs,
# extra splits needed, leading width, trailing width.
def _scan(separators, width, data):
    runs = data.split(b"\n") if separators == b"\n" else data.split()
    lengths = list(map(len, runs))
    long = [n for n in lengths if n > width]
    first = lengths[0] if data and data[0] not in separators else 0
    last = lengths[-1] if data and data[-1] not in separators else 0
    return (len(data), sum(lengths), len(lengths) - lengths.count(0), len(long),
            sum((n - 1) // width for n in long), first, last)


def _merge(width, a, b):
    x, y = a[6], b[5]
    count, long, extra = a[2] + b[2], a[3] + b[3], a[4] + b[4]
    if x and y:
        count -= 1
        long += (x + y > width) - (x > width) - (y > width)
        extra += (x + y - 1) // width - (x - 1) // width - (y - 1) // width
    first = a[5] + y if a[5] == a[0] else a[5]
    last = x + b[6] if b[6] == b[0] else b[6]
    return a[0] + b[0], a[1] + b[1], count, long, extra, first, last


def cases():
    histories = records()
    out = {}
    for name, path, separators, width in LAYOUTS:
        rows = histories[path]
        edits = [payload for _, _, payload in rows[1:]]
        out[name] = (rows[0][2], partial(_scan, separators, width),
                     partial(_merge, width), edits)
    return out


def _local(data, width, left, right):
    """Count payload bytes inside the splice, but whole runs at both boundaries."""
    if 10 not in data:
        n = left + len(data) + right
        return len(data), int(n > 0), int(n > width), (n - 1) // width if n else 0, n, n
    sizes = list(map(len, data.split(b"\n")))
    sizes[0] += left
    sizes[-1] += right
    long = [n for n in sizes if n > width]
    return (len(data) - len(sizes) + 1, len(sizes) - sizes.count(0), len(long),
            sum((n - 1) // width for n in long), sizes[0], sizes[-1])


class _Runs:
    def __init__(self, initial, separators, width):
        table = bytearray(b"x" * 256)
        for i in separators:
            table[i] = 10
        self.classes = bytes(table)
        self.width = width
        self.buffer = bytearray(initial.translate(self.classes))
        self.summary = (len(initial),) + _local(self.buffer, width, 0, 0)

    def value(self):
        return self.summary

    def replace(self, start, stop, data):
        buf, width = self.buffer, self.width
        n = len(buf)
        inserted = data.translate(self.classes)
        if 2 * (stop - start) >= n:
            # At least as many old bytes removed as kept. Recount the result.
            buf = self.buffer = buf[:start] + inserted + buf[stop:]
            self.summary = (len(buf),) + _local(buf, width, 0, 0)
            return self.summary
        removed = buf[start:stop]
        if removed == inserted:
            return self.summary
        left = start - 1 - buf.rfind(b"\n", 0, start)
        end = buf.find(b"\n", stop)
        right = (n if end < 0 else end) - stop
        old = _local(removed, width, left, right)
        new = _local(inserted, width, left, right)
        buf[start:stop] = inserted
        s = self.summary
        self.summary = (len(buf), s[1] + new[0] - old[0], s[2] + new[1] - old[1],
                        s[3] + new[2] - old[2], s[4] + new[3] - old[3],
                        new[4] if start == left else s[5],
                        new[5] if stop + right == n else s[6])
        return self.summary


def special(name, initial, scan, merge):
    """Application-specific control. Only the indicated layout semantics are supported."""
    for key, _, separators, width in LAYOUTS:
        if name == key:
            return _Runs(initial, separators, width)
    raise KeyError(name)


def diagnostics(initial, edits):
    """Byte accounting only. Every snapshot contributes its full current length."""
    size = total = maximum = len(initial)
    added = removed = 0
    for start, stop, data in edits:
        added += len(data)
        removed += stop - start
        size += len(data) - (stop - start)
        total += size
        maximum = max(size, maximum)
    return dict(revisions=len(edits) + 1, initial=len(initial), final=size,
                inserted=added, removed=removed, full_snapshots=total, maximum=maximum)
