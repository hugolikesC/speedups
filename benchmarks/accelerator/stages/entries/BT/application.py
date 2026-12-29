"""Build metric browsing paths for a custom picture frame catalog."""


def label():
    return "Metric category paths for custom picture frames"


def make(seed, n, k):
    if not n:
        return ()
    profiles = (
        b"SLIM-LINE", b"Round Edge", b"Desk & Wall", b"Shadow  Box",
        b"Deep Gallery", b"Wide Bevel", b"Float-Mount", b"Classic",
        b"Ripple Edge", b"Flat Face", b"Reverse Bevel", b"Art Deco",
        b"Narrow Rib", b"Step Edge", b"Canvas Tray", b"Double  Bead",
    )
    coatings = (
        b"Matte White", b"Blue-Grey", b"Walnut", b"Antique  Brass",
        b"Natural Oak", b"Bright Silver", b"Slate Green", b"Mahogany",
        b"Black & Gold", b"Pewter", b"White-Wash", b"Dark Copper",
        b"Satin Black", b"Ivory", b"Amber  Maple", b"Navy Blue",
    )
    categories = []
    for index in range(k):
        # An odd stride visits every combination before repeating.
        slot = (269 * seed + 1291 * index) % 16384
        profile = profiles[slot % 16]
        coating = coatings[(slot // 16) % 16]
        size = slot // 256
        if size < 32:
            width = 4 + 2 * (size % 8)
            height = width + 2 * (1 + size // 8)
            unit = b"in"
        else:
            width = 15 + 5 * (size % 8)
            height = width + 5 * (1 + (size - 32) // 8)
            unit = b"cm"
        dimensions = b"%d x %d %s" % (width, height, unit)
        categories.append(b"/".join((profile, coating, dimensions)))
    first_sku = (seed - 1) * 8192 + 1
    return tuple(categories[i % k] + b"/SKU-%013d" % (first_sku + i) for i in range(n))


def prepare(item):
    """Remove the individual product code from a supplier path."""
    return item.rpartition(b"/")[0]


def _slug(name):
    words = name.lower().replace(b"&", b" and ").replace(b"-", b" ").split()
    return b"-".join(words)


def _metric(size):
    dimensions, unit = size.lower().rsplit(None, 1)
    width, height = map(int, dimensions.split(b"x"))
    tenths_per_unit = 254 if unit == b"in" else 100
    w, w_digit = divmod(width * tenths_per_unit, 10)
    h, h_digit = divmod(height * tenths_per_unit, 10)
    return b"%d.%dx%d.%d-mm" % (w, w_digit, h, h_digit)


def finish(value):
    """Normalize a category with width and height in tenths of a millimetre."""
    profile, coating, size = value.split(b"/")
    return b"/".join((_slug(profile), _slug(coating), _metric(size)))


def fast(items):
    """Share whole categories and independently share their names and sizes."""
    routes = {}
    prefixes = {}
    dimensions = {}
    result = []
    for item in items:
        category = item.rpartition(b"/")[0]
        route = routes.get(category)
        if route is None:
            names, _, size = category.rpartition(b"/")
            prefix = prefixes.get(names)
            if prefix is None:
                profile, coating = names.split(b"/")
                prefix = _slug(profile) + b"/" + _slug(coating) + b"/"
                prefixes[names] = prefix
            suffix = dimensions.get(size)
            if suffix is None:
                suffix = dimensions[size] = _metric(size)
            routes[category] = route = prefix + suffix
        result.append(route)
    return tuple(result)
