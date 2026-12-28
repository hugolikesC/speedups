"""Batch transforms with compact source strips and shared output intervals."""

from bisect import bisect_left
from itertools import accumulate, compress


def _union(answers):
    """Consecutive groups of sorted, distinct, nonempty source windows."""
    pairs = []
    hi = -1
    for pair in sorted(answers):
        a, b = pair
        if a == b:
            continue
        if a > hi:
            if pairs:
                yield lo, hi, pairs
            lo, hi, pairs = a, b, []
        elif b > hi:
            hi = b
        pairs.append(pair)
    if pairs:
        yield lo, hi, pairs


def _fixed(source, book, width, regions, answers):
    # Compact first so gaps cost no translations and each lane runs once.
    strips = list(regions)
    if not strips:
        return
    data = b"".join(source[a:b] for a, b, _ in strips)
    if book is None:
        packed = data.upper()
    elif len(data) < 32:
        packed = b"".join(map(book.__getitem__, data))
    elif width == 1:
        packed = data.translate(b"".join(book))
    else:
        palette = b"".join(book)
        buf = bytearray(width * len(data))
        for lane in range(width):
            buf[lane::width] = data.translate(palette[lane::width])
        packed = bytes(buf)
        del buf
    del data
    size = 0
    for lo, hi, pairs in strips:
        offset = width * (size - lo)
        for pair in pairs:
            answers[pair] = packed[offset + pair[0] * width:offset + pair[1] * width]
        size += hi - lo


def _project(pairs, answers, packed, lo=0, cuts=None, pieces=False):
    """Share equal output intervals. Only the current left rank can recur."""
    if not packed:
        return
    left = right = -1
    ends = None
    for key in pairs:
        a, b = key
        if cuts is None:
            i, j = bisect_left(packed, a), bisect_left(packed, b)
        else:
            i, j = cuts[a - lo], cuts[b - lo]
        if i == j:
            continue
        if i != left:
            left, ends = i, None
        elif j == right:
            answers[key] = value
            continue
        elif ends is None:
            # Allocate a map only after two distinct right ranks share a left.
            ends = {right: value}
        elif j in ends:
            answers[key] = ends[j]
            continue
        right = j
        value = b"".join(packed[i:j]) if pieces else packed[i:j]
        if ends is not None:
            ends[j] = value
        answers[key] = value


def _crossings(source, threshold, regions, answers):
    # One left context sample per strip. Never consume a transition at a seam.
    work, pieces = [], []
    for lo, stop, pairs in regions:
        first = max(1, lo)
        if first < stop:
            pieces.append(source[first - 1:stop])
            work.append((first, stop, pairs))
    if not work:
        return
    flags = bytes(threshold) + b"\x01" * (256 - threshold)
    data = b"".join(pieces).translate(flags)
    del pieces
    bits = int.from_bytes(data, "little")
    size = len(data)
    del data
    changes = (bits >> 8) & ~bits
    del bits
    if not changes:
        return
    # With few hits, native search skips long stretches of unused indices.
    sparse = changes.bit_count() * 24 < size
    mask = changes.to_bytes(size - 1, "little")
    del changes
    offset = 0
    for first, stop, pairs in work:
        end = offset + stop - first
        if sparse:
            hits = []
            k = mask.find(b"\x01", offset, end)
            while k != -1:
                hits.append(first + k - offset)
                k = mask.find(b"\x01", k + 1, end)
            events = tuple(hits)
        else:
            events = tuple(compress(range(first, stop), mask[offset:end]))
        offset = end + 1
        if len(pairs) == 1:
            answers[pairs[0]] = events
        else:
            _project(pairs, answers, events)


def _variable(source, book, regions, answers):
    # Omit zero-length emissions before building rows when the plan needs
    # only aggregate cuts. Preserve the original decimal conversion for CSV.
    if book is None:
        def encode(part):
            return b"".join([b"%d,%d,%d\n" % (num, qty, qty * price)
                             for num, qty, price, void in part if not void])
    else:
        lookup = book.__getitem__
        deleted = bytes(i for i, entry in enumerate(book) if not entry)
        if len(deleted) == len(book):
            return

        if all(len(entry) <= 1 for entry in book):
            table = bytes(entry[0] if entry else 0 for entry in book)

            def encode(part):
                return part.translate(table, deleted)
        else:
            def encode(part):
                if deleted:
                    part = part.translate(None, deleted)
                return b"".join(map(lookup, part))

    for lo, hi, pairs in regions:
        d = len(pairs)
        if d == 1:
            answers[pairs[0]] = encode(source[lo:hi])
            continue
        small = 2 * d * d <= hi - lo
        if small or 8 * d <= hi - lo:
            # Every request consists of whole cells. Skip empty cells so
            # different endpoints can map to the same output boundary.
            boundaries = sorted({x for pair in pairs for x in pair})
            chunks = []
            rank = {lo: 0}
            a, size = lo, 0
            for b in boundaries[1:]:
                block = encode(source[a:b])
                if block:
                    chunks.append(block)
                    size += len(block)
                rank[b] = len(chunks) if small else size
                a = b
            # Bound total chunk references per strip before using direct joins.
            packed = chunks if small else b"".join(chunks)
            _project(pairs, answers, packed, cuts=rank, pieces=small)
        else:
            if book is None:
                rows = [b"%d,%d,%d\n" % (num, qty, qty * price) if not void else b""
                        for num, qty, price, void in source[lo:hi]]
            else:
                rows = list(map(lookup, source[lo:hi]))
            cuts = list(accumulate(map(len, rows), initial=0))
            _project(pairs, answers, b"".join(rows), lo, cuts)


def improved(payload):
    if len(payload) == 3:
        source, arg, windows = payload
        op = "expand"
    else:
        op, source, arg, windows = payload
    if not windows:
        return ()
    if op == "upper" and sum(b - a for a, b in windows) <= 64 * len(windows):
        # Bound the work of the unsorted path even on repeated long ranges.
        if len(source) <= 64 * len(windows):
            text = source.upper()
            return tuple([text[a:b] for a, b in windows])
        return tuple([source[a:b].upper() for a, b in windows])
    if op == "rises" and not 0 < arg <= 255:
        return ((),) * len(windows)

    answers = dict.fromkeys(windows, () if op == "rises" else b"")
    regions = _union(answers)
    if op == "rises":
        _crossings(source, arg, regions, answers)
    elif op == "upper":
        _fixed(source, None, 1, regions, answers)
    elif op == "rgb":
        _fixed(source, arg, 3, regions, answers)
    elif op == "expand" and 1 <= len(arg[0]) <= 8 and all(len(v) == len(arg[0]) for v in arg):
        _fixed(source, arg, len(arg[0]), regions, answers)
    elif op in ("sales", "expand"):
        _variable(source, arg, regions, answers)
    else:
        raise ValueError(op)
    if len(windows) == len(answers):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, windows))
