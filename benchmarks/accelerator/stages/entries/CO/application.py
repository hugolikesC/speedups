"""Locate page-level proof marks on the sheets of a folded section."""

from operator import itemgetter


def label():
    return "Locate proof marks on folded document sections"


def make(seed, n, k):
    capacity = 9999 * 16
    first = 37 * (1 - seed) % capacity
    records = []
    for i in range(n):
        section, page = divmod((first + i % k) % capacity, 16)
        records.append(b"%04d%02d M%010d-%04d" % (section + 1, page + 1, seed, i + 1))
    return tuple(records)


def prepare(item):
    """Read the numeric page key from the fixed-width proof record."""
    return int(item[:6])


def finish(value):
    """Return the section, outer-to-inner sheet number, face and panel."""
    section, page = divmod(value, 100)
    face = min(page - 1, 16 - page)
    sheet, back = divmod(face, 2)
    side = b"back" if back else b"front"
    panel = b"right" if page % 2 else b"left"
    return b"%04d/%d/%s/%s" % (section, sheet + 1, side, panel)


def fast(items):
    if not items:
        return ()
    fields = tuple(map(itemgetter(slice(6)), items))
    labels = dict.fromkeys(fields)
    placements = {}
    for field in labels:
        page = field[4:]
        tail = placements.get(page)
        if tail is None:
            label_bytes = finish(int(field))
            placements[page] = label_bytes[4:]
        else:
            label_bytes = field[:4] + tail
        labels[field] = label_bytes
    return tuple(map(labels.__getitem__, fields))
