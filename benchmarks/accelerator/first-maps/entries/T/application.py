"""Canonical room labels for a hotel directory."""


def label():
    return "Uppercase room labels for a hotel directory"


def unique(seed, n):
    # Each directory has eight properties. An odd stride visits all 8192
    # combinations before repeating, interleaving the property exports.
    start, directory = divmod(seed - 1, 131072)
    rows = []
    for i in range(n):
        slot = (start + 1093 * i) % 8192
        hotel, room = divmod(slot, 1024)
        wing, room = divmod(room, 256)
        level, door = divmod(room, 32)
        number = 8 * directory + hotel + 1
        prefix = "h" if number % 2 else "H"
        compass = "nesw" if number % 4 < 2 else "NESW"
        rows.append(f"{prefix}{number:04d}-{compass[wing]}-{level + 1}{door + 1:02d}")
    return tuple(rows)


def convert(item):
    return item.upper()


def fast(items):
    return tuple(map(str.upper, items))
