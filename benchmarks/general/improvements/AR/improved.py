"""Reuse whole records on both sides of an edit in a batch of byte exports."""


def _order(row):
    key, units, cents, rate = map(int, row.split())
    gross = units * cents
    discount = (gross * rate + 5000) // 10000
    return key, gross, discount, gross - discount


def _bounds(row):
    fields = map(int, row.split())
    key = next(fields)
    left = right = next(fields)
    bottom = top = next(fields)
    for x in fields:
        y = next(fields)
        if x < left:
            left = x
        elif x > right:
            right = x
        if y < bottom:
            bottom = y
        elif y > top:
            top = y
    return key, left, bottom, right, top


def _terms(row):
    key, _, words = row.partition(b" ")
    return key, tuple(sorted(set(words.lower().split())))


class _Rows(dict):
    """Optional row index, local to one batch."""

    def __missing__(self, row):
        result = self.decode(row)
        self[row] = result
        return result


def _bulk(decode, raw):
    if not raw:
        return ()
    if decode is _order:
        # Four integers in every record, including across joined fragments.
        fields = map(int, raw.split())
        values = []
        for key, units, cents, rate in zip(fields, fields, fields, fields):
            gross = units * cents
            discount = (gross * rate + 5000) // 10000
            values.append((key, gross, discount, gross - discount))
        return tuple(values)
    return tuple(map(decode, raw.splitlines()))


def _match(old, data, i, j, limit, backward=False):
    """Length of the equal byte span from (or ending at) offsets i and j."""
    if not limit:
        return 0
    length = 0
    step = 1 << (limit.bit_length() - 1)
    while step:
        if length + step <= limit:
            if backward:
                a, b = i - length - step, j - length - step
            else:
                a, b = i + length, j + length
            if old.startswith(data[b:b + step], a):
                length += step
        step >>= 1
    return length


def _splice(old, data, cut):
    """Return offsets for two verified runs separated by a fresh gap.

    Both buffers are nonempty and LF terminated. The candidate cut starts
    a record in old. The new ranges [0,left) and [right,end) map to a
    run at cut and a suffix of old respectively.
    """
    threshold = max(1, min(len(old), len(data)) // 8)
    # A short probe can repeatedly hit a shared field. Include more context
    # during repair, while keeping substring search needles bounded.
    width = min(256, threshold)
    probe = data[:width]
    if not old.startswith(probe, cut):
        cut = old.find(b"\n" + probe) + 1
    left = 0
    if cut or old.startswith(probe):
        limit = min(len(old) - cut, len(data)) - width
        length = width + _match(old, data, cut + width, width, limit)
        left = data.rfind(b"\n", 0, length) + 1

    # The old last record can precede newly appended records in data.
    right = end = left
    pos = data.rfind(old[-width:], left)
    if pos >= 0:
        stop = pos + width
        limit = min(len(old) - width, pos - left)
        length = width + _match(old, data, len(old) - width, pos, limit, True)
        start = stop - length
        # A common suffix can begin partway through either record.
        if ((start and data[start - 1] != 10) or
                (length < len(old) and old[-length - 1] != 10)):
            start = data.index(b"\n", start, stop) + 1
        if start < stop:
            right, end = start, stop
    if left + end - right >= threshold:
        return cut, left, right, end
    return None


def _emit(out, head, pieces, last, ranges, decode):
    """Decode the additions in one batch and materialize each requested view."""
    if pieces:
        pieces.append(last)
        last = b"".join(pieces)
    values = head + _bulk(decode, last)
    previous = None
    for span in ranges:
        if span != previous:
            lo, hi = span
            result = values[lo:hi]
            previous = span
        out.append(result)


def improved(payload):
    operation, snapshots = payload
    if operation == "orders":
        decode = _order
    elif operation == "geometry":
        decode = _bounds
    elif operation == "search":
        decode = _terms
    else:
        raise ValueError(operation)

    out = []
    table = None
    old = b""
    # Each view is an interval of head + decode(pieces + old[pending:]).
    # Consecutive appends leave the raw tail in the latest input buffer.
    head = ()
    pieces, ranges = [], []
    lo = hi = pending = 0
    for data in snapshots:
        if data and data[-1] != 10:
            data += b"\n"
        if data == old:
            ranges.append((lo, hi))
            continue
        if data.startswith(old):
            hi += data.count(b"\n", len(old))
        else:
            # Once the row index exists, look for a longer leading match
            # before paying for a second search in a likely permutation.
            width = 24 if table is None else min(256, max(24, len(data) // 8))
            cut = old.find(data[:width]) if data else 0
            try_repair = table is None or cut >= 0
            if cut < 1 or old[cut - 1] != 10:
                cut = 0
            shared = len(old) - cut
            if cut and shared <= len(data) and data.startswith(memoryview(old)[cut:]):
                pieces.append(old[pending:])
                pending = shared
                lo += old.count(b"\n", 0, cut)
                hi += data.count(b"\n", shared)
            else:
                if ranges:
                    _emit(out, head, pieces, old[pending:], ranges, decode)
                pieces, ranges = [], []
                lo = 0
                if not data:
                    head = ()
                    hi = pending = 0
                elif try_repair and (patch := _splice(old, data, cut)) is not None:
                    cut, left, right, pending = patch
                    prior = out[-1]
                    first = old.count(b"\n", 0, cut)
                    head = prior[first:first + data.count(b"\n", 0, left)]
                    if right < pending:
                        count = data.count(b"\n", right, pending)
                        head += _bulk(decode, data[left:right]) + prior[-count:]
                    hi = len(head) + data.count(b"\n", pending)
                else:
                    # Disorder. Index just the last view on first use.
                    # Future intervals can resume from this decoded head.
                    if table is None:
                        table = _Rows(zip(old.splitlines(), out[-1]))
                        table.decode = decode
                        decode = table.__getitem__
                    head = tuple(map(decode, data.splitlines()))
                    hi, pending = len(head), len(data)
                    out.append(head)
                    old = data
                    continue
        ranges.append((lo, hi))
        old = data
    if ranges:
        _emit(out, head, pieces, old[pending:], ranges, decode)
    return tuple(out)
