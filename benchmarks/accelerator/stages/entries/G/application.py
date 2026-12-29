"""Preview the space reserved for files in a staging area."""


def label():
    return "File staging reservations in MiB"


def make(seed, n, k):
    """Choose distinct byte counts inside k allocation intervals."""
    if not n:
        return ()
    high, low = divmod(seed, 65_536)
    offset = high + low * 9973
    sizes = []
    for i in range(n):
        # Both strides are odd, so neither walk repeats within 8192 steps.
        interval = (low + 40_503 * (i % k)) % 65_536
        position = (offset + i * 161_803) % 262_144
        sizes.append(interval * 262_144 + position + 1)
    return tuple(sizes)


def prepare(item):
    """Encode the scheduler's reservation field as decimal KiB in ASCII."""
    blocks = (item + 262_143) // 262_144
    return b"%d" % (blocks * 256)


def finish(value):
    """Show the reservation in MiB with two decimal places."""
    return f"{int(value) / 1024:.2f} MiB"


def fast(items):
    """Preview reservations without encoding and parsing the wire field."""
    if not items:
        return ()
    labels = {}
    suffixes = [None] * 4
    result = []
    for size in items:
        quarters = (size + 262_143) >> 18
        text = labels.get(quarters)
        if text is None:
            fraction = quarters & 3
            suffix = suffixes[fraction]
            if suffix is None:
                suffix = suffixes[fraction] = f".{fraction * 25:02d} MiB"
            text = labels[quarters] = str(quarters >> 2) + suffix
        result.append(text)
    return tuple(result)
