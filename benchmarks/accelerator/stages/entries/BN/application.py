"""Turn stock records into picture frame catalogue breadcrumbs."""

_PROFILES = ("Flat", "Bevelled", "Cove", "Box", "Rounded",
             "Stepped", "Fluted", "Reeded", "Floating", "Ornate")
_SURFACES = ("Matte black", "White", "Walnut", "Oak", "Maple",
             "Gold", "Silver", "Bronze", "Blue", "Red")


def label():
    return "Picture frame catalogue categories from stock records"


def make(seed, n, k):
    if not n:
        return ()
    # A stride ending in 3 visits every four-digit code before repeating.
    stride = 10 * (seed % 1000) + 3
    return tuple(
        b"%04d,L%08X,F%04d" % ((seed + stride * (i % k)) % 10000, seed, i + 1)
        for i in range(n)
    )


def prepare(item):
    return int(item[:4])


def finish(value):
    style, size = divmod(value, 100)
    profile, surface = divmod(style, 10)
    width, height = divmod(size, 10)
    return (f"Frames > {_PROFILES[profile]} > {_SURFACES[surface]} > "
            f"{20 + 5 * width} x {20 + 5 * height} cm")


def fast(items):
    if not items:
        return ()
    styles = [None] * 100
    sizes = [None] * 100
    categories = {}
    lookup = categories.get
    result = []
    append = result.append
    for item in items:
        code = item[:4]
        path = lookup(code)
        if path is None:
            style, size = divmod(int(code), 100)
            head = styles[style]
            if head is None:
                profile, surface = divmod(style, 10)
                head = f"Frames > {_PROFILES[profile]} > {_SURFACES[surface]} > "
                styles[style] = head
            tail = sizes[size]
            if tail is None:
                width, height = divmod(size, 10)
                tail = f"{20 + 5 * width} x {20 + 5 * height} cm"
                sizes[size] = tail
            path = head + tail
            categories[code] = path
        append(path)
    return tuple(result)
