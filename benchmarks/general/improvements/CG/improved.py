"""Compile groups of ordered byte projections onto smaller source streams."""

from collections import defaultdict
from itertools import compress


def _tile(data):
    """A missed period costs an opportunity. Accept only proved whole tiles."""
    n = len(data)
    probe = n.bit_length()
    if n and n >= 2 * probe:
        horizon = min(n // 2, probe << (probe // 2))
        step = data.find(data[:probe], 1, horizon + probe)
        if step > 0 and n % step == 0 and data.startswith(memoryview(data)[:-step], step):
            return data[:step], n // step
    return data, 1


def _cascade(data, repeats, levels, alphabet):
    rows = {}
    previous = stride = 0
    for level in sorted(set(levels)):
        delta = level - previous
        if level == 256:
            data = b""
        elif level == 255:
            data = bytes(data.count(255 - previous))
        elif delta and data:
            if delta != stride:
                subtract = alphabet[-delta:] + alphabet[:-delta]
                drop = alphabet[:delta]
                stride = delta
            data = data.translate(subtract, drop)
        previous = level
        rows[level] = data * repeats
    return tuple(rows[level] for level in levels)


def _partitions(domain, labels, count):
    groups = defaultdict(bytearray)
    for code in domain:
        key = labels[code]
        if key < count:
            groups[key].append(code)
    return [(bytes(bucket), key) for key, bucket in groups.items()]


def _route(data, domain, groups):
    """Join narrow branches under a raw filter when the estimated reads fall."""
    size = len(groups)
    if not data or not size:
        return
    if size <= 3:
        for codes, target in groups:
            yield data, domain.translate(None, codes), codes, target
        return

    # Balance the number of selectors, allowing unions of overlapping sets.
    arity = 2 if size == 4 else 3
    width, extra = divmod(size, arity)
    start = 0
    for branch in range(arity):
        stop = start + width + (branch < extra)
        children = groups[start:stop]
        start = stop
        if len(children) > 1:
            union = b"".join(codes for codes, _ in children)
            drop = domain.translate(None, union)
            if len(children) * len(drop) > len(domain):
                reduced = data.translate(None, drop)
                kept = domain.translate(None, drop)
                yield from _route(reduced, kept, children)
                continue
        yield from _route(data, domain, children)


def _recode(names, columns):
    """Can an emitted name replace its source code for every child?"""
    result = []
    for values in columns:
        mapping = bytes.maketrans(names, values)
        if names.translate(mapping) != values:
            return None
        result.append(mapping)
    return result


def _emit(source, drop, codes, fields, rows, repeats):
    """Fuse filtering and a required output even when selectors are equal."""
    if len(fields) == 1:
        slot, table = fields[0]
        rows[slot] = source.translate(table, drop) * repeats
        return
    unique = {}
    copies = []
    for slot, table in fields:
        values = codes.translate(table)
        if values in unique:
            copies.append((slot, unique[values][0]))
        else:
            unique[values] = slot, table
    if drop and len(unique) > 1:
        # If any column suffices, one with maximum image size must suffice.
        names = max(unique, key=lambda values: len(set(values)))
        slot, table = unique.pop(names)
        maps = _recode(names, unique)
        if maps is not None:
            source = source.translate(table, drop)
            rows[slot] = source * repeats
            for (slot, _), mapping in zip(unique.values(), maps):
                rows[slot] = source.translate(mapping) * repeats
        else:
            unique[names] = slot, table
            source = source.translate(None, drop)
            for slot, table in unique.values():
                rows[slot] = source.translate(table) * repeats
    else:
        for slot, table in unique.values():
            rows[slot] = source.translate(table, drop) * repeats
    for slot, original in copies:
        rows[slot] = rows[original]


def _children(source, drop, codes, parent, tables):
    """Use a required parent stream when it preserves child decisions."""
    if drop and tables:
        names = codes.translate(parent)
        recoded = _recode(names, (codes.translate(table) for table in tables))
        if recoded is not None:
            output = source.translate(parent, drop)
            return output, output, names, recoded
    raw = source.translate(None, drop) if drop else source
    return raw.translate(parent), raw, codes, tables


def improved(payload):
    data, spec = payload
    alphabet = bytes(range(256))
    data, repeats = _tile(data)
    kind = spec[0]
    if kind == "alarms":
        return _cascade(data, repeats, spec[1], alphabet)
    if kind == "graphics":
        _, count, materials, labels, material, parent, channels = spec
        tables = (material, *channels)
        width = 1 + materials * len(channels)
    elif kind == "print":
        _, count, labels, parent, tables = spec
        width = 1 + len(tables)
        enabled = bytes([1]) * 255 + b"\0"
    else:
        raise ValueError("unknown projection")

    rows = [b""] * (count * width)
    outer = _partitions(alphabet, labels, count)
    for source, drop, codes, group in _route(data, alphabet, outer):
        pos = group * width
        if width == 1:
            rows[pos] = source.translate(parent, drop) * repeats
            continue
        output, stream, domain, attrs = _children(source, drop, codes, parent, tables)
        rows[pos] = output * repeats
        if not stream:
            continue
        if kind == "graphics":
            children = []
            for part, tag in _partitions(domain, attrs[0], materials):
                start = pos + 1 + tag * len(channels)
                children.append((part, list(enumerate(attrs[1:], start))))
        else:
            masks = {}
            for slot, table in enumerate(attrs, pos + 1):
                active = bytes(compress(domain, domain.translate(table).translate(enabled)))
                if active:
                    masks.setdefault(active, []).append((slot, table))
            children = sorted(masks.items(), key=lambda pair: len(pair[0]))
        for args in _route(stream, domain, children):
            _emit(*args, rows, repeats)
    return tuple(rows)
