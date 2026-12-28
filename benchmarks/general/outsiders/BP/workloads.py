"""Font preflight for fixed-cell information boards."""

from random import Random


def label():
    return ("List glyph slots for a batch of convention hall signs",
            "List glyph slots for a pictogram proof sheet across display models")


def _profiles(pick):
    # Each device packs the add-on banks it supports in catalog order.
    profiles = []
    for _ in range(12):
        banks = list(range(16))
        selected = [banks.pop(pick(len(banks))) for _ in range(6 + pick(7))]
        table = bytearray(b"?" * 256)
        table[32:127] = bytes(range(32, 127))
        for position, bank in enumerate(sorted(selected)):
            start, slot = 128 + 8 * bank, 128 + 8 * position
            table[start:start + 8] = bytes(range(slot, slot + 8))
        profiles.append(bytes(table))
    return tuple(profiles)


def _signs(pick):
    topics = (b"Paper making", b"Glass work", b"Book repair", b"Pottery",
              b"Printing", b"Wood carving", b"Textile arts", b"Origami")
    lines = []
    for panel in range(8 + pick(5)):
        for index in range(24):
            hour = 8 + index // 3
            minute = 20 * (index % 3)
            room = 10 * (panel + 1) + pick(8)
            topic = pick(len(topics))
            arrow = bytes([128 + pick(8)])
            activity = bytes([168 + topic])
            line = (arrow + b" %02d:%02d  Hall %03d " % (hour, minute, room)
                    + activity + b" " + topics[topic])
            if pick(3) == 0:
                line += b" " + bytes([224 + pick(8)])
            lines.append(line.ljust(40, b"\x00"))
    return b"".join(lines)


def _proof(pick):
    # A technician marks a selection from every bank for visual approval.
    lines = []
    for bank in range(16):
        items = list(range(8))
        chosen = [items.pop(pick(len(items))) for _ in range(4 + pick(4))]
        line = b"Set %02d \x01 " % bank
        for item in sorted(chosen):
            line += b"%d=" % item + bytes([128 + 8 * bank + item]) + b" "
        lines.append(line.ljust(40, b"\x00"))
    return b"".join(lines)


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    path = (bytes.maketrans(b"\x00\x01", b" -"), bytes(range(256)).upper())
    profiles = _profiles(pick)
    return {"ordinary": ("cover", path, profiles, _signs(pick), b""),
            "adverse": ("cover", path, profiles, _proof(pick), b"")}


def special(payload):
    """For coverage, remove absent symbols from the ordered byte universe."""
    operation, path, profiles, data, query = payload
    if operation == "cover":
        delete = bytes(range(256)).translate
        symbols = delete(None, delete(None, data))
        for table in path:
            symbols = symbols.translate(table)
        return tuple(delete(None, delete(None, symbols.translate(table)))
                     for table in profiles)

    # Positional operations require the full input, including repeated codes.
    for table in path:
        data = data.translate(table)
        query = query.translate(table)
    if operation == "render":
        return tuple(data.translate(table) for table in profiles)
    if operation == "search":
        return tuple(data.translate(t).find(query.translate(t)) for t in profiles)
    raise ValueError(operation)
