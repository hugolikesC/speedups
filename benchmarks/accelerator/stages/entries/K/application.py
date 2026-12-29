"""Turn carton scan records into shelf labels for printed products."""


def label():
    return "Print carton labels by design number and edition"


def make(seed, n, k):
    """Cycle through k catalogue entries, giving each carton its own serial."""
    first = seed * 10_000
    rows = []
    for i in range(n):
        slot = (first + i % k) % (999_999 * 26)
        design, edition = divmod(slot, 26)
        rows.append(f"{design + 1:06d}{edition + 1:02d}|{first + i + 1:014d}")
    return tuple(rows)


def prepare(item):
    """Read the inventory system's numeric product ID."""
    return int(item[:8])


def finish(value):
    """Print the six-digit design and its one-based edition as a letter."""
    design, edition = divmod(value, 100)
    return f"{design:06d}-{chr(64 + edition)}"


def fast(items):
    """Preserve the padded design field and share just the edition suffix."""
    endings = {}
    out = []
    for item in items:
        digits = item[6:8]
        ending = endings.get(digits)
        if ending is None:
            ending = "-" + chr(64 + int(digits))
            endings[digits] = ending
        out.append(item[:6] + ending)
    return tuple(out)
