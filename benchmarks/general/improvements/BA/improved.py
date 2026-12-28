"""Evaluate conjunctive filters by packing a whole axis of the answer."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, chain


def _emit(columns, rules, height, full, reports=None):
    """Intersect record sets for each rule, then transpose once in bytes."""
    blocks = []
    for rule in rules:
        live = full
        for i in rule:
            # With a single possible report, testing it directly avoids
            # materializing a new column just for a rare surviving lead.
            if reports is not None and live.bit_count() == 1 and i not in columns:
                if columns.checks[i] in reports[live.bit_length() // 8]:
                    continue
                live = 0
                break
            live &= columns[i]
            if not live:
                break
        blocks.append(live.to_bytes(height, "little"))
    grid = b"".join(blocks)
    del blocks
    return tuple(grid[i::height] for i in range(height))


class _SearchColumns(dict):
    """Materialize a phrase only when some surviving record needs it."""

    def __init__(self, checks, records, full):
        self.checks = checks
        self.ends = list(accumulate(map(len, records)))
        self.text = b"".join(records)
        self.cache = {b"": full}
        # Small batches can label every byte with its report in one byte.
        self.owners = None
        if len(records) <= 256:
            self.owners = b"".join(bytes((i,)) * len(r) for i, r in enumerate(records))

    def __missing__(self, i):
        phrase = self.checks[i]
        cache = self.cache
        if phrase not in cache:
            ends = self.ends
            text = self.text
            owners = self.owners
            size = len(phrase)
            matches = bytearray(len(ends))
            start = 0
            # No separator is safe for arbitrary bytes. Check the end of
            # the containing record, then jump to the next record.
            while True:
                pos = text.find(phrase, start)
                if pos < 0:
                    break
                row = owners[pos] if owners is not None else bisect_right(ends, pos)
                start = ends[row]
                if pos + size <= start:
                    matches[row] = 1
            cache[phrase] = int.from_bytes(matches, "little")
        self[i] = result = cache[phrase]
        return result


def _kits(checks, used, records, full):
    # If a complete rectangular byte matrix is economical, gather each
    # requested column by slicing, then evaluate a bound by translation.
    stride = len(records[0])
    matrix = None
    if 0 < stride <= 4 * len(used) and all(len(r) == stride for r in records):
        try:
            matrix = b"".join(map(bytes, records))
        except (ValueError, OverflowError, TypeError):
            pass

    columns = {}
    tables = {}
    for i in used:
        part, minimum = checks[i]
        if matrix is None or type(minimum) is not int:
            flags = bytes(stock[part] >= minimum for stock in records)
        elif minimum <= 0:
            columns[i] = full
            continue
        elif minimum > 255:
            columns[i] = 0
            continue
        else:
            table = tables.get(minimum)
            if table is None:
                table = bytes(minimum) + b"\x01" * (256 - minimum)
                tables[minimum] = table
            flags = matrix[part % stride::stride].translate(table)
        columns[i] = int.from_bytes(flags, "little")
    return columns


def _calendar(checks, rules, records):
    # Dual orientation. An appointment supplies a point, so compile the
    # rule counters for every region between adjacent window endpoints.
    width = len(rules)
    depth = max(map(len, rules))
    if not depth:
        return (b"\x01" * width,) * len(records)
    lane = (depth.bit_length() + 8) // 8
    bits = 8 * lane
    weights = {}
    for j, rule in enumerate(rules):
        mark = 1 << (j * bits)
        for i in rule:
            weights[i] = weights.get(i, 0) + mark

    ones = int.from_bytes((b"\x01" + bytes(lane - 1)) * width, "little")
    guard = ones << (bits - 1)
    yes = b"\x01" * width
    total = sum(map(len, records))
    if not total:
        return (yes,) * len(records)

    # For long sorted schedules, the existing binary searches can avoid
    # reading nearly all the points. OR the corresponding one-bit masks.
    if total > len(records) * len(weights) * 4:
        tests = []
        for i, weight in weights.items():
            a, b = checks[i]
            affected = ones ^ (((guard - weight) >> (bits - 1)) & ones)
            tests.append((a, b, affected))
        rows = []
        for times in records:
            blocked = 0
            n = len(times)
            for a, b, mask in tests:
                pos = bisect_left(times, a)
                if pos < n and times[pos] < b:
                    blocked |= mask
            rows.append(yes if not blocked else
                        (ones ^ blocked).to_bytes(lane * width, "little")[::lane])
        return tuple(rows)

    deltas = {}
    for i, weight in weights.items():
        a, b = checks[i]
        if a < b:
            deltas[a] = deltas.get(a, 0) + weight
            deltas[b] = deltas.get(b, 0) - weight
    if not deltas:
        return (yes,) * len(records)
    bounds = sorted(deltas)
    origin, stop = bounds[0], bounds[-1]
    levels = list(accumulate(map(deltas.__getitem__, bounds), initial=0))

    # Limit replication by both input size and the number of segments.
    lookup = None
    if (all(type(t) is int for t in bounds) and
            stop - origin <= min(4 * total, 64 * len(bounds))):
        lookup = []
        for j in range(1, len(bounds)):
            lookup.extend([levels[j]] * (bounds[j] - bounds[j - 1]))

    rows = []
    for times in records:
        if not times:
            rows.append(yes)
            continue
        blocked = 0
        if lookup is not None:
            if times[0] < origin or times[-1] >= stop:
                times = times[bisect_left(times, origin):bisect_left(times, stop)]
            try:
                for t in times:
                    blocked |= lookup[t - origin]
            except TypeError:
                # Non-integral appointment times also have exact regions.
                lookup = None
        if lookup is None:
            for t in times:
                blocked |= levels[bisect_right(bounds, t)]
        if not blocked:
            rows.append(yes)
        else:
            passed = ((guard - blocked) >> (bits - 1)) & ones
            rows.append(passed.to_bytes(lane * width, "little")[::lane])
    return tuple(rows)


def improved(payload):
    kind, checks, rules, records = payload
    height = len(records)
    if not height:
        return ()
    if not any(rules):
        return (b"\x01" * len(rules),) * height
    if kind == "calendar":
        return _calendar(checks, rules, records)
    full = int.from_bytes(b"\x01" * height, "little")
    if kind == "search":
        columns = _SearchColumns(checks, records, full)
        return _emit(columns, rules, height, full, records)
    elif kind == "kits":
        used = set(chain.from_iterable(rules))
        columns = _kits(checks, used, records, full)
        if all(mask == full for mask in columns.values()):
            return (b"\x01" * len(rules),) * height
    else:
        raise ValueError(kind)
    return _emit(columns, rules, height, full)
