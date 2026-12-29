"""Category labels for a home goods catalog's image browser."""

_DEPARTMENTS = (
    "Lighting", "Seating", "Tables", "Storage", "Textiles",
    "Rugs", "Mirrors", "Tableware", "Cookware", "Decor",
)


def label():
    return "Home goods category labels from catalog image paths"


def make(seed, n, k):
    if not n:
        return ()
    first_image = 10_000 * seed
    first_category = (1009 * seed) % 10_000
    # The stride is coprime to 10,000, so each residue gets a different ID.
    return tuple(
        f"{(first_category + 3001 * (i % k)) % 10_000:04d}/image-{first_image + i:014d}.jpg"
        for i in range(n)
    )


def prepare(item):
    """Read the numeric category ID from its four-digit directory name."""
    return int(item[:4])


def finish(value):
    """Format a numeric category ID for the image browser."""
    department, collection = divmod(value, 1000)
    return f"{_DEPARTMENTS[department]} / {collection:03d}"


def fast(items):
    if not items:
        return ()
    # The directory already contains the zero-padded collection number.
    prefixes = {str(i): name + " / " for i, name in enumerate(_DEPARTMENTS)}
    return tuple(prefixes[item[0]] + item[1:4] for item in items)
