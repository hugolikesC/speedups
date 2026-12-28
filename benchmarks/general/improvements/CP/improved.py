"""Ordered occurrence queries with lazy rank directories and dense fallbacks."""

from bisect import bisect_right
from collections import defaultdict, deque
from itertools import chain, compress, islice, repeat
from math import isqrt
from operator import eq


class _Directory:
    """Count consecutive blocks once. Decode only blocks containing requests."""

    __slots__ = ("source", "key", "base", "width", "counts", "decoded")

    def __init__(self, source, key, base=0):
        self.source = source
        self.key = key
        self.base = base
        self.width = max(512, isqrt(len(source) - base))
        self.counts = [0]
        self.decoded = {}

    def locate(self, rank):
        """Return a position sequence and local rank, or an empty sequence."""
        counts = self.counts
        src, key = self.source, self.key
        n = len(src)
        while counts[-1] <= rank:
            left = self.base + (len(counts) - 1) * self.width
            # Even a solid run in the rest of the column cannot supply rank.
            if rank - counts[-1] >= n - left:
                return (), 0
            right = min(n, left + self.width)
            if type(src) is bytes:
                hits = src.count(key, left, right)
            else:
                hits = src[left:right].count(key)
            counts.append(counts[-1] + hits)

        block = bisect_right(counts, rank) - 1
        positions = self.decoded.get(block)
        if positions is None:
            left = self.base + block * self.width
            right = min(n, left + self.width)
            hits = counts[block + 1] - counts[block]
            if hits == right - left:
                positions = range(left, right)
            elif type(src) is bytes and hits * 4 >= right - left:
                mask = bytearray(256)
                mask[key] = 1
                positions = tuple(compress(range(left, right),
                                           src[left:right].translate(mask)))
            else:
                positions = []
                seek = src.index
                at = left
                for _ in range(hits):
                    pos = seek(key, at, right)
                    positions.append(pos)
                    at = pos + 1
            self.decoded[block] = positions
        return positions, rank - counts[block]

    def position(self, rank):
        positions, local = self.locate(rank)
        return positions[local] if positions else -1

    def page(self, rows, offset, stop):
        batch = []
        while offset < stop:
            positions, local = self.locate(offset)
            if not positions:
                break
            take = min(stop - offset, len(positions) - local)
            if type(positions) is range and take == stop - offset and not batch:
                start = positions[local]
                return rows[start:start + take]
            batch.extend(map(rows.__getitem__, positions[local:local + take]))
            offset += take
        return tuple(batch)


def _lines(src, requests):
    # The last LF within the window ends a complete prefix. Never extend
    # a speculative split through an arbitrarily long subsequent line.
    n = len(src)
    if n <= 1024:
        head = src.split(b"\n")
        size = len(head)
        return tuple(head[i] if i < size else None for i in requests)
    base = src.rfind(10, 0, 1024) + 1
    head = src[:base - 1].split(b"\n") if base else ()
    size = len(head)
    tail = None
    saved = {}

    def read(i):
        nonlocal tail
        if i in saved:
            return saved[i]
        if i > n - base:
            return None
        if tail is None:
            tail = _Directory(src, 10, base)
        start = base
        if i:
            prev = tail.position(i - 1)
            if prev < 0:
                return None
            start = prev + 1
        end = tail.position(i)
        value = src[start:] if end < 0 else src[start:end]
        saved[i] = value
        return value

    return tuple(head[i] if i < size else read(i - size) for i in requests)


def _gaps(src, ticks, requests):
    buckets = [None] * 256
    cursors = [0] * 256
    index = src.index
    out = []
    for code, lo, hi in requests:
        values = buckets[code]
        if values is None:
            values = buckets[code] = []
        have = len(values)
        if hi >= have:
            cursor = cursors[code]
            if type(cursor) is int:
                if cursor < 0 or hi - have >= len(src) - cursor:
                    out.append(None)
                    continue
                if hi < 64:
                    # A negative lookup can happen at most once per byte.
                    try:
                        for _ in range(have, hi + 1):
                            at = index(code, cursor)
                            values.append(ticks[at])
                            cursor = at + 1
                    except ValueError:
                        cursors[code] = -1
                        out.append(None)
                        continue
                    cursors[code] = cursor
                else:
                    cursor = cursors[code] = _Directory(src, code, cursor)
            if type(cursor) is _Directory:
                end = cursor.position(hi - have)
                if end < 0:
                    out.append(None)
                else:
                    if lo < have:
                        begin = values[lo]
                    else:
                        at = end if lo == hi else cursor.position(lo - have)
                        begin = ticks[at]
                    out.append(ticks[end] - begin)
                continue
        out.append(values[hi] - values[lo])
    return tuple(out)


def _pages(labels, rows, requests):
    n = len(labels)
    if len(requests) == 1:
        name, offset, count = requests[0]
        if not offset and (count is None or count >= n):
            return (tuple(compress(rows, map(eq, labels, repeat(name)))),)

    groups = defaultdict(list)
    get = groups.get
    names, records = iter(labels), iter(rows)
    frontier = 0
    private = {}
    pending = iter(requests)
    out = []
    for request in pending:
        name, offset, count = request
        if count == 0 or offset >= n:
            out.append(())
            continue
        group = get(name, ())
        stop = n if count is None else offset + count
        if stop >= n:
            if offset < 128:
                break
            stop = n
        if len(group) >= stop or frontier == n:
            out.append(tuple(group[offset:stop]))
            continue
        while (len(group) < stop and frontier < n
               and name not in private and len(private) < 2):
            if offset - len(group) >= 128:
                first = frontier
            else:
                try:
                    first = labels.index(name, frontier)
                except ValueError:
                    private[name] = None
                    break
                if first - frontier < 128:
                    end = min(n, first + 128)
                    for key, row in zip(islice(names, end - frontier), records):
                        groups[key].append(row)
                    frontier = end
                    group = get(name)
                    continue
            # Save the rank at the cut. The shared group can later grow
            # past the cut, but only its original prefix belongs before it.
            private[name] = len(group), _Directory(labels, name, first)

        if len(group) >= stop or frontier == n:
            out.append(tuple(group[offset:stop]))
        elif name not in private:
            break
        elif private[name] is None:
            out.append(tuple(group[offset:stop]))
        else:
            cut, directory = private[name]
            rest = directory.page(rows, max(0, offset - cut), stop - cut)
            out.append(tuple(group[offset:cut]) + rest if offset < cut else rest)
    else:
        return tuple(out)

    # Group the remaining suffix once. Freeze on first use so that repeated
    # exports can share the same immutable tuple, even across other requests.
    deque(map(list.append, map(groups.__getitem__, names), records), maxlen=0)
    for name, offset, count in chain((request,), pending):
        group = get(name, ())
        if type(group) is list:
            group = groups[name] = tuple(group)
        if count is None:
            out.append(group[offset:] if offset else group)
        else:
            out.append(group[offset:offset + count])
    return tuple(out)


def improved(payload):
    """Return complete immutable answers for one immutable column and request tuple."""
    op, source, data, requests = payload
    if not requests:
        return ()
    if op == "line":
        return _lines(source, requests)
    if op == "gap":
        return _gaps(source, data, requests)
    if op == "page":
        return _pages(source, data, requests)
    raise ValueError("unknown operation")
