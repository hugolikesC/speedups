"""Direct byte filters compiled from each catalog's grouping attributes."""

from itertools import compress


def _partitions(attribute, count, alphabet):
    # A missing group has no input codes. An empty deletion list keeps all.
    buckets = [bytearray() for _ in range(count)]
    for code, group in enumerate(attribute):
        if group < count:
            buckets[group].append(code)
    return [alphabet.translate(None, bucket) if bucket else None for bucket in buckets]


def _alarms(data, limits, alphabet):
    rows = {}
    previous = stride = 0
    for limit in sorted(set(limits)):
        delta = limit - previous
        if delta and data:
            if delta != stride:
                stride = delta
                drop = alphabet[:delta]
                subtract = alphabet[-delta:] + alphabet[:-delta]
            data = data.translate(subtract, drop)
        rows[limit] = data
        previous = limit
    return tuple(rows[t] for t in limits)


def competitor(payload):
    data, spec = payload
    alphabet = bytes(range(256))
    kind = spec[0]
    if kind == "alarms":
        return _alarms(data, spec[1], alphabet)

    out = []
    if kind == "graphics":
        _, layers, materials, layer, material, local, channels = spec
        masks = _partitions(material, materials, alphabet)
        for drop in _partitions(layer, layers, alphabet):
            raw = data.translate(None, drop) if drop is not None else b""
            out.append(raw.translate(local))
            for mask in masks:
                pixels = raw.translate(None, mask) if mask is not None else b""
                for table in channels:
                    out.append(pixels.translate(table))
    elif kind == "print":
        _, lines, line, program, stations = spec
        skipped = bytes(255) + b"\x01"
        commands = [(table, bytes(compress(alphabet, table.translate(skipped))))
                    for table in stations]
        for drop in _partitions(line, lines, alphabet):
            raw = data.translate(None, drop) if drop is not None else b""
            out.append(raw.translate(program))
            for table, omit in commands:
                out.append(raw.translate(table, omit))
    else:
        raise ValueError("unknown projection")
    return tuple(out)
