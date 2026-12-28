"""Export hierarchical typography styles as CSS variable references."""

from operator import itemgetter


def label():
    return "Typography styles to CSS variable references"


def unique(seed, n):
    families = ("Sans", "Serif", "Mono", "Slab", "Round", "Script", "Display", "Condensed")
    roles = ("Page Title", "Section Title", "Card Heading", "Body Copy",
             "Button Label", "Caption", "Menu Item", "Footnote")
    weights = ("Thin", "Light", "Regular", "Medium", "Semi Bold", "Bold", "Extra Bold", "Black")
    slants = ("Roman", "Italic")

    # An odd stride visits all 65536 style combinations before repeating.
    stride = 2 * (seed + seed // 65536) + 1
    styles = []
    for i in range(n):
        code = (seed + i * stride) % 65536
        code, family = divmod(code, 8)
        code, role = divmod(code, 8)
        code, weight = divmod(code, 8)
        size, slant = divmod(code, 2)
        styles.append(f"{families[family]}/{roles[role]}/"
                      f"{weights[weight]} {slants[slant]}/{size + 8}px")
    return tuple(styles)


def convert(item):
    name = item.lower().replace("/", "-").replace(" ", "-")
    return f"var(--{name})"


def fast(items):
    n = len(items)
    if n <= 8:
        return tuple(map(convert, items))

    # Sample at most 128 actual labels before spending space on a dictionary.
    sample = items[::(n + 127) // 128]
    distinct = None
    if len(set(sample)) < len(sample):
        distinct = dict.fromkeys(items)
        if len(distinct) == 1:
            return (convert(items[0]),) * n
        if 2 * len(distinct) > n:
            distinct = None

    names = items if distinct is None else distinct
    if len(names) <= 8:
        parts = map(convert, names)
    else:
        # Each join supplies the closing and opening text between two labels.
        # Translation preserves the inserted punctuation and NUL separator.
        table = bytes.maketrans(b" /ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                                b"--abcdefghijklmnopqrstuvwxyz")
        parts = ")\0var(--".join(names).translate(table).split("\0")
        parts[0] = "var(--" + parts[0]
        parts[-1] += ")"

    if distinct is None:
        return tuple(parts)

    # Filling existing values preserves the iteration order of the names.
    distinct.update(zip(distinct, parts))
    return itemgetter(*items)(distinct)
