"""Match printed studio fixture tags to compact inventory codes."""


def label():
    return "Normalize studio lighting fixture tags"


def unique(seed, n):
    families = (b"Par", b"wash", b"Spot", b"led", b"Bar", b"beam")
    tags = []
    for i in range(n):
        family = families[(seed + i) % len(families)]
        tag = b"%s %08x-%04d" % (family, seed, i + 1)
        tags.append(tag.center(20))
    return tuple(tags)


def convert(item):
    return item.replace(b" ", b"").upper()


def fast(items):
    if len(items) < 4:
        return tuple(map(convert, items))
    lower = b"abcdefghijklmnopqrstuvwxyz"
    table = bytes.maketrans(lower, lower.upper())
    # Printable tags cannot contain NUL. Translation preserves this separator.
    batch = b"\0".join(items)
    return tuple(batch.translate(table, b" ").split(b"\0"))
