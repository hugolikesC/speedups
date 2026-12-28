"""Ordered fixed-record reports with incremental repair and verified byte keys."""

from operator import itemgetter
from struct import Struct


def _sign_rule():
    digits = [str(i).zfill(2) for i in range(60)]

    def signs(records, offset):
        out = []
        for route, minute, bay, delayed in records:
            local = (minute + offset) % 1440
            suffix = "  late" if delayed else ""
            clock = f"{digits[local // 60]}:{digits[local % 60]}"
            out.append(f"{clock}  R{str(route).zfill(3)}  Bay {bay}{suffix}")
        return out

    return signs


def _weights(records, density):
    out = []
    for x, y, z, mass in records:
        charge = (x * y * z * density + 999999) // 1000000
        out.append(mass if mass >= charge else charge)
    return out


def _extrema(records, zero):
    return [(min(row) - zero, max(row) - zero) for row in records]


def _xor(a, b):
    # Combine corresponding byte positions without carrying between lanes.
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(len(a), "little")


def _book(data, width, unpack, transform, option):
    # Only index a low-diversity population. The sample is an admission
    # heuristic, never evidence for the exactness of the chosen keys.
    if len(data) < 128 * width:
        return None
    fields = Struct(f"{width}s").iter_unpack
    if len(set(fields(data[:48 * width]))) > 24:
        return None
    distinct = {}
    chunk = 512 * width
    for pos in range(0, len(data), chunk):
        distinct.update(dict.fromkeys(fields(data[pos:pos + chunk])))
        if len(distinct) > 256:
            return None
    packed = b"".join(row for row, in distinct)
    columns = [packed[i::width] for i in range(width)]
    for left, keys in enumerate(columns):
        if len(set(keys)) == len(distinct):
            right = None
            break
    else:
        # Two columns can separate rows even when neither does alone.
        for left in range(width):
            for right in range(left):
                keys = _xor(columns[left], columns[right])
                if len(set(keys)) == len(distinct):
                    break
            else:
                continue
            break
        else:
            return None

    lookup = [None] * 256
    for key, value in zip(keys, transform(unpack(packed), option)):
        lookup[key] = value
    proof = tuple((i, bytes.maketrans(keys, col)) for i, col in enumerate(columns)
                  if right is not None or i != left)
    return left, right, keys, proof, tuple(lookup)


def _gather(data, width, book, verify):
    left, right, keys, proof, lookup = book
    tags = data[left::width]
    if right is not None:
        tags = _xor(tags, data[right::width])
    if verify:
        if tags.translate(None, keys):
            return None
        for offset, translation in proof:
            if tags.translate(translation) != data[offset::width]:
                return None
    if len(tags) < 2:
        return tuple(lookup[i] for i in tags)
    return itemgetter(*tags)(lookup)


def _scatter(old, data, width, unpack, transform, option, current, first, last):
    # A byte flag indicates a mismatch. A run of width zeros might start
    # inside a row, so round its start up and check again from there.
    start, stop = first * width, last * width
    marks = _xor(old[start:stop], data[start:stop]).translate(b"\0" + b"\1" * 255)
    clean = bytes(width)
    i = 0
    while i < len(marks):
        gap = marks.find(clean, i + width)
        j = len(marks) if gap == -1 else ((gap + width - 1) // width) * width
        current[first + i // width:first + j // width] = transform(
            unpack(data[start + i:start + j]), option)
        dirty = marks.find(b"\1", j)
        if dirty == -1:
            break
        i = dirty // width * width


def _repair(old, data, width, unpack, transform, option, current):
    # Identify the longest common prefix, testing only the part of the
    # current search interval which might extend the established match.
    m = len(old) // width
    n = len(data) // width
    overlap = min(m, n)
    first, limit = 0, overlap
    while first < limit:
        mid = (first + limit + 1) >> 1
        start = first * width
        if old.startswith(data[start:mid * width], start):
            first = mid
        else:
            limit = mid - 1

    shift = m - n
    # A single insertion or deletion needs just one suffix comparison.
    if shift and old.endswith(data[(first + max(0, -shift)) * width:]):
        last = first + max(0, -shift)
    else:
        lo, last = n - (overlap - first), n
        while lo < last:
            mid = (lo + last) >> 1
            if old.startswith(data[mid * width:last * width], (mid + shift) * width):
                last = mid
            else:
                lo = mid + 1

    if shift:
        current[first:last + shift] = transform(unpack(data[first * width:last * width]), option)
        return

    if last - first > 2:
        left, right = (first + 1) * width, (last - 1) * width
        if old.startswith(data[left:right], left):
            current[first], current[last - 1] = transform(
                unpack(data[first * width:left] + data[right:last * width]), option)
            return
    if last - first <= 16:
        current[first:last] = transform(unpack(data[first * width:last * width]), option)
    else:
        _scatter(old, data, width, unpack, transform, option, current, first, last)


def _rule(tag):
    if tag == "departures":
        return Struct(">HHBB"), _sign_rule()
    if tag == "cartons":
        return Struct(">4H"), _weights
    if tag == "signal":
        return Struct(">8h"), _extrema
    raise ValueError(tag)


def _reports(tag, frames, layout, transform):
    width, unpack = layout.size, layout.iter_unpack
    options = {}
    reports = []
    last_data = last_option = None
    for option, data in frames:
        if tag == "departures":
            option %= 1440
        elif tag == "cartons" and option < 0:
            option = 0
        previous = options.get(option)
        if previous is not None and previous[0] == data:
            report = previous[1]
        else:
            old, saved, current, book = previous or (b"", None, None, None)
            shift_signal = tag == "signal" and data == last_data
            if previous is None and not shift_signal:
                book = _book(data, width, unpack, transform, option)
            report = None
            if book is not None:
                report = _gather(data, width, book, previous is not None)
                if report is None:
                    # A projected key no longer proves the entire record.
                    # Repair against the previous complete report instead.
                    book = None
                    if not shift_signal and min(len(data), len(old)) >= 16 * width:
                        current = list(saved)

            if report is None:
                if shift_signal:
                    difference = last_option - option
                    current = [(a + difference, b + difference) for a, b in reports[-1]]
                elif current is None or min(len(data), len(old)) < 16 * width:
                    current = transform(unpack(data), option)
                else:
                    _repair(old, data, width, unpack, transform, option, current)
                report = tuple(current)
            options[option] = data, report, current, book
        reports.append(report)
        last_data, last_option = data, option
    return tuple(reports)


def improved(payload):
    tag, frames = payload
    return _reports(tag, frames, *_rule(tag))
