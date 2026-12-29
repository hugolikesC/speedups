"""Link packed product records to their category pages in a static catalog."""

_DEPARTMENTS = ("art", "books", "crafts", "decor", "electronics", "furniture",
                "garden", "hardware")


def label():
    return "Catalog category links from packed product numbers"


def make(seed, n, k):
    """Encode a four-byte category tag followed by a two-byte variant."""
    batch, start = divmod(seed - 1, 20800)
    offset = 3137 * start
    prefixes = []
    for residue in range(k):
        category = (offset + 137 * residue) % 20800
        letters, family = divmod(category, 100)
        department, section = divmod(letters, 26)
        tag = b"%c%c%02d" % (65 + department, 65 + section, family)
        prefixes.append(int.from_bytes(tag, "big") << 16)
    return tuple(prefixes[i % k] | (batch + i + 1) for i in range(n))


def prepare(item):
    """Extract the category tag used in the catalog feed."""
    return (item >> 16).to_bytes(4, "big")


def finish(value):
    """Produce the public category URL path."""
    department = _DEPARTMENTS[value[0] - 65]
    slug = value.decode("ascii").lower()
    return f"/catalog/{department}/{slug[1]}/{slug}.html"


def fast(items):
    """Reuse complete links and share their independent path components."""
    links = {}
    stems = {}
    endings = {}
    lookup = links.get
    result = []
    append = result.append
    for item in items:
        tag = item >> 16
        path = lookup(tag)
        if path is None:
            letters = tag >> 16
            stem = stems.get(letters)
            if stem is None:
                department = _DEPARTMENTS[(letters >> 8) - 65]
                pair = letters.to_bytes(2, "big").decode("ascii").lower()
                stem = f"/catalog/{department}/{pair[1]}/{pair}"
                stems[letters] = stem

            digits = tag & 65535
            ending = endings.get(digits)
            if ending is None:
                ending = digits.to_bytes(2, "big").decode("ascii") + ".html"
                endings[digits] = ending

            path = stem + ending
            links[tag] = path
        append(path)
    return tuple(result)
