"""Reports from fixed-width binary snapshots, with exact changed-row bounds."""

from struct import Struct


def _decode(tag, option, records):
    if tag == "signal":
        return tuple((min(r) - option, max(r) - option) for r in records)

    result = []
    append = result.append
    if tag == "cartons":
        for width, depth, height, mass in records:
            charge = (width * depth * height * option + 999_999) // 1_000_000
            append(mass if mass >= charge else charge)
    else:
        for route, minute, bay, late in records:
            local = (minute + option) % 1440
            pattern = "%02d:%02d  R%03d  Bay %d  late" if late else "%02d:%02d  R%03d  Bay %d"
            append(pattern % (local // 60, local % 60, route, bay))
    return tuple(result)


class _Stock(dict):
    """Interpret each native word as an opaque key for eight original bytes."""

    def __init__(self, density, layout):
        self.density = density
        self.pack = Struct("@Q").pack
        self.unpack = layout.unpack

    def __missing__(self, key):
        x, y, z, mass = self.unpack(self.pack(key))
        weight = (x * y * z * self.density + 999_999) // 1_000_000
        value = mass if mass >= weight else weight
        self[key] = value
        return value


def _patch(tag, option, layout, previous, data, current):
    old, number, answers, _ = previous
    if number is None:
        number = int.from_bytes(old, "little")
    width = layout.size
    bits = 8 * width
    old_n, n = len(answers), len(data) // width
    overlap = min(old_n, n)
    diff = number ^ current

    # Low-order bits correspond to leading rows. Without the length cap,
    # trailing all-zero records could disappear in the integer representation.
    first = overlap
    if diff:
        first = min(first, ((diff & -diff).bit_length() - 1) // bits)
    if old_n != n:
        # Match from the right by discarding the excess leading records.
        if old_n > n:
            diff = (number >> ((old_n - n) * bits)) ^ current
        else:
            diff = (current >> ((n - old_n) * bits)) ^ number
    aligned_end = (diff.bit_length() + bits - 1) // bits
    suffix = min(overlap - first, overlap - aligned_end)
    end = n - suffix

    # Equal-size edits can have widely separated islands. Peel a bounded
    # number of individual rows, then decode a compact contiguous interval.
    isolated = []
    if old_n == n:
        if end - first > 16 and diff.bit_count() > 24 * bits:
            return _decode(tag, option, layout.iter_unpack(data))
        while end - first > 16:
            if len(isolated) == 8:
                return _decode(tag, option, layout.iter_unpack(data))
            isolated.append(end - 1)
            diff &= (1 << ((end - 1) * bits)) - 1
            end = (diff.bit_length() + bits - 1) // bits
    result = list(answers)
    for i in isolated:
        record = layout.unpack_from(data, i * width)
        result[i] = _decode(tag, option, (record,))[0]
    stop = end if old_n == n else old_n - suffix
    result[first:stop] = _decode(tag, option, layout.iter_unpack(data[first*width:end*width]))
    return tuple(result)


def competitor(payload):
    tag, frames = payload
    if tag == "cartons":
        layout = Struct(">4H")
    elif tag == "departures":
        layout = Struct(">HHBB")
    elif tag == "signal":
        layout = Struct(">8h")
    else:
        raise ValueError(tag)

    recent = {}
    reports = []
    last_data = last_option = last_number = None
    for option, data in frames:
        previous = recent.get(option)
        if previous is not None and previous[0] == data:
            _, number, answers, stock = previous
        elif tag == "signal" and last_option != option and last_data == data:
            shift = last_option - option
            answers = tuple((a + shift, b + shift) for a, b in reports[-1])
            number, stock = last_number, None
        else:
            number = None
            stock = previous[3] if previous is not None else None
            if tag == "cartons" and previous is None and len(data) >= 256:
                sample = memoryview(data[:512]).cast("Q")
                if len(set(sample)) * 2 <= len(sample):
                    stock = _Stock(option, layout)
            if stock is not None and data:
                raw = memoryview(data).cast("Q")
                before = len(stock)
                answers = tuple(map(stock.__getitem__, raw))
                if len(stock) - before > len(raw) // 2:
                    stock = None
            elif previous is None or min(len(data), len(previous[0])) < 16*layout.size:
                answers = _decode(tag, option, layout.iter_unpack(data))
            else:
                number = int.from_bytes(data, "little")
                answers = _patch(tag, option, layout, previous, data, number)
        recent[option] = data, number, answers, stock
        reports.append(answers)
        last_option, last_data, last_number = option, data, number
    return tuple(reports)
