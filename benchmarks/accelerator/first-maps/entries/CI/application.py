"""Build link slugs for periodical articles in a library reading list."""

_DROP = b"'.:,()"


def label():
    return "Reading list links for periodical articles"


def unique(seed, n):
    journals = (
        b"Paper & Ink", b"The Maker's Desk", b"Studio Quarterly", b"Map Room",
        b"Line & Form", b"Art on Paper", b"Print Exchange", b"Book Arts",
        b"TYPE", b"City Sketches", b"Light & Shade", b"The Design Shelf",
        b"Small Press", b"Pattern Book", b"Colour Notes", b"Letter & Line",
    )
    columns = (
        b"Editor's Note", b"Tools & Materials", b"Reader's Shelf", b"Work in Progress",
        b"Q & A", b"New Editions", b"From the Archive", b"Exhibits",
    )
    # An odd stride visits every one of the 16 * 64 * 8 issue codes.
    start = seed + (seed >> 13)
    step = 2 * (563 * seed + (seed >> 12)) + 1
    rows = []
    for i in range(n):
        code = (start + i * step) % 8192
        journal = journals[code % 16]
        volume = 1 + (code // 16) % 64
        number = 1 + code // 1024
        column = columns[(volume + 3 * number + seed) % 8]
        rows.append(b"%s: %s (Vol. %d, No. %d)" % (journal, column, volume, number))
    return tuple(rows)


def convert(item):
    heading = item.lower().translate(None, _DROP)
    return heading.replace(b" ", b"-").replace(b"&", b"and")


def fast(items):
    n = len(items)
    if n < 3:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    reuse = False
    if n >= 64:
        step = n // 64
        sample = items[:64 * step:step]
        reuse = (64 - len(set(sample))) * step >= 16
    source = tuple(dict.fromkeys(items)) if reuse else items

    table = bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ ",
                            b"abcdefghijklmnopqrstuvwxyz-")
    joined = b"\x00".join(source).translate(table, _DROP)
    slugs = joined.replace(b"&", b"and").split(b"\x00")
    if reuse:
        links = dict(zip(source, slugs))
        return tuple(map(links.__getitem__, items))
    return tuple(slugs)
