"""Export hierarchical type style labels as CSS custom property names."""


def label():
    return "Export type styles as CSS custom property names"


def unique(seed, n):
    families = ("Column Sans", "Lattice Serif", "Dune Grotesk", "Tile Mono",
                "Arc Slab", "Beacon Sans", "Ribbon Serif", "Grid Mono")
    weights = ("Thin", "Extra Light", "Light", "Regular",
               "Medium", "Semi Bold", "Bold", "Extra Bold")
    # An odd stride visits each 16-bit style code once before repeating.
    code = (40503 * seed) & 65535
    stride = 7919 + 2 * (seed + (seed >> 16))
    items = []
    for _ in range(n):
        family = families[code & 7]
        face = weights[(code >> 3) & 7]
        if code & 64:
            face += " Italic"
        halves = 20 + ((code >> 7) & 63)
        size = str(halves // 2) + (".5" if halves & 1 else "")
        height = (halves + 1) // 2 + 1 + (code >> 13)
        items.append(f"{family}/{face}/{size}px/{height}px")
        code = (code + stride) & 65535
    return tuple(items)


def convert(item):
    slug = item.lower().replace("/", "_").replace(" ", "-").replace(".", "p")
    return "--type-" + slug


def fast(items):
    n = len(items)
    if n <= 8:
        return tuple(map(convert, items))

    keys = dict.fromkeys(items)
    if len(keys) == 1:
        return (convert(items[0]),) * n
    compact = 2 * len(keys) <= n
    source = keys if compact else items

    if len(source) <= 8:
        names = map(convert, source)
    else:
        # Each substitution maps one ASCII character to one other character.
        table = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ/ .",
                              "abcdefghijklmnopqrstuvwxyz_-p")
        batch = "\n--type-".join(source)
        names = batch.translate(table).split("\n")
        names[0] = "--type-" + names[0]

    if compact:
        # Only overwrite values, preserving the original order of the keys.
        keys.update(zip(keys, names))
        return tuple(map(keys.__getitem__, items))
    return tuple(names)
